"""Run the frozen ten-question Method 3 construction benchmark once."""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict, replace
from pathlib import Path

from method1.audit import AuditStore
from method1.config import load_settings
from method1.final_benchmark import BENCHMARK_QUESTIONS
from method1.model_client import OpenRouterClient
from method1.results import QueryResult
from method1.verification import matches_answer_key
from method3.retrieval import CardRetriever
from method3.runner import run_method3


def run() -> dict:
    root = Path(__file__).resolve().parents[1]
    settings = replace(load_settings(root), audit_path=str(root / "data/local/method3_audit.sqlite3"))
    audit, client, retriever = AuditStore(Path(settings.audit_path)), OpenRouterClient(settings), CardRetriever()
    session_id = f"method3-final-benchmark-{uuid.uuid4().hex[:12]}"
    runs = []
    for item in BENCHMARK_QUESTIONS:
        outcome = run_method3(settings, audit, item.question_id, item.question, session_id, client, retriever=retriever)
        expected = QueryResult(item.expected_columns, item.expected_rows)
        correct = bool(outcome.outcome.result and matches_answer_key(outcome.outcome.result, expected, order_sensitive=item.order_sensitive))
        row = next(row for row in audit.all_records() if row["run_id"] == outcome.outcome.audit_run_id)
        runs.append({"id": item.question_id, "question": item.question, "route": outcome.route, "status": outcome.status, "card_id": outcome.card_id, "correct": correct, "answer": outcome.outcome.answer, "tokens": (row.get("input_tokens") or 0) + (row.get("output_tokens") or 0) + (row.get("answer_input_tokens") or 0) + (row.get("answer_output_tokens") or 0), "cost": (row.get("estimated_cost") or 0) + (row.get("answer_estimated_cost") or 0), "latency_ms": row.get("elapsed_ms") or 0, "retrieval_ms": row.get("retrieval_ms") or 0})
    return {"session_id": session_id, "runs": runs, "correct": sum(run["correct"] for run in runs), "total": len(runs), "total_tokens": sum(run["tokens"] for run in runs), "total_cost": sum(run["cost"] for run in runs), "total_latency_ms": sum(run["latency_ms"] for run in runs)}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
