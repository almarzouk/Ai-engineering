import sqlite3

def register(connection, event_id: str, digest: str) -> str:
    with connection:
        inserted = connection.execute(
            "INSERT INTO events VALUES (?, ?) ON CONFLICT (id) DO NOTHING",
            (event_id, digest),
        )
        saved, = connection.execute("SELECT digest FROM events WHERE id = ?", (event_id,)).fetchone()
        if saved != digest:
            return "conflict"
        return "created" if inserted.rowcount else "replay"

if __name__ == "__main__":
    with sqlite3.connect(":memory:") as connection:
        connection.execute("CREATE TABLE events (id TEXT PRIMARY KEY, digest TEXT NOT NULL)")
        first = register(connection, "E-1", "same")
        second = register(connection, "E-1", "same")
        third = register(connection, "E-1", "different")
        assert connection.execute("SELECT count(*) FROM events").fetchone()[0] == 1
        print(first, second, third)
