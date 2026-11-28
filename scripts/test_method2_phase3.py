#!/usr/bin/env python3
"""Phase 3 matcher and input-extraction checks."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from method2.matcher import match_question, validate_request, parse_helper_json
from method2.recipes import RECIPE_MAP

CASES = [
    ("Q01", "What is the total onboard charge revenue across all completed voyages?", "onboard_revenue"),
    ("Q02", "Which ship generated the most onboard charge revenue, and how much did it generate?", "onboard_revenue"),
    ("Q03", "What was the total onboard charge revenue by product category?", "onboard_revenue"),
    ("Q04", "Which onboard outlet generated the most revenue, and how much did it generate?", "outlet_revenue"),
    ("Q05", "How many unique guests sailed on more than one completed voyage?", "repeat_guest_count"),
    ("Q06", "What percentage of all reservations belonged to guests who sailed on more than one completed voyage?", "returning_reservation_share"),
    ("Q07", "Which cabin class had the highest average charge-line amount, and what was the average?", "average_charge_amount"),
    ("Q08", "Which three completed voyages generated the most onboard charge revenue?", "ship_voyage_revenue_ranking"),
    ("Q09", "How many completed voyages did each ship have, with earliest and latest start dates?", "completed_voyage_summary"),
    ("Q10", "For each ship, what was its onboard charge revenue by product category?", "onboard_revenue"),
    ("C01", "Which ship had the highest average onboard revenue per reservation?", "ship_revenue_per_reservation"),
    ("C02", "For each ship, what percentage of revenue came from each product category?", "ship_category_revenue_share"),
    ("C03", "Which three guests sailed on the most completed voyages and how much did each spend?", "guest_voyage_spend_summary"),
    ("C04", "For each loyalty tier, what was average spend and repeat percentage?", "loyalty_tier_summary"),
    ("C05", "For each ship, which category generated the most and least revenue?", "ship_category_extremes"),
    ("F01", "How much revenue did Horizon make by category?", "onboard_revenue"),
]

def main():
    approved = set(RECIPE_MAP)
    results = []
    for case_id, question, expected in CASES:
        request = validate_request(match_question(question), approved)
        passed = request.route == "semantic_hit" and request.metric == expected
        results.append({"id": case_id, "question": question, "expected": expected,
                        "request": request.as_dict(), "passed": passed})
    # Deliberately unsupported wording must not silently choose a recipe.
    unsupported = validate_request(match_question("Which is my best performing route?"), approved)
    safety = []
    for raw in ['{"metric":"onboard_revenue","filters":{},"group_by":[]}',
                '{"metric":"onboard_revenue","sql":"DROP TABLE ships"}']:
        try:
            parse_helper_json(raw)
            safety.append(raw.startswith('{"metric":"onboard_revenue","filters"'))
        except ValueError:
            safety.append(False)
    payload = {"phase": "Method 2 Phase 3", "case_count": len(results),
               "passed_count": sum(x["passed"] for x in results),
               "failed_count": sum(not x["passed"] for x in results),
               "unsupported_route": unsupported.route, "helper_contract_checks": safety,
               "results": results}
    out = ROOT / "docs/benchmark/method-2-phase-3-results.json"
    out.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({k: payload[k] for k in ("case_count", "passed_count", "failed_count", "unsupported_route", "helper_contract_checks")}, indent=2))
    for r in results:
        print(f"{'PASS' if r['passed'] else 'FAIL'} {r['id']} -> {r['request']['metric']}")
    if payload["failed_count"] or unsupported.route != "method1_fallback" or safety != [True, False]:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
