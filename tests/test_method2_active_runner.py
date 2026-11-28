import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from method1.audit import AuditStore
from method1.model_client import ModelResponse
from method1.results import QueryResult
from method1.runner import RunOutcome
from method2.active_runner import run_method2


class QueueClient:
    def __init__(self, responses):
        self.responses = list(responses)

    def generate_text(self, _prompt):
        return self.responses.pop(0)


class Method2ActiveRunnerTests(unittest.TestCase):
    def test_semantic_hit_executes_approved_sql_and_records_natural_answer(self):
        router = QueueClient([ModelResponse(json.dumps({"recipe": "onboard_revenue", "inputs": {"voyage_window": "all_completed", "view": "fleet_total"}, "confidence": .99}), "router", "test", 10, 5, .0001)])
        answer = QueueClient([ModelResponse("Total onboard revenue is $882,560.16.", "answer", "test", 8, 6, .0002)])
        with tempfile.TemporaryDirectory() as directory:
            audit = AuditStore(Path(directory) / "audit.sqlite3")
            with patch("method2.active_runner.execute_read_only", return_value=QueryResult(("total_onboard_revenue",), (("882560.16",),))):
                outcome = run_method2(object(), audit, "test", "What is total onboard revenue?", "session", router, answer)
            self.assertEqual(outcome.route, "method2_semantic_hit")
            self.assertEqual(outcome.outcome.answer, "Total onboard revenue is $882,560.16.")
            row = audit.all_records()[0]
            self.assertEqual(row["route"], "method2_semantic_hit")
            self.assertEqual(row["metric"], "onboard_revenue")
            self.assertEqual(row["answer_text"], "Total onboard revenue is $882,560.16.")
            self.assertEqual(row["result_columns_json"], '["total_onboard_revenue"]')
            self.assertEqual(row["semantic_inputs_json"], '{"view": "fleet_total", "voyage_window": "all_completed"}')

    def test_fallback_keeps_original_question_and_records_router_usage(self):
        router = QueueClient([ModelResponse('{"recipe":null,"inputs":{},"confidence":0}', "router", "test", 10, 5, .0001)])
        with tempfile.TemporaryDirectory() as directory:
            audit = AuditStore(Path(directory) / "audit.sqlite3")
            fallback = RunOutcome("success", audit.record(__import__("method1.audit", fromlist=["AuditRecord"]).AuditRecord("test", "Why did Aurora revenue change?", "session", "success")), answer="Method 1 answer")
            with patch("method2.active_runner.run_once", return_value=fallback) as run_once:
                outcome = run_method2(object(), audit, "test", "Why did Aurora revenue change?", "session", router)
            self.assertEqual(outcome.route, "method2_fallback")
            self.assertEqual(run_once.call_args.args[3], "Why did Aurora revenue change?")
            row = audit.all_records()[0]
            self.assertEqual(row["route"], "method2_fallback")
            self.assertEqual(row["input_tokens"], 10)
