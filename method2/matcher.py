"""Phase 3: constrained question-to-recipe matching.

The production helper may be an LLM, but its only permitted output is the
structured request defined here. This module provides an inspectable matcher for
tests and a strict parser for an eventual model response. No SQL is accepted
from the helper.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import re
from typing import Any


SHIPS = {"aurora": "Aurora", "horizon": "Horizon", "solstice": "Solstice"}
CATEGORIES = {x.lower(): x for x in ("Dining", "Beverage", "Retail", "Spa", "Activities")}
TIERS = {x.lower(): x for x in ("Blue", "Silver", "Gold", "Platinum")}


@dataclass(frozen=True)
class StructuredRequest:
    route: str
    metric: str | None = None
    filters: dict[str, Any] = field(default_factory=dict)
    group_by: list[str] = field(default_factory=list)
    sort: str | None = None
    limit: int | None = None
    confidence: float = 0.0
    reason: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"route": self.route, "metric": self.metric, "filters": self.filters,
                "group_by": self.group_by, "sort": self.sort, "limit": self.limit,
                "confidence": self.confidence, "reason": self.reason}


def helper_system_prompt() -> str:
    """The contract sent to an AI helper; it never receives raw database rows."""
    return (
        "You are a constrained intent parser. Choose exactly one metric from the "
        "approved metric list supplied by the application and extract only the "
        "allowed filters, grouping, sorting, and limit. Never write SQL. Never "
        "invent a metric, field, category, ship, or value. If uncertain, return "
        "route=method1_fallback. Return JSON only: metric, filters, group_by, "
        "sort, limit, confidence."
    )


def parse_helper_json(raw: str) -> dict[str, Any]:
    """Parse and minimally validate a helper response before application rules."""
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("helper response must be a JSON object")
    allowed = {"metric", "filters", "group_by", "sort", "limit", "confidence"}
    unknown = set(value) - allowed
    if unknown:
        raise ValueError(f"helper returned unsupported fields: {sorted(unknown)}")
    if "metric" in value and value["metric"] is not None and not isinstance(value["metric"], str):
        raise ValueError("metric must be a string or null")
    if "filters" in value and value["filters"] == []:
        value["filters"] = {}
    if "filters" in value and not isinstance(value["filters"], dict):
        raise ValueError("filters must be an object")
    if value.get("sort") == []:
        value["sort"] = None
    return value


def _number(text: str) -> int | None:
    words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ten": 10}
    m = re.search(r"\b(\d+)\b", text)
    if m:
        return int(m.group(1))
    for word, value in words.items():
        if re.search(rf"\b{word}\b", text):
            return value
    return None


def _extract(question: str) -> tuple[dict[str, Any], list[str], str | None, int | None]:
    q = question.lower()
    filters: dict[str, Any] = {"status": "completed"}
    group_by: list[str] = []
    sort = None
    limit = None
    for needle, value in SHIPS.items():
        if re.search(rf"\b{re.escape(needle)}\b", q):
            filters["ship"] = value
    for needle, value in CATEGORIES.items():
        if re.search(rf"\b{re.escape(needle)}\b", q):
            filters["category"] = value
    for needle, value in TIERS.items():
        if re.search(rf"\b{re.escape(needle)}\b", q):
            filters["loyalty_tier"] = value
    if "by ship" in q or "each ship" in q or "per ship" in q:
        group_by.append("ship")
    if "by product categor" in q or "by categor" in q or "each categor" in q:
        group_by.append("category")
    if "by outlet" in q or "each outlet" in q:
        group_by.append("outlet")
    if "by cabin" in q or "each cabin" in q:
        group_by.append("cabin_class")
    if "by loyalty tier" in q or "each loyalty tier" in q:
        group_by.append("loyalty_tier")
    if "top" in q or "most" in q or "highest" in q:
        sort = "desc"
        limit = _number(q)
        if limit is None and ("top" in q or "three" in q):
            limit = 3
    if "last two" in q or "last 2" in q:
        filters["voyage_count"] = 2
    return filters, group_by, sort, limit


def match_question(question: str) -> StructuredRequest:
    """Match common wording to an approved recipe using transparent rules.

    This is the deterministic test implementation of the helper contract. An
    LLM adapter can replace only the parsing step and must still pass the same
    validation boundary.
    """
    q = " ".join(question.lower().split())
    filters, group_by, sort, limit = _extract(q)
    metric = None
    if any(x in q for x in ("best performing route", "route", "profit", "occupancy")):
        return StructuredRequest("method1_fallback", filters=filters, confidence=.99,
                                 reason="No approved recipe covers this wording.")
    if "percentage" in q and "revenue" in q and "category" in q and "ship" in q:
        metric = "ship_category_revenue_share"
    elif "highest and lowest" in q or ("most" in q and "least" in q and "category" in q):
        metric = "ship_category_extremes"
    elif "average revenue per reservation" in q or "revenue per reservation" in q:
        metric = "ship_revenue_per_reservation"
    elif "most completed voyages" in q and "guest" in q:
        metric = "guest_voyage_spend_summary"
    elif "loyalty tier" in q and ("repeat" in q or "average spend" in q):
        metric = "loyalty_tier_summary"
    elif "revenue per guest day" in q:
        metric = "onboard_revenue_per_guest_day"
    elif "booking" in q and ("advance" in q or "lead" in q):
        metric = "booking_lead_time"
    elif "port call" in q or "port-call" in q:
        metric = "port_call_spend_profile"
    elif re.search(r"\bage\b", q) and "ship" in q:
        metric = "ship_age_performance"
    elif "port" in q and ("itinerar" in q or "highest-revenue" in q):
        metric = "itinerary_port_performance"
    elif "outlet" in q and "revenue" in q:
        metric = "outlet_revenue"
    elif "more than one" in q and "guest" in q and "reservation" not in q:
        metric = "repeat_guest_count"
    elif "repeat" in q and "guest" in q and "reservation" not in q:
        metric = "repeat_guest_count"
    elif "percentage" in q and "reservation" in q and ("return" in q or "more than one" in q):
        metric = "returning_reservation_share"
    elif "cabin class" in q and "average" in q:
        metric = "average_charge_amount"
    elif ("single trip" in q or "specific trip" in q or "highest revenue in a trip" in q) and "revenue" in q:
        metric = "ship_voyage_revenue_ranking"
        # This wording asks for one winning voyage, not the recipe's default
        # top-three slice.
        limit = 1
    elif "voyage" in q and ("top" in q or "three" in q) and "revenue" in q:
        metric = "ship_voyage_revenue_ranking"
    elif "voyage" in q and "earliest" in q and "latest" in q:
        metric = "completed_voyage_summary"
    elif "revenue" in q and "category" in q:
        metric = "onboard_revenue"
    elif "revenue" in q:
        metric = "onboard_revenue"
    if metric is None:
        return StructuredRequest("method1_fallback", filters=filters, group_by=group_by,
                                 sort=sort, limit=limit, confidence=.35,
                                 reason="No approved recipe matched with sufficient confidence.")
    # A single exact recipe match is a semantic hit. The helper cannot create
    # dimensions that the recipe does not declare; those checks happen here.
    confidence = .94 if metric in {"onboard_revenue", "outlet_revenue", "repeat_guest_count"} else .9
    return StructuredRequest("semantic_hit", metric=metric, filters=filters,
                             group_by=group_by, sort=sort, limit=limit,
                             confidence=confidence, reason="Matched approved recipe alias.")


def validate_request(request: StructuredRequest, approved_metrics: set[str]) -> StructuredRequest:
    """Final application-side allowlist check after helper output."""
    if request.route != "semantic_hit":
        return request
    if request.metric not in approved_metrics:
        return StructuredRequest("method1_fallback", reason="Metric is not approved.")
    allowed_groups = {"ship", "category", "outlet", "cabin_class", "loyalty_tier"}
    if any(group not in allowed_groups for group in request.group_by):
        return StructuredRequest("method1_fallback", reason="Grouping is not approved.")
    if request.limit is not None and not 1 <= request.limit <= 10:
        return StructuredRequest("clarification", metric=request.metric,
                                 reason="Limit must be between 1 and 10.")
    return request
