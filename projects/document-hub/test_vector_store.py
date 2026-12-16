import os
from pathlib import Path
import unittest
from uuid import uuid4

import psycopg

from answer import answer
from search import HashEncoder
from vector_store import BASELINE_VERSION, install, nearest, store_pdf

DSN = os.environ.get("ACADEMY_PGVECTOR_DSN")
SAMPLE = Path(__file__).resolve().parents[2] / "datasets" / "pdf" / "mixed-pages.pdf"


@unittest.skipUnless(DSN, "Set ACADEMY_PGVECTOR_DSN to run PostgreSQL integration tests")
class VectorStoreTests(unittest.TestCase):
    def test_pdf_persists_and_search_excludes_other_scope_and_version(self):
        tenant = uuid4().hex
        with psycopg.connect(DSN, autocommit=True) as connection:
            install(connection)
            try:
                self.assertEqual(store_pdf(connection, tenant, SAMPLE), 1)
                self.assertEqual(store_pdf(connection, tenant, SAMPLE), 1)
                vector, = HashEncoder().encode(["returns receipt"])
                with psycopg.connect(DSN) as reader:
                    result = nearest(reader, tenant, BASELINE_VERSION, vector)
                    self.assertEqual(len(result), 1)
                    self.assertEqual((result[0]["file"], result[0]["page"]), (SAMPLE.name, 1))
                    self.assertEqual(nearest(reader, tenant + "-other", BASELINE_VERSION, vector), [])
                    self.assertEqual(nearest(reader, tenant, "hash-v2", vector), [])
            finally:
                connection.execute("DELETE FROM hub_vectors WHERE tenant = %s", (tenant,))

    def test_extract_or_abstain_on_an_isolated_index(self):
        tenant = uuid4().hex
        with psycopg.connect(DSN, autocommit=True) as connection:
            install(connection)
            try:
                store_pdf(connection, tenant, SAMPLE)
                result = answer(connection, tenant, "returns receipt")
                self.assertEqual(result["status"], "answered")
                self.assertIn("Returns require a receipt", result["quote"])
                self.assertEqual(result["citation"]["page"], 1)
                self.assertEqual(answer(connection, tenant, "warranty"), {
                    "status": "insufficient_evidence",
                })
                self.assertEqual(answer(connection, tenant + "-other", "returns receipt"), {
                    "status": "insufficient_evidence",
                })
            finally:
                connection.execute("DELETE FROM hub_vectors WHERE tenant = %s", (tenant,))
