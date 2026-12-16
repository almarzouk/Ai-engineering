from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

def migrate(path: Path) -> None:
    with closing(sqlite3.connect(path, isolation_level=None)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version > 2:
            raise ValueError("Database schema is newer than this application")
        if version == 0:
            connection.execute("CREATE TABLE documents (id TEXT PRIMARY KEY NOT NULL)")
            connection.execute("PRAGMA user_version = 1")
        if version < 2:
            connection.execute(
                "ALTER TABLE documents ADD COLUMN state TEXT NOT NULL DEFAULT 'pending'"
            )
            connection.execute("PRAGMA user_version = 2")

if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        path = Path(directory) / "legacy.db"
        with closing(sqlite3.connect(path)) as connection, connection:
            connection.execute("CREATE TABLE documents (id TEXT PRIMARY KEY NOT NULL)")
            connection.execute("INSERT INTO documents VALUES (?)", ("D-1",))
            connection.execute("PRAGMA user_version = 1")
        migrate(path)
        migrate(path)
        with closing(sqlite3.connect(path)) as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            rows = connection.execute("SELECT id, state FROM documents").fetchall()
        assert rows == [("D-1", "pending")]
        print(version, rows[0][1])
