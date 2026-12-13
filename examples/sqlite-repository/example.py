from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from typing import Optional

class Documents:
    def __init__(self, path: Path):
        self.path = path
        with closing(sqlite3.connect(path)) as connection, connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS documents ("
                "id TEXT PRIMARY KEY, title TEXT NOT NULL, sha256 TEXT NOT NULL)"
            )

    def save(self, identifier: str, title: str, digest: str) -> None:
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute(
                "INSERT INTO documents (id, title, sha256) VALUES (?, ?, ?)",
                (identifier, title, digest),
            )

    def find(self, identifier: str) -> Optional[dict]:
        with closing(sqlite3.connect(self.path)) as connection:
            connection.row_factory = sqlite3.Row
            row = connection.execute(
                "SELECT id, title, sha256 FROM documents WHERE id = ?", (identifier,),
            ).fetchone()
            return dict(row) if row is not None else None

if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        path = Path(temp) / "documents.db"
        Documents(path).save("D-1", "Driver's handbook", "a" * 64)
        reader = Documents(path)
        assert reader.find("unknown") is None
        found = reader.find("D-1")
        print(f"{found['id']}: {found['title']}")
