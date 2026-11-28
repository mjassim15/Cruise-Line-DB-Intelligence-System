#!/usr/bin/env python3
"""Phase 4 execution checks against the live read-only database."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from method2.executor import execute_semantic
from method2.matcher import match_question, validate_request, StructuredRequest
from method2.recipes import RECIPE_MAP

def req(question):
    return validate_request(match_question(question), set(RECIPE_MAP))

def main():
    cases = [
        ("total", req("What is the total onboard charge revenue across all completed voyages?"), "success"),
        ("by category", req("What was the total onboard charge revenue by product category?"), "success"),
        ("filtered", req("How much revenue did Horizon make by category?"), "success"),
        ("repeat guests", req("How many unique guests sailed on more than one completed voyage?"), "success"),
        ("leadership", req("Which ship earns the most onboard revenue per guest day?"), "success"),
    ]
    results = []
    for name, request, expected in cases:
        outcome = execute_semantic(request)
        results.append({"name": name, "request": request.as_dict(), "status": outcome.status,
                        "route": outcome.route, "metric": outcome.metric,
                        "columns": list(outcome.columns), "rows": [list(r) for r in outcome.rows[:5]],
                        "sql": outcome.sql, "error": outcome.error,
                        "passed": outcome.status == expected})
    invalid_metric = execute_semantic(StructuredRequest("semantic_hit", metric="not_approved"))
    unsupported_filter = execute_semantic(StructuredRequest("semantic_hit", metric="onboard_revenue",
                                                             filters={"ship": "Unknown Ship"}, group_by=["ship"]))
    fallback = execute_semantic(StructuredRequest("method1_fallback", reason="not a semantic hit"))
    payload = {"phase": "Method 2 Phase 4", "case_count": len(results),
               "passed_count": sum(x["passed"] for x in results),
               "failed_count": sum(not x["passed"] for x in results),
               "invalid_metric_status": invalid_metric.status,
               "unsupported_filter_status": unsupported_filter.status,
               "fallback_status": fallback.status, "results": results}
    out = ROOT / "docs/benchmark/method-2-phase-4-results.json"
    out.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({k: payload[k] for k in ("case_count", "passed_count", "failed_count", "invalid_metric_status", "unsupported_filter_status", "fallback_status")}, indent=2))
    for row in results:
        print(f"{'PASS' if row['passed'] else 'FAIL'} {row['name']} -> {row['metric']} ({row['status']})")
    if payload["failed_count"] or invalid_metric.status != "rejected" or unsupported_filter.status != "rejected" or fallback.status != "rejected":
        raise SystemExit(1)

if __name__ == "__main__":
    main()
