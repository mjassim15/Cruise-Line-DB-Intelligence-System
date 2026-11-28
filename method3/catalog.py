"""Approved Method 3 SQL card/template catalog.

Nothing in this module asks an AI to write SQL.  A card has a fixed query kind;
templates merely fill that kind with values already validated against this
small synthetic database.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Mapping


SHIPS = ("Aurora", "Horizon", "Solstice")
CATEGORIES = ("Dining", "Beverage", "Retail", "Spa", "Activities")
VOYAGES_BY_SHIP = {
    "Aurora": ("VY-20250106-1", "VY-20250519-1", "VY-20251006-1", "VY-20260302-1"),
    "Horizon": ("VY-20250217-2", "VY-20250707-2", "VY-20251124-2", "VY-20260420-2"),
    "Solstice": ("VY-20250407-3", "VY-20250825-3", "VY-20260112-3", "VY-20260601-3"),
}
LAST_N = (1, 2, 3, 4)


@dataclass(frozen=True)
class CatalogCard:
    card_id: str
    question: str
    paraphrases: tuple[str, ...]
    query_kind: str
    decision_area: str
    answer_type: str
    parameters: tuple[str, ...] = ()
    fixed: tuple[tuple[str, str | int], ...] = ()

    @property
    def is_template(self) -> bool:
        return bool(self.parameters)

    def render(self, values: Mapping[str, str | int] | None = None) -> str:
        params = dict(self.fixed)
        params.update(values or {})
        normalized = validate_values(params, required=self.parameters)
        return _render_query(self.query_kind, normalized)

    def variants(self) -> tuple[dict[str, str | int], ...]:
        """Every permitted rendering, used by the Phase 1 database gate."""
        if not self.parameters:
            return ({},)
        choices = []
        for name in self.parameters:
            if name == "ship":
                choices.append(SHIPS)
            elif name == "category":
                choices.append(CATEGORIES)
            elif name == "n":
                choices.append(LAST_N)
            elif name == "voyage":
                choices.append(tuple(code for codes in VOYAGES_BY_SHIP.values() for code in codes))
            else:
                raise ValueError(f"unknown approved parameter: {name}")
        candidates = []
        for row in product(*choices):
            candidate = dict(zip(self.parameters, row))
            try:
                validate_values({**dict(self.fixed), **candidate}, required=self.parameters)
            except ValueError:
                continue
            candidates.append(candidate)
        return tuple(candidates)


def validate_values(values: Mapping[str, str | int], *, required: tuple[str, ...] = ()) -> dict[str, str | int]:
    """Accept only real, allow-listed values; never pass raw question text to SQL."""
    normalized = dict(values)
    missing = [name for name in required if name not in normalized]
    if missing:
        raise ValueError(f"missing approved parameter: {', '.join(missing)}")
    if "ship" in normalized and normalized["ship"] not in SHIPS:
        raise ValueError("unknown ship")
    if "category" in normalized and normalized["category"] not in CATEGORIES:
        raise ValueError("unknown category")
    if "n" in normalized and normalized["n"] not in LAST_N:
        raise ValueError("last N must be an integer from 1 through 4")
    if "voyage" in normalized:
        voyage = normalized["voyage"]
        owner = next((ship for ship, codes in VOYAGES_BY_SHIP.items() if voyage in codes), None)
        if owner is None:
            raise ValueError("unknown completed voyage")
        if "ship" in normalized and normalized["ship"] != owner:
            raise ValueError("voyage does not belong to the stated ship")
    return normalized


def _last_n(params: Mapping[str, str | int]) -> str:
    return f"""WITH selected_voyages AS (
    SELECT v.voyage_id, v.voyage_code, v.start_date, v.end_date
    FROM voyages v JOIN ships s ON s.ship_id = v.ship_id
    WHERE s.ship_name = '{params['ship']}' AND v.status = 'completed'
    ORDER BY v.end_date DESC, v.voyage_id DESC
    LIMIT {params['n']}
)"""


def _render_query(kind: str, p: Mapping[str, str | int]) -> str:
    if kind == "total":
        return "SELECT ROUND(SUM(cl.line_amount), 2) AS total_onboard_revenue FROM charge_lines cl JOIN reservations r ON r.reservation_id=cl.reservation_id JOIN voyages v ON v.voyage_id=r.voyage_id WHERE v.status='completed'"
    if kind == "category_all":
        return "SELECT p.category, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM charge_lines cl JOIN reservations r ON r.reservation_id=cl.reservation_id JOIN voyages v ON v.voyage_id=r.voyage_id JOIN products p ON p.product_id=cl.product_id WHERE v.status='completed' GROUP BY p.category ORDER BY p.category"
    if kind == "top_ship":
        return "SELECT s.ship_name, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM charge_lines cl JOIN reservations r ON r.reservation_id=cl.reservation_id JOIN voyages v ON v.voyage_id=r.voyage_id JOIN ships s ON s.ship_id=v.ship_id WHERE v.status='completed' GROUP BY s.ship_name ORDER BY onboard_revenue DESC, s.ship_name LIMIT 1"
    if kind == "top_outlet":
        return "SELECT o.outlet_name, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM charge_lines cl JOIN reservations r ON r.reservation_id=cl.reservation_id JOIN voyages v ON v.voyage_id=r.voyage_id JOIN products p ON p.product_id=cl.product_id JOIN outlets o ON o.outlet_id=p.outlet_id WHERE v.status='completed' GROUP BY o.outlet_name ORDER BY onboard_revenue DESC, o.outlet_name LIMIT 1"
    if kind == "repeat_guests":
        return "SELECT COUNT(*) AS repeat_guest_count FROM (SELECT r.guest_id FROM reservations r JOIN voyages v ON v.voyage_id=r.voyage_id WHERE v.status='completed' GROUP BY r.guest_id HAVING COUNT(DISTINCT r.voyage_id)>1) repeat_guests"
    if kind == "avg_reservation_by_ship":
        return "SELECT s.ship_name, ROUND(SUM(cl.line_amount)/COUNT(DISTINCT r.reservation_id), 2) AS average_onboard_revenue_per_reservation FROM ships s JOIN voyages v ON v.ship_id=s.ship_id JOIN reservations r ON r.voyage_id=v.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id WHERE v.status='completed' GROUP BY s.ship_name ORDER BY s.ship_name"
    if kind == "revenue_by_ship":
        return "SELECT s.ship_name, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM ships s JOIN voyages v ON v.ship_id=s.ship_id JOIN reservations r ON r.voyage_id=v.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id WHERE v.status='completed' GROUP BY s.ship_name ORDER BY onboard_revenue DESC, s.ship_name"
    if kind == "top_voyage":
        return "SELECT v.voyage_code, s.ship_name, ROUND(SUM(cl.line_amount), 2) AS total_revenue FROM voyages v JOIN ships s ON s.ship_id=v.ship_id JOIN reservations r ON r.voyage_id=v.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id WHERE v.status='completed' GROUP BY v.voyage_code, s.ship_name, v.end_date ORDER BY total_revenue DESC, v.end_date DESC, v.voyage_code LIMIT 1"
    if kind == "ship_total":
        return f"SELECT ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM ships s JOIN voyages v ON v.ship_id=s.ship_id JOIN reservations r ON r.voyage_id=v.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id WHERE v.status='completed' AND s.ship_name='{p['ship']}'"
    if kind == "ship_category_all":
        return f"SELECT pr.category, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM ships s JOIN voyages v ON v.ship_id=s.ship_id JOIN reservations r ON r.voyage_id=v.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id JOIN products pr ON pr.product_id=cl.product_id WHERE v.status='completed' AND s.ship_name='{p['ship']}' GROUP BY pr.category ORDER BY pr.category"
    if kind == "latest_ship":
        return _last_n({**p, "n": 1}) + " SELECT ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM selected_voyages sv JOIN reservations r ON r.voyage_id=sv.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id"
    if kind == "last_n_total":
        return _last_n(p) + " SELECT ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM selected_voyages sv JOIN reservations r ON r.voyage_id=sv.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id"
    if kind == "top_category_last_n":
        return _last_n(p) + " SELECT pr.category, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM selected_voyages sv JOIN reservations r ON r.voyage_id=sv.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id JOIN products pr ON pr.product_id=cl.product_id GROUP BY pr.category ORDER BY onboard_revenue DESC, pr.category LIMIT 1"
    if kind == "voyage_revenue_last_n":
        return _last_n(p) + " SELECT sv.voyage_code, sv.start_date, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM selected_voyages sv JOIN reservations r ON r.voyage_id=sv.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id GROUP BY sv.voyage_code, sv.start_date ORDER BY sv.start_date, sv.voyage_code"
    if kind == "voyage_category_mix":
        return _last_n(p) + " SELECT sv.voyage_code, pr.category, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM selected_voyages sv JOIN reservations r ON r.voyage_id=sv.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id JOIN products pr ON pr.product_id=cl.product_id GROUP BY sv.voyage_code, sv.start_date, pr.category ORDER BY sv.start_date, pr.category"
    if kind == "category_last_n":
        return _last_n(p) + f" SELECT ROUND(SUM(cl.line_amount), 2) AS category_revenue FROM selected_voyages sv JOIN reservations r ON r.voyage_id=sv.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id JOIN products pr ON pr.product_id=cl.product_id WHERE pr.category='{p['category']}'"
    if kind == "outlets_last_n":
        return _last_n(p) + " SELECT o.outlet_name, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM selected_voyages sv JOIN reservations r ON r.voyage_id=sv.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id JOIN products pr ON pr.product_id=cl.product_id JOIN outlets o ON o.outlet_id=pr.outlet_id GROUP BY o.outlet_name ORDER BY onboard_revenue DESC, o.outlet_name"
    if kind == "outlets_voyage":
        return f"SELECT o.outlet_name, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue FROM voyages v JOIN ships s ON s.ship_id=v.ship_id JOIN reservations r ON r.voyage_id=v.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id JOIN products pr ON pr.product_id=cl.product_id JOIN outlets o ON o.outlet_id=pr.outlet_id WHERE v.status='completed' AND s.ship_name='{p['ship']}' AND v.voyage_code='{p['voyage']}' GROUP BY o.outlet_name ORDER BY onboard_revenue DESC, o.outlet_name"
    if kind == "ship_average":
        return f"SELECT ROUND(SUM(cl.line_amount)/COUNT(DISTINCT r.reservation_id), 2) AS average_onboard_revenue_per_reservation FROM ships s JOIN voyages v ON v.ship_id=s.ship_id JOIN reservations r ON r.voyage_id=v.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id WHERE v.status='completed' AND s.ship_name='{p['ship']}'"
    raise ValueError(f"unknown approved query kind: {kind}")


def _card(card_id, question, paraphrases, kind, area, answer_type="table", parameters=(), fixed=()):
    return CatalogCard(card_id, question, tuple(paraphrases), kind, area, answer_type, tuple(parameters), tuple(fixed))


CARDS = (
    _card("T01", "What is total onboard revenue across all completed voyages?", ("How much onboard revenue did the whole fleet generate?", "What was total guest onboard spend?"), "total", "fleet_ship_revenue", "fact"),
    _card("T02", "What is onboard revenue by product category across all completed voyages?", ("Break all onboard revenue down by category.", "How much did each product category generate?"), "category_all", "category_performance"),
    _card("T03", "Which ship generated the most onboard revenue, and how much?", ("What was the highest-revenue ship?", "Which ship led the fleet in onboard revenue?"), "top_ship", "fleet_ship_revenue", "comparison"),
    _card("T04", "Which onboard outlet generated the most revenue, and how much?", ("What was the highest-revenue outlet?", "Which outlet led in onboard revenue?"), "top_outlet", "outlet_performance", "comparison"),
    _card("T05", "How much onboard revenue did a ship generate on its most recent completed voyage?", ("What did this ship generate on its last voyage?", "Give the most recent voyage revenue for a ship.", "How much onboard revenue did Aurora generate on its most recent completed voyage?"), "latest_ship", "voyage_performance", "fact", ("ship",)),
    _card("T06", "How much onboard revenue did a ship generate across its last N completed voyages?", ("What was this ship's revenue over its past N voyages?", "Give total revenue for a ship's last N voyages.", "How much onboard revenue did Aurora generate across its last 3 completed voyages?"), "last_n_total", "voyage_performance", "fact", ("ship", "n")),
    _card("T07", "For a ship's last N voyages, which product category generated the most revenue?", ("What was this ship's top category over its past N voyages?", "Find the highest-revenue category for a ship's last N voyages.", "For Aurora's last 3 voyages, which product category generated the most revenue?"), "top_category_last_n", "category_performance", "comparison", ("ship", "n")),
    _card("T08", "Show onboard revenue by voyage for a ship's last N completed voyages in chronological order.", ("Show a ship's revenue trend over its past N voyages.", "List voyage revenue chronologically for the last N voyages.", "Show onboard revenue by voyage for Aurora's last 3 completed voyages in chronological order."), "voyage_revenue_last_n", "voyage_performance", "trend", ("ship", "n")),
    _card("T09", "How many unique guests sailed on more than one completed voyage?", ("How many repeat guests are there?", "Count guests who sailed on multiple voyages."), "repeat_guests", "guest_behavior", "fact"),
    _card("T10", "What was average onboard revenue per reservation for each ship?", ("Show onboard spend per booking by ship.", "How much revenue per reservation did each ship generate?"), "avg_reservation_by_ship", "spend_per_reservation"),
    _card("C11", "Show onboard revenue by ship across all completed voyages.", ("Break fleet revenue down by ship.", "How much revenue did each ship generate?"), "revenue_by_ship", "fleet_ship_revenue"),
    _card("C12", "Give the voyage code, ship name, and total revenue for the highest-revenue voyage.", ("Which voyage made the most revenue?", "Find the top revenue voyage and its ship."), "top_voyage", "voyage_performance", "comparison"),
    *(_card(f"C{12 + i}", f"How much onboard revenue did {ship} generate across all completed voyages?", (f"What was {ship}'s total onboard revenue?", f"Give all completed-voyage revenue for {ship}."), "ship_total", "fleet_ship_revenue", "fact", fixed=(("ship", ship),)) for i, ship in enumerate(SHIPS, 1)),
    *(_card(f"C{15 + i}", f"Show {ship}'s onboard revenue by product category across all completed voyages.", (f"Break {ship} revenue down by category.", f"What did {ship} generate by product category?"), "ship_category_all", "category_performance", fixed=(("ship", ship),)) for i, ship in enumerate(SHIPS, 1)),
    _card("C19", "For each of Aurora's last three completed voyages, show onboard revenue by product category.", ("Show Aurora's category mix voyage by voyage for the last three voyages.", "How did Aurora category revenue vary across its past three voyages?"), "voyage_category_mix", "voyage_category_mix", fixed=(("ship", "Aurora"), ("n", 3))),
    _card("C20", "For each of Horizon's last three completed voyages, show onboard revenue by product category.", ("Show Horizon's category mix voyage by voyage for the last three voyages.", "How did Horizon category revenue vary across its past three voyages?"), "voyage_category_mix", "voyage_category_mix", fixed=(("ship", "Horizon"), ("n", 3))),
    _card("C21", "For each of Solstice's last four completed voyages, show onboard revenue by product category.", ("Show Solstice's category mix voyage by voyage for the last four voyages.", "How did Solstice category revenue vary across its past four voyages?"), "voyage_category_mix", "voyage_category_mix", fixed=(("ship", "Solstice"), ("n", 4))),
    _card("C22", "How much Dining revenue did Aurora generate across its last three completed voyages?", ("What was Aurora Dining revenue for the past three voyages?", "Show Dining spend on Aurora's last three voyages."), "category_last_n", "category_performance", "fact", fixed=(("ship", "Aurora"), ("category", "Dining"), ("n", 3))),
    _card("C23", "How much Beverage revenue did Horizon generate across its last three completed voyages?", ("What was Horizon Beverage revenue for the past three voyages?", "Show Beverage spend on Horizon's last three voyages."), "category_last_n", "category_performance", "fact", fixed=(("ship", "Horizon"), ("category", "Beverage"), ("n", 3))),
    _card("C24", "How much Spa revenue did Solstice generate across its last three completed voyages?", ("What was Solstice Spa revenue for the past three voyages?", "Show Spa spend on Solstice's last three voyages."), "category_last_n", "category_performance", "fact", fixed=(("ship", "Solstice"), ("category", "Spa"), ("n", 3))),
    _card("C25", "Rank onboard outlets by revenue on Aurora's last three completed voyages.", ("Rank Aurora outlets for the past three voyages.", "Show outlet revenue on Aurora's last three voyages."), "outlets_last_n", "outlet_performance", fixed=(("ship", "Aurora"), ("n", 3))),
    _card("C26", "Rank onboard outlets by revenue on Horizon voyage VY-20260420-2.", ("Show outlet revenue for Horizon voyage VY-20260420-2.", "Rank outlets on Horizon's VY-20260420-2 voyage."), "outlets_voyage", "outlet_performance", fixed=(("ship", "Horizon"), ("voyage", "VY-20260420-2"))),
    _card("C27", "What was Aurora's average onboard revenue per reservation across all completed voyages?", ("What was Aurora spend per booking?", "Give Aurora revenue per reservation."), "ship_average", "spend_per_reservation", "fact", fixed=(("ship", "Aurora"),)),
    _card("C28", "What was Horizon's average onboard revenue per reservation across all completed voyages?", ("What was Horizon spend per booking?", "Give Horizon revenue per reservation."), "ship_average", "spend_per_reservation", "fact", fixed=(("ship", "Horizon"),)),
    _card("T29", "How much revenue did a named product category generate for a ship across its last N completed voyages?", ("What was category revenue for this ship over its past N voyages?", "Show a category's spend on a ship's last N voyages.", "How much Activities revenue did Aurora generate across its last 3 completed voyages?"), "category_last_n", "category_performance", "fact", ("ship", "category", "n")),
    _card("T30", "Rank onboard outlets by revenue on a named ship's selected completed voyage.", ("Show outlet revenue for a chosen ship voyage.", "Rank outlets on a selected completed voyage.", "Rank onboard outlets by revenue on Aurora voyage VY-20260302-1."), "outlets_voyage", "outlet_performance", "table", ("ship", "voyage")),
)

CARDS_BY_ID = {card.card_id: card for card in CARDS}
