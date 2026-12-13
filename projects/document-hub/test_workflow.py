from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from workflow import claim, inspect, process_one, review, submit


SAMPLE = Path(__file__).resolve().parents[2] / "datasets" / "invoice-text" / "invoice-ar.txt"


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "workflow.db"

    def test_duplicates_conflicts_and_scope(self):
        self.assertEqual(submit(self.database, "office", "E-1", SAMPLE, 100), "created")
        self.assertEqual(submit(self.database, "office", "E-1", SAMPLE, 101), "replay")
        modified = self.database.parent / SAMPLE.name
        modified.write_bytes(SAMPLE.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "different source"):
            submit(self.database, "office", "E-1", modified, 101)
        self.assertIsNone(inspect(self.database, "other", "E-1"))

    def test_extraction_resumes_and_stale_review_fails(self):
        submit(self.database, "office", "E-1", SAMPLE, 100)
        self.assertEqual(process_one(self.database, "office", clock=lambda: 100)["status"], "pending_review")
        state = inspect(self.database, "office", "E-1")
        self.assertTrue(review(self.database, "office", "E-1", state["revision"], "approved", "operator", 105))
        self.assertFalse(review(self.database, "office", "E-1", state["revision"], "rejected", "operator-2", 106))
        self.assertEqual(inspect(self.database, "office", "E-1")["status"], "approved")

    def test_transient_failure_waits_and_stops_at_attempt_limit(self):
        submit(self.database, "office", "E-1", SAMPLE, 100)

        def unavailable(payload, filename):
            raise TimeoutError

        def step(now):
            return process_one(self.database, "office", clock=lambda: now, extractor=unavailable)

        self.assertEqual(step(100)["status"], "queued")
        self.assertIsNone(step(101))
        self.assertEqual(step(102)["status"], "queued")
        self.assertEqual(step(106)["status"], "failed")
        self.assertEqual(inspect(self.database, "office", "E-1")["attempts"], 3)
        self.assertIsNone(step(200))

    def test_expired_claim_is_recovered_by_a_new_worker(self):
        submit(self.database, "office", "E-1", SAMPLE, 100)
        self.assertEqual(claim(self.database, "office", 100)["attempts"], 1)
        self.assertIsNone(claim(self.database, "office", 129))
        self.assertEqual(process_one(self.database, "office", clock=lambda: 130)["status"], "pending_review")
        self.assertEqual(inspect(self.database, "office", "E-1")["attempts"], 2)

    def test_old_worker_cannot_overwrite_a_reclaimed_job(self):
        submit(self.database, "office", "E-1", SAMPLE, 100)
        times = iter((100, 131))

        def slow_worker(payload, filename):
            replacement = process_one(self.database, "office", clock=lambda: 130)
            self.assertEqual(replacement["status"], "pending_review")
            return {"stale_worker": True}

        result = process_one(self.database, "office", clock=lambda: next(times), extractor=slow_worker)
        self.assertEqual(result["status"], "claim_expired")
        self.assertNotIn("stale_worker", inspect(self.database, "office", "E-1")["detail"])

    def test_invalid_input_is_not_retried(self):
        source = self.database.parent / "invalid.txt"
        source.write_text("invalid document", encoding="utf-8")
        submit(self.database, "office", "E-1", source, 100)
        self.assertEqual(process_one(self.database, "office", clock=lambda: 100)["status"], "invalid")
        self.assertIsNone(claim(self.database, "office", 110))
