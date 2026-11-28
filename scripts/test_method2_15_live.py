#!/usr/bin/env python3
"""Run the unchanged 10+5 Method 2 functional question set live."""
from __future__ import annotations
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from method1.audit import AuditStore
from method1.config import load_settings
from method1.model_client import OpenRouterClient
from method2.interface import run_and_audit

QUESTIONS = [
    ("Q01", "What is the total onboard charge revenue across all completed voyages?"),
    ("Q02", "Which ship generated the most onboard charge revenue, and how much did it generate?"),
    ("Q03", "What was the total onboard charge revenue by product category?"),
    ("Q04", "Which onboard outlet generated the most revenue, and how much did it generate?"),
    ("Q05", "How many unique guests sailed on more than one completed voyage?"),
    ("Q06", "What percentage of all reservations belonged to guests who sailed on more than one completed voyage?"),
    ("Q07", "Which cabin class had the highest average charge-line amount, and what was the average?"),
    ("Q08", "Which three completed voyages generated the most onboard charge revenue? Include voyage code, ship, start date, and revenue."),
    ("Q09", "How many completed voyages did each ship have, and what were each ship's earliest and latest voyage start dates?"),
    ("Q10", "For each ship, what was its onboard charge revenue by product category?"),
    ("C01", "Which ship had the highest average onboard revenue per reservation, and what were its average revenue and reservation count?"),
    ("C02", "For each ship, what percentage of that ship's onboard revenue came from each product category?"),
    ("C03", "Which three guests sailed on the most completed voyages, and how much did each spend across all of those voyages?"),
    ("C04", "For each loyalty tier, what was the average spend per reservation and what percentage of guests in that tier sailed on more than one completed voyage?"),
    ("C05", "For each ship, which product category generated the most revenue, which generated the least, and what was the revenue gap?"),
]


def main() -> None:
    settings = load_settings()
    client = OpenRouterClient(settings)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        audit = AuditStore(Path(tmp) / "audit.sqlite3")
        for question_id, question in QUESTIONS:
            try:
                outcome = run_and_audit(settings, audit, question_id, question, "method2-15-live", client)
                row = audit.all_records()[-1]
                item = {
                    "id": question_id, "route": outcome.route, "status": outcome.status,
                    "metric": outcome.request.metric,
                    "tokens": (row.get("input_tokens") or 0) + (row.get("output_tokens") or 0),
                    "cost": row.get("estimated_cost") or 0.0,
                    "result": row.get("result"), "error": row.get("error"),
                }
            except Exception as exc:  # keep the full test report complete
                item = {"id": question_id, "route": "test_error", "status": "test_error", "error": repr(exc)}
            results.append(item)
            print(f"{question_id}: {item['route']} / {item['status']} / {item.get('metric')} / {item.get('tokens', 0)} tokens / ${item.get('cost', 0):.6f}", flush=True)
        totals = audit.session_totals("method2-15-live")
    output = ROOT / "docs/benchmark/method-2-15-functional-results.json"
    output.write_text(json.dumps({"test": "Method 2 live 15-question functional test", "questions": results, "totals": totals}, indent=2) + "\n")
    print("TOTALS", json.dumps(totals))


if __name__ == "__main__":
    main()
