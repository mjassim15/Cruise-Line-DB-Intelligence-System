"""Safe SQL compilation for the frozen Method 2 active registry.

Only named recipe inputs are accepted. The AI router will later supply those
inputs, but it never supplies SQL, identifiers, predicates, or literals.
"""

from __future__ import annotations

from itertools import product
from typing import Mapping

from .active_registry import ACTIVE_RECIPE_MAP, CATEGORIES, LAST_N, SHIPS, VOYAGE_WINDOWS


def validate_selection(recipe_key: str, raw_inputs: Mapping[str, str | int]) -> dict[str, str | int]:
    """Return a complete approved selection or raise ValueError.

    This is intentionally stricter than natural language. An incomplete or
    unsupported router choice must become a Method 1 fallback in Phase 3.
    """
    recipe = ACTIVE_RECIPE_MAP.get(recipe_key)
    if recipe is None:
        raise ValueError("recipe is not active")
    inputs = dict(raw_inputs)
    unknown = set(inputs) - set(recipe.allowed_inputs)
    if unknown:
        raise ValueError(f"unsupported recipe inputs: {sorted(unknown)}")
    view = inputs.get("view")
    if view not in recipe.views:
        raise ValueError("view is not approved for this recipe")

    if recipe_key != "onboard_revenue":
        if set(inputs) != {"view"}:
            raise ValueError("this recipe accepts no filters")
        return inputs

    window = inputs.get("voyage_window")
    if window not in VOYAGE_WINDOWS:
        raise ValueError("voyage_window is required and must be approved")
    ship = inputs.get("ship")
    category = inputs.get("category")
    count = inputs.get("voyage_count")
    if ship is not None and ship not in SHIPS:
        raise ValueError("ship is not approved")
    if category is not None and category not in CATEGORIES:
        raise ValueError("category is not approved")
    if window == "last_n_completed":
        if ship is None or count not in LAST_N:
            raise ValueError("last_n_completed requires one approved ship and N from 1 through 4")
    elif count is not None:
        raise ValueError("voyage_count is only allowed with last_n_completed")
    if window == "latest_completed" and ship is None:
        raise ValueError("latest_completed requires one approved ship")
    if view == "fleet_total" and (window != "all_completed" or ship is not None or category is not None):
        raise ValueError("fleet_total is only the unfiltered all-completed fleet total")
    if view == "top_ship" and (window != "all_completed" or ship is not None or category is not None):
        raise ValueError("top_ship is only the unfiltered all-completed fleet ranking")
    if view in {"top_category", "by_voyage"} and (ship is None or window == "all_completed" or category is not None):
        raise ValueError(f"{view} requires one ship, a latest/last-N window, and no category filter")
    if view == "by_category" and category is not None:
        raise ValueError("by_category cannot also filter to one category")
    return inputs


def _selected_voyages(p: Mapping[str, str | int]) -> str:
    count = 1 if p["voyage_window"] == "latest_completed" else p["voyage_count"]
    return f"""WITH selected_voyages AS (
    SELECT v.voyage_id, v.voyage_code, v.start_date
    FROM voyages v JOIN ships s ON s.ship_id = v.ship_id
    WHERE v.status = 'completed' AND s.ship_name = '{p['ship']}'
    ORDER BY v.end_date DESC, v.voyage_id DESC
    LIMIT {count}
)"""


def _revenue_scope(p: Mapping[str, str | int]) -> tuple[str, str, str]:
    """Return CTE prefix, FROM clause, and validated optional category predicate."""
    if p["voyage_window"] == "all_completed":
        prefix = ""
        from_clause = (
            "FROM charge_lines cl JOIN reservations r ON r.reservation_id=cl.reservation_id "
            "JOIN voyages v ON v.voyage_id=r.voyage_id JOIN ships s ON s.ship_id=v.ship_id "
            "JOIN products p ON p.product_id=cl.product_id"
        )
        predicates = ["v.status='completed'"]
        if "ship" in p:
            predicates.append(f"s.ship_name='{p['ship']}'")
    else:
        prefix = _selected_voyages(p)
        from_clause = (
            "FROM selected_voyages sv JOIN reservations r ON r.voyage_id=sv.voyage_id "
            "JOIN charge_lines cl ON cl.reservation_id=r.reservation_id "
            "JOIN products p ON p.product_id=cl.product_id"
        )
        predicates = []
    if "category" in p:
        predicates.append(f"p.category='{p['category']}'")
    return prefix, from_clause, (" WHERE " + " AND ".join(predicates)) if predicates else ""


def render_sql(recipe_key: str, raw_inputs: Mapping[str, str | int]) -> str:
    p = validate_selection(recipe_key, raw_inputs)
    view = p["view"]
    if recipe_key == "top_outlet_by_revenue":
        return "SELECT o.outlet_name, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM charge_lines cl JOIN reservations r ON r.reservation_id=cl.reservation_id JOIN voyages v ON v.voyage_id=r.voyage_id JOIN products p ON p.product_id=cl.product_id JOIN outlets o ON o.outlet_id=p.outlet_id WHERE v.status='completed' GROUP BY o.outlet_name ORDER BY onboard_revenue DESC, o.outlet_name ASC LIMIT 1"
    if recipe_key == "repeat_guest_count":
        return "SELECT COUNT(*) AS repeat_guest_count FROM (SELECT r.guest_id FROM reservations r JOIN voyages v ON v.voyage_id=r.voyage_id WHERE v.status='completed' GROUP BY r.guest_id HAVING COUNT(DISTINCT r.voyage_id)>1) repeat_guests"
    if recipe_key == "revenue_per_reservation_by_ship":
        return "SELECT s.ship_name, ROUND(SUM(cl.line_amount)/COUNT(DISTINCT r.reservation_id), 2) AS average_onboard_revenue_per_reservation FROM ships s JOIN voyages v ON v.ship_id=s.ship_id JOIN reservations r ON r.voyage_id=v.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id WHERE v.status='completed' GROUP BY s.ship_name ORDER BY s.ship_name ASC"

    prefix, from_clause, where = _revenue_scope(p)
    if view == "fleet_total":
        return f"SELECT ROUND(SUM(cl.line_amount), 2) AS total_onboard_revenue {from_clause}{where}"
    if view == "total":
        return f"{prefix} SELECT ROUND(SUM(cl.line_amount), 2) AS onboard_revenue {from_clause}{where}"
    if view == "by_category":
        return f"{prefix} SELECT p.category, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue {from_clause}{where} GROUP BY p.category ORDER BY p.category ASC"
    if view == "top_ship":
        return f"SELECT s.ship_name, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue {from_clause}{where} GROUP BY s.ship_name ORDER BY onboard_revenue DESC, s.ship_name ASC LIMIT 1"
    if view == "top_category":
        return f"{prefix} SELECT p.category, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue {from_clause}{where} GROUP BY p.category ORDER BY onboard_revenue DESC, p.category ASC LIMIT 1"
    if view == "by_voyage":
        return f"{prefix} SELECT sv.voyage_code, sv.start_date, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue {from_clause}{where} GROUP BY sv.voyage_code, sv.start_date ORDER BY sv.start_date ASC, sv.voyage_code ASC"
    raise ValueError("no SQL compiler for this approved view")


def approved_selections() -> tuple[tuple[str, dict[str, str | int]], ...]:
    """Every Phase-2-approved calculation/input combination for direct checks."""
    choices: list[tuple[str, dict[str, str | int]]] = []
    choices.append(("onboard_revenue", {"voyage_window": "all_completed", "view": "fleet_total"}))
    choices.append(("onboard_revenue", {"voyage_window": "all_completed", "view": "top_ship"}))
    choices.append(("onboard_revenue", {"voyage_window": "all_completed", "view": "by_category"}))
    for ship in SHIPS:
        choices.append(("onboard_revenue", {"ship": ship, "voyage_window": "all_completed", "view": "total"}))
        choices.append(("onboard_revenue", {"ship": ship, "voyage_window": "all_completed", "view": "by_category"}))
    for category in CATEGORIES:
        choices.append(("onboard_revenue", {"category": category, "voyage_window": "all_completed", "view": "total"}))
        for ship in SHIPS:
            choices.append(("onboard_revenue", {"ship": ship, "category": category, "voyage_window": "all_completed", "view": "total"}))
    for ship, window, count in product(SHIPS, ("latest_completed", "last_n_completed"), (1, 2, 3, 4)):
        if window == "latest_completed" and count != 1:
            continue
        base: dict[str, str | int] = {"ship": ship, "voyage_window": window, "view": "total"}
        if window == "last_n_completed":
            base["voyage_count"] = count
        choices.extend([
            ("onboard_revenue", base),
            ("onboard_revenue", {**base, "view": "top_category"}),
            ("onboard_revenue", {**base, "view": "by_voyage"}),
        ])
        for category in CATEGORIES:
            choices.append(("onboard_revenue", {**base, "category": category}))
    choices.extend([
        ("top_outlet_by_revenue", {"view": "top_outlet"}),
        ("repeat_guest_count", {"view": "repeat_guest_count"}),
        ("revenue_per_reservation_by_ship", {"view": "average_per_reservation_by_ship"}),
    ])
    return tuple(choices)
