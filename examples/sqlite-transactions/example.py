from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

def register(path: Path, document_id: str, event_id: str) -> None:
    with closing(sqlite3.connect(path, isolation_level=None)) as connection, connection:
        connection.execute("BEGIN")
        connection.execute("INSERT INTO documents VALUES (?)", (document_id,))
        connection.execute("INSERT INTO events VALUES (?, ?)", (event_id, document_id))

if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        path = Path(directory) / "documents.db"
        with closing(sqlite3.connect(path)) as setup:
            setup.executescript(
                "CREATE TABLE documents (id TEXT PRIMARY KEY NOT NULL);"
                "CREATE TABLE events (id TEXT PRIMARY KEY NOT NULL, document_id TEXT NOT NULL);"
            )

        register(path, "D-1", "E-1")
        try:
            register(path, "D-2", "E-1")
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("Expected duplicate event rejection")

        with closing(sqlite3.connect(path)) as connection:
            documents = connection.execute("SELECT id FROM documents").fetchall()
            events = connection.execute("SELECT id, document_id FROM events").fetchall()
        assert documents == [("D-1",)]
        assert events == [("E-1", "D-1")]
        print(f"{len(documents)} document, {len(events)} event")
