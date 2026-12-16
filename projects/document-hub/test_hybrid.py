import json
import os
import unittest

import httpx
import psycopg

from evaluate_search import DATA, evaluate, prepare
from generated_answer import generate_selection, resolve_selection
from hybrid import hybrid

DSN = os.environ.get("ACADEMY_PGVECTOR_DSN")
FIXTURE = json.loads(DATA.read_text(encoding="utf-8"))


@unittest.skipUnless(DSN, "Set ACADEMY_PGVECTOR_DSN to run PostgreSQL integration tests")
class HybridTests(unittest.TestCase):
    def test_hybrid_returns_ranked_citations_only_for_requested_tenant(self):
        with psycopg.connect(DSN) as connection:
            prepare(connection, FIXTURE["passages"])
            hits = hybrid(connection, "evaluation", "battery protective case", k=1)
            self.assertEqual([(hit["chunk_id"], hit["page"]) for hit in hits], [("battery", 2)])
            self.assertEqual(hybrid(connection, "another-tenant", "battery protective case"), [])

    def test_reference_evaluation_reports_hit_and_coverage(self):
        with psycopg.connect(DSN) as connection:
            scores = evaluate(connection, FIXTURE, k=2)
        self.assertEqual(set(scores), {"vector", "lexical", "hybrid"})
        self.assertEqual(scores["hybrid"], {"questions": 4, "k": 2, "hit_rate": 1.0, "recall": 1.0})


class GeneratedCitationTests(unittest.TestCase):
    candidates = [{"chunk_id": "P-1", "file": "policy.pdf", "page": 2, "text": "Returns require a receipt."}]

    def test_mock_model_selects_verbatim_quote(self):
        def model(request):
            self.assertEqual(request.url.path, "/v1/responses")
            body = json.loads(request.content)
            self.assertFalse(body["store"])
            self.assertEqual(json.loads(body["input"])["evidence"], [
                {"chunk_id": "P-1", "text": "Returns require a receipt."},
            ])
            return httpx.Response(200, json={"status": "completed", "output": [{
                "type": "message", "role": "assistant", "content": [{
                    "type": "output_text", "text": '{"chunk_id":"P-1","quote":"require a receipt"}',
                }],
            }]})

        with httpx.Client(
            base_url="https://provider.test/v1/", transport=httpx.MockTransport(model),
        ) as client:
            selection = generate_selection(client, "classroom-model", "How do I return this?", self.candidates)
        result = resolve_selection(selection, self.candidates)
        self.assertEqual(result["citation"], {"file": "policy.pdf", "page": 2, "chunk_id": "P-1"})

    def test_invalid_quote_and_unknown_id_are_rejected(self):
        for result in [
            {},
            {"chunk_id": "P-1", "quote": "Store credit only"},
            {"chunk_id": "P-9", "quote": "require a receipt"},
            {"chunk_id": "P-1", "quote": None},
        ]:
            with self.subTest(result=result), self.assertRaises(ValueError):
                resolve_selection(result, self.candidates)
        self.assertEqual(
            resolve_selection({"chunk_id": None, "quote": None}, self.candidates),
            {"status": "insufficient_evidence"},
        )
