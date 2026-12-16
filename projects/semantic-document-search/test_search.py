import os
import unittest

import psycopg

from search import LexicalEncoder, compare, hybrid, install, nearest, reindex

DSN = os.environ.get("ACADEMY_PGVECTOR_DSN")


@unittest.skipUnless(DSN, "Set ACADEMY_PGVECTOR_DSN for the search integration tests")
class SemanticSearchTests(unittest.TestCase):
    def setUp(self):
        self.db = psycopg.connect(DSN)
        self.addCleanup(self.db.close)
        self.encoder = LexicalEncoder()
        install(self.db, temporary=True)

    def test_scoped_replacement_preserves_other_tenant(self):
        reindex(self.db, "office", [{"id": "returns", "text": "Returns need a receipt"}], self.encoder)
        reindex(self.db, "warehouse", [{"id": "private", "text": "Warehouse receipt"}], self.encoder)
        reindex(self.db, "office", [{"id": "policy", "text": "Returns require a receipt"}], self.encoder)
        query, = self.encoder.encode(["returns receipt"])
        self.assertEqual([row["id"] for row in nearest(
            self.db, "office", self.encoder.version, query, 3, approximate=False,
        )], ["policy"])
        self.assertEqual([row["id"] for row in nearest(
            self.db, "warehouse", self.encoder.version, query, 3, approximate=False,
        )], ["private"])
        self.assertEqual(nearest(self.db, "office", "other", query, 3, approximate=False), [])

    def test_comparison_and_hybrid_retrieve_expected_document(self):
        reindex(self.db, "office", [
            {"id": "returns", "text": "Returns require a receipt"},
            {"id": "hours", "text": "Warehouse closes after Friday"},
        ], self.encoder)
        self.db.execute("SET LOCAL enable_seqscan = off")
        self.db.execute("SET LOCAL enable_sort = off")
        self.db.execute("SET LOCAL hnsw.iterative_scan = strict_order")
        report = compare(self.db, "office", self.encoder, "returns receipt", 1)
        self.assertEqual(report["recall"], 1.0)
        self.assertTrue(report["ann_uses_hnsw"])
        self.assertEqual(report["results"]["exact"][0]["id"], "returns")
        self.assertEqual(hybrid(self.db, "office", "returns receipt", self.encoder, 1)[0]["id"], "returns")
