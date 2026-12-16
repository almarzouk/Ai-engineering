from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient

from api import Settings, create_app


class DocumentApiTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "hub.db"

    def client(self, tenant="office"):
        return TestClient(create_app(Settings(self.database, tenant)))

    def test_scoped_persistence_and_duplicate_response(self):
        payload = {"id": "D-1", "title": "Office", "sha256": "a" * 64}
        with self.client() as office:
            response = office.post("/documents", json=payload)
            self.assertEqual(response.status_code, 201)
            location = response.headers["location"]
            self.assertEqual(office.post("/documents", json=payload).status_code, 409)
        with self.client("warehouse") as warehouse:
            self.assertEqual(warehouse.get(location).status_code, 404)
            self.assertEqual(warehouse.post("/documents", json={**payload, "title": "Warehouse"}).status_code, 201)
        with self.client() as office:
            saved = office.get(location)
            self.assertEqual(saved.status_code, 200)
            self.assertEqual(saved.json(), {**payload, "state": "pending"})
        with self.client("warehouse") as warehouse:
            self.assertEqual(warehouse.get(location).json()["title"], "Warehouse")

    def test_migration_of_existing_record(self):
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute(
                "CREATE TABLE documents (tenant TEXT NOT NULL, id TEXT NOT NULL, "
                "title TEXT NOT NULL, sha256 TEXT NOT NULL, PRIMARY KEY (tenant, id))"
            )
            connection.execute("INSERT INTO documents VALUES (?, ?, ?, ?)", (
                "office", "D-1", "Legacy", "a" * 64,
            ))
            connection.execute("PRAGMA user_version = 1")
        for _ in range(2):
            with self.client() as office:
                self.assertEqual(office.get("/documents/D-1").json()["state"], "pending")
        with closing(sqlite3.connect(self.database)) as connection:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 2)

    def test_invalid_fingerprint_does_not_create_document(self):
        with self.client() as office:
            invalid = office.post("/documents", json={
                "id": "D-1", "title": "Policy", "sha256": "invalid",
            })
            self.assertEqual(invalid.status_code, 422)
            self.assertEqual(office.get("/documents/D-1").status_code, 404)
