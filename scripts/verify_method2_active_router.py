"""One live AI-router acceptance pass over the frozen Method 2 benchmark."""

from __future__ import annotations

from method1.config import load_settings
from method1.final_benchmark import BENCHMARK_QUESTIONS
from method1.model_client import OpenRouterClient
from method2.active_registry import BENCHMARK_ROUTE_MAP
from method2.active_router import route_question


REWORDINGS = {
    "B01": "What was total onboard spend for the whole fleet?",
    "B02": "Break completed-voyage onboard revenue down by product category.",
    "B03": "Which ship led the fleet in onboard revenue?",
    "B04": "Name the outlet with the greatest completed-voyage onboard revenue.",
    "B05": "What was Aurora's onboard revenue on its latest completed voyage?",
    "B06": "Give Aurora's total onboard revenue for its last 3 completed voyages.",
    "B07": "Over Aurora's latest three completed voyages, what was the top product category?",
    "B08": "List Aurora's last three voyage revenues in chronological order.",
    "B09": "How many unique guests completed more than one voyage?",
    "B10": "Show average onboard spend per reservation for every ship.",
}


def verify() -> dict[str, int | float]:
    client = OpenRouterClient(load_settings())
    hits = 0
    tokens = 0
    cost = 0.0
    cases = [(item.question_id, item.question) for item in BENCHMARK_QUESTIONS]
    cases.extend(REWORDINGS.items())
    for benchmark_id, question in cases:
        expected = BENCHMARK_ROUTE_MAP[benchmark_id]
        decision, usage = route_question(question, client)
        if decision.route != "semantic_hit" or decision.recipe_key != expected.recipe_key or decision.inputs != dict(expected.inputs):
            raise AssertionError(f"{benchmark_id} routed incorrectly for {question!r}: {decision}")
        hits += 1
        tokens += usage.input_tokens + usage.output_tokens
        cost += usage.estimated_cost
    return {"benchmark_hits": hits, "tokens": tokens, "cost": cost, "cases": len(cases)}


if __name__ == "__main__":
    result = verify()
    print(f"Method 2 live router verified: {result['benchmark_hits']}/{result['cases']} hits, {result['tokens']} tokens, ${result['cost']:.8f}.")
