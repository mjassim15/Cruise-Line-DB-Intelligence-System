import unittest

from method1.scope import scope_clarification
from method1.sql_safety import validate_sql
from method3.catalog import CARDS, CARDS_BY_ID
from method3.retrieval import CardRetriever


class FakeEmbedder:
    """Small deterministic embedding stand-in; retrieval logic stays testable offline."""
    def encode(self, texts):
        vectors = []
        for text in texts:
            lowered = text.lower()
            if "aurora" in lowered:
                vectors.append([1.0, 0.0, 0.0])
            elif "horizon" in lowered:
                vectors.append([0.0, 1.0, 0.0])
            elif "solstice" in lowered:
                vectors.append([0.0, 0.0, 1.0])
            else:
                vectors.append([0.0, 0.0, 0.5])
        return vectors


class Method3Tests(unittest.TestCase):
    def test_frozen_construction_catalog_has_thirty_safe_static_cards(self):
        self.assertEqual(len(CARDS), 30)
        self.assertEqual(len({card.card_id for card in CARDS}), 30)
        for card in CARDS:
            for values in card.variants():
                self.assertTrue(validate_sql(card.render(values)).allowed, card.card_id)
            self.assertGreaterEqual(len(card.paraphrases), 2)

    def test_scope_guard_refuses_more_than_four_voyages(self):
        self.assertIn("only four", scope_clarification("Show Aurora's last 5 completed voyages.") or "")
        self.assertIsNone(scope_clarification("Show Aurora's last 4 completed voyages."))

    def test_embedding_retrieval_returns_safe_ship_specific_hit(self):
        cards = (CARDS_BY_ID["C13"], CARDS_BY_ID["C14"])
        retriever = CardRetriever(cards, FakeEmbedder())
        match = retriever.match("What was Aurora's total onboard revenue?")
        self.assertEqual(match.card.card_id if match.card else None, "C13")
        self.assertIsNone(match.reason)

    def test_explicit_ship_facts_override_an_embedding_that_prefers_another_ship(self):
        cards = (CARDS_BY_ID["C13"], CARDS_BY_ID["C14"])
        retriever = CardRetriever(cards, FakeEmbedder())
        # The fake vectors intentionally favor Aurora even though the text asks for Horizon.
        retriever._vectors = [[[1.0, 0.0, 0.0]], [[0.0, 0.0, 1.0]]]
        class QueryEmbedder:
            def encode(self, texts): return [[1.0, 0.0, 0.0] for _ in texts]
        retriever.embedder = QueryEmbedder()
        match = retriever.match("What was Horizon's total onboard revenue?")
        self.assertEqual(match.card.card_id if match.card else None, "C14")
        self.assertIsNone(match.reason)


if __name__ == "__main__":
    unittest.main()
