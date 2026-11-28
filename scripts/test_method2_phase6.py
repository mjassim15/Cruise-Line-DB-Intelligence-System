#!/usr/bin/env python3
"""Phase 6 audit and evidence-view checks."""
import json
import sys
import tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from method1.audit import AuditStore
from method1.config import load_settings
from method2.interface import render_method2_page, run_and_audit
from scripts.test_method2_phase5 import FakeClient

def main():
    with tempfile.TemporaryDirectory() as tmp:
        audit = AuditStore(Path(tmp) / "audit.sqlite3")
        settings = load_settings(ROOT)
        fake = FakeClient()
        semantic = run_and_audit(settings, audit, "P6-S", "What is the total onboard charge revenue?", "phase6", fake)
        semantic_page = render_method2_page(audit, "phase6")
        fallback = run_and_audit(settings, audit, "P6-F", "Which is my best performing route?", "phase6", fake)
        rows = audit.all_records()
        # The answer view intentionally shows only the latest answer, while
        # the audit store retains both rows for session totals and evidence.
        page = render_method2_page(audit, "phase6")
        checks = [
            ("semantic route audited", rows[0]["route"] == "semantic_hit" and rows[0]["metric"] == "onboard_revenue"),
            ("semantic zero model cost", rows[0]["input_tokens"] == 0 and rows[0]["output_tokens"] == 0 and rows[0]["estimated_cost"] == 0),
            ("fallback route audited", rows[1]["route"] == "method1_fallback" and rows[1]["provider"] == "local-test"),
            ("fallback model usage retained", rows[1]["input_tokens"] == 10 and rows[1]["output_tokens"] == 5),
            ("SQL evidence rendered", "Show SQL and raw result" in page and "SELECT" in page),
            ("route labels rendered", "semantic_hit" in semantic_page and "method1_fallback" in page),
            ("definition version recorded", rows[0]["definition_version"] == "method2-current" and rows[1]["definition_version"] == "method2-current"),
        ]
        payload = {"phase": "Method 2 Phase 6", "passed_count": sum(p for _,p in checks),
                   "failed_count": sum(not p for _,p in checks),
                   "checks": [{"name": n, "passed": p} for n,p in checks]}
        out = ROOT / "docs/benchmark/method-2-phase-6-results.json"
        out.write_text(json.dumps(payload, indent=2) + "\n")
        print(json.dumps({k: payload[k] for k in ("passed_count", "failed_count")}, indent=2))
        for name, passed in checks:
            print(f"{'PASS' if passed else 'FAIL'} {name}")
        if payload["failed_count"]:
            raise SystemExit(1)

if __name__ == "__main__":
    main()
