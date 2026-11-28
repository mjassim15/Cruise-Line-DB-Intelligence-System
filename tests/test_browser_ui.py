"""Real Chromium acceptance checks for the focused Method 1 chat."""

import tempfile
import threading
import unittest
from dataclasses import replace
from http.server import ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

from method1.audit import AuditStore
from method1.config import load_settings
from method1.final_benchmark import BENCHMARK_BY_ID
from method1.model_client import ModelClientError, ModelResponse
from method1.server import make_handler


class FakeClient:
    def generate(self, prompt):
        return ModelResponse("SELECT SUM(line_amount) AS total_onboard_revenue FROM charge_lines", "fake/model", "fake", 10, 4, 0.01)

    def generate_text(self, prompt):
        return ModelResponse("The total onboard revenue is $882,560.16.", "fake/model", "fake", 12, 8, 0.01)


class AnswerFailureClient(FakeClient):
    def generate_text(self, prompt):
        raise ModelClientError("fake answer outage")


class BrowserUiTests(unittest.TestCase):
    def _server(self, client):
        directory = tempfile.TemporaryDirectory()
        root = Path(directory.name)
        settings = replace(load_settings(), audit_path=str(root / "audit.sqlite3"))
        audit = AuditStore(root / "audit.sqlite3")
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(settings, audit, client))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return directory, server, thread

    def test_method1_chat_shows_answer_evidence_keyboard_reset_and_mobile(self):
        directory, server, thread = self._server(FakeClient())
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page(viewport={"width": 1280, "height": 800})
                page.goto(f"http://127.0.0.1:{server.server_port}")
                self.assertTrue(page.get_by_text("Method 1 · fresh SQL for each question", exact=True).is_visible())
                self.assertFalse(page.get_by_text("Method 3", exact=True).count())
                composer = page.get_by_placeholder("Ask a question about the cruise database…")
                composer.fill("first line")
                composer.press("Shift+Enter")
                self.assertIn("\n", composer.input_value())
                composer.fill(BENCHMARK_BY_ID["B01"].question)
                composer.press("Enter")
                page.wait_for_selector("text=The total onboard revenue is $882,560.16.")
                self.assertTrue(page.get_by_role("columnheader", name="total_onboard_revenue").is_visible())
                page.get_by_text("Show evidence", exact=True).click()
                self.assertTrue(page.get_by_text("SQL-writing AI", exact=True).is_visible())
                self.assertTrue(page.get_by_text("Answer-writing AI", exact=True).is_visible())
                self.assertFalse(page.get_by_text("B01", exact=True).count())
                self.assertFalse(page.get_by_text("Verified against the frozen PostgreSQL answer key.", exact=True).count())
                page.get_by_text("＋ New chat", exact=True).click()
                self.assertTrue(page.get_by_text("New session started. Earlier audit records were preserved.").is_visible())
                page.set_viewport_size({"width": 390, "height": 844})
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
                browser.close()
        finally:
            server.shutdown(); thread.join(timeout=2); server.server_close(); directory.cleanup()

    def test_method1_chat_keeps_database_table_when_answer_layer_fails(self):
        directory, server, thread = self._server(AnswerFailureClient())
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{server.server_port}")
                page.get_by_placeholder("Ask a question about the cruise database…").fill(BENCHMARK_BY_ID["B01"].question)
                page.get_by_placeholder("Ask a question about the cruise database…").press("Enter")
                page.wait_for_selector("text=The database returned the facts below, but the explanation step failed.")
                self.assertTrue(page.get_by_role("columnheader", name="total_onboard_revenue").is_visible())
                self.assertTrue(page.get_by_text("fake answer outage").is_visible())
                browser.close()
        finally:
            server.shutdown(); thread.join(timeout=2); server.server_close(); directory.cleanup()


if __name__ == "__main__":
    unittest.main()
