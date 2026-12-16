from concurrent.futures import ThreadPoolExecutor
import os
import secrets
from uuid import uuid4
import unittest

from fastapi.testclient import TestClient
import psycopg
from psycopg import sql
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from schema_admin import require_current, upgrade_schema

from app import create_app

DSN = os.environ.get("DOCUMENTS_DSN")


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


@unittest.skipUnless(DSN, "Set DOCUMENTS_DSN to an isolated PostgreSQL lab database")
class PostgresCase(unittest.TestCase):
    def setUp(self):
        self.schema = "management_test_" + uuid4().hex
        self.admin = secrets.token_urlsafe(32)
        with psycopg.connect(DSN.replace("postgresql+psycopg:", "postgresql:", 1), autocommit=True) as db:
            db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(self.schema)))
        self.addCleanup(self.drop_schema)
        self.connect_args = {"options": f"-csearch_path={self.schema}"}
        self.engine = create_engine(DSN, connect_args=self.connect_args)
        self.addCleanup(self.engine.dispose)

    def drop_schema(self):
        with psycopg.connect(DSN.replace("postgresql+psycopg:", "postgresql:", 1), autocommit=True) as db:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(self.schema)))


class ManagementTests(PostgresCase):
    def setUp(self):
        super().setUp()
        self.client = self.enterContext(TestClient(create_app(
            DSN, self.admin, connect_args=self.connect_args,
        )))
        self.headers = bearer(self.admin)

    def post_document(self, title):
        response = self.client.post("/documents", headers=self.headers, json={"title": title})
        self.assertEqual(response.status_code, 201)
        return response

    def test_role_permissions_and_one_time_token_output(self):
        self.assertEqual(self.client.get("/documents").status_code, 401)
        response = self.client.post("/users", headers=self.headers, json={"username": "reviewer", "role": "reader"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.headers["cache-control"], "no-store")
        reader = bearer(response.json()["token"])
        self.assertEqual(self.client.get("/documents", headers=reader).status_code, 200)
        self.assertEqual(self.client.post("/documents", headers=reader, json={"title": "Forbidden"}).status_code, 403)
        self.assertEqual(self.client.get("/users", headers=reader).status_code, 403)
        users = self.client.get("/users", headers=self.headers).json()
        self.assertEqual(users[1]["username"], "reviewer")
        self.assertTrue(all(set(user) == {"id", "username", "role"} for user in users))

    def test_stale_updates_and_deletes_do_not_overwrite_current_version(self):
        response = self.post_document("Original")
        path = response.headers["location"]
        version = response.headers["etag"]
        self.assertEqual(self.client.patch(path, headers=self.headers, json={"title": "Missing"}).status_code, 428)
        first = self.client.patch(path, headers={**self.headers, "If-Match": version}, json={"title": "Updated"})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.headers["etag"], '"2"')
        self.assertEqual(self.client.patch(
            path, headers={**self.headers, "If-Match": version}, json={"title": "Stale"},
        ).status_code, 412)
        self.assertEqual(self.client.delete(path, headers={**self.headers, "If-Match": version}).status_code, 412)
        self.assertEqual(self.client.get(path, headers=self.headers).json()["title"], "Updated")
        self.assertEqual(self.client.delete(
            path, headers={**self.headers, "If-Match": first.headers["etag"]},
        ).status_code, 204)
        self.assertEqual(self.client.get(path, headers=self.headers).status_code, 404)

    def test_pagination_carries_upper_bound_and_operation_ids_are_stable(self):
        for name in ("First", "Second", "Third"):
            self.post_document(name)
        first = self.client.get("/documents", headers=self.headers, params={"limit": 2}).json()
        self.post_document("After paging began")
        second = self.client.get("/documents", headers=self.headers, params={
            "after": first["next_after"], "through": first["through"], "limit": 2,
        }).json()
        self.assertEqual([document["title"] for document in second["documents"]], ["Third"])
        self.assertIsNone(second["next_after"])
        schema = self.client.get("/openapi.json").json()["paths"]
        self.assertEqual(schema["/documents"]["get"]["operationId"], "listDocuments")
        self.assertEqual(schema["/documents/{identifier}"]["patch"]["operationId"], "updateDocument")

    def test_two_writers_using_the_same_revision_cannot_both_commit(self):
        created = self.post_document("Original")
        path = created.headers["location"]
        headers = {**self.headers, "If-Match": created.headers["etag"]}

        def write(title):
            return self.client.patch(path, headers=headers, json={"title": title}).status_code

        with ThreadPoolExecutor(max_workers=2) as workers:
            statuses = sorted(workers.map(write, ("First edit", "Second edit")))
        self.assertEqual(statuses, [200, 412])
        self.assertEqual(self.client.get(path, headers=self.headers).json()["revision"], 2)


    def test_audit_history_shares_the_write_transaction(self):
        created = self.post_document("Kept document")
        path = created.headers["location"]
        version = created.headers["etag"]
        with self.engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE management_audit ADD CONSTRAINT lab_block_updates CHECK (action <> 'updated')"
            ))
        with self.assertRaises(IntegrityError):
            self.client.patch(path, headers={**self.headers, "If-Match": version},
                              json={"title": "Must roll back"})
        kept = self.client.get(path, headers=self.headers)
        self.assertEqual(kept.headers["etag"], version)
        self.assertEqual(kept.json()["title"], "Kept document")
        history = self.client.get("/audit", headers=self.headers).json()
        self.assertEqual([row["action"] for row in history], ["created"])


class MigrationTests(PostgresCase):
    def test_existing_documents_survive_explicit_upgrade(self):
        with self.engine.begin() as connection:
            upgrade_schema(connection, "0001_management_tables")
            connection.execute(text(
                "INSERT INTO management_documents (title,revision) VALUES ('Pre-upgrade document',1)"
            ))
        with self.engine.connect() as connection, self.assertRaises(RuntimeError):
            require_current(connection)
        with self.engine.begin() as connection:
            upgrade_schema(connection)
            require_current(connection)
        with TestClient(create_app(
            DSN, self.admin, connect_args=self.connect_args, require_migrations=True,
        )) as client:
            response = client.get("/documents", headers=bearer(self.admin)).json()
            self.assertEqual(response["documents"][0]["title"], "Pre-upgrade document")
            self.assertEqual(client.get("/audit", headers=bearer(self.admin)).json(), [])
