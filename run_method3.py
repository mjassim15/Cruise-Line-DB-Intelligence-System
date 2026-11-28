"""Run the separate local Method 3 chat app."""

import os
from dataclasses import replace
from pathlib import Path

from method1.config import load_settings
from method3.server import serve


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    settings = replace(load_settings(root), port=int(os.getenv("METHOD3_PORT", "8014")), audit_path=os.getenv("METHOD3_AUDIT_PATH", str(root / "data/local/method3_audit.sqlite3")))
    serve(settings)
