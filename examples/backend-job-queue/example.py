import sqlite3

SCHEMA = """CREATE TABLE jobs (
    id INTEGER PRIMARY KEY, payload TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'queued',
    attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL,
    available_at INTEGER NOT NULL, lease_until INTEGER, last_error TEXT)"""


def enqueue(db, payload: str, now: int, max_attempts: int = 2) -> int:
    cursor = db.execute(
        "INSERT INTO jobs (payload, max_attempts, available_at) VALUES (?, ?, ?)",
        (payload, max_attempts, now),
    )
    return cursor.lastrowid


def claim(db, now: int, lease: int = 30):
    db.execute("BEGIN IMMEDIATE")
    db.execute(
        "UPDATE jobs SET state='dead', last_error='lease expired' "
        "WHERE state='running' AND lease_until <= ? AND attempts >= max_attempts", (now,))
    row = db.execute(
        "SELECT id, payload, attempts FROM jobs WHERE "
        "(state='queued' AND available_at <= ?) OR (state='running' AND lease_until <= ?) "
        "ORDER BY id LIMIT 1", (now, now)).fetchone()
    if row:
        db.execute("UPDATE jobs SET state='running', attempts=attempts+1, lease_until=? WHERE id=?",
                   (now + lease, row[0]))
    db.execute("COMMIT")
    return (row[0], row[1], row[2] + 1) if row else None


def complete(db, job_id: int) -> None:
    db.execute("UPDATE jobs SET state='done', lease_until=NULL WHERE id=?", (job_id,))


def fail(db, job_id: int, now: int, error: str, backoff: int = 5) -> None:
    attempts, limit = db.execute("SELECT attempts, max_attempts FROM jobs WHERE id=?", (job_id,)).fetchone()
    if attempts >= limit:
        db.execute("UPDATE jobs SET state='dead', last_error=? WHERE id=?", (error, job_id))
    else:
        delay = backoff * 2 ** (attempts - 1)
        db.execute("UPDATE jobs SET state='queued', available_at=?, lease_until=NULL, last_error=? WHERE id=?",
                   (now + delay, error, job_id))


def states(db) -> list:
    return db.execute("SELECT id, state, attempts FROM jobs ORDER BY id").fetchall()


if __name__ == "__main__":
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.execute(SCHEMA)
    enqueue(db, "summarize invoice A-7", now=0)
    enqueue(db, "summarize invoice B-2", now=0)
    first = claim(db, now=0)
    fail(db, first[0], now=0, error="provider 429")
    print("t=1 claim:", claim(db, now=1))
    print("t=3 claim:", claim(db, now=3))
    second = claim(db, now=10)
    print("t=10 claim:", second)
    fail(db, second[0], now=10, error="provider 429")
    print("t=20 claim:", claim(db, now=20))
    again = claim(db, now=31)
    print("t=31 claim:", again)
    complete(db, again[0])
    print(states(db))
