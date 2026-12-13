from contextlib import closing
import sqlite3

def rename(connection, tenant: str, identifier: str, title: str) -> bool:
    with connection:
        result = connection.execute(
            "UPDATE documents SET title = ? WHERE tenant = ? AND id = ?",
            (title, tenant, identifier),
        )
    return result.rowcount == 1

def title_for(connection, tenant: str, identifier: str):
    row = connection.execute(
        "SELECT title FROM documents WHERE tenant = ? AND id = ?",
        (tenant, identifier),
    ).fetchone()
    return row[0] if row is not None else None

if __name__ == "__main__":
    with closing(sqlite3.connect(":memory:")) as connection, connection:
        connection.execute(
            "CREATE TABLE documents (tenant TEXT NOT NULL, id TEXT NOT NULL,"
            "title TEXT NOT NULL, PRIMARY KEY (tenant, id))"
        )
        connection.executemany("INSERT INTO documents VALUES (?, ?, ?)", [
            ("office", "D-1", "Office terms"),
            ("warehouse", "D-1", "Warehouse terms"),
        ])
        assert rename(connection, "office", "D-1", "Office revised")
        assert not rename(connection, "unknown", "D-1", "Unexpected")
        office = title_for(connection, "office", "D-1")
        warehouse = title_for(connection, "warehouse", "D-1")
        assert office == "Office revised" and warehouse == "Warehouse terms"
        print(f"{office}, {warehouse}")
