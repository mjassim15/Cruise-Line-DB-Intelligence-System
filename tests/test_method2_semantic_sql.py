import unittest

from method1.sql_safety import validate_sql
from method2.active_registry import BENCHMARK_ROUTES
from method2.semantic_reference import render_reference
from method2.semantic_sql import approved_selections, render_sql, validate_selection


class Method2SemanticSqlTests(unittest.TestCase):
    def test_every_approved_selection_compiles_to_safe_sql_and_reference_sql(self):
        selections = approved_selections()
        self.assertGreaterEqual(len(selections), 70)
        for key, inputs in selections:
            self.assertTrue(validate_sql(render_sql(key, inputs)).allowed, (key, inputs))
            reference = render_reference(key, inputs)
            self.assertTrue(validate_sql(reference).allowed, (key, inputs))
            self.assertTrue(
                "scoped_facts" in reference or "completed_reservations" in reference,
                (key, inputs),
            )

    def test_frozen_benchmark_routes_compile_with_their_declared_shape(self):
        for route in BENCHMARK_ROUTES:
            sql = render_sql(route.recipe_key, route.inputs)
            self.assertTrue(validate_sql(sql).allowed, route.benchmark_id)

    def test_invalid_or_incomplete_variations_are_rejected(self):
        with self.assertRaises(ValueError):
            validate_selection("onboard_revenue", {"voyage_window": "last_n_completed", "view": "total"})
        with self.assertRaises(ValueError):
            validate_selection("onboard_revenue", {"ship": "Aurora", "voyage_window": "last_n_completed", "voyage_count": 5, "view": "total"})
        with self.assertRaises(ValueError):
            validate_selection("onboard_revenue", {"voyage_window": "all_completed", "view": "top_ship", "ship": "Aurora"})
