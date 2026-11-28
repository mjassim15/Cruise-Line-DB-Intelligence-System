"""Resume only missing rows from an interrupted official Method 2 run."""

from __future__ import annotations

import json
from pathlib import Path

from method1.audit import AuditStore
from method1.config import load_settings
from method1.final_benchmark import BENCHMARK_QUESTIONS
from method1.model_client import OpenRouterClient
from method1.results import QueryResult
from method1.verification import matches_answer_key
from method2.active_runner import run_method2


AUDIT_PATH = Path("data/local/method2_final_benchmark_audit.sqlite3")


def resume() -> dict:
    audit = AuditStore(AUDIT_PATH)
    existing = audit.all_records()
    completed = {row["question_id"] for row in existing}
    session_id = existing[0]["session_id"] if existing else "method2-final-benchmark-resume"
    settings = load_settings()
    client = OpenRouterClient(settings)
    for item in BENCHMARK_QUESTIONS:
        if item.question_id in completed:
            continue
        outcome = run_method2(settings, audit, item.question_id, item.question, session_id, client)
        expected = QueryResult(item.expected_columns, item.expected_rows)
        correct = matches_answer_key(outcome.outcome.result, expected, order_sensitive=item.order_sensitive)
        audit.update_verification(outcome.outcome.audit_run_id, status="verified" if correct else "failed", answer_key_id=item.question_id)
    rows = audit.all_records()
    return {"runs": len(rows), "verified": sum(row.get("verification_status") == "verified" for row in rows), "failed": sum(row.get("verification_status") == "failed" for row in rows)}


if __name__ == "__main__":
    print(json.dumps(resume(), sort_keys=True))
