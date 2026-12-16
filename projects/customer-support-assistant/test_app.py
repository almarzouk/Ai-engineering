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

    def test_responses_round_trip_keeps_only_validated_tool_output(self):
        import json
        import httpx
        from provider import ResponsesProvider

        calls = []

        def upstream(request):
            body = json.loads(request.content)
            calls.append(body)
            if len(calls) == 1:
                return httpx.Response(200, json={"status": "completed", "output": [{
                    "type": "function_call", "name": "order_status", "call_id": "call_1",
                    "arguments": '{"order_id":"A-1"}',
                }]})
            return httpx.Response(200, text=(
                'data: {"type":"response.output_text.delta","delta":"invented"}\n\n'
                'data: {"type":"response.completed","response":{"status":"completed"}}\n\n'
            ))

        with httpx.Client(base_url="https://provider.test/v1/", transport=httpx.MockTransport(upstream)) as client:
            with TestClient(create_app(provider=ResponsesProvider(client, "classroom-model"))) as app:
                result = app.post("/ask/stream", json={"text": "Where is my order A-1?"})
        self.assertIn("event: completed", result.text)
        self.assertIn('"order_status":"ready"', result.text)
        self.assertNotIn("invented", result.text)
        self.assertEqual(calls[1]["input"][-1]["call_id"], "call_1")

    def test_provider_failure_maps_to_503_and_failed_stream(self):
        from provider import ProviderUnavailable

        class Unavailable:
            def answer(self, question, dispatch, abstain):
                raise ProviderUnavailable("private details")

        with TestClient(create_app(provider=Unavailable())) as app:
            self.assertEqual(app.post("/ask", json={"text": "status A-1"}).status_code, 503)
            stream = app.post("/ask/stream", json={"text": "status A-1"}).text
        self.assertIn("event: failed", stream)
        self.assertNotIn("event: completed", stream)
        self.assertNotIn("private details", stream)

    def test_upstream_eof_without_completion_is_a_failed_stream(self):
        import httpx
        from provider import ResponsesProvider

        def upstream(request):
            if b'"stream":true' in request.content:
                return httpx.Response(200, text='data: {"type":"response.output_text.delta","delta":"partial"}\n\n')
            return httpx.Response(200, json={"status": "completed", "output": [{
                "type": "function_call", "name": "order_status", "call_id": "call_1",
                "arguments": '{"order_id":"A-1"}',
            }]})

        with httpx.Client(base_url="https://provider.test/v1/", transport=httpx.MockTransport(upstream)) as client:
            with TestClient(create_app(provider=ResponsesProvider(client, "classroom-model"))) as app:
                stream = app.post("/ask/stream", json={"text": "status A-1"}).text
        self.assertIn("event: failed", stream)
        self.assertNotIn("event: completed", stream)
        self.assertNotIn("partial", stream)
