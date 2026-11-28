import os
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from method1.audit import AuditRecord, AuditStore
from method1.answer_composer import compose_verified_answer
from method1.answer_prompt import build_answer_prompt
from method1.insights import derive_supported_insight
from method1.config import load_settings
from method1.model_client import ModelResponse
from method1.model_client import ModelClientError, OpenRouterClient
from method1.prompt import SCHEMA_MAP, build_sql_prompt
from method1.runner import run_once
from method1.server import _plain_answer, make_handler, render_page
from method1.sql_safety import validate_sql


class FoundationTests(unittest.TestCase):
    def _settings_without_project_key(self, root: Path):
        """Keep no-key tests independent of a real project .env loaded elsewhere."""
        saved = os.environ.pop("OPENROUTER_API_KEY", None)
        try:
            return load_settings(root)
        finally:
            if saved is not None:
                os.environ["OPENROUTER_API_KEY"] = saved

    def test_verified_answer_composer_preserves_raw_fact_and_evidence(self):
        answer = compose_verified_answer(
            "What is total revenue?", "882560.16", source_sql="SELECT sum(total)", scope="all completed voyages"
        ).as_dict()
        self.assertEqual(answer["data"]["rows"], [["882560.16"]])
        self.assertEqual(answer["evidence"]["raw_result"], "882560.16")
        self.assertEqual(answer["evidence"]["status"], "verified")
        self.assertTrue(answer["display"]["typing"])

    def test_verified_answer_composer_keeps_tables_structured(self):
        answer = compose_verified_answer(
            "Which ships lead?", "Aurora|100\nHorizon|90", answer_type="comparison", columns=["ship", "value"]
        ).as_dict()
        self.assertEqual(answer["display"]["component"], "comparison")
        self.assertEqual(answer["data"]["rows"], [["Aurora", "100"], ["Horizon", "90"]])
        self.assertEqual(answer["insight"]["basis"], "comparison")

    def test_verified_answer_composer_rejects_invalid_type_and_status(self):
        with self.assertRaises(ValueError):
            compose_verified_answer("Q", "1", answer_type="made_up")
        with self.assertRaises(ValueError):
            compose_verified_answer("Q", "1", status="guessed")

    def test_insight_rule_is_evidence_bound(self):
        insight = derive_supported_insight("comparison", ["Ship", "Revenue"], [["Aurora", "100"], ["Horizon", "90"]])
        self.assertEqual(insight["basis"], "comparison")
        self.assertIn("Aurora", insight["text"])
        self.assertIn("does not establish why", insight["caveat"])

    def test_fact_does_not_receive_forced_insight(self):
        insight = derive_supported_insight("fact", ["Value"], [["100"]])
        self.assertEqual(insight["basis"], "none")

    def test_defaults_do_not_require_a_secret(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = self._settings_without_project_key(Path(directory))
        self.assertEqual(settings.database, "cruise_intelligence")
        self.assertFalse(settings.has_openrouter_key)

    def test_dotenv_is_loaded_without_printing_the_key(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".env").write_text("OPENROUTER_API_KEY=local-test-secret\n", encoding="utf-8")
            old = os.environ.pop("OPENROUTER_API_KEY", None)
            try:
                settings = load_settings(root)
                self.assertTrue(settings.has_openrouter_key)
            finally:
                os.environ.pop("OPENROUTER_API_KEY", None)
                if old is not None:
                    os.environ["OPENROUTER_API_KEY"] = old

    def test_prompt_contains_schema_and_question_but_no_data_rows(self):
        prompt = build_sql_prompt("What is the total onboard charge revenue?")
        combined = "\n".join(message["content"] for message in prompt.messages)
        self.assertIn("charge_lines", combined)
        self.assertIn("reservations.guest_id -> guests.guest_id", combined)
        self.assertIn("What is the total onboard charge revenue?", combined)
        for raw_value in ("Avery Hart", "882560.16", "Harbor Kitchen", "VY-20250217-2"):
            self.assertNotIn(raw_value, combined)

    def test_prompt_has_fixed_generation_settings_and_no_retrieval_boundary(self):
        prompt = build_sql_prompt("Which ship generated the most revenue?")
        combined = "\n".join(message["content"] for message in prompt.messages).lower()
        self.assertEqual(prompt.temperature, 0)
        self.assertEqual(prompt.max_output_tokens, 2000)
        self.assertEqual(build_sql_prompt("Same question", max_output_tokens=2500).max_output_tokens, 2500)
        self.assertNotIn("answer key", combined)
        self.assertNotIn("previous model", combined)
        self.assertNotIn("retrieval example", combined)
        self.assertNotIn("semantic metric", combined)

    def test_empty_question_is_rejected(self):
        with self.assertRaises(ValueError):
            build_sql_prompt("   ")

    def test_answer_prompt_receives_question_and_result_but_no_schema(self):
        from method1.results import QueryResult

        prompt = build_answer_prompt(
            "Which ship led?", QueryResult(("ship_name", "revenue"), (("Horizon", "300156.37"),))
        )
        combined = "\n".join(message["content"] for message in prompt.messages)
        self.assertIn("Which ship led?", combined)
        self.assertIn("Horizon", combined)
        self.assertIn("300156.37", combined)
        self.assertNotIn("charge_lines", combined)
        self.assertNotIn("reservations.guest_id", combined)

    def test_ui_strips_lightweight_answer_markdown(self):
        self.assertEqual(_plain_answer("Revenue is **$882,560.16**."), "Revenue is $882,560.16.")

    def test_sql_safety_allows_read_only_selects(self):
        self.assertTrue(validate_sql("SELECT count(*) FROM charge_lines;").allowed)
        self.assertTrue(validate_sql("WITH totals AS (SELECT 1 AS n) SELECT n FROM totals").allowed)

    def test_sql_safety_rejects_writes_and_multiple_statements(self):
        for sql in (
            "INSERT INTO guests VALUES (1, 'x');",
            "SELECT 1; DELETE FROM guests;",
            "WITH changed AS (DELETE FROM guests RETURNING guest_id) SELECT * FROM changed",
            "SELECT 1 INTO new_table",
            "SELECT 1 -- hide a second statement",
        ):
            self.assertFalse(validate_sql(sql).allowed, sql)

    def test_sql_safety_rejects_non_select_and_empty_sql(self):
        self.assertFalse(validate_sql("").allowed)
        self.assertFalse(validate_sql("EXPLAIN SELECT 1").allowed)

    def test_audit_store_preserves_success_and_failure_records(self):
        with tempfile.TemporaryDirectory() as directory:
            store = AuditStore(Path(directory) / "audit.sqlite3")
            success_id = store.record(AuditRecord("Q01", "total", "s1", "success", result="1", input_tokens=10, output_tokens=4, estimated_cost=0.01))
            failure_id = store.record(AuditRecord("Q02", "unsafe", "s1", "rejected_sql", error="not allowed"))
            self.assertLess(success_id, failure_id)
            self.assertEqual(store.session_totals("s1")["runs"], 2)
            self.assertEqual(len(store.all_records()), 2)

    def test_controlled_run_executes_approved_sql_and_records_rejection(self):
        class FakeClient:
            def __init__(self, sql):
                self.sql = sql

            def generate(self, prompt):
                return ModelResponse(self.sql, "fake/model", "fake-provider", 10, 4, 0.01)

            def generate_text(self, prompt):
                return ModelResponse("There are 30,165 charge lines.", "fake/model", "fake-provider", 12, 8, 0.02)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            settings = load_settings(root)
            settings = settings.__class__(**{**settings.__dict__, "audit_path": str(root / "audit.sqlite3")})
            store = AuditStore(root / "audit.sqlite3")
            success = run_once(settings, store, "Q01", "count charge lines", "s1", FakeClient("SELECT count(*) FROM charge_lines"))
            rejected = run_once(settings, store, "Q02", "unsafe", "s1", FakeClient("DELETE FROM guests"))
            self.assertEqual(success.status, "success")
            self.assertEqual(success.answer, "There are 30,165 charge lines.")
            self.assertEqual(rejected.status, "rejected_sql")
            self.assertEqual(store.session_totals("s1")["runs"], 2)
            row = store.all_records()[0]
            self.assertEqual(row["input_tokens"], 10)
            self.assertEqual(row["answer_input_tokens"], 12)
            self.assertEqual(row["answer_text"], "There are 30,165 charge lines.")
            self.assertEqual(row["result"], "30165")

    def test_answer_model_error_preserves_database_result_and_costs(self):
        class FakeClient:
            def generate(self, prompt):
                return ModelResponse("SELECT count(*) FROM charge_lines", "fake/sql", "fake", 10, 4, 0.01)

            def generate_text(self, prompt):
                raise ModelClientError("fake answer outage")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            settings = load_settings(root)
            settings = settings.__class__(**{**settings.__dict__, "audit_path": str(root / "audit.sqlite3")})
            store = AuditStore(root / "audit.sqlite3")
            outcome = run_once(settings, store, "Q01", "count charge lines", "s1", FakeClient())
            self.assertEqual(outcome.status, "answer_error")
            self.assertEqual(outcome.result.rows, (("30165",),))
            row = store.all_records()[0]
            self.assertEqual(row["status"], "answer_error")
            self.assertIn("answer-writing AI failed", row["answer_error"])
            self.assertEqual(row["result"], "30165")

    def test_sql_model_and_database_errors_are_audited_without_an_answer_call(self):
        class SqlFailureClient:
            def generate(self, prompt):
                raise ModelClientError("fake SQL outage")

            def generate_text(self, prompt):
                self.fail("answer layer must not run")

        class DatabaseFailureClient:
            answer_called = False

            def generate(self, prompt):
                return ModelResponse("SELECT * FROM missing_table", "fake/sql", "fake", 10, 4, 0.01)

            def generate_text(self, prompt):
                self.answer_called = True
                return ModelResponse("should not happen", "fake/answer", "fake", 1, 1, 0.01)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            settings = load_settings(root)
            store = AuditStore(root / "audit.sqlite3")
            sql_failure = run_once(settings, store, "Q01", "count charge lines", "s1", SqlFailureClient())
            database_client = DatabaseFailureClient()
            database_failure = run_once(settings, store, "Q02", "bad table", "s1", database_client)
            self.assertEqual(sql_failure.status, "model_error")
            self.assertEqual(database_failure.status, "database_error")
            self.assertFalse(database_client.answer_called)
            rows = store.all_records()
            self.assertEqual(rows[0]["status"], "model_error")
            self.assertEqual(rows[1]["status"], "database_error")
            self.assertIsNone(rows[1]["answer_text"])

    def test_openrouter_client_does_not_call_without_local_key(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = self._settings_without_project_key(Path(directory))
            with self.assertRaises(ModelClientError):
                OpenRouterClient(settings).generate(build_sql_prompt("test"))

    def test_focused_method1_page_has_session_meter_without_secret(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            settings = self._settings_without_project_key(root)
            store = AuditStore(root / "audit.sqlite3")
            page = render_page(settings, store, "session-test")
            self.assertIn("Cruise Intelligence", page)
            self.assertIn("action='/run'", page)
            self.assertIn("New chat", page)
            self.assertIn("Method 1", page)
            self.assertNotIn("Method 3", page)
            self.assertIn("needs API key", page)
            self.assertNotIn("OPENROUTER_API_KEY", page)

    def test_browser_page_has_chat_controls_and_structured_result_styles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            settings = load_settings(root)
            store = AuditStore(root / "audit.sqlite3")
            store.record(AuditRecord("Q01", "total revenue", "session-test", "success", result="882560.16", result_columns=("total_revenue",), result_rows=(("882560.16",),), answer_text="Total revenue is $882,560.16."))
            page = render_page(settings, store, "session-test")
            self.assertIn("Show evidence", page)
            self.assertIn("textarea", page)
            self.assertIn("Shift+Enter", page)
            self.assertIn("Total revenue is $882,560.16.", page)
            self.assertIn("SQL-writing AI", page)
            self.assertIn("Answer-writing AI", page)
            self.assertIn("result_columns_json", store.all_records()[0])

    def test_browser_run_path_displays_controlled_success_and_reset(self):
        class FakeClient:
            def generate(self, prompt):
                return ModelResponse("SELECT count(*) FROM charge_lines", "fake/model", "fake", 10, 4, 0.01)

            def generate_text(self, prompt):
                return ModelResponse("There are 30,165 charge lines.", "fake/model", "fake", 10, 8, 0.01)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            settings = load_settings(root)
            store = AuditStore(root / "audit.sqlite3")
            server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(settings, store, FakeClient()))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                base = f"http://127.0.0.1:{server.server_port}"
                request = urllib.request.Request(base + "/run", data=b"question_id=Q01&question=total", method="POST")
                page = urllib.request.urlopen(request).read().decode("utf-8")
                self.assertIn("Method 1 · success", page)
                self.assertIn("There are 30,165 charge lines.", page)
                reset = urllib.request.Request(base + "/reset", data=b"", method="POST")
                reset_page = urllib.request.urlopen(reset).read().decode("utf-8")
                self.assertIn("New session started. Earlier audit records were preserved", reset_page)
                self.assertIn("<strong>0</strong>", reset_page)
                self.assertEqual(len(store.all_records()), 1)
            finally:
                server.shutdown()
                thread.join(timeout=2)
                server.server_close()


if __name__ == "__main__":
    unittest.main()
