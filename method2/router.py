"""OpenRouter-backed intent router for Method 2.

The model may choose only an approved recipe and structured parameters. It
never writes SQL; application validation remains the authority.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from method1.model_client import ModelClientError, TextPrompt
from .matcher import StructuredRequest, parse_helper_json, validate_request
from .recipes import RECIPE_MAP


@dataclass(frozen=True)
class RouterUsage:
    model: str | None = None
    provider: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost: float = 0.0


def _prompt(question: str) -> TextPrompt:
    catalog = [
        {"metric": r.key, "family": r.family, "meaning": r.plain_english,
         "example": r.example_question, "columns": r.output_columns}
        for r in RECIPE_MAP.values()
    ]
    system = (
        "You are the Method 2 intent router for a cruise analytics database. "
        "Choose one approved metric from the catalog, or choose null when no "
        "recipe clearly answers the question. Extract only filters, grouping, "
        "sort and limit supported by the catalog. Ranking words such as highest, "
        "best, top, and most must be applied to the entity the user names (for "
        "example, a voyage/trip, not total revenue). Return JSON only with keys "
        "metric, filters, group_by, sort, limit, confidence. If uncertain, "
        "return metric null and confidence 0."
    )
    user = json.dumps({"catalog": catalog, "question": question}, ensure_ascii=False)
    return TextPrompt(({"role": "system", "content": system}, {"role": "user", "content": user}), temperature=0, max_output_tokens=500)


def route(question: str, client) -> tuple[StructuredRequest, RouterUsage]:
    """Ask the AI router, then force its answer through local validation."""
    if client is None or not hasattr(client, "generate_text"):
        raise ModelClientError("AI router client is not available")
    response = client.generate_text(_prompt(question))
    try:
        value = parse_helper_json(response.sql)
    except (ValueError, json.JSONDecodeError) as exc:
        raise ModelClientError(f"AI router returned invalid JSON: {exc}") from exc
    # Some models serialize empty object/values as [] despite the JSON
    # contract. Normalize only those empty containers; reject non-empty type
    # mismatches through the normal validation path.
    if value.get("filters") == []:
        value["filters"] = {}
    if value.get("sort") == []:
        value["sort"] = None
    if isinstance(value.get("sort"), list):
        # Accept the common structured form [{"revenue": "desc"}] but keep
        # only the allow-listed direction used by the executor.
        direction = value["sort"][0].get("revenue") if value["sort"] and isinstance(value["sort"][0], dict) else None
        value["sort"] = direction if direction in {"asc", "desc"} else None
    if isinstance(value.get("sort"), dict):
        direction = value["sort"].get("revenue") or value["sort"].get("direction")
        value["sort"] = direction if direction in {"asc", "desc"} else None
    metric = value.get("metric")
    request = StructuredRequest(
        "semantic_hit" if metric else "method1_fallback", metric=metric,
        filters=value.get("filters") or {"status": "completed"},
        group_by=value.get("group_by") or [], sort=value.get("sort"),
        limit=value.get("limit"), confidence=float(value.get("confidence") or 0),
        reason="AI router selection." if metric else "AI router could not identify an approved recipe.",
    )
    request = validate_request(request, set(RECIPE_MAP))
    usage = RouterUsage(response.model, response.provider, response.input_tokens or 0,
                        response.output_tokens or 0, response.estimated_cost or 0.0)
    return request, usage
