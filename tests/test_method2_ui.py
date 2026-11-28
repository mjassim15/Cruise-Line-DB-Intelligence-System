import tempfile
import unittest
from pathlib import Path

from method1.audit import AuditRecord, AuditStore
from method1.config import Settings
from method2.server import render_page


SETTINGS = Settings("127.0.0.1", 8015, "cruise_intelligence", "", "method1_reader", "", "", "psql", "key", "model", "audit.sqlite3")


class Method2UiTests(unittest.TestCase):
    def test_page_shows_natural_answer_table_evidence_and_route(self):
        with tempfile.TemporaryDirectory() as directory:
            audit = AuditStore(Path(directory) / "audit.sqlite3")
            audit.record(AuditRecord(
                "interactive", "What is total revenue?", "session", "success",
                sql="SELECT 1", result="882560.16",
                result_columns=("total_onboard_revenue",), result_rows=(("882560.16",),),
                answer_text="Total onboard revenue is $882,560.16.",
                route="method2_semantic_hit", metric="onboard_revenue",
                semantic_inputs_json='{"view":"fleet_total","voyage_window":"all_completed"}',
            ))
            page = render_page(SETTINGS, audit, "session")
        self.assertIn("Total onboard revenue is $882,560.16.", page)
        self.assertIn("total_onboard_revenue", page)
        self.assertIn("Approved semantic recipe", page)
        self.assertIn("Validated inputs", page)
        self.assertIn("Show evidence", page)
        self.assertIn("Enter to send", page)

    def test_new_session_does_not_show_prior_session_records(self):
        with tempfile.TemporaryDirectory() as directory:
            audit = AuditStore(Path(directory) / "audit.sqlite3")
            audit.record(AuditRecord("interactive", "old question", "old", "success"))
            page = render_page(SETTINGS, audit, "new")
        self.assertIn("What would you like to know?", page)
        self.assertNotIn("old question", page)
