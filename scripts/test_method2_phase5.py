#!/usr/bin/env python3
"""Phase 5 hybrid routing checks; no OpenRouter calls are made."""
import json
import sys
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from method1.audit import AuditStore
from method1.config import load_settings
from method1.model_client import ModelResponse
from method2.hybrid import run_hybrid, promote_candidate


@dataclass
class FakeClient:
    sql: str = "SELECT COUNT(*) FROM guests"
    calls: int = 0
    def generate(self, prompt):
        self.calls += 1
        return ModelResponse(self.sql, "fake-fallback-model", "local-test", 10, 5, 0.0)


def main():
    settings = load_settings(ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        audit = AuditStore(Path(tmp) / "audit.sqlite3")
        fake = FakeClient()
        semantic = run_hybrid(settings, audit, "P5-S", "What is the total onboard charge revenue?", "phase5-test", fake)
        fallback = run_hybrid(settings, audit, "P5-F", "Which is my best performing route?", "phase5-test", fake)
        no_client = run_hybrid(settings, audit, "P5-N", "Which is my best performing route?", "phase5-test", None)
        held = promote_candidate(verified=False, recipe_key="onboard_revenue", review_note="")
        approved = promote_candidate(verified=True, recipe_key="onboard_revenue", review_note="Reference query matched.")
        checks = [
            ("semantic route", semantic.route == "semantic_hit" and semantic.status == "success"),
            ("semantic avoids fallback model", fake.calls == 1),
            ("fallback route", fallback.route == "method1_fallback" and fallback.status == "success"),
            ("missing fallback client is explicit", no_client.status == "fallback_required"),
            ("unverified candidate held", held["status"] == "held"),
            ("verified candidate reviewable", approved["status"] == "ready_for_review"),
        ]
        payload = {"phase": "Method 2 Phase 5", "checks": [{"name": n, "passed": p} for n,p in checks],
                   "passed_count": sum(p for _,p in checks), "failed_count": sum(not p for _,p in checks),
                   "semantic": {"route": semantic.route, "status": semantic.status, "metric": semantic.request.metric,
                                "rows": [list(r) for r in (semantic.semantic.rows[:3] if semantic.semantic else [])]},
                   "fallback": {"route": fallback.route, "status": fallback.status, "audit_run_id": fallback.fallback.audit_run_id if fallback.fallback else None},
                   "promotion": {"held": held, "approved": approved}}
        out = ROOT / "docs/benchmark/method-2-phase-5-results.json"
        out.write_text(json.dumps(payload, indent=2) + "\n")
        print(json.dumps({k: payload[k] for k in ("passed_count", "failed_count")}, indent=2))
        for name, passed in checks:
            print(f"{'PASS' if passed else 'FAIL'} {name}")
        if payload["failed_count"]:
            raise SystemExit(1)

if __name__ == "__main__":
    main()
