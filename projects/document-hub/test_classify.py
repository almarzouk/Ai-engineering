import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import httpx

from classify import (
    HttpProvider, MAX_DOCUMENT_BYTES, ResponsesProvider, classify_document, synthetic_provider,
)


class ClassificationTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.document = Path(directory.name) / "specimen.txt"

    def client(self, responder=synthetic_provider):
        return httpx.Client(
            base_url="https://provider.test", transport=httpx.MockTransport(responder),
        )

    def test_unknown_document_requires_review(self):
        self.document.write_text("A generic document", encoding="utf-8")
        with self.client() as client:
            result = classify_document(self.document, HttpProvider(client))
        self.assertEqual(result, {
            "document": "specimen.txt", "category": "unknown", "requires_review": True,
        })

    def test_disallowed_category_is_rejected(self):
        self.document.write_text("Invoice", encoding="utf-8")
        with self.client(lambda request: httpx.Response(200, json={"category": []})) as client:
            with self.assertRaisesRegex(ValueError, "unsupported category"):
                classify_document(self.document, HttpProvider(client))

    def test_oversized_input_never_reaches_provider(self):
        self.document.write_bytes(b"a" * (MAX_DOCUMENT_BYTES + 1))

        def unexpected(request):
            self.fail("Oversized content was sent to provider")

        with self.client(unexpected) as client:
            with self.assertRaisesRegex(ValueError, "input limit"):
                classify_document(self.document, HttpProvider(client))

    def test_provider_timeout_is_visible(self):
        self.document.write_text("Returns policy", encoding="utf-8")

        def slow(request):
            raise httpx.ReadTimeout("Mock timeout", request=request)

        with self.client(slow) as client:
            with self.assertRaises(httpx.ReadTimeout):
                classify_document(self.document, HttpProvider(client))

    def test_responses_adapter_sends_schema_and_parses_assistant_message(self):
        self.document.write_text("Returns policy", encoding="utf-8")

        def responder(request):
            self.assertEqual(request.url.path, "/v1/responses")
            self.assertEqual(request.method, "POST")
            body = json.loads(request.content)
            self.assertEqual(body["model"], "classroom-model")
            self.assertEqual(body["input"], "Returns policy")
            self.assertFalse(body["store"])
            self.assertTrue(body["text"]["format"]["strict"])
            self.assertEqual(body["text"]["format"]["schema"]["required"], ["category"])
            return httpx.Response(200, json={"status": "completed", "output": [
                {"type": "reasoning"},
                {"type": "message", "role": "assistant", "content": [
                    {"type": "output_text", "text": '{"category":"policy"}'},
                ]},
            ]})

        with httpx.Client(
            base_url="https://provider.test/v1/", transport=httpx.MockTransport(responder),
        ) as client:
            result = classify_document(self.document, ResponsesProvider(client, "classroom-model"))
        self.assertEqual(result["category"], "policy")
        self.assertFalse(result["requires_review"])

    def test_responses_adapter_rejects_incomplete_and_refusal(self):
        self.document.write_text("Returns policy", encoding="utf-8")
        cases = [
            ({"status": "incomplete"}, "did not complete"),
            ({"status": "completed", "output": [
                {"type": "message", "role": "assistant", "content": [
                    {"type": "refusal", "refusal": "Cannot classify"},
                ]},
            ]}, "refused"),
        ]
        for body, reason in cases:
            with self.subTest(reason=reason):
                with self.client(lambda request: httpx.Response(200, json=body)) as client:
                    with self.assertRaisesRegex(ValueError, reason):
                        classify_document(self.document, ResponsesProvider(client, "classroom-model"))
