"""Approved Method 2 recipes for the current cruise dataset.

Each recipe is a small, named calculation.  It is deliberately separate from
the natural-language parser: the parser may select a recipe and fill its
allow-listed inputs, but it never writes SQL.
"""
from dataclasses import dataclass
from typing import Callable, Dict, List


@dataclass(frozen=True)
class Recipe:
    key: str
    family: str
    plain_english: str
    example_question: str
    sql: str
    reference_sql: str
    output_columns: List[str]
    format_result: Callable[[List[Dict[str, str]]], str]


def _fmt(rows: List[Dict[str, str]], max_rows: int = 4) -> str:
    if not rows:
        return "No rows"
    shown = rows[:max_rows]
    parts = []
    for row in shown:
        parts.append(" · ".join(f"{k}: {v}" for k, v in row.items()))
    if len(rows) > max_rows:
        parts.append(f"… +{len(rows) - max_rows} more rows")
    return "\n".join(parts)


def _recipe(key, family, plain, question, sql, ref, cols, limit=4):
    # The recipe text is authored as readable multi-line literals.  Strip the
    # visual continuation quotes before sending it to PostgreSQL; SQL in this
    # library does not use double-quoted identifiers.
    sql = sql.replace('"', '')
    ref = ref.replace('"', '')
    return Recipe(key, family, plain, question, sql, ref, cols,
                  lambda rows, n=limit: _fmt(rows, n))


RECIPES = [
    _recipe(
        "onboard_revenue", "Revenue", "Add all onboard charge revenue.",
        "How much onboard revenue did we make by category?",
        """SELECT p.category, ROUND(SUM(cl.line_amount), 2) AS revenue\n"
        "FROM charge_lines cl JOIN products p ON p.product_id = cl.product_id\n"
        "GROUP BY p.category ORDER BY revenue DESC, p.category""",
        """SELECT category, ROUND(SUM(line_amount), 2) AS revenue\n"
        "FROM (SELECT p.category, cl.line_amount FROM charge_lines cl\n"
        "JOIN products p ON p.product_id = cl.product_id) x\n"
        "GROUP BY category ORDER BY revenue DESC, category""",
        ["category", "revenue"]),
    _recipe(
        "outlet_revenue", "Revenue", "Rank onboard outlets by revenue.",
        "Which onboard outlet made the most revenue?",
        """SELECT o.outlet_name, ROUND(SUM(cl.line_amount), 2) AS revenue\n"
        "FROM charge_lines cl JOIN products p ON p.product_id = cl.product_id\n"
        "JOIN outlets o ON o.outlet_id = p.outlet_id\n"
        "GROUP BY o.outlet_name ORDER BY revenue DESC, o.outlet_name LIMIT 3""",
        """SELECT outlet_name, ROUND(SUM(line_amount), 2) AS revenue\n"
        "FROM (SELECT o.outlet_name, cl.line_amount FROM charge_lines cl\n"
        "JOIN products p ON p.product_id = cl.product_id\n"
        "JOIN outlets o ON o.outlet_id = p.outlet_id) x\n"
        "GROUP BY outlet_name ORDER BY revenue DESC, outlet_name LIMIT 3""",
        ["outlet_name", "revenue"], 3),
    _recipe(
        "repeat_guest_count", "Guests", "Count guests who completed more than one voyage.",
        "How many guests sailed more than once?",
        """SELECT COUNT(*) AS repeat_guests FROM (\n"
        "SELECT r.guest_id FROM reservations r\n"
        "GROUP BY r.guest_id HAVING COUNT(DISTINCT r.voyage_id) > 1) x""",
        """SELECT COUNT(*) AS repeat_guests FROM (\n"
        "SELECT guest_id, COUNT(*) AS voyages FROM reservations\n"
        "GROUP BY guest_id) x WHERE voyages > 1""",
        ["repeat_guests"]),
    _recipe(
        "returning_reservation_share", "Guests", "Calculate the reservation share from returning guests.",
        "What percentage of reservations came from returning guests?",
        """WITH guest_counts AS (SELECT guest_id, COUNT(*) AS voyage_count\n"
        "FROM reservations GROUP BY guest_id)\n"
        "SELECT ROUND(100.0 * SUM(CASE WHEN voyage_count > 1 THEN voyage_count ELSE 0 END)\n"
        "/ NULLIF(SUM(voyage_count), 0), 2) AS returning_reservation_pct\n"
        "FROM guest_counts""",
        """SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE guest_id IN (\n"
        "SELECT guest_id FROM reservations GROUP BY guest_id HAVING COUNT(*) > 1))\n"
        "/ COUNT(*), 2) AS returning_reservation_pct FROM reservations""",
        ["returning_reservation_pct"]),
    _recipe(
        "average_charge_amount", "Revenue", "Compare average charge-line amount by cabin class.",
        "Which cabin class has the highest average onboard charge?",
        """SELECT c.cabin_class, ROUND(AVG(cl.line_amount), 2) AS avg_charge\n"
        "FROM charge_lines cl JOIN reservations r ON r.reservation_id = cl.reservation_id\n"
        "JOIN cabins c ON c.cabin_id = r.cabin_id\n"
        "GROUP BY c.cabin_class ORDER BY avg_charge DESC, c.cabin_class""",
        """SELECT cabin_class, ROUND(avg(line_amount), 2) AS avg_charge\n"
        "FROM (SELECT c.cabin_class, cl.line_amount FROM charge_lines cl\n"
        "JOIN reservations r ON r.reservation_id = cl.reservation_id\n"
        "JOIN cabins c ON c.cabin_id = r.cabin_id) x\n"
        "GROUP BY cabin_class ORDER BY avg_charge DESC, cabin_class""",
        ["cabin_class", "avg_charge"]),
    _recipe(
        "completed_voyage_summary", "Voyages", "Count voyages and show their date range by ship.",
        "How many completed voyages did each ship run, and over what dates?",
        """SELECT s.ship_name, COUNT(v.voyage_id) AS voyage_count,\n"
        "MIN(v.start_date) AS first_start, MAX(v.start_date) AS last_start\n"
        "FROM voyages v JOIN ships s ON s.ship_id = v.ship_id\n"
        "WHERE v.status = 'completed' GROUP BY s.ship_name\n"
        "ORDER BY s.ship_name""",
        """SELECT ship_name, COUNT(*) AS voyage_count, MIN(start_date) AS first_start,\n"
        "MAX(start_date) AS last_start FROM (SELECT s.ship_name, v.start_date\n"
        "FROM voyages v JOIN ships s ON s.ship_id = v.ship_id\n"
        "WHERE status = 'completed') x GROUP BY ship_name ORDER BY ship_name""",
        ["ship_name", "voyage_count", "first_start", "last_start"]),
    _recipe(
        "ship_voyage_revenue_ranking", "Revenue", "Rank voyages by onboard revenue.",
        "What are the top three voyages by onboard revenue?",
        """SELECT v.voyage_code, s.ship_name, ROUND(SUM(cl.line_amount), 2) AS revenue\n"
        "FROM charge_lines cl JOIN reservations r ON r.reservation_id = cl.reservation_id\n"
        "JOIN voyages v ON v.voyage_id = r.voyage_id JOIN ships s ON s.ship_id = v.ship_id\n"
        "GROUP BY v.voyage_code, s.ship_name ORDER BY revenue DESC, v.voyage_code LIMIT 3""",
        """SELECT voyage_code, ship_name, ROUND(revenue, 2) AS revenue FROM (\n"
        "SELECT v.voyage_code, s.ship_name, SUM(cl.line_amount) AS revenue\n"
        "FROM charge_lines cl JOIN reservations r ON r.reservation_id = cl.reservation_id\n"
        "JOIN voyages v ON v.voyage_id = r.voyage_id JOIN ships s ON s.ship_id = v.ship_id\n"
        "GROUP BY v.voyage_code, s.ship_name) x ORDER BY revenue DESC, voyage_code LIMIT 3""",
        ["voyage_code", "ship_name", "revenue"], 3),
    _recipe(
        "ship_revenue_per_reservation", "Revenue", "Show average onboard revenue per reservation by ship.",
        "Which ship has the highest onboard revenue per reservation?",
        """WITH revenue AS (SELECT v.ship_id, SUM(cl.line_amount) AS revenue\n"
        "FROM charge_lines cl JOIN reservations r ON r.reservation_id = cl.reservation_id\n"
        "JOIN voyages v ON v.voyage_id = r.voyage_id GROUP BY v.ship_id),\n"
        "res AS (SELECT v.ship_id, COUNT(*) AS reservations FROM reservations r\n"
        "JOIN voyages v ON v.voyage_id = r.voyage_id GROUP BY v.ship_id)\n"
        "SELECT s.ship_name, res.reservations, ROUND(revenue / res.reservations, 2) AS avg_revenue\n"
        "FROM revenue JOIN res USING (ship_id) JOIN ships s USING (ship_id)\n"
        "ORDER BY avg_revenue DESC, s.ship_name""",
        """SELECT ship_name, reservations, ROUND(revenue / reservations, 2) AS avg_revenue\n"
        "FROM (SELECT s.ship_name, s.ship_id, SUM(cl.line_amount) AS revenue,\n"
        "COUNT(DISTINCT r.reservation_id) AS reservations\n"
        "FROM charge_lines cl JOIN reservations r ON r.reservation_id = cl.reservation_id\n"
        "JOIN voyages v ON v.voyage_id = r.voyage_id JOIN ships s ON s.ship_id = v.ship_id\n"
        "GROUP BY s.ship_name, s.ship_id) x ORDER BY avg_revenue DESC, ship_name""",
        ["ship_name", "reservations", "avg_revenue"]),
    _recipe(
        "ship_category_revenue_share", "Revenue", "Show category revenue and its share within each ship.",
        "What percentage of each ship's revenue comes from each category?",
        """WITH by_cat AS (SELECT s.ship_name, p.category, SUM(cl.line_amount) AS revenue\n"
        "FROM charge_lines cl JOIN products p ON p.product_id = cl.product_id\n"
        "JOIN outlets o ON o.outlet_id = p.outlet_id JOIN ships s ON s.ship_id = o.ship_id\n"
        "GROUP BY s.ship_name, p.category), totals AS (SELECT ship_name, SUM(revenue) total\n"
        "FROM by_cat GROUP BY ship_name) SELECT b.ship_name, b.category,\n"
        "ROUND(b.revenue, 2) AS revenue, ROUND(100*b.revenue/t.total, 2) AS share_pct\n"
        "FROM by_cat b JOIN totals t USING (ship_name) ORDER BY b.ship_name, revenue DESC""",
        """SELECT ship_name, category, ROUND(revenue, 2) AS revenue, ROUND(100*revenue/ship_total, 2) AS share_pct\n"
        "FROM (SELECT s.ship_name, p.category, SUM(cl.line_amount) revenue,\n"
        "SUM(SUM(cl.line_amount)) OVER (PARTITION BY s.ship_name) ship_total\n"
        "FROM charge_lines cl JOIN products p ON p.product_id = cl.product_id\n"
        "JOIN outlets o ON o.outlet_id = p.outlet_id JOIN ships s ON s.ship_id = o.ship_id\n"
        "GROUP BY s.ship_name, p.category) x ORDER BY ship_name, revenue DESC""",
        ["ship_name", "category", "revenue", "share_pct"], 6),
    _recipe(
        "guest_voyage_spend_summary", "Guests", "Rank guests by completed voyages and total onboard spend.",
        "Which guests sailed most often, and how much did they spend?",
        """SELECT g.guest_id, g.first_name || ' ' || g.last_name AS guest_name,\n"
        "COUNT(DISTINCT r.voyage_id) AS voyages, ROUND(SUM(cl.line_amount), 2) AS spend\n"
        "FROM guests g JOIN reservations r ON r.guest_id = g.guest_id\n"
        "JOIN charge_lines cl ON cl.reservation_id = r.reservation_id\n"
        "GROUP BY g.guest_id, guest_name ORDER BY voyages DESC, spend DESC, g.guest_id LIMIT 3""",
        """SELECT guest_id, guest_name, voyages, ROUND(spend, 2) AS spend FROM (\n"
        "SELECT g.guest_id, g.first_name || ' ' || g.last_name guest_name,\n"
        "COUNT(DISTINCT r.voyage_id) voyages, SUM(cl.line_amount) spend\n"
        "FROM guests g JOIN reservations r ON r.guest_id = g.guest_id\n"
        "JOIN charge_lines cl ON cl.reservation_id = r.reservation_id\n"
        "GROUP BY g.guest_id, guest_name) x ORDER BY voyages DESC, spend DESC, guest_id LIMIT 3""",
        ["guest_id", "guest_name", "voyages", "spend"], 3),
    _recipe(
        "loyalty_tier_summary", "Guests", "Compare spend and returning share by loyalty tier.",
        "How do spend and repeat behavior differ by loyalty tier?",
        """WITH guest_stats AS (SELECT g.guest_id, g.loyalty_tier, COUNT(DISTINCT r.voyage_id) voyages,\n"
        "SUM(cl.line_amount) spend FROM guests g JOIN reservations r ON r.guest_id = g.guest_id\n"
        "JOIN charge_lines cl ON cl.reservation_id = r.reservation_id GROUP BY g.guest_id, g.loyalty_tier),\n"
        "tier AS (SELECT loyalty_tier, AVG(spend) avg_spend,\n"
        "100.0*AVG(CASE WHEN voyages > 1 THEN 1 ELSE 0 END) repeat_pct FROM guest_stats GROUP BY loyalty_tier)\n"
        "SELECT loyalty_tier, ROUND(avg_spend, 2) avg_spend, ROUND(repeat_pct, 2) repeat_pct FROM tier\n"
        "ORDER BY avg_spend DESC, loyalty_tier""",
        """SELECT loyalty_tier, ROUND(AVG(spend), 2) avg_spend,\n"
        "ROUND(100.0*AVG(CASE WHEN voyages > 1 THEN 1 ELSE 0 END), 2) repeat_pct\n"
        "FROM (SELECT g.loyalty_tier, g.guest_id, COUNT(DISTINCT r.voyage_id) voyages,\n"
        "SUM(cl.line_amount) spend FROM guests g JOIN reservations r ON r.guest_id = g.guest_id\n"
        "JOIN charge_lines cl ON cl.reservation_id = r.reservation_id\n"
        "GROUP BY g.loyalty_tier, g.guest_id) x GROUP BY loyalty_tier\n"
        "ORDER BY avg_spend DESC, loyalty_tier""",
        ["loyalty_tier", "avg_spend", "repeat_pct"]),
    _recipe(
        "ship_category_extremes", "Revenue", "Find each ship's highest and lowest revenue categories and the gap.",
        "For each ship, which category is highest, which is lowest, and what is the gap?",
        """WITH cats AS (SELECT s.ship_name, p.category, SUM(cl.line_amount) revenue\n"
        "FROM charge_lines cl JOIN products p ON p.product_id = cl.product_id\n"
        "JOIN outlets o ON o.outlet_id = p.outlet_id JOIN ships s ON s.ship_id = o.ship_id\n"
        "GROUP BY s.ship_name, p.category), ranked AS (SELECT *,\n"
        "ROW_NUMBER() OVER (PARTITION BY ship_name ORDER BY revenue DESC, category) hi,\n"
        "ROW_NUMBER() OVER (PARTITION BY ship_name ORDER BY revenue, category) lo FROM cats)\n"
        "SELECT ship_name, MAX(category) FILTER (WHERE hi=1) highest_category,\n"
        "ROUND(MAX(revenue) FILTER (WHERE hi=1), 2) highest_revenue,\n"
        "MAX(category) FILTER (WHERE lo=1) lowest_category,\n"
        "ROUND(MAX(revenue) FILTER (WHERE lo=1), 2) lowest_revenue,\n"
        "ROUND(MAX(revenue) FILTER (WHERE hi=1)-MAX(revenue) FILTER (WHERE lo=1), 2) gap\n"
        "FROM ranked GROUP BY ship_name ORDER BY ship_name""",
        """SELECT ship_name, highest_category, ROUND(highest_revenue,2) highest_revenue,\n"
        "lowest_category, ROUND(lowest_revenue,2) lowest_revenue,\n"
        "ROUND(highest_revenue-lowest_revenue,2) gap FROM (SELECT ship_name,\n"
        "(ARRAY_AGG(category ORDER BY revenue DESC, category))[1] highest_category,\n"
        "MAX(revenue) highest_revenue, (ARRAY_AGG(category ORDER BY revenue, category))[1] lowest_category,\n"
        "MIN(revenue) lowest_revenue FROM (SELECT s.ship_name,p.category,SUM(cl.line_amount) revenue\n"
        "FROM charge_lines cl JOIN products p ON p.product_id=cl.product_id JOIN outlets o ON o.outlet_id=p.outlet_id\n"
        "JOIN ships s ON s.ship_id=o.ship_id GROUP BY s.ship_name,p.category) z GROUP BY ship_name) q\n"
        "ORDER BY ship_name""",
        ["ship_name", "highest_category", "highest_revenue", "lowest_category", "lowest_revenue", "gap"]),
    _recipe(
        "onboard_revenue_per_guest_day", "Leadership", "Compare onboard revenue per guest day by ship.",
        "Which ship earns the most onboard revenue per guest day?",
        """WITH revenue AS (SELECT v.ship_id, SUM(cl.line_amount) revenue\n"
        "FROM charge_lines cl JOIN reservations r ON r.reservation_id=cl.reservation_id\n"
        "JOIN voyages v ON v.voyage_id=r.voyage_id GROUP BY v.ship_id),\n"
        "days AS (SELECT ship_id, AVG(end_date-start_date) voyage_days FROM voyages GROUP BY ship_id),\n"
        "res AS (SELECT v.ship_id, COUNT(*) reservations FROM reservations r JOIN voyages v ON v.voyage_id=r.voyage_id GROUP BY v.ship_id)\n"
        "SELECT s.ship_name, ROUND(revenue/(reservations*voyage_days),2) revenue_per_guest_day\n"
        "FROM revenue JOIN days USING(ship_id) JOIN res USING(ship_id) JOIN ships s USING(ship_id)\n"
        "ORDER BY revenue_per_guest_day DESC, s.ship_name""",
        """SELECT ship_name, ROUND(revenue / NULLIF(reservations * voyage_days,0),2) revenue_per_guest_day\n"
        "FROM (SELECT s.ship_name, SUM(cl.line_amount) revenue, COUNT(DISTINCT r.reservation_id) reservations,\n"
        "AVG(DISTINCT v.end_date-v.start_date) voyage_days FROM charge_lines cl\n"
        "JOIN reservations r ON r.reservation_id=cl.reservation_id JOIN voyages v ON v.voyage_id=r.voyage_id\n"
        "JOIN ships s ON s.ship_id=v.ship_id GROUP BY s.ship_name) x\n"
        "ORDER BY revenue_per_guest_day DESC, ship_name""",
        ["ship_name", "revenue_per_guest_day"]),
    _recipe(
        "booking_lead_time", "Leadership", "Measure how many days before sailing guests book.",
        "How far in advance are guests booking on each ship?",
        """SELECT s.ship_name, ROUND(AVG(v.start_date-r.booked_on),1) avg_lead_days,\n"
        "MIN(v.start_date-r.booked_on) min_lead_days, MAX(v.start_date-r.booked_on) max_lead_days\n"
        "FROM reservations r JOIN voyages v ON v.voyage_id=r.voyage_id JOIN ships s ON s.ship_id=v.ship_id\n"
        "GROUP BY s.ship_name ORDER BY avg_lead_days DESC, s.ship_name""",
        """SELECT ship_name, ROUND(AVG(lead_days),1) avg_lead_days, MIN(lead_days) min_lead_days, MAX(lead_days) max_lead_days\n"
        "FROM (SELECT s.ship_name, v.start_date-r.booked_on lead_days FROM reservations r\n"
        "JOIN voyages v ON v.voyage_id=r.voyage_id JOIN ships s ON s.ship_id=v.ship_id) x\n"
        "GROUP BY ship_name ORDER BY avg_lead_days DESC, ship_name""",
        ["ship_name", "avg_lead_days", "min_lead_days", "max_lead_days"]),
    _recipe(
        "guest_segment_value", "Leadership", "Compare average spend by loyalty tier.",
        "Which loyalty tier spends the most per reservation?",
        """SELECT g.loyalty_tier, COUNT(DISTINCT r.reservation_id) reservations,\n"
        "ROUND(SUM(cl.line_amount)/COUNT(DISTINCT r.reservation_id),2) spend_per_reservation\n"
        "FROM guests g JOIN reservations r ON r.guest_id=g.guest_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id\n"
        "GROUP BY g.loyalty_tier ORDER BY spend_per_reservation DESC, g.loyalty_tier""",
        """SELECT loyalty_tier, reservations, ROUND(spend/reservations,2) spend_per_reservation\n"
        "FROM (SELECT g.loyalty_tier, COUNT(DISTINCT r.reservation_id) reservations, SUM(cl.line_amount) spend\n"
        "FROM guests g JOIN reservations r ON r.guest_id=g.guest_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id\n"
        "GROUP BY g.loyalty_tier) x ORDER BY spend_per_reservation DESC, loyalty_tier""",
        ["loyalty_tier", "reservations", "spend_per_reservation"]),
    _recipe(
        "port_call_spend_profile", "Leadership", "Compare spend during port-call windows with other voyage time.",
        "How much onboard spending happens during port calls versus other times?",
        """WITH tagged AS (SELECT CASE WHEN EXISTS (SELECT 1 FROM voyage_stops vs\n"
        "JOIN reservations r ON r.voyage_id=vs.voyage_id WHERE r.reservation_id=cl.reservation_id\n"
        "AND cl.charged_at BETWEEN vs.arrival_at AND vs.departure_at) THEN 'During port call' ELSE 'Other voyage time' END period,\n"
        "cl.line_amount FROM charge_lines cl) SELECT period, COUNT(*) charge_lines, ROUND(SUM(line_amount),2) revenue,\n"
        "ROUND(AVG(line_amount),2) avg_charge FROM tagged GROUP BY period ORDER BY period DESC""",
        """SELECT period, COUNT(*) charge_lines, ROUND(SUM(line_amount),2) revenue, ROUND(AVG(line_amount),2) avg_charge\n"
        "FROM (SELECT CASE WHEN EXISTS (SELECT 1 FROM voyage_stops vs WHERE vs.voyage_id=v.voyage_id\n"
        "AND cl.charged_at >= vs.arrival_at AND cl.charged_at <= vs.departure_at)\n"
        "THEN 'During port call' ELSE 'Other voyage time' END period, cl.line_amount FROM charge_lines cl\n"
        "JOIN reservations r ON r.reservation_id=cl.reservation_id JOIN voyages v ON v.voyage_id=r.voyage_id) x\n"
        "GROUP BY period ORDER BY period DESC""",
        ["period", "charge_lines", "revenue", "avg_charge"]),
    _recipe(
        "ship_age_performance", "Leadership", "Compare ship age with total onboard revenue.",
        "How does onboard revenue compare with ship age?",
        """SELECT s.ship_name, 2026-s.launched_year AS age_years, ROUND(SUM(cl.line_amount),2) revenue\n"
        "FROM ships s JOIN voyages v ON v.ship_id=s.ship_id JOIN reservations r ON r.voyage_id=v.voyage_id\n"
        "JOIN charge_lines cl ON cl.reservation_id=r.reservation_id GROUP BY s.ship_name,s.launched_year\n"
        "ORDER BY revenue DESC, s.ship_name""",
        """SELECT ship_name, age_years, ROUND(revenue,2) revenue FROM (SELECT s.ship_name,\n"
        "2026-s.launched_year age_years, SUM(cl.line_amount) revenue FROM charge_lines cl\n"
        "JOIN reservations r ON r.reservation_id=cl.reservation_id JOIN voyages v ON v.voyage_id=r.voyage_id\n"
        "JOIN ships s ON s.ship_id=v.ship_id GROUP BY s.ship_name,s.launched_year) x\n"
        "ORDER BY revenue DESC, ship_name""",
        ["ship_name", "age_years", "revenue"]),
    _recipe(
        "itinerary_port_performance", "Leadership", "Rank ports by the onboard revenue of their visited voyages.",
        "Which ports appear on the highest-revenue itineraries?",
        """SELECT p.port_name, p.region, COUNT(DISTINCT v.voyage_id) voyages,\n"
        "ROUND(AVG(voyage_revenue),2) avg_voyage_revenue FROM voyage_stops vs\n"
        "JOIN ports p ON p.port_id=vs.port_id JOIN voyages v ON v.voyage_id=vs.voyage_id\n"
        "JOIN (SELECT r.voyage_id, SUM(cl.line_amount) voyage_revenue FROM reservations r\n"
        "JOIN charge_lines cl ON cl.reservation_id=r.reservation_id GROUP BY r.voyage_id) rev\n"
        "ON rev.voyage_id=v.voyage_id GROUP BY p.port_name,p.region\n"
        "ORDER BY avg_voyage_revenue DESC,p.port_name LIMIT 5""",
        """SELECT port_name, region, COUNT(*) voyages, ROUND(AVG(voyage_revenue),2) avg_voyage_revenue\n"
        "FROM (SELECT p.port_name,p.region,v.voyage_id,SUM(cl.line_amount) voyage_revenue FROM voyage_stops vs\n"
        "JOIN ports p ON p.port_id=vs.port_id JOIN voyages v ON v.voyage_id=vs.voyage_id\n"
        "JOIN reservations r ON r.voyage_id=v.voyage_id JOIN charge_lines cl ON cl.reservation_id=r.reservation_id\n"
        "GROUP BY p.port_name,p.region,v.voyage_id) x GROUP BY port_name,region\n"
        "ORDER BY avg_voyage_revenue DESC,port_name LIMIT 5""",
        ["port_name", "region", "voyages", "avg_voyage_revenue"], 5),
]

RECIPE_MAP = {r.key: r for r in RECIPES}
