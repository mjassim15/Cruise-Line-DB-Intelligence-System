import json
import unittest

from method1.model_client import ModelResponse
from method2.active_registry import BENCHMARK_ROUTES
from method2.active_router import build_router_prompt, route_question


class FakeClient:
    def __init__(self, body):
        self.body = body
        self.prompt = None

    def generate_text(self, prompt):
        self.prompt = prompt
        return ModelResponse(self.body, "fake-router", "test", 11, 7, 0.0001)


class Method2ActiveRouterTests(unittest.TestCase):
    def test_all_frozen_routes_are_accepted_when_the_ai_selects_the_contract(self):
        for expected in BENCHMARK_ROUTES:
            client = FakeClient(json.dumps({"recipe": expected.recipe_key, "inputs": expected.inputs, "confidence": .95}))
            decision, usage = route_question(f"test {expected.benchmark_id}", client)
            self.assertEqual(decision.route, "semantic_hit", expected.benchmark_id)
            self.assertEqual(decision.recipe_key, expected.recipe_key)
            self.assertEqual(decision.inputs, dict(expected.inputs))
            self.assertEqual(usage.model, "fake-router")

    def test_invalid_model_choice_falls_back_and_preserves_question(self):
        question = "Why did Aurora revenue fall?"
        client = FakeClient('{"recipe":"onboard_revenue","inputs":{"ship":"Aurora","voyage_window":"last_n_completed","voyage_count":9,"view":"total"},"confidence":0.9}')
        decision, _ = route_question(question, client)
        self.assertEqual(decision.route, "method1_fallback")
        self.assertEqual(decision.question, question)
        self.assertIn("outside the approved registry", decision.reason)

    def test_router_prompt_exposes_no_sql(self):
        prompt = build_router_prompt("What did Aurora make on its latest voyage?")
        payload = prompt.messages[1]["content"].lower()
        self.assertNotIn("select ", payload)
        self.assertIn("onboard_revenue", payload)

    def test_bad_json_falls_back_safely(self):
        decision, usage = route_question("Anything", FakeClient("not JSON"))
        self.assertEqual(decision.route, "method1_fallback")
        self.assertEqual(usage.input_tokens, 0)
