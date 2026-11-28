"""Independently authored PostgreSQL references for Method 3 catalog checks.

The operational cards aggregate directly through their own joins.  These
references first build a normalized, scoped fact table and aggregate from that
table, giving Phase 1 a genuinely separate calculation path.
"""

from __future__ import annotations

from typing import Mapping

from .catalog import CatalogCard, validate_values


def _values(card: CatalogCard, values: Mapping[str, str | int] | None) -> dict[str, str | int]:
    merged = dict(card.fixed)
    merged.update(values or {})
    return validate_values(merged, required=card.parameters)


def _facts(p: Mapping[str, str | int], *, recent: bool = False) -> str:
    """A reference-only fact table: one purchase with all reporting dimensions."""
    if recent:
        return f"""WITH selected_voyages AS (
    SELECT v.voyage_id
    FROM voyages v JOIN ships s ON s.ship_id = v.ship_id
    WHERE v.status = 'completed' AND s.ship_name = '{p['ship']}'
    ORDER BY v.end_date DESC, v.voyage_id DESC
    LIMIT {p['n']}
), scoped_facts AS (
    SELECT s.ship_name, v.voyage_code, v.start_date, r.guest_id,
           r.reservation_id, cl.line_amount, pr.category, o.outlet_name
    FROM selected_voyages sv
    JOIN voyages v ON v.voyage_id = sv.voyage_id
    JOIN ships s ON s.ship_id = v.ship_id
    JOIN reservations r ON r.voyage_id = v.voyage_id
    JOIN charge_lines cl ON cl.reservation_id = r.reservation_id
    JOIN products pr ON pr.product_id = cl.product_id
    JOIN outlets o ON o.outlet_id = pr.outlet_id
)"""
    filters = ["v.status = 'completed'"]
    if "ship" in p:
        filters.append(f"s.ship_name = '{p['ship']}'")
    if "voyage" in p:
        filters.append(f"v.voyage_code = '{p['voyage']}'")
    return """WITH scoped_facts AS (
    SELECT s.ship_name, v.voyage_code, v.start_date, r.guest_id,
           r.reservation_id, cl.line_amount, pr.category, o.outlet_name
    FROM charge_lines cl
    JOIN reservations r ON r.reservation_id = cl.reservation_id
    JOIN voyages v ON v.voyage_id = r.voyage_id
    JOIN ships s ON s.ship_id = v.ship_id
    JOIN products pr ON pr.product_id = cl.product_id
    JOIN outlets o ON o.outlet_id = pr.outlet_id
    WHERE """ + " AND ".join(filters) + "\n)"


def render_reference(card: CatalogCard, values: Mapping[str, str | int] | None = None) -> str:
    p = _values(card, values)
    kind = card.query_kind
    if kind == "latest_ship":
        p = {**p, "n": 1}
        kind = "last_n_total"
    if kind in {"last_n_total", "top_category_last_n", "voyage_revenue_last_n", "voyage_category_mix", "category_last_n", "outlets_last_n"}:
        prefix = _facts(p, recent=True)
    else:
        prefix = _facts(p)
    if kind == "total":
        return prefix + " SELECT ROUND(SUM(line_amount), 2) AS total_onboard_revenue FROM scoped_facts"
    if kind == "category_all" or kind == "ship_category_all":
        return prefix + " SELECT category, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY category ORDER BY category"
    if kind == "top_ship":
        return prefix + " SELECT ship_name, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY ship_name ORDER BY onboard_revenue DESC, ship_name LIMIT 1"
    if kind == "top_outlet":
        return prefix + " SELECT outlet_name, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY outlet_name ORDER BY onboard_revenue DESC, outlet_name LIMIT 1"
    if kind == "repeat_guests":
        return prefix + " SELECT COUNT(*) AS repeat_guest_count FROM (SELECT guest_id FROM scoped_facts GROUP BY guest_id HAVING COUNT(DISTINCT voyage_code) > 1) repeat_guests"
    if kind == "avg_reservation_by_ship":
        return prefix + " SELECT ship_name, ROUND(SUM(line_amount) / COUNT(DISTINCT reservation_id), 2) AS average_onboard_revenue_per_reservation FROM scoped_facts GROUP BY ship_name ORDER BY ship_name"
    if kind == "revenue_by_ship":
        return prefix + " SELECT ship_name, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY ship_name ORDER BY onboard_revenue DESC, ship_name"
    if kind == "top_voyage":
        return prefix + " SELECT voyage_code, ship_name, ROUND(SUM(line_amount), 2) AS total_revenue FROM scoped_facts GROUP BY voyage_code, ship_name, start_date ORDER BY total_revenue DESC, start_date DESC, voyage_code LIMIT 1"
    if kind in {"ship_total", "last_n_total"}:
        return prefix + " SELECT ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts"
    if kind == "top_category_last_n":
        return prefix + " SELECT category, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY category ORDER BY onboard_revenue DESC, category LIMIT 1"
    if kind == "voyage_revenue_last_n":
        return prefix + " SELECT voyage_code, start_date, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY voyage_code, start_date ORDER BY start_date, voyage_code"
    if kind == "voyage_category_mix":
        return prefix + " SELECT voyage_code, category, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY voyage_code, start_date, category ORDER BY start_date, category"
    if kind == "category_last_n":
        return prefix + f" SELECT ROUND(SUM(line_amount), 2) AS category_revenue FROM scoped_facts WHERE category = '{p['category']}'"
    if kind in {"outlets_last_n", "outlets_voyage"}:
        return prefix + " SELECT outlet_name, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM scoped_facts GROUP BY outlet_name ORDER BY onboard_revenue DESC, outlet_name"
    if kind == "ship_average":
        return prefix + " SELECT ROUND(SUM(line_amount) / COUNT(DISTINCT reservation_id), 2) AS average_onboard_revenue_per_reservation FROM scoped_facts"
    raise ValueError(f"no reference implementation for {card.card_id}/{card.query_kind}")
