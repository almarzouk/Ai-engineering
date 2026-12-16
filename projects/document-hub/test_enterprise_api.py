from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient

from enterprise_api import Directory, Policy, create_app, reserve


def bearer(label: str) -> dict:
    return {"Authorization": f"Bearer {label}"}


def digest(label: str) -> str:
    return hashlib.sha256(label.encode()).hexdigest()


class EnterpriseApiTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "hub.db"
        self.now = 0
        self.members = Directory.model_validate({
            "members": [
                {"subject": "dual", "token_sha256": digest("test-dual"), "tenants": {
                    "office": "editor", "warehouse": "reader",
                }},
                {"subject": "office", "token_sha256": digest("test-office"), "tenants": {"office": "editor"}},
                {"subject": "warehouse", "token_sha256": digest("test-warehouse"), "tenants": {"warehouse": "editor"}},
            ],
        })

    def client(self, limit=20):
        return TestClient(create_app(
            self.database, self.members, policy=Policy(limit, 60), clock=lambda: self.now,
        ))

    @staticmethod
    def document(title: str) -> dict:
        return {"id": "D-1", "title": title, "sha256": "a" * 64}

    def test_authentication_scope_and_role(self):
        with self.client() as client:
            target = "/tenants/warehouse/documents"
            rejected = client.get(target + "/D-1")
            self.assertEqual(rejected.status_code, 401)
            self.assertEqual(rejected.headers["www-authenticate"], "Bearer")
            self.assertEqual(client.get(target + "/D-1", headers=bearer("test-office")).status_code, 403)
            self.assertEqual(client.post(target, headers=bearer("test-dual"), json=self.document("Title")).status_code, 403)
            created = client.post(target, headers=bearer("test-warehouse"), json=self.document("Warehouse"))
            self.assertEqual(created.status_code, 201)
            outcome = client.get(created.headers["location"], headers=bearer("test-dual"))
            self.assertEqual(outcome.json()["title"], "Warehouse")

    def test_shared_identifier_stays_tenant_scoped(self):
        with self.client() as client:
            for scope in ("office", "warehouse"):
                created = client.post(
                    f"/tenants/{scope}/documents", headers=bearer(f"test-{scope}"),
                    json=self.document(scope),
                )
                self.assertEqual(created.status_code, 201)
            for scope in ("office", "warehouse"):
                response = client.get(f"/tenants/{scope}/documents/D-1", headers=bearer("test-dual"))
                self.assertEqual(response.json()["title"], scope)

    def test_quota_is_shared_across_instances_and_resets_at_window_boundary(self):
        path = "/tenants/office/documents/D-1"
        with self.client(limit=1) as first, self.client(limit=1) as second:
            self.assertEqual(first.get(path, headers=bearer("test-warehouse")).status_code, 403)
            self.assertEqual(first.get(path, headers=bearer("test-office")).status_code, 404)
            self.now = 59
            rate_limited = second.get(path, headers=bearer("test-dual"))
            self.assertEqual(rate_limited.status_code, 429)
            self.assertEqual(rate_limited.headers["retry-after"], "1")
            self.assertEqual(second.get("/tenants/warehouse/documents/D-1",
                                        headers=bearer("test-dual")).status_code, 404)
            self.now = 60
            self.assertEqual(first.get(path, headers=bearer("test-office")).status_code, 404)

    def test_concurrent_workers_cannot_exceed_quota(self):
        create_app(self.database, self.members)
        policy = Policy(3, 60)

        def compete(_):
            return reserve(self.database, "office", 0, policy)

        with ThreadPoolExecutor(max_workers=8) as executor:
            outcomes = list(executor.map(compete, range(8)))
        self.assertEqual(outcomes.count(None), 3)
        self.assertEqual(outcomes.count(60), 5)
