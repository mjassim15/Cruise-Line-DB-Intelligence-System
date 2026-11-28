import unittest

from method1.sql_safety import validate_sql
from method3.catalog import CARDS, CARDS_BY_ID, SHIPS, validate_values


class Method3CatalogTests(unittest.TestCase):
    def test_contract_has_thirty_unique_cards_and_six_templates(self):
        self.assertEqual(len(CARDS), 30)
        self.assertEqual(len(CARDS_BY_ID), 30)
        self.assertEqual(sum(card.is_template for card in CARDS), 6)
        self.assertEqual(sum(not card.is_template for card in CARDS), 24)

    def test_every_approved_rendering_is_safe_and_has_rewordings(self):
        for card in CARDS:
            self.assertGreaterEqual(len(card.paraphrases), 2, card.card_id)
            for values in card.variants():
                validation = validate_sql(card.render(values))
                self.assertTrue(validation.allowed, f"{card.card_id}: {validation.reason}")

    def test_template_values_are_limited_to_real_snapshot_values(self):
        self.assertEqual(CARDS_BY_ID["T06"].render({"ship": "Horizon", "n": 2}), CARDS_BY_ID["T06"].render({"ship": "Horizon", "n": 2}))
        with self.assertRaises(ValueError):
            validate_values({"ship": "Imaginary", "n": 2}, required=("ship", "n"))
        with self.assertRaises(ValueError):
            validate_values({"ship": SHIPS[0], "n": 5}, required=("ship", "n"))
        with self.assertRaises(ValueError):
            validate_values({"ship": "Aurora", "voyage": "VY-20260420-2"}, required=("ship", "voyage"))

