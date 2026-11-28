"""Materialize independent PostgreSQL keys and route-label baselines for Q001–Q100.

The SQL here is a reference-only fact-table implementation. It does not call
Method 1, Method 2, Method 3, a router, retrieval, or an AI model.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from method1.config import load_settings
from method1.runner import execute_read_only


BANK = Path("docs/benchmark/100-question-evaluation-bank.md")
OUTPUT = Path("docs/benchmark/100-question-answer-keys.json")
SHIPS = ("Aurora", "Horizon", "Solstice")
CATEGORIES = ("Dining", "Beverage", "Retail", "Spa", "Activities")


def questions() -> dict[str, str]:
    text = BANK.read_text(encoding="utf-8")
    pairs = re.findall(r"\| (Q\d{3}) \| [123] \| (.*?) \|", text)
    result = dict(pairs)
    if list(result) != [f"Q{i:03d}" for i in range(1, 101)]:
        raise RuntimeError("question bank IDs are not exactly Q001–Q100")
    return result


def facts(*, ship: str | None = None, voyage: str | None = None, n: int | None = None) -> str:
    """Independent reporting fact table; its aggregation is separate from method SQL."""
    if n is not None:
        if ship not in SHIPS or n not in {1, 2, 3, 4}:
            raise ValueError("invalid last-N reference scope")
        selector = f"""selected_voyages AS (
    SELECT v.voyage_id
    FROM voyages v JOIN ships s ON s.ship_id=v.ship_id
    WHERE v.status='completed' AND s.ship_name='{ship}'
    ORDER BY v.end_date DESC, v.voyage_id DESC
    LIMIT {n}
), """
        where = "v.voyage_id IN (SELECT voyage_id FROM selected_voyages)"
    else:
        selector = ""
        where = "v.status='completed'"
        if ship:
            where += f" AND s.ship_name='{ship}'"
        if voyage:
            where += f" AND v.voyage_code='{voyage}'"
    return f"""WITH {selector}facts AS (
    SELECT s.ship_name, v.voyage_id, v.voyage_code, v.start_date, v.end_date,
           r.reservation_id, r.guest_id, cl.line_amount, p.category, o.outlet_name
    FROM charge_lines cl
    JOIN reservations r ON r.reservation_id=cl.reservation_id
    JOIN voyages v ON v.voyage_id=r.voyage_id
    JOIN ships s ON s.ship_id=v.ship_id
    JOIN products p ON p.product_id=cl.product_id
    JOIN outlets o ON o.outlet_id=p.outlet_id
    WHERE {where}
)"""


def total(*, ship=None, voyage=None, n=None, category=None, alias="onboard_revenue"):
    where = f" WHERE category='{category}'" if category else ""
    return facts(ship=ship, voyage=voyage, n=n) + f" SELECT ROUND(SUM(line_amount), 2) AS {alias} FROM facts{where}"


def category_table(*, ship=None, voyage=None, n=None):
    return facts(ship=ship, voyage=voyage, n=n) + " SELECT category, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM facts GROUP BY category ORDER BY category ASC"


def top_category(*, ship=None, voyage=None, n=None, reverse=False):
    direction = "ASC" if reverse else "DESC"
    return facts(ship=ship, voyage=voyage, n=n) + f" SELECT category, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM facts GROUP BY category ORDER BY onboard_revenue {direction}, category ASC LIMIT 1"


def voyage_table(*, ship: str, n: int):
    return facts(ship=ship, n=n) + " SELECT voyage_code, start_date, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM facts GROUP BY voyage_code, start_date ORDER BY start_date ASC, voyage_code ASC"


def category_by_voyage(*, ship: str, n: int, category: str | None = None):
    where = f" WHERE category='{category}'" if category else ""
    return facts(ship=ship, n=n) + f" SELECT voyage_code, start_date, category, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM facts{where} GROUP BY voyage_code, start_date, category ORDER BY start_date ASC, voyage_code ASC, category ASC"


def ship_revenue(*, limit: int | None = None, reverse=False, alphabetical=False):
    order = "ship_name ASC" if alphabetical else f"onboard_revenue {'ASC' if reverse else 'DESC'}, ship_name ASC"
    suffix = f" LIMIT {limit}" if limit else ""
    return facts() + f" SELECT ship_name, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM facts GROUP BY ship_name ORDER BY {order}{suffix}"


def ship_rank():
    return facts() + " SELECT ship_name, ROUND(SUM(line_amount), 2) AS onboard_revenue, RANK() OVER (ORDER BY SUM(line_amount) DESC) AS revenue_rank FROM facts GROUP BY ship_name ORDER BY revenue_rank ASC, ship_name ASC"


def top_voyage():
    return facts() + " SELECT voyage_code, ship_name, ROUND(SUM(line_amount), 2) AS total_revenue FROM facts GROUP BY voyage_code, ship_name, end_date, voyage_id ORDER BY total_revenue DESC, end_date DESC, voyage_id DESC LIMIT 1"


def top_voyage_for_ship(*, ship: str, n: int):
    return facts(ship=ship, n=n) + " SELECT voyage_code, start_date, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM facts GROUP BY voyage_code, start_date ORDER BY onboard_revenue DESC, start_date DESC, voyage_code DESC LIMIT 1"


def avg_per_reservation(*, ship=None, n=None, latest=False):
    if ship and (n or latest):
        scoped = facts(ship=ship, n=1 if latest else n)
        return scoped + " SELECT ROUND(SUM(line_amount)/COUNT(DISTINCT reservation_id), 2) AS average_onboard_revenue_per_reservation FROM facts"
    if ship:
        return facts(ship=ship) + " SELECT ROUND(SUM(line_amount)/COUNT(DISTINCT reservation_id), 2) AS average_onboard_revenue_per_reservation FROM facts"
    return facts() + " SELECT ship_name, ROUND(SUM(line_amount)/COUNT(DISTINCT reservation_id), 2) AS average_onboard_revenue_per_reservation FROM facts GROUP BY ship_name ORDER BY ship_name ASC"


def avg_ship_rank(reverse=False):
    return facts() + f" SELECT ship_name, ROUND(SUM(line_amount)/COUNT(DISTINCT reservation_id), 2) AS average_onboard_revenue_per_reservation FROM facts GROUP BY ship_name ORDER BY average_onboard_revenue_per_reservation {'ASC' if reverse else 'DESC'}, ship_name ASC LIMIT 1"


def avg_by_voyage(ship: str, n: int):
    return facts(ship=ship, n=n) + " SELECT voyage_code, start_date, ROUND(SUM(line_amount)/COUNT(DISTINCT reservation_id), 2) AS average_onboard_revenue_per_reservation FROM facts GROUP BY voyage_code, start_date ORDER BY start_date ASC, voyage_code ASC"


def repeat_guests():
    return """WITH completed_reservations AS (
    SELECT r.guest_id, r.voyage_id FROM reservations r JOIN voyages v ON v.voyage_id=r.voyage_id WHERE v.status='completed'
)
SELECT COUNT(*) AS repeat_guest_count FROM (
    SELECT guest_id FROM completed_reservations GROUP BY guest_id HAVING COUNT(DISTINCT voyage_id)>1
) repeated"""


def outlet_table(*, ship=None, voyage=None, n=None, limit=None, reverse=False):
    direction = "ASC" if reverse else "DESC"
    suffix = f" LIMIT {limit}" if limit else ""
    return facts(ship=ship, voyage=voyage, n=n) + f" SELECT outlet_name, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM facts GROUP BY outlet_name ORDER BY onboard_revenue {direction}, outlet_name ASC{suffix}"


def queries() -> dict[str, str]:
    q: dict[str, str] = {}
    q["Q001"] = total(alias="total_onboard_revenue")
    q["Q002"] = ship_revenue()
    q["Q003"] = ship_revenue(limit=1)
    q["Q004"] = ship_revenue(limit=1, reverse=True)
    for key, ship in zip(("Q005", "Q006", "Q007"), SHIPS): q[key] = total(ship=ship)
    q["Q008"] = ship_revenue(); q["Q009"] = ship_revenue(alphabetical=True); q["Q010"] = ship_revenue(limit=2)
    q["Q011"] = facts() + " SELECT ship_name, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM facts GROUP BY ship_name ORDER BY onboard_revenue DESC, ship_name ASC OFFSET 1 LIMIT 1"
    q["Q012"] = ship_revenue(limit=2); q["Q013"] = ship_revenue(); q["Q014"] = ship_rank()
    q["Q015"] = facts() + " SELECT ship_name, ROUND(SUM(line_amount), 2) AS onboard_revenue FROM facts WHERE ship_name IN ('Aurora','Horizon') GROUP BY ship_name ORDER BY onboard_revenue DESC, ship_name ASC"
    q["Q016"] = top_voyage()
    for key, ship in zip(("Q017", "Q018", "Q019"), SHIPS): q[key] = total(ship=ship, n=1)
    for keys, n in ((("Q020","Q021","Q022"),2), (("Q023","Q024","Q025"),3)):
        for key, ship in zip(keys, SHIPS): q[key] = total(ship=ship, n=n)
    for keys, n in ((("Q026","Q027","Q028"),3), (("Q032","Q033","Q034"),4)):
        for key, ship in zip(keys, SHIPS): q[key] = voyage_table(ship=ship, n=n)
    for key, ship in zip(("Q029","Q030","Q031"), SHIPS): q[key] = top_voyage_for_ship(ship=ship, n=3)
    q["Q035"] = total(ship="Aurora", voyage="VY-20260302-1"); q["Q036"] = total(ship="Horizon", voyage="VY-20260420-2")
    q["Q037"] = category_table(); q["Q038"] = top_category(); q["Q039"] = top_category(reverse=True)
    for key, category in zip(("Q040","Q041","Q042","Q043","Q044"), CATEGORIES): q[key] = total(category=category)
    for key, ship in zip(("Q045","Q046","Q047"), SHIPS): q[key] = category_table(ship=ship)
    for key, ship in zip(("Q048","Q049","Q050"), SHIPS): q[key] = top_category(ship=ship, n=3)
    for key, ship, category, n in (("Q051","Aurora","Dining",3),("Q052","Horizon","Beverage",3),("Q053","Solstice","Spa",3),("Q054","Aurora","Activities",1),("Q055","Horizon","Retail",1),("Q056","Solstice","Dining",2)):
        q[key] = total(ship=ship, n=n, category=category)
    q["Q057"] = category_table(ship="Aurora", n=4); q["Q058"] = category_table(ship="Horizon", n=4)
    for key, ship in zip(("Q059","Q060","Q061"), SHIPS): q[key] = category_by_voyage(ship=ship, n=3)
    for key, ship, category in (("Q062","Aurora","Dining"),("Q063","Horizon","Beverage"),("Q064","Solstice","Spa")):
        q[key] = category_by_voyage(ship=ship, n=2, category=category)
    for key, ship in zip(("Q065","Q066","Q067"), SHIPS): q[key] = category_table(ship=ship, n=1)
    for key, ship, voyage in (("Q068","Aurora","VY-20260302-1"),("Q069","Horizon","VY-20260420-2"),("Q070","Solstice","VY-20260601-3")):
        q[key] = top_category(ship=ship, voyage=voyage)
    for key, ship, voyage, category in (("Q071","Aurora","VY-20260302-1","Dining"),("Q072","Horizon","VY-20260420-2","Beverage"),("Q073","Solstice","VY-20260601-3","Spa")):
        q[key] = total(ship=ship, voyage=voyage, category=category)
    q["Q074"] = category_by_voyage(ship="Aurora", n=4)
    q["Q075"] = avg_per_reservation(); q["Q076"] = avg_ship_rank(); q["Q077"] = avg_ship_rank(reverse=True)
    for key, ship in zip(("Q078","Q079","Q080"), SHIPS): q[key] = avg_per_reservation(ship=ship)
    for key, ship in zip(("Q081","Q082","Q083"), SHIPS): q[key] = avg_per_reservation(ship=ship, n=3)
    q["Q084"] = avg_per_reservation(ship="Aurora", latest=True); q["Q085"] = avg_by_voyage("Aurora",3); q["Q086"] = repeat_guests()
    q["Q087"] = outlet_table(limit=1); q["Q088"] = outlet_table(limit=1, reverse=True); q["Q089"] = outlet_table()
    for key, ship in zip(("Q090","Q091","Q092"), SHIPS): q[key] = outlet_table(ship=ship)
    for key, ship in zip(("Q093","Q094","Q095"), SHIPS): q[key] = outlet_table(ship=ship, n=3)
    for key, ship, voyage in (("Q096","Aurora","VY-20260302-1"),("Q097","Horizon","VY-20260420-2"),("Q098","Solstice","VY-20260601-3")):
        q[key] = outlet_table(ship=ship, voyage=voyage, limit=1)
    q["Q099"] = facts() + " SELECT ROUND(SUM(line_amount), 2) AS onboard_revenue FROM facts WHERE outlet_name='Harbor Kitchen'"
    q["Q100"] = outlet_table(limit=3)
    expected = [f"Q{i:03d}" for i in range(1,101)]
    if set(q) != set(expected):
        raise RuntimeError(f"missing reference SQL: {sorted(set(expected) - set(q))}; unexpected: {sorted(set(q) - set(expected))}")
    return q


M2_HITS = {
    "Q001","Q003","Q005","Q006","Q007","Q017","Q018","Q019","Q020","Q021","Q022","Q023","Q024","Q025","Q026","Q027","Q028","Q032","Q033","Q034","Q037","Q040","Q041","Q042","Q043","Q044","Q045","Q046","Q047","Q048","Q049","Q050","Q051","Q052","Q053","Q054","Q055","Q056","Q057","Q058","Q065","Q066","Q067","Q075","Q086","Q087"
}
# Frozen from the deterministic local-retrieval audit on the exact final wording.
# This is an observed coverage baseline, not a balancing target or score adjustment.
M3_HITS = {
    "Q001","Q002","Q003","Q004","Q005","Q006","Q007","Q010","Q011","Q016","Q017","Q018","Q019","Q020","Q021","Q022","Q023","Q024","Q025","Q026","Q027","Q028","Q032","Q033","Q034","Q037","Q038","Q039","Q045","Q046","Q047","Q048","Q049","Q050","Q051","Q052","Q053","Q056","Q059","Q060","Q065","Q066","Q067","Q075","Q076","Q077","Q078","Q079","Q081","Q082","Q083","Q084","Q085","Q086","Q090","Q091","Q092","Q093","Q096","Q098","Q100"
}


def build() -> dict[str, object]:
    prompt_questions, sql_by_id, settings = questions(), queries(), load_settings()
    keys = []
    for question_id, question in prompt_questions.items():
        result = execute_read_only(settings, sql_by_id[question_id])
        keys.append({
            "id": question_id, "question": question, "reference_sql": sql_by_id[question_id],
            "expected_columns": list(result.columns), "expected_rows": [list(row) for row in result.rows],
            "method2_expected_route": "semantic_hit" if question_id in M2_HITS else "method1_fallback",
            "method3_expected_route": "card_hit" if question_id in M3_HITS else "method1_fallback",
        })
    payload = {"status":"frozen", "database":"synthetic cruise_intelligence snapshot", "question_count":len(keys), "keys":keys}
    OUTPUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    payload = build()
    print(f"Built {payload['question_count']} independent answer keys; expected routes: Method 2 {len(M2_HITS)} hits, Method 3 {len(M3_HITS)} hits.")
