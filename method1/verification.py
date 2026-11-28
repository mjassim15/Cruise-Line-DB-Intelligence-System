"""Answer-key comparison that tolerates SQL aliases but not missing business facts."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from .results import QueryResult


def _same_value(expected: str, actual: str) -> bool:
    if expected == actual:
        return True
    try:
        return Decimal(expected).quantize(Decimal("0.01")) == Decimal(actual).quantize(Decimal("0.01"))
    except InvalidOperation:
        return False


def _is_subsequence(expected: tuple[str, ...], actual: tuple[str, ...]) -> bool:
    position = 0
    for value in actual:
        if position < len(expected) and _same_value(expected[position], value):
            position += 1
    return position == len(expected)


def matches_answer_key(actual: QueryResult | None, expected: QueryResult, *, order_sensitive: bool = True) -> bool:
    """Require every requested reference value at the requested grain and order.

    Generated aliases such as ``total_revenue`` versus ``onboard_revenue`` are
    presentation differences. Extra columns are allowed only when each reference
    row is still present, in order, as a subsequence of the returned row.
    """
    if actual is None or len(actual.rows) != len(expected.rows):
        return False
    if order_sensitive:
        return all(_is_subsequence(expected_row, actual_row) for expected_row, actual_row in zip(expected.rows, actual.rows))
    remaining = list(actual.rows)
    for expected_row in expected.rows:
        for index, actual_row in enumerate(remaining):
            if _is_subsequence(expected_row, actual_row):
                remaining.pop(index)
                break
        else:
            return False
    return True
