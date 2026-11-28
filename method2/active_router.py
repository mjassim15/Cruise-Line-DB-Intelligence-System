"""AI routing for the frozen Method 2 semantic registry.

The model understands the user's wording. It is limited to selecting a named
calculation and filling the registry's typed inputs; it never writes SQL.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from method1.model_client import ModelClientError, TextPrompt

from .active_registry import recipe_prompt_catalog
from .semantic_sql import validate_selection


@dataclass(frozen=True)
class ActiveRouterUsage:
    model: str | None = None
    provider: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost: float = 0.0


@dataclass(frozen=True)
class ActiveRouteDecision:
    question: str
    route: str
    recipe_key: str | None = None
    inputs: dict[str, str | int] | None = None
    confidence: float = 0.0
    reason: str = ""


def build_router_prompt(question: str) -> TextPrompt:
    system = (
        "You are the constrained Method 2 router for a synthetic cruise analytics database. "
        "Understand the user's question, then choose one approved recipe and fill only its allowed inputs. "
        "You do not write SQL. You do not invent metrics, ships, categories, fields, or values. "
        "Use latest_completed for 'latest'/'most recent'; use last_n_completed only when a named ship and N are stated. "
        "Every onboard_revenue choice must include voyage_window and view. "
        "For example, a fleet total is {\"recipe\":\"onboard_revenue\",\"inputs\":{\"voyage_window\":\"all_completed\",\"view\":\"fleet_total\"},\"confidence\":0.95}. "
        "Aurora's last three total is {\"recipe\":\"onboard_revenue\",\"inputs\":{\"ship\":\"Aurora\",\"voyage_window\":\"last_n_completed\",\"voyage_count\":3,\"view\":\"total\"},\"confidence\":0.95}. "
        "'By product category' means view by_category; 'which ship generated the most' means view top_ship; "
        "'which category generated the most' for a named ship's latest/last-N window means view top_category; "
        "and 'by voyage in chronological order' means view by_voyage. "
        "Questions asking why, causes, forecasts, recommendations, or what will happen next are not approved calculations; set recipe to null. "
        "If an approved recipe cannot completely and safely answer the question, set recipe to null. "
        "Return JSON only with exactly recipe, inputs, confidence. inputs must be an object."
    )
    user = json.dumps({"approved_recipes": recipe_prompt_catalog(), "question": question}, ensure_ascii=False)
    return TextPrompt(({"role": "system", "content": system}, {"role": "user", "content": user}), temperature=0, max_output_tokens=350)


def _parse(raw: str) -> dict[str, object]:
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
    value = json.loads(text)
    if not isinstance(value, dict) or set(value) != {"recipe", "inputs", "confidence"}:
        raise ValueError("router response must contain exactly recipe, inputs, confidence")
    if value["recipe"] is not None and not isinstance(value["recipe"], str):
        raise ValueError("recipe must be a string or null")
    if not isinstance(value["inputs"], dict):
        raise ValueError("inputs must be an object")
    if not isinstance(value["confidence"], (int, float)):
        raise ValueError("confidence must be numeric")
    return value


def route_question(question: str, client) -> tuple[ActiveRouteDecision, ActiveRouterUsage]:
    """Ask the router and fail closed to Method 1 on any unusable response."""
    try:
        response = client.generate_text(build_router_prompt(question))
        value = _parse(response.sql)
        usage = ActiveRouterUsage(
            response.model, response.provider, response.input_tokens or 0,
            response.output_tokens or 0, response.estimated_cost or 0.0,
        )
    except (ModelClientError, ValueError, json.JSONDecodeError, AttributeError, TypeError) as exc:
        return ActiveRouteDecision(question, "method1_fallback", reason=f"AI router unavailable or invalid: {exc}"), ActiveRouterUsage()

    if value["recipe"] is None:
        return ActiveRouteDecision(question, "method1_fallback", confidence=float(value["confidence"]), reason="AI router found no approved recipe."), usage
    try:
        inputs = validate_selection(str(value["recipe"]), value["inputs"])
    except (ValueError, TypeError) as exc:
        return ActiveRouteDecision(question, "method1_fallback", confidence=float(value["confidence"]), reason=f"AI router choice was outside the approved registry: {exc}"), usage
    return ActiveRouteDecision(question, "semantic_hit", str(value["recipe"]), inputs, float(value["confidence"]), "AI router selected a validated active recipe."), usage
