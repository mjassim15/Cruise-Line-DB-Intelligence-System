import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from method1.audit import AuditStore
from method1.config import load_settings
from method1.model_client import ModelResponse
from method1.results import QueryResult
from method3.catalog import CARDS_BY_ID
from method3.retrieval import CardRetriever, RetrievalMatch
from method3.runner import run_method3


class IntentEmbedder:
    def encode(self, texts):
        vectors = []
        for text in texts:
            lowered = text.lower()
            if "product category generated the most" in lowered or "top category" in lowered or "highest-revenue category" in lowered: vectors.append([0.0, 1.0, 0.0])
            elif "by voyage" in lowered or "chronological" in lowered or "revenue trend" in lowered or "voyage revenue" in lowered: vectors.append([0.0, 0.0, 1.0])
            else: vectors.append([1.0, 0.0, 0.0])
        return vectors


class AnswerClient:
    def generate(self, prompt):
        self.fail("card hit must not call the SQL-writing AI")
    def generate_text(self, prompt):
        return ModelResponse("Aurora generated $1.00.", "fake/answer", "fake", 4, 2, 0.01)


class Method3PipelineTests(unittest.TestCase):
    def test_fixed_card_and_changed_n_template_retrieve(self):
        retriever = CardRetriever(embedder=IntentEmbedder())
        fixed = retriever.match("How much onboard revenue did Aurora generate across all completed voyages?")
        templated = retriever.match("How much onboard revenue did Horizon generate across its last 2 completed voyages?")
        self.assertEqual(fixed.card.card_id if fixed.card else None, "C13")
        self.assertEqual(templated.card.card_id if templated.card else None, "T06")
        self.assertEqual(templated.values, {"ship": "Horizon", "n": 2})

    def test_mismatched_ship_and_voyage_cannot_retrieve_a_template(self):
        retriever = CardRetriever(embedder=IntentEmbedder())
        match = retriever.match("Rank outlets by revenue on Horizon voyage VY-20260302-1.")
        self.assertIsNone(match.card)

    def test_card_hit_uses_answer_ai_but_not_sql_writing_ai(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); settings = load_settings(root); audit = AuditStore(root / "audit.sqlite3")
            match = RetrievalMatch(CARDS_BY_ID["C13"], {"ship": "Aurora"}, 1.0, 0.0, 1)
            class Retriever:
                def match(self, question): return match
            with patch("method3.runner.execute_read_only", return_value=QueryResult(("onboard_revenue",), (("1.00",),))):
                outcome = run_method3(settings, audit, "test", "How much did Aurora generate?", "s1", AnswerClient(), retriever=Retriever())
            self.assertEqual(outcome.route, "method3_card_hit")
            self.assertEqual(outcome.status, "success")
            row = audit.all_records()[0]
            self.assertEqual(row["input_tokens"], 0)
            self.assertEqual(row["answer_input_tokens"], 4)
            self.assertEqual(row["card_id"], "C13")

    def test_declined_match_preserves_the_original_question_for_method1_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); settings = load_settings(root); audit = AuditStore(root / "audit.sqlite3")
            class Retriever:
                def match(self, question): return RetrievalMatch(None, {}, 0.40, 0.39, 2, "ambiguous")
            def fallback(settings, audit, question_id, question, session_id, client, answer_client):
                run_id = audit.record(__import__("method1.audit", fromlist=["AuditRecord"]).AuditRecord(question_id, question, session_id, "success"))
                return __import__("method1.runner", fromlist=["RunOutcome"]).RunOutcome("success", run_id, answer="fallback answer")
            with patch("method3.runner.run_once", side_effect=fallback) as mocked:
                outcome = run_method3(settings, audit, "test", "Why did Aurora revenue change?", "s1", AnswerClient(), retriever=Retriever())
            self.assertEqual(outcome.route, "method3_fallback")
            self.assertEqual(mocked.call_args.args[3], "Why did Aurora revenue change?")
            row = audit.all_records()[0]
            self.assertEqual(row["route"], "method3_fallback")
            self.assertEqual(row["fallback_reason"], "ambiguous")
