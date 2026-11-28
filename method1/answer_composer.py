"""Build a safe answer envelope from an independently verified DB result.

Phase 2 deliberately starts with a deterministic composer. It owns no facts and
cannot change the SQL result; a future language-model wording pass can sit
behind this contract and be tested separately.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

from .insights import derive_supported_insight


@dataclass(frozen=True)
class VerifiedAnswer:
    answer_type: str
    headline: str
    summary: str
    data: dict[str, Any]
    insight: dict[str, str]
    display: dict[str, Any]
    evidence: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


VALID_TYPES = {"fact", "table", "comparison", "trend", "exception", "decision_support"}
VALID_COMPONENTS = {"kpi", "prose", "table", "chart", "comparison", "exception"}


def _rows(result: str | None, columns: list[str]) -> list[list[str]]:
    if not result:
        return []
    return [line.split("|") for line in result.splitlines() if line.strip()]


def compose_verified_answer(
    question: str,
    result: str | None,
    *,
    answer_type: str = "fact",
    columns: list[str] | None = None,
    source_sql: str | None = None,
    scope: str | None = None,
    status: str = "verified",
    generated_at: str | None = None,
) -> VerifiedAnswer:
    """Create a response envelope without inventing or modifying facts."""

    if not question.strip():
        raise ValueError("question is required")
    if answer_type not in VALID_TYPES:
        raise ValueError(f"unsupported answer_type: {answer_type}")
    if status not in {"verified", "pending", "rejected"}:
        raise ValueError(f"unsupported evidence status: {status}")

    raw = result or ""
    cols = list(columns or [])
    rows = _rows(raw, cols)
    component = "kpi" if answer_type == "fact" else ("chart" if answer_type == "trend" else answer_type)
    if component not in VALID_COMPONENTS:
        component = "prose"
    if answer_type == "fact":
        headline = "Verified answer"
        summary = raw if raw else "No result was returned."
    else:
        headline = f"Verified {answer_type.replace('_', ' ')}"
        summary = f"The verified database result for this question is shown below."

    insight = derive_supported_insight(answer_type, cols, rows)
    return VerifiedAnswer(
        answer_type=answer_type,
        headline=headline,
        summary=summary,
        data={"columns": cols, "rows": rows, "series": []},
        insight=insight,
        display={"component": component, "typing": True},
        evidence={
            "status": status,
            "source_sql": source_sql or "",
            "scope": scope or "",
            "generated_at": generated_at or datetime.now(timezone.utc).isoformat(),
            "raw_result": raw,
            "question": question,
        },
    )
