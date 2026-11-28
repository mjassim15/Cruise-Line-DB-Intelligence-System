"""Independent fact-table reference SQL for Method 2 active recipes."""

from __future__ import annotations

from typing import Mapping

from .semantic_sql import validate_selection


def _facts(p: Mapping[str, str | int]) -> str:
    if p.get("voyage_window") in {"latest_completed", "last_n_completed"}:
        count = 1 if p["voyage_window"] == "latest_completed" else p["voyage_count"]
        selected = f"""selected_voyages AS (
    SELECT v.voyage_id
    FROM voyages v JOIN ships s ON s.ship_id=v.ship_id
    WHERE v.status='completed' AND s.ship_name='{p['ship']}'
    ORDER BY v.end_date DESC, v.voyage_id DESC
    LIMIT {count}
), """
        voyage_filter = "v.voyage_id IN (SELECT voyage_id FROM selected_voyages)"
    else:
        selected = ""
        voyage_filter = "v.status='completed'"
        if "ship" in p:
            voyage_filter += f" AND s.ship_name='{p['ship']}'"
    category_filter = f" AND pr.category='{p['category']}'" if "category" in p else ""
    return f"""WITH {selected}scoped_facts AS (
    SELECT s.ship_name, v.voyage_code, v.start_date, r.guest_id,
           r.reservation_id, cl.line_amount, pr.category, o.outlet_name
    FROM charge_lines cl
    JOIN reservations r ON r.reservation_id=cl.reservation_id
    JOIN voyages v ON v.voyage_id=r.voyage_id
    JOIN ships s ON s.ship_id=v.ship_id
    JOIN products pr ON pr.product_id=cl.product_id
    JOIN outlets o ON o.outlet_id=pr.outlet_id
    WHERE {voyage_filter}{category_filter}
)"""


def render_reference(recipe_key: str, raw_inputs: Mapping[str, str | int]) -> str:
    p = validate_selection(recipe_key, raw_inputs)
    if recipe_key == "repeat_guest_count":
        return "WITH completed_reservations AS (SELECT r.guest_id, r.voyage_id FROM reservations r JOIN voyages v ON v.voyage_id=r.voyage_id WHERE v.status='completed') SELECT COUNT(*) AS repeat_guest_count FROM (SELECT guest_id FROM completed_reservations GROUP BY guest_id HAVING COUNT(DISTINCT voyage_id)>1) repeat_guests"
    if recipe_key == "revenue_per_reservation_by_ship":
        return "WITH scoped_facts AS (SELECT s.ship_name, r.reservation_id, cl.line_amount FROM ships s JOIN voyages v ON v.ship_id=s.ship_id JOIN reservations r ON r.voyage_id=v.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id WHERE v.status='completed') SELECT ship_name, ROUND(SUM(line_amount)/COUNT(DISTINCT reservation_id), 2) AS average_onboard_revenue_per_reservation FROM scoped_facts GROUP BY ship_name ORDER BY ship_name ASC"
    prefix = _facts(p)
    view = p["view"]
    if recipe_key == "top_outlet_by_revenue":
        # This branch is intentionally separate because it does not use the
        # general onboard-revenue selection input contract.
        return "WITH scoped_facts AS (SELECT o.outlet_name, cl.line_amount FROM charge_lines cl JOIN reservations r ON r.reservation_id=cl.reservation_id JOIN voyages v ON v.voyage_id=r.voyage_id JOIN products p ON p.product_id=cl.product_id JOIN outlets o ON o.outlet_id=p.outlet_id WHERE v.status='completed') SELECT outlet_name, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY outlet_name ORDER BY onboard_revenue DESC, outlet_name ASC LIMIT 1"
    if view == "fleet_total":
        return prefix + " SELECT ROUND(SUM(line_amount), 2) AS total_onboard_revenue FROM scoped_facts"
    if view == "total":
        return prefix + " SELECT ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts"
    if view == "by_category":
        return prefix + " SELECT category, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY category ORDER BY category ASC"
    if view == "top_ship":
        return prefix + " SELECT ship_name, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY ship_name ORDER BY onboard_revenue DESC, ship_name ASC LIMIT 1"
    if view == "top_category":
        return prefix + " SELECT category, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY category ORDER BY onboard_revenue DESC, category ASC LIMIT 1"
    if view == "by_voyage":
        return prefix + " SELECT voyage_code, start_date, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY voyage_code, start_date ORDER BY start_date ASC, voyage_code ASC"
    raise ValueError("no independent reference for approved view")
