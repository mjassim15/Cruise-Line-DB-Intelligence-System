import unittest

from method1.results import QueryResult
from method1.verification import matches_answer_key


class VerificationTests(unittest.TestCase):
    def test_alias_and_extra_identifier_are_not_false_misses(self):
        expected = QueryResult(("ship_name", "onboard_revenue"), (("Aurora", "100.00"),))
        actual = QueryResult(("ship_code", "ship_name", "total_revenue"), (("AUR", "Aurora", "100.00"),))
        self.assertTrue(matches_answer_key(actual, expected))

    def test_missing_requested_dimension_or_wrong_grain_fails(self):
        expected = QueryResult(("voyage_code", "onboard_revenue"), (("VY-1", "100.00"),))
        self.assertFalse(matches_answer_key(QueryResult(("onboard_revenue",), (("100.00",),)), expected))
        self.assertFalse(matches_answer_key(QueryResult(("voyage_code", "onboard_revenue"), (("VY-1", "50.00"), ("VY-2", "50.00"))), expected))


if __name__ == "__main__":
    unittest.main()
