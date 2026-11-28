"""Run the frozen ten-question Method 1 benchmark exactly once per question."""

from __future__ import annotations

import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from method1.audit import AuditStore
from method1.config import load_settings
from method1.final_benchmark import BENCHMARK_QUESTIONS
from method1.model_client import OpenRouterClient
from method1.results import QueryResult
from method1.runner import run_once
from method1.verification import matches_answer_key


def main() -> int:
    settings = load_settings(ROOT)
    if not settings.has_openrouter_key:
        raise SystemExit("OPENROUTER_API_KEY is not configured in the local .env")
    audit = AuditStore(Path(settings.audit_path))
    client = OpenRouterClient(settings)
    session_id = os.getenv("METHOD1_BENCHMARK_SESSION") or f"method1-final-benchmark-{uuid.uuid4().hex[:10]}"
    existing_rows = {row["question_id"]: row for row in audit.all_records() if row["session_id"] == session_id}
    runs: list[dict] = []

    print(f"Starting {session_id}: {len(BENCHMARK_QUESTIONS)} frozen questions, one attempt each, no retries. Existing runs: {len(existing_rows)}.")
    for item in BENCHMARK_QUESTIONS:
        row = existing_rows.get(item.question_id)
        if row is None:
            outcome = run_once(settings, audit, item.question_id, item.question, session_id, client)
            row = next(record for record in audit.all_records() if record["run_id"] == outcome.audit_run_id)
            source = "new"
        else:
            source = "existing"
        expected = QueryResult(item.expected_columns, item.expected_rows)
        actual = QueryResult(tuple(json.loads(row.get("result_columns_json") or "[]")), tuple(tuple(values) for values in json.loads(row.get("result_rows_json") or "[]")))
        database_match = matches_answer_key(actual, expected, order_sensitive=item.order_sensitive)
        passed = row["status"] == "success" and database_match and bool(row.get("answer_text") and row["answer_text"].strip())
        if source == "new":
            audit.update_verification(row["run_id"], status="verified" if passed else "failed", answer_key_id=item.question_id)
        runs.append({
            "id": item.question_id,
            "type": item.question_type,
            "question": item.question,
            "status": row["status"],
            "database_match": database_match,
            "answer_present": bool(row.get("answer_text") and row["answer_text"].strip()),
            "passed": passed,
            "sql": row.get("sql"),
            "database_columns": json.loads(row.get("result_columns_json") or "[]"),
            "database_rows": json.loads(row.get("result_rows_json") or "[]"),
            "answer": row.get("answer_text"),
            "error": row.get("error"),
            "sql_ai": {"input_tokens": row.get("input_tokens"), "output_tokens": row.get("output_tokens"), "cost": row.get("estimated_cost")},
            "answer_ai": {"input_tokens": row.get("answer_input_tokens"), "output_tokens": row.get("answer_output_tokens"), "cost": row.get("answer_estimated_cost")},
            "total_latency_ms": row.get("elapsed_ms"),
        })
        print(f"{item.question_id}: {'PASS' if passed else 'FAIL'} · {row['status']} · {source} · run {row['run_id']}")

    passed_count = sum(run["passed"] for run in runs)
    sql_tokens = sum((run["sql_ai"]["input_tokens"] or 0) + (run["sql_ai"]["output_tokens"] or 0) for run in runs)
    answer_tokens = sum((run["answer_ai"]["input_tokens"] or 0) + (run["answer_ai"]["output_tokens"] or 0) for run in runs)
    sql_cost = sum(run["sql_ai"]["cost"] or 0 for run in runs)
    answer_cost = sum(run["answer_ai"]["cost"] or 0 for run in runs)
    report = {
        "benchmark": "Method 1 final build benchmark",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "model": settings.openrouter_model,
        "one_attempt_per_question": True,
        "retries": 0,
        "questions": len(runs),
        "passed": passed_count,
        "failed": len(runs) - passed_count,
        "usage": {"sql_ai_tokens": sql_tokens, "answer_ai_tokens": answer_tokens, "total_tokens": sql_tokens + answer_tokens, "sql_ai_cost": sql_cost, "answer_ai_cost": answer_cost, "total_cost": sql_cost + answer_cost},
        "runs": runs,
    }
    output = ROOT / "docs" / "benchmark" / "method-1-final-build-run.json"
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Completed: {passed_count}/{len(runs)} passed. Report: {output}")
    return 0 if passed_count == len(runs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
