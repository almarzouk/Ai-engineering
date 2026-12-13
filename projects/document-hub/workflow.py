"""Resumable invoice intake with a SQLite-backed operator queue."""
from argparse import ArgumentParser
from contextlib import closing, contextmanager
import hashlib
import json
from pathlib import Path
import sqlite3
import time

from extract import MAX_SOURCE_BYTES, extract_bytes

ATTEMPT_LIMIT = 3
LEASE_SECONDS = 30

SCHEMA = """
CREATE TABLE IF NOT EXISTS invoice_jobs (
    tenant TEXT NOT NULL, event TEXT NOT NULL, filename TEXT NOT NULL,
    digest TEXT NOT NULL, payload BLOB NOT NULL,
    status TEXT NOT NULL, available_at INTEGER NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0, revision INTEGER NOT NULL DEFAULT 0,
    lease_until INTEGER, detail TEXT, reviewer TEXT, reviewed_at INTEGER,
    PRIMARY KEY (tenant, event)
)
"""


@contextmanager
def database(path: Path):
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.row_factory = sqlite3.Row
        connection.execute(SCHEMA)
        yield connection


def submit(path: Path, tenant: str, event: str, source: Path, now: int) -> str:
    with source.open("rb") as stream:
        payload = stream.read(MAX_SOURCE_BYTES + 1)
    if len(payload) > MAX_SOURCE_BYTES:
        raise ValueError("Invoice source exceeds the size limit")
    digest = hashlib.sha256(payload).hexdigest()
    with database(path) as connection:
        result = connection.execute(
            """
            INSERT INTO invoice_jobs (tenant,event,filename,digest,payload,status,available_at)
            VALUES (?,?,?,?,?,'queued',?) ON CONFLICT (tenant,event) DO NOTHING
            """, (tenant, event, source.name, digest, payload, now),
        )
        saved = connection.execute(
            "SELECT filename,digest FROM invoice_jobs WHERE tenant=? AND event=?", (tenant, event),
        ).fetchone()
        if (saved["filename"], saved["digest"]) != (source.name, digest):
            raise ValueError("Event already registered with different source data")
        return "created" if result.rowcount else "replay"


def claim(path: Path, tenant: str, now: int):
    with database(path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            """
            UPDATE invoice_jobs SET status='failed', lease_until=NULL, revision=revision+1,
              detail='Lease expired after final attempt'
            WHERE tenant=? AND status='running' AND lease_until<=? AND attempts>=?
            """, (tenant, now, ATTEMPT_LIMIT),
        )
        job = connection.execute(
            """
            SELECT event,filename,payload,attempts,revision FROM invoice_jobs
            WHERE tenant=? AND attempts<? AND
              ((status='queued' AND available_at<=?) OR (status='running' AND lease_until<=?))
            ORDER BY available_at,event LIMIT 1
            """, (tenant, ATTEMPT_LIMIT, now, now),
        ).fetchone()
        if job is None:
            return None
        connection.execute(
            """
            UPDATE invoice_jobs SET status='running', lease_until=?, attempts=attempts+1,
              revision=revision+1 WHERE tenant=? AND event=?
            """, (now + LEASE_SECONDS, tenant, job["event"]),
        )
        return {**dict(job), "attempts": job["attempts"] + 1, "revision": job["revision"] + 1}


def process_one(path: Path, tenant: str, *, clock=time.time, extractor=extract_bytes):
    job = claim(path, tenant, int(clock()))
    if job is None:
        return None
    status, detail = "pending_review", None
    try:
        detail = json.dumps(extractor(job["payload"], job["filename"]), ensure_ascii=False)
    except ValueError as error:
        status, detail = "invalid", str(error)
    except TimeoutError:
        status = "queued" if job["attempts"] < ATTEMPT_LIMIT else "failed"
        detail = "Transient extraction timeout"

    now = int(clock())
    available = now + min(30, 2 ** job["attempts"]) if status == "queued" else now
    with database(path) as connection:
        result = connection.execute(
            """
            UPDATE invoice_jobs SET status=?, detail=?, available_at=?, lease_until=NULL,
              revision=revision+1 WHERE tenant=? AND event=? AND revision=?
              AND status='running' AND lease_until>?
            """, (status, detail, available, tenant, job["event"], job["revision"], now),
        )
    return {"event": job["event"], "status": status if result.rowcount else "claim_expired"}


def review(path: Path, tenant: str, event: str, revision: int, decision: str, reviewer: str, now: int) -> bool:
    if decision not in {"approved", "rejected"} or not reviewer.strip():
        raise ValueError("Expected a reviewer and a supported review decision")
    with database(path) as connection:
        result = connection.execute(
            """
            UPDATE invoice_jobs SET status=?, reviewer=?, reviewed_at=?, revision=revision+1
            WHERE tenant=? AND event=? AND revision=? AND status='pending_review'
            """, (decision, reviewer, now, tenant, event, revision),
        )
    return result.rowcount == 1


def inspect(path: Path, tenant: str, event: str):
    with database(path) as connection:
        row = connection.execute(
            """
            SELECT event,status,attempts,revision,available_at,detail,reviewer
            FROM invoice_jobs WHERE tenant=? AND event=?
            """, (tenant, event),
        ).fetchone()
        return dict(row) if row else None


def main():
    parser = ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("tenant")
    actions = parser.add_subparsers(dest="action", required=True)
    enqueue = actions.add_parser("submit")
    enqueue.add_argument("event")
    enqueue.add_argument("source", type=Path)
    actions.add_parser("work")
    get = actions.add_parser("show")
    get.add_argument("event")
    decide = actions.add_parser("review")
    decide.add_argument("event")
    decide.add_argument("revision", type=int)
    decide.add_argument("decision", choices=("approved", "rejected"))
    decide.add_argument("reviewer")
    args = parser.parse_args()
    now = int(time.time())
    try:
        if args.action == "submit":
            result = {"status": submit(args.database, args.tenant, args.event, args.source, now)}
        elif args.action == "work":
            result = process_one(args.database, args.tenant)
        elif args.action == "show":
            result = inspect(args.database, args.tenant, args.event)
        else:
            accepted = review(args.database, args.tenant, args.event, args.revision, args.decision, args.reviewer, now)
            if not accepted:
                parser.exit(3, "Review declined: reload the job and its revision\n")
            result = {"status": args.decision}
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
