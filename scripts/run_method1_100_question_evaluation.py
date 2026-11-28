"""Run the frozen Q001–Q100 bank through Method 1 once, with resumable evidence.

This runner never changes a question, prompt, model setting, or answer key.  It
stores the complete SQL/answer audit in its own SQLite file and updates the JSON
report after every question, so an interrupted process can resume without
repeating completed model calls.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from method1.audit import AuditStore
from method1.config import load_settings
from method1.model_client import OpenRouterClient
from method1.results import QueryResult
from method1.runner import run_once
from method1.verification import matches_answer_key


KEYS_PATH = ROOT / "docs/benchmark/100-question-answer-keys.json"
REPORT_PATH = ROOT / "docs/benchmark/method-1-100-question-evaluation.json"
AUDIT_PATH = ROOT / "data/local/method1_100_question_evaluation_audit.sqlite3"
DEFAULT_SESSION = "method1-100-question-evaluation-20260817"


def _records_by_question(audit: AuditStore, session_id: str) -> dict[str, dict]:
    return {row["question_id"]: row for row in audit.all_records() if row["session_id"] == session_id}


def _run_record(item: dict, row: dict, source: str) -> dict:
    expected = QueryResult(tuple(item["expected_columns"]), tuple(tuple(values) for values in item["expected_rows"]))
    actual = QueryResult(
        tuple(json.loads(row.get("result_columns_json") or "[]")),
        tuple(tuple(values) for values in json.loads(row.get("result_rows_json") or "[]")),
    )
    database_match = matches_answer_key(actual, expected, order_sensitive=True)
    answer_present = bool((row.get("answer_text") or "").strip())
    passed = row["status"] == "success" and database_match and answer_present
    return {
        "id": item["id"], "question": item["question"], "source": source,
        "status": row["status"], "passed": passed,
        "database_match": database_match, "answer_present": answer_present,
        "sql": row.get("sql"), "database_columns": json.loads(row.get("result_columns_json") or "[]"),
        "database_rows": json.loads(row.get("result_rows_json") or "[]"),
        "answer": row.get("answer_text"), "error": row.get("error"),
        "verification_status": "verified" if passed else "failed",
        "sql_ai": {"model": row.get("model"), "provider": row.get("provider"),
                   "input_tokens": row.get("input_tokens"), "output_tokens": row.get("output_tokens"),
                   "cost": row.get("estimated_cost")},
        "answer_ai": {"model": row.get("answer_model"), "source": row.get("answer_source"),
                      "input_tokens": row.get("answer_input_tokens"), "output_tokens": row.get("answer_output_tokens"),
                      "cost": row.get("answer_estimated_cost"), "error": row.get("answer_error")},
        "latency_ms": row.get("elapsed_ms"), "audit_run_id": row["run_id"],
    }


def _write_report(*, settings, session_id: str, runs: list[dict], completed: bool) -> None:
    sql_tokens = sum((r["sql_ai"]["input_tokens"] or 0) + (r["sql_ai"]["output_tokens"] or 0) for r in runs)
    answer_tokens = sum((r["answer_ai"]["input_tokens"] or 0) + (r["answer_ai"]["output_tokens"] or 0) for r in runs)
    sql_cost = sum(r["sql_ai"]["cost"] or 0 for r in runs)
    answer_cost = sum(r["answer_ai"]["cost"] or 0 for r in runs)
    report = {
        "evaluation": "Method 1 — frozen Q001–Q100 evaluation",
        "created_at": datetime.now(timezone.utc).isoformat(), "session_id": session_id,
        "model": settings.openrouter_model, "one_attempt_per_question": True,
        "retries": 0, "completed": completed, "questions_completed": len(runs),
        "passed": sum(r["passed"] for r in runs), "failed": sum(not r["passed"] for r in runs),
        "usage": {"sql_ai_tokens": sql_tokens, "answer_ai_tokens": answer_tokens,
                  "total_tokens": sql_tokens + answer_tokens, "sql_ai_cost": sql_cost,
                  "answer_ai_cost": answer_cost, "total_cost": sql_cost + answer_cost,
                  "total_latency_ms": sum(r["latency_ms"] or 0 for r in runs)},
        "tracking": {"audit_database": str(AUDIT_PATH.relative_to(ROOT)),
                     "answer_keys": str(KEYS_PATH.relative_to(ROOT)),
                     "comparison": "frozen headed database rows; aliases and harmless extra columns tolerated"},
        "runs": runs,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    settings = load_settings(ROOT)
    if not settings.has_openrouter_key:
        raise SystemExit("OPENROUTER_API_KEY is not configured in the local .env")
    items = json.loads(KEYS_PATH.read_text(encoding="utf-8"))["keys"]
    if [item["id"] for item in items] != [f"Q{i:03d}" for i in range(1, 101)]:
        raise SystemExit("frozen answer-key file does not contain exactly Q001–Q100")
    session_id = os.getenv("METHOD1_100_EVALUATION_SESSION", DEFAULT_SESSION)
    audit = AuditStore(AUDIT_PATH)
    client = OpenRouterClient(settings)
    existing = _records_by_question(audit, session_id)
    print(f"Method 1 100-question evaluation: session {session_id}; {len(existing)}/100 already recorded; no retries.", flush=True)
    for position, item in enumerate(items, start=1):
        row = existing.get(item["id"])
        source = "existing"
        if row is None:
            outcome = run_once(settings, audit, item["id"], item["question"], session_id, client)
            row = next(record for record in audit.all_records() if record["run_id"] == outcome.audit_run_id)
            source = "new"
            existing[item["id"]] = row
        run = _run_record(item, row, source)
        if source == "new":
            audit.update_verification(row["run_id"], status=run["verification_status"], answer_key_id=item["id"])
            row = next(record for record in audit.all_records() if record["run_id"] == row["run_id"])
            existing[item["id"]] = row
        runs = [_run_record(key, existing[key["id"]], "existing" if key["id"] in existing else "new") for key in items[:position]]
        _write_report(settings=settings, session_id=session_id, runs=runs, completed=position == len(items))
        print(f"{position:03d}/100 {item['id']}: {'PASS' if run['passed'] else 'FAIL'} · {row['status']} · {source} · audit {row['run_id']}", flush=True)
    final_runs = [_run_record(item, existing[item["id"]], "existing") for item in items]
    _write_report(settings=settings, session_id=session_id, runs=final_runs, completed=True)
    print(f"Completed: {sum(r['passed'] for r in final_runs)}/100 correct. Report: {REPORT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
