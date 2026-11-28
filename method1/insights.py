"""Deterministic, evidence-bound insight rules for verified result tables."""

from __future__ import annotations

from typing import Sequence


def _number(value: str) -> float | None:
    try:
        return float(value.replace(",", "").replace("$", "").strip())
    except (AttributeError, ValueError):
        return None


def derive_supported_insight(
    answer_type: str,
    columns: Sequence[str],
    rows: Sequence[Sequence[str]],
    *,
    threshold: float | None = None,
) -> dict[str, str]:
    """Return an insight only when the supplied result supports one directly."""

    none = {"text": "", "basis": "none", "caveat": ""}
    if answer_type not in {"comparison", "trend", "exception"} or not rows:
        return none
    if len(columns) < 2:
        return none
    numeric_index = next((i for i in range(len(columns) - 1, -1, -1) if _number(rows[0][i]) is not None), None)
    if numeric_index is None:
        return none
    values = [(row[0], _number(row[numeric_index])) for row in rows if len(row) > numeric_index and _number(row[numeric_index]) is not None]
    if not values:
        return none
    label = columns[0]
    metric = columns[numeric_index]
    if answer_type == "comparison":
        winner, value = max(values, key=lambda item: item[1] or float("-inf"))
        return {"text": f"{winner} has the highest {metric} in this result ({value:g}).", "basis": "comparison", "caveat": "This describes the returned values; it does not establish why the difference exists."}
    if answer_type == "trend" and len(values) >= 2:
        first, first_value = values[0]
        last, last_value = values[-1]
        direction = "increased" if (last_value or 0) > (first_value or 0) else "decreased" if (last_value or 0) < (first_value or 0) else "was unchanged"
        return {"text": f"{metric} {direction} from {first_value:g} to {last_value:g} across the returned sequence.", "basis": "trend", "caveat": "The direction is descriptive; it does not establish a cause."}
    if answer_type == "exception" and threshold is not None:
        flagged = [name for name, value in values if (value or 0) < threshold]
        if flagged:
            return {"text": f"{len(flagged)} {label} value(s) are below the threshold of {threshold:g}.", "basis": "threshold", "caveat": "The threshold was supplied by the question or business rule."}
    return none
