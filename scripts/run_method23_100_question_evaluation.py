"""Run the frozen Q001–Q100 evaluation for Method 2 or Method 3 once.

Usage: python scripts/run_method23_100_question_evaluation.py method2
       python scripts/run_method23_100_question_evaluation.py method3
Both modes checkpoint after every question and resume only missing IDs.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from method1.audit import AuditStore
from method1.config import load_settings
from method1.model_client import OpenRouterClient
from method1.results import QueryResult
from method1.verification import matches_answer_key
from method2.active_runner import run_method2
from method3.retrieval import CardRetriever
from method3.runner import run_method3


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in {"method2", "method3"}:
        raise SystemExit("usage: run_method23_100_question_evaluation.py method2|method3")
    method = sys.argv[1]
    keys = json.loads((ROOT / "docs/benchmark/100-question-answer-keys.json").read_text())["keys"]
    audit_path = ROOT / f"data/local/{method}_100_question_evaluation_audit.sqlite3"
    report_path = ROOT / f"docs/benchmark/{method}-100-question-evaluation.json"
    session_id = f"{method}-100-question-final-20260817"
    settings = load_settings(ROOT)
    if not settings.has_openrouter_key:
        raise SystemExit("OPENROUTER_API_KEY is not configured")
    audit, client = AuditStore(audit_path), OpenRouterClient(settings)
    retriever = CardRetriever() if method == "method3" else None
    existing = {r["question_id"]: r for r in audit.all_records() if r["session_id"] == session_id}

    def snapshot(completed: bool) -> list[dict]:
        runs = []
        for item in keys:
            row = existing.get(item["id"])
            if not row:
                continue
            expected = QueryResult(tuple(item["expected_columns"]), tuple(tuple(v) for v in item["expected_rows"]))
            actual = QueryResult(tuple(json.loads(row.get("result_columns_json") or "[]")), tuple(tuple(v) for v in json.loads(row.get("result_rows_json") or "[]")))
            correct = row["status"] == "success" and matches_answer_key(actual, expected, order_sensitive=True)
            runs.append({
                "id": item["id"], "question": item["question"], "status": row["status"], "correct": correct,
                "route": row.get("route"), "route_expected": item[f"{method}_expected_route"],
                "route_matches_expected": (row.get("route") == "method2_semantic_hit") == (item["method2_expected_route"] == "semantic_hit") if method == "method2" else (row.get("route") == "method3_card_hit") == (item["method3_expected_route"] == "card_hit"),
                "card_id": row.get("card_id"), "semantic_inputs": json.loads(row.get("semantic_inputs_json") or "null"),
                "similarity_score": row.get("similarity_score"), "retrieval_ms": row.get("retrieval_ms"), "fallback_reason": row.get("fallback_reason"),
                "sql": row.get("sql"), "database_columns": json.loads(row.get("result_columns_json") or "[]"), "database_rows": json.loads(row.get("result_rows_json") or "[]"),
                "answer": row.get("answer_text"), "error": row.get("error"), "answer_error": row.get("answer_error"),
                "tokens": (row.get("input_tokens") or 0) + (row.get("output_tokens") or 0) + (row.get("answer_input_tokens") or 0) + (row.get("answer_output_tokens") or 0),
                "cost": (row.get("estimated_cost") or 0) + (row.get("answer_estimated_cost") or 0), "latency_ms": row.get("elapsed_ms") or 0, "audit_run_id": row["run_id"],
            })
        report = {"evaluation": f"{method} — frozen Q001–Q100 evaluation", "created_at": datetime.now(timezone.utc).isoformat(), "session_id": session_id, "model": settings.openrouter_model, "one_attempt_per_question": True, "retries": 0, "completed": completed, "questions_completed": len(runs), "correct": sum(r["correct"] for r in runs), "incorrect_or_failed": sum(not r["correct"] for r in runs), "usage": {"total_tokens":sum(r["tokens"] for r in runs), "total_cost":sum(r["cost"] for r in runs), "total_latency_ms":sum(r["latency_ms"] for r in runs)}, "tracking":{"audit_database":str(audit_path.relative_to(ROOT)),"answer_keys":"docs/benchmark/100-question-answer-keys.json"}, "runs":runs}
        report_path.write_text(json.dumps(report, indent=2) + "\n")
        return runs

    print(f"{method}: {len(existing)}/100 saved; one attempt only.", flush=True)
    for index, item in enumerate(keys, 1):
        row = existing.get(item["id"])
        if row is None:
            if method == "method2":
                outcome = run_method2(settings, audit, item["id"], item["question"], session_id, client)
            else:
                outcome = run_method3(settings, audit, item["id"], item["question"], session_id, client, retriever=retriever)
            row = next(r for r in audit.all_records() if r["run_id"] == outcome.outcome.audit_run_id)
            existing[item["id"]] = row
            expected = QueryResult(tuple(item["expected_columns"]), tuple(tuple(v) for v in item["expected_rows"]))
            actual = outcome.outcome.result
            correct = outcome.status == "success" and matches_answer_key(actual, expected, order_sensitive=True)
            audit.update_verification(row["run_id"], status="verified" if correct else "failed", answer_key_id=item["id"])
            print(f"{index:03d}/100 {item['id']}: {'PASS' if correct else 'FAIL'} · {outcome.route} · audit {row['run_id']}", flush=True)
        snapshot(index == len(keys))
    runs = snapshot(True)
    print(f"Completed {method}: {sum(r['correct'] for r in runs)}/100 correct. {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
