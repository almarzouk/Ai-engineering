from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from review_agent import local_planner, run_agent
from workflow import inspect, process_one, submit


SAMPLE = Path(__file__).resolve().parents[2] / "datasets" / "invoice-text" / "invoice-ar.txt"


class ReviewAgentTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "workflow.db"
        submit(self.database, "office", "E-1", SAMPLE, 100)
        process_one(self.database, "office", clock=lambda: 100)

    def test_reads_status_without_exposing_document_detail(self):
        result = run_agent(self.database, "office", local_planner("status", "E-1"))
        self.assertEqual(result, {"status": "done", "observations": [{
            "event_id": "E-1", "status": "pending_review", "requires_review": True,
        }]})

    def test_denies_approval_and_preserves_pending_review(self):
        result = run_agent(self.database, "office", local_planner("approve", "E-1"))
        self.assertEqual(result["status"], "tool_denied")
        self.assertEqual(inspect(self.database, "office", "E-1")["status"], "pending_review")

    def test_checks_tool_input_and_tenant_scope(self):
        denied = run_agent(self.database, "office", lambda history: (
            "lookup_status", '{"event_id":"E-1","tenant":"other"}',
        ))
        self.assertEqual(denied, {"status": "invalid_tool_input", "observations": []})
        result = run_agent(self.database, "other", local_planner("status", "E-1"))
        self.assertEqual(result["observations"], [{"event_id": "E-1", "status": "unavailable"}])

    def test_stops_repeated_reads_at_budget(self):
        attempts = []
        def repeats(history):
            attempts.append(len(history))
            return "lookup_status", '{"event_id":"E-1"}'

        result = run_agent(self.database, "office", repeats, max_steps=2)
        self.assertEqual(result["status"], "step_limit")
        self.assertEqual(attempts, [0, 1])
        self.assertEqual(len(result["observations"]), 2)
