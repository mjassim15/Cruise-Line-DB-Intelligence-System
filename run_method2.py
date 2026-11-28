"""Run the separate local Method 2 chat app."""

import os
from dataclasses import replace
from pathlib import Path

from method1.config import load_settings
from method2.server import serve


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    settings = replace(load_settings(root), port=int(os.getenv("METHOD2_PORT", "8015")), audit_path=os.getenv("METHOD2_AUDIT_PATH", str(root / "data/local/method2_audit.sqlite3")))
    serve(settings)
