"""Direct PostgreSQL gate for the approved Method 3 card/template catalog.

Run this before retrieval is connected.  It deliberately makes no model call.
"""

from __future__ import annotations

from method1.config import load_settings
from method1.final_benchmark import BENCHMARK_BY_ID
from method1.results import QueryResult
from method1.runner import execute_read_only
from method1.sql_safety import validate_sql
from method1.verification import matches_answer_key
from method3.catalog import CARDS, CARDS_BY_ID
from method3.reference_catalog import render_reference


BENCHMARK_CARD_VALUES = {
    "T01": ("B01", {}), "T02": ("B02", {}), "T03": ("B03", {}), "T04": ("B04", {}),
    "T05": ("B05", {"ship": "Aurora"}), "T06": ("B06", {"ship": "Aurora", "n": 3}),
    "T07": ("B07", {"ship": "Aurora", "n": 3}), "T08": ("B08", {"ship": "Aurora", "n": 3}),
    "T09": ("B09", {}), "T10": ("B10", {}),
}


def verify() -> dict[str, int]:
    settings = load_settings()
    checked = 0
    for card in CARDS:
        for values in card.variants():
            validation = validate_sql(card.render(values))
            if not validation.allowed:
                raise AssertionError(f"{card.card_id} rejected by SQL safety: {validation.reason}")
            result = execute_read_only(settings, validation.statement)
            reference = execute_read_only(settings, render_reference(card, values))
            if not result.columns:
                raise AssertionError(f"{card.card_id} returned no headed result")
            if result != reference:
                raise AssertionError(f"{card.card_id} values {values} disagreed with its independent reference: {result} != {reference}")
            checked += 1

    for card_id, (benchmark_id, values) in BENCHMARK_CARD_VALUES.items():
        card = CARDS_BY_ID[card_id]
        actual = execute_read_only(settings, card.render(values))
        key = BENCHMARK_BY_ID[benchmark_id]
        expected = QueryResult(key.expected_columns, key.expected_rows)
        if not matches_answer_key(actual, expected, order_sensitive=key.order_sensitive):
            raise AssertionError(f"{card_id} did not match independent {benchmark_id} answer key: {actual}")
    return {"cards": len(CARDS), "renderings": checked, "benchmark_keys": len(BENCHMARK_CARD_VALUES)}


if __name__ == "__main__":
    result = verify()
    print(f"Method 3 catalog verified: {result['cards']} cards, {result['renderings']} safe database renderings, {result['benchmark_keys']} benchmark keys.")
