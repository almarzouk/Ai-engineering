import json
import traceback
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import Settings, create_app
from operations import LOGGER


class OperationsTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "hub.db"

    def test_dependency_failure_does_not_change_liveness(self):
        with TestClient(create_app(Settings(self.database, "office"))) as client:
            self.assertEqual(client.get("/health/ready").json(), {"status": "ready"})
            self.database.rename(self.database.with_suffix(".offline"))
            failed = client.get("/health/ready")
            self.assertEqual(failed.status_code, 503)
            self.assertEqual(failed.json(), {"status": "not_ready"})
            self.assertEqual(client.get("/health/live").status_code, 200)
        self.assertFalse(self.database.exists())

    def test_logs_and_metric_labels_exclude_query_path_and_body_values(self):
        identifiers = ("doc-private-first", "doc-private-second")
        title = "confidential-training-invoice"
        fingerprint = "a" * 64
        with TestClient(create_app(Settings(self.database, "office"))) as client:
            with self.assertLogs(LOGGER, level="INFO") as recorded:
                for identifier in identifiers:
                    response = client.post("/documents", json={
                        "id": identifier, "title": title, "sha256": fingerprint,
                    })
                    self.assertEqual(response.status_code, 201)
                    self.assertEqual(client.get(
                        f"/documents/{identifier}?token=private-query",
                    ).status_code, 200)
            exposition = client.get("/metrics").text
        for line in recorded.records:
            self.assertEqual(set(json.loads(line.getMessage())), {
                "operation", "status_class", "duration_seconds",
            })
        combined = "\n".join(recorded.output) + exposition
        for secret in (*identifiers, title, fingerprint, "private-query"):
            self.assertNotIn(secret, combined)
        self.assertIn('hub_requests_total{operation="lookup",status_class="2xx"} 2', exposition)
        self.assertIn('hub_requests_total{operation="register",status_class="2xx"} 2', exposition)

    def test_invalid_deployment_timeout_does_not_echo_input(self):
        with patch.dict("os.environ", {"HUB_READY_TIMEOUT": "private-config"}, clear=True):
            try:
                Settings.from_env()
            except ValueError as error:
                self.assertEqual(str(error), "HUB_READY_TIMEOUT must be an integer")
                self.assertNotIn("private-config", "".join(traceback.format_exception(type(error), error, error.__traceback__)))
            else:
                self.fail("Invalid deployment timeout was accepted")
