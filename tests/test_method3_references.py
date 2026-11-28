import unittest

from method1.sql_safety import validate_sql
from method3.catalog import CARDS
from method3.reference_catalog import render_reference


class Method3ReferenceTests(unittest.TestCase):
    def test_every_approved_rendering_has_safe_independent_reference_sql(self):
        for card in CARDS:
            for values in card.variants():
                reference = render_reference(card, values)
                validation = validate_sql(reference)
                self.assertTrue(validation.allowed, f"{card.card_id}: {validation.reason}")
                self.assertIn("scoped_facts", reference, card.card_id)

