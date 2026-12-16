import json
import sqlite3
import tempfile
from pathlib import Path

CALLS = {"extract": 0, "classify": 0, "send": 0}


class Crash(Exception):
    """Stands for a process that dies in the middle of a run."""


def open_db(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS steps (run_id TEXT, step TEXT, result TEXT, "
               "PRIMARY KEY (run_id, step))")
    return db


def run_step(db, run_id: str, step: str, fn):
    row = db.execute("SELECT result FROM steps WHERE run_id = ? AND step = ?", (run_id, step)).fetchone()
    if row:
        return json.loads(row[0])  # replay the recorded result, do not recompute
    value = fn()
    with db:
        db.execute("INSERT INTO steps VALUES (?, ?, ?)", (run_id, step, json.dumps(value)))
    return value


def workflow(db, run_id: str, crash_at: str = "") -> str:
    def extract():
        CALLS["extract"] += 1
        return {"order_id": "A-17"}

    def classify():
        CALLS["classify"] += 1
        return "delivery"

    def send():
        if crash_at == "send":
            raise Crash("worker died before the reply was sent")
        CALLS["send"] += 1
        return "sent"

    facts = run_step(db, run_id, "extract", extract)
    category = run_step(db, run_id, "classify", classify)
    status = run_step(db, run_id, "send", send)
    return f"{facts['order_id']} {category} {status}"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "runs.db"
        db = open_db(path)
        try:
            workflow(db, "run-1", crash_at="send")
        except Crash as error:
            print("crashed:", error)
        db.close()  # the process is gone
        db = open_db(path)  # a new process opens the same file
        print("stored:", sorted(r[0] for r in db.execute("SELECT step FROM steps WHERE run_id = 'run-1'")))
        print("resumed:", workflow(db, "run-1"))
        print("calls:", CALLS)
        print("other run:", workflow(db, "run-2"), CALLS)
