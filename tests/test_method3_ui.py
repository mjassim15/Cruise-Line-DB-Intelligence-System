import tempfile
import threading
import unittest
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from method1.audit import AuditStore
from method1.config import load_settings
from method1.model_client import ModelResponse
from method3.server import make_handler, render_page


class FakeClient:
    def generate(self, prompt):
        return ModelResponse("SELECT COUNT(*) AS fallback_count FROM charge_lines", "fake/sql", "fake", 7, 3, 0.01)
    def generate_text(self, prompt):
        return ModelResponse("The database returned the requested fact.", "fake/answer", "fake", 5, 2, 0.02)


class Method3UiTests(unittest.TestCase):
    def _server(self):
        directory = tempfile.TemporaryDirectory(); root = Path(directory.name); settings = load_settings(root); audit = AuditStore(root / "audit.sqlite3")
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(settings, audit, FakeClient()))
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        return directory, server, thread

    def test_page_has_method3_chat_controls_and_session_meter(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = load_settings(Path(directory)); page = render_page(settings, AuditStore(Path(directory) / "audit.sqlite3"), "s1")
        for text in ("Method 3", "Card hits", "Fallbacks", "Enter to send", "Shift+Enter"):
            self.assertIn(text, page)
        self.assertIn("action='/run'", page)

    def test_card_hit_fallback_and_reset_are_visibly_distinct(self):
        directory, server, thread = self._server()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            def post(path, question=""):
                data = urllib.parse.urlencode({"question": question}).encode() if question else b""
                return urllib.request.urlopen(urllib.request.Request(base + path, data=data, method="POST"), timeout=10).read().decode()
            hit = post("/run", "What is total onboard revenue across all completed voyages?")
            fallback = post("/run", "Why did Aurora revenue change?")
            reset = post("/reset")
            self.assertIn("Approved card/template", hit); self.assertIn("Card", hit); self.assertIn("T01", hit)
            self.assertIn("Method 1 fallback", fallback); self.assertIn("Fallback reason", fallback)
            self.assertIn("New session started", reset); self.assertIn("Card hits</span><strong>0", reset)
        finally:
            server.shutdown(); server.server_close(); thread.join(timeout=2); directory.cleanup()
