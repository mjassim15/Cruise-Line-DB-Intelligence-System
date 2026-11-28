import unittest

from method1.final_benchmark import BENCHMARK_BY_ID
from method2.active_registry import ACTIVE_RECIPES, ACTIVE_RECIPE_MAP, BENCHMARK_ROUTES, LAST_N, recipe_prompt_catalog


class Method2ActiveRegistryTests(unittest.TestCase):
    def test_small_registry_has_four_unique_recipes(self):
        self.assertEqual(len(ACTIVE_RECIPES), 4)
        self.assertEqual(len(ACTIVE_RECIPE_MAP), 4)

    def test_every_frozen_benchmark_has_one_approved_semantic_route(self):
        self.assertEqual({route.benchmark_id for route in BENCHMARK_ROUTES}, set(BENCHMARK_BY_ID))
        for route in BENCHMARK_ROUTES:
            recipe = ACTIVE_RECIPE_MAP[route.recipe_key]
            self.assertIn(route.inputs["view"], recipe.views)
            self.assertEqual(
                recipe.output_columns[route.inputs["view"]],
                BENCHMARK_BY_ID[route.benchmark_id].expected_columns,
            )

    def test_last_n_boundary_and_router_catalog_are_explicit(self):
        self.assertEqual(LAST_N, (1, 2, 3, 4))
        catalog = recipe_prompt_catalog()
        self.assertEqual(len(catalog), 4)
        self.assertTrue(all("sql" not in entry for entry in catalog))
