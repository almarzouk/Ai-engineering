import sqlite3

def decide(connection, identifier: str, revision: int, decision: str) -> bool:
    if decision not in {"approved", "rejected"}:
        raise ValueError("Invalid review decision")
    with connection:
        result = connection.execute(
            "UPDATE jobs SET status = ?, revision = revision + 1 "
            "WHERE id = ? AND revision = ? AND status = 'pending_review'",
            (decision, identifier, revision),
        )
    return result.rowcount == 1

if __name__ == "__main__":
    with sqlite3.connect(":memory:") as connection:
        connection.execute("CREATE TABLE jobs (id TEXT PRIMARY KEY, status TEXT, revision INTEGER)")
        connection.execute("INSERT INTO jobs VALUES ('J-1', 'pending_review', 1)")
        assert decide(connection, "J-1", 1, "approved")
        assert not decide(connection, "J-1", 1, "rejected")
        print(*connection.execute("SELECT status, revision FROM jobs").fetchone())
