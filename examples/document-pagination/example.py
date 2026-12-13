from contextlib import closing
import sqlite3

def page_ids(connection, state, *, after=0, size=2):
    if state not in {"ready", "pending"} or after < 0 or not 1 <= size <= 100:
        raise ValueError("Invalid page filter")
    rows = connection.execute(
        "SELECT id FROM documents WHERE state = ? AND id > ? ORDER BY id LIMIT ?",
        (state, after, size + 1),
    ).fetchall()
    ids = [row[0] for row in rows[:size]]
    return ids, ids[-1] if len(rows) > size else None

if __name__ == "__main__":
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.execute("CREATE TABLE documents (id INTEGER PRIMARY KEY, state TEXT NOT NULL)")
        connection.executemany("INSERT INTO documents VALUES (?, ?)", [
            (1, "ready"), (2, "pending"), (3, "ready"), (4, "ready"),
        ])
        first, cursor = page_ids(connection, "ready")
        second, end = page_ids(connection, "ready", after=cursor)
        assert cursor == 3 and end is None
        assert page_ids(connection, "pending") == ([2], None)
        assert page_ids(connection, "ready", after=4) == ([], None)
        print(first, second, end)
