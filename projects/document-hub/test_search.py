import json
from pathlib import Path
import unittest
from unittest.mock import patch

import httpx

from search import HashEncoder, OllamaEncoder, TenantSearch


SAMPLE = Path(__file__).resolve().parents[2] / "datasets" / "pdf" / "mixed-pages.pdf"


class VectorSearchTests(unittest.TestCase):
    def test_exact_search_preserves_page_references_and_tenant_scope(self):
        index = TenantSearch(HashEncoder())
        self.assertEqual(index.add_pdf("warehouse", SAMPLE), 1)
        self.assertEqual(index.add_pdf("warehouse", SAMPLE), 1)
        hits = index.query("warehouse", "returns receipt")
        self.assertEqual(len(hits), 1)
        self.assertEqual((hits[0]["file"], hits[0]["page"]), (SAMPLE.name, 1))
        self.assertGreater(hits[0]["score"], 0)
        self.assertEqual(index.query("office", "returns receipt"), [])

    def test_ranking_limits_results_before_any_other_tenant_can_compete(self):
        manifest = {"chunks": [
            {"id": "terms", "page": 2, "text": "returns require a receipt"},
            {"id": "hours", "page": 1, "text": "warehouse opens on Monday"},
        ]}
        unauthorized = {"chunks": [
            {"id": "other", "page": 7, "text": "returns receipt"},
        ]}
        index = TenantSearch(HashEncoder())
        with patch("search.page_manifest", side_effect=[manifest, unauthorized]):
            index.add_pdf("office", Path("internal.pdf"))
            index.add_pdf("warehouse", Path("private.pdf"))
        self.assertEqual([hit["chunk_id"] for hit in index.query("office", "returns receipt", k=1)], ["terms"])
        self.assertEqual([hit["chunk_id"] for hit in index.query("office", "returns receipt", k=2)], [
            "terms", "hours",
        ])

    def test_ollama_adapter_uses_one_space_for_documents_and_query(self):
        calls = []

        def provider(request):
            self.assertEqual(request.url.path, "/api/embed")
            body = json.loads(request.content)
            self.assertEqual(body["model"], "mock-embedding-model")
            self.assertFalse(body["truncate"])
            calls.extend(body["input"])
            return httpx.Response(200, json={"embeddings": [[1.0, 0.0]] * len(body["input"])})

        with httpx.Client(
            base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(provider),
        ) as client:
            index = TenantSearch(OllamaEncoder(client, "mock-embedding-model"))
            index.add_pdf("office", SAMPLE)
            self.assertEqual(index.query("office", "receipts")[0]["score"], 1.0)
        self.assertEqual(len(calls), 2)
        self.assertIn("Returns", calls[0])
        self.assertEqual(calls[1], "receipts")

    def test_rejects_mismatched_query_dimensions(self):
        class IncompatibleEncoder:
            def encode(self, texts):
                return [(1.0,) if text == "query" else (1.0, 0.0) for text in texts]

        index = TenantSearch(IncompatibleEncoder())
        index.add_pdf("office", SAMPLE)
        with self.assertRaisesRegex(ValueError, "dimension"):
            index.query("office", "query")
