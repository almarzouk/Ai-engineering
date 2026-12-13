from copy import deepcopy
import json
import os
import unittest

import psycopg

from evaluate_answers import DATA, check_fixture, classify_result, evaluate

DSN = os.environ.get("ACADEMY_PGVECTOR_DSN")
FIXTURE = json.loads(DATA.read_text(encoding="utf-8"))


class EvaluationContractTests(unittest.TestCase):
    def test_rejects_source_leakage_across_splits(self):
        changed = deepcopy(FIXTURE)
        development = changed["splits"]["development"]["passages"][0]
        changed["splits"]["holdout"]["passages"][0]["file"] = development["file"]
        with self.assertRaisesRegex(ValueError, "distinct source"):
            check_fixture(changed)

    def test_rejects_wrong_page_and_unverified_quote(self):
        sample = FIXTURE["splits"]["holdout"]
        passages = {item["id"]: item for item in sample["passages"]}
        question = sample["questions"][0]
        base = {"status": "answered", "quote": passages["battery"]["text"]}
        for response in [
            {**base, "citation": {"chunk_id": "battery", "file": "battery-transport.txt", "page": 1}},
            {"status": "answered", "quote": "protective case and valid insurance",
             "citation": {"chunk_id": "battery", "file": "battery-transport.txt", "page": 2}},
        ]:
            with self.subTest(response=response):
                self.assertEqual(classify_result(question, response, passages), ("grounded", False))


@unittest.skipUnless(DSN, "Set ACADEMY_PGVECTOR_DSN to run PostgreSQL integration tests")
class EvaluationIntegrationTests(unittest.TestCase):
    def test_holdout_reports_both_slices(self):
        with psycopg.connect(DSN) as connection:
            result = evaluate(connection, FIXTURE, "holdout")
        self.assertEqual(result["rejected_slices"], [])
        self.assertEqual(result["metrics"], {
            "grounded": {"passed": 2, "total": 2},
            "abstention": {"passed": 2, "total": 2},
        })

    def test_regression_fails_gate_without_hiding_successful_abstentions(self):
        with psycopg.connect(DSN) as connection:
            result = evaluate(connection, FIXTURE, "holdout", maximum_distance=0.01)
        self.assertEqual(result["rejected_slices"], ["grounded"])
        self.assertEqual(result["metrics"]["abstention"], {"passed": 2, "total": 2})
        self.assertTrue(all(item["slice"] == "grounded" for item in result["failures"]))
