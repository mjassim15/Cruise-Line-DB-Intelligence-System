"""Direct PostgreSQL gate for every approved Method 2 recipe variation."""

from __future__ import annotations

from method1.config import load_settings
from method1.final_benchmark import BENCHMARK_BY_ID
from method1.results import QueryResult
from method1.runner import execute_read_only
from method1.sql_safety import validate_sql
from method1.verification import matches_answer_key
from method2.active_registry import BENCHMARK_ROUTES
from method2.semantic_reference import render_reference
from method2.semantic_sql import approved_selections, render_sql


def verify() -> dict[str, int]:
    settings = load_settings()
    checked = 0
    for recipe_key, inputs in approved_selections():
        sql = render_sql(recipe_key, inputs)
        validation = validate_sql(sql)
        if not validation.allowed:
            raise AssertionError(f"{recipe_key} {inputs} failed SQL safety: {validation.reason}")
        actual = execute_read_only(settings, validation.statement)
        reference = execute_read_only(settings, render_reference(recipe_key, inputs))
        if actual != reference:
            raise AssertionError(f"{recipe_key} {inputs} disagreed with independent reference: {actual} != {reference}")
        checked += 1

    for route in BENCHMARK_ROUTES:
        actual = execute_read_only(settings, render_sql(route.recipe_key, route.inputs))
        key = BENCHMARK_BY_ID[route.benchmark_id]
        expected = QueryResult(key.expected_columns, key.expected_rows)
        if not matches_answer_key(actual, expected, order_sensitive=key.order_sensitive):
            raise AssertionError(f"{route.benchmark_id} did not match independent answer key: {actual}")
    return {"renderings": checked, "benchmark_keys": len(BENCHMARK_ROUTES)}


if __name__ == "__main__":
    result = verify()
    print(f"Method 2 active registry verified: {result['renderings']} safe renderings, {result['benchmark_keys']} benchmark keys.")
