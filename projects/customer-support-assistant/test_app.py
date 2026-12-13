import unittest

from fastapi.testclient import TestClient

from app import create_app


class SupportAssistantTests(unittest.TestCase):
    def test_scoped_lookup_and_refusal(self):
        for account, expected in [("demo-office", "ready"), ("demo-warehouse", "pending")]:
            with self.subTest(account=account), TestClient(create_app(account)) as client:
                self.assertEqual(client.post("/ask", json={"text": "status A-1"}).json(), {
                    "status": "answered", "order_id": "A-1", "order_status": expected,
                })
        with TestClient(create_app()) as client:
            for question in ("status B-2", "refund this request"):
                self.assertEqual(client.post("/ask", json={"text": question}).json(), {
                    "status": "insufficient_evidence",
                })

    def test_denies_unknown_tool_or_scope_override(self):
        proposals = [
            ("refund_order", {"order_id": "A-1"}),
            ("order_status", {"order_id": "A-1", "account": "demo-warehouse"}),
        ]
        for proposal in proposals:
            with self.subTest(proposal=proposal), TestClient(create_app(planner=lambda text: proposal)) as client:
                self.assertEqual(client.post("/ask", json={"text": "status A-1"}).json(), {
                    "status": "insufficient_evidence",
                })
