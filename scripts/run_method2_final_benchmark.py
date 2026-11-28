"""One unrepaired live Method 2 construction-benchmark run.

This script deliberately refuses to reuse an existing official audit file.
It does not modify recipes, prompts, questions, or answer keys after results
are observed.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from method1.audit import AuditStore
from method1.config import load_settings
from method1.final_benchmark import BENCHMARK_QUESTIONS
from method1.model_client import OpenRouterClient
from method1.results import QueryResult
from method1.verification import matches_answer_key
from method2.active_runner import run_method2


AUDIT_PATH = Path("data/local/method2_final_benchmark_audit.sqlite3")


def run() -> dict:
    if AUDIT_PATH.exists():
        raise RuntimeError(f"official audit already exists: {AUDIT_PATH}")
    settings = load_settings()
    audit = AuditStore(AUDIT_PATH)
    client = OpenRouterClient(settings)
    session_id = f"method2-final-benchmark-{uuid.uuid4().hex[:12]}"
    results = []
    for item in BENCHMARK_QUESTIONS:
        outcome = run_method2(settings, audit, item.question_id, item.question, session_id, client)
        expected = QueryResult(item.expected_columns, item.expected_rows)
        correct = matches_answer_key(outcome.outcome.result, expected, order_sensitive=item.order_sensitive)
        audit.update_verification(outcome.outcome.audit_run_id, status="verified" if correct else "failed", answer_key_id=item.question_id)
        row = next(record for record in audit.all_records() if record["run_id"] == outcome.outcome.audit_run_id)
        tokens = sum((row.get(key) or 0) for key in ("input_tokens", "output_tokens", "answer_input_tokens", "answer_output_tokens"))
        cost = sum((row.get(key) or 0.0) for key in ("estimated_cost", "answer_estimated_cost"))
        results.append({
            "id": item.question_id, "route": outcome.route, "recipe": outcome.decision.recipe_key,
            "status": outcome.status, "correct": correct, "tokens": tokens, "cost": cost,
            "latency_ms": row.get("elapsed_ms") or 0, "error": outcome.outcome.error,
            "actual_columns": list(outcome.outcome.result.columns) if outcome.outcome.result else [],
            "actual_rows": [list(row) for row in outcome.outcome.result.rows] if outcome.outcome.result else [],
        })
    return {
        "session_id": session_id, "correct": sum(item["correct"] for item in results),
        "total": len(results), "tokens": sum(item["tokens"] for item in results),
        "cost": sum(item["cost"] for item in results), "latency_ms": sum(item["latency_ms"] for item in results),
        "results": results,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
