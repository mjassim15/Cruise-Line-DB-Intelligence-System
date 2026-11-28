"""Frozen ten-question Method 1 build benchmark.

These reference queries are authored independently of model-generated SQL and
were executed directly against the local PostgreSQL snapshot on 2026-08-17.
They are the answer keys for the Method 1 construction gate, not a limit on
what an interactive user may ask.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BenchmarkQuestion:
    question_id: str
    question_type: str
    question: str
    reference_sql: str
    expected_columns: tuple[str, ...]
    expected_rows: tuple[tuple[str, ...], ...]
    order_sensitive: bool = False


BENCHMARK_QUESTIONS: tuple[BenchmarkQuestion, ...] = (
    BenchmarkQuestion(
        "B01", "total_revenue",
        "What is total onboard revenue across all completed voyages?",
        "SELECT ROUND(SUM(line_amount), 2) AS total_onboard_revenue FROM charge_lines;",
        ("total_onboard_revenue",), (("882560.16",),),
    ),
    BenchmarkQuestion(
        "B02", "revenue_by_category",
        "What is onboard revenue by product category across all completed voyages?",
        """SELECT p.category, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue
FROM charge_lines cl
JOIN products p ON p.product_id = cl.product_id
GROUP BY p.category
ORDER BY p.category;""",
        ("category", "onboard_revenue"),
        (("Activities", "206827.64"), ("Beverage", "77428.65"),
         ("Dining", "321790.37"), ("Retail", "122001.25"),
         ("Spa", "154512.25")),
    ),
    BenchmarkQuestion(
        "B03", "ranked_ship",
        "Which ship generated the most onboard revenue, and how much?",
        """SELECT s.ship_name, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue
FROM charge_lines cl
JOIN reservations r ON r.reservation_id = cl.reservation_id
JOIN voyages v ON v.voyage_id = r.voyage_id
JOIN ships s ON s.ship_id = v.ship_id
GROUP BY s.ship_name
ORDER BY onboard_revenue DESC, s.ship_name ASC
LIMIT 1;""",
        ("ship_name", "onboard_revenue"), (("Horizon", "300156.37"),),
    ),
    BenchmarkQuestion(
        "B04", "ranked_outlet",
        "Which onboard outlet generated the most revenue, and how much?",
        """SELECT o.outlet_name, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue
FROM charge_lines cl
JOIN products p ON p.product_id = cl.product_id
JOIN outlets o ON o.outlet_id = p.outlet_id
GROUP BY o.outlet_name
ORDER BY onboard_revenue DESC, o.outlet_name ASC
LIMIT 1;""",
        ("outlet_name", "onboard_revenue"), (("Harbor Kitchen", "321790.37"),),
    ),
    BenchmarkQuestion(
        "B05", "latest_voyage_revenue",
        "How much onboard revenue did Aurora generate on its most recent completed voyage?",
        """WITH latest_aurora_voyage AS (
    SELECT v.voyage_id
    FROM voyages v
    JOIN ships s ON s.ship_id = v.ship_id
    WHERE s.ship_name = 'Aurora' AND v.status = 'completed'
    ORDER BY v.end_date DESC, v.voyage_id DESC
    LIMIT 1
)
SELECT ROUND(SUM(cl.line_amount), 2) AS onboard_revenue
FROM latest_aurora_voyage a
JOIN reservations r ON r.voyage_id = a.voyage_id
JOIN charge_lines cl ON cl.reservation_id = r.reservation_id
;""",
        ("onboard_revenue",), (("74687.30",),),
    ),
    BenchmarkQuestion(
        "B06", "last_three_voyages_revenue",
        "How much onboard revenue did Aurora generate across its most recent three completed voyages?",
        """WITH latest_three_aurora_voyages AS (
    SELECT v.voyage_id
    FROM voyages v
    JOIN ships s ON s.ship_id = v.ship_id
    WHERE s.ship_name = 'Aurora' AND v.status = 'completed'
    ORDER BY v.end_date DESC, v.voyage_id DESC
    LIMIT 3
)
SELECT ROUND(SUM(cl.line_amount), 2) AS onboard_revenue
FROM latest_three_aurora_voyages a
JOIN reservations r ON r.voyage_id = a.voyage_id
JOIN charge_lines cl ON cl.reservation_id = r.reservation_id;""",
        ("onboard_revenue",), (("215399.57",),),
    ),
    BenchmarkQuestion(
        "B07", "last_three_category_ranking",
        "For Aurora’s most recent three voyages, which product category generated the most revenue?",
        """WITH latest_three_aurora_voyages AS (
    SELECT v.voyage_id
    FROM voyages v
    JOIN ships s ON s.ship_id = v.ship_id
    WHERE s.ship_name = 'Aurora' AND v.status = 'completed'
    ORDER BY v.end_date DESC, v.voyage_id DESC
    LIMIT 3
)
SELECT p.category, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue
FROM latest_three_aurora_voyages a
JOIN reservations r ON r.voyage_id = a.voyage_id
JOIN charge_lines cl ON cl.reservation_id = r.reservation_id
JOIN products p ON p.product_id = cl.product_id
GROUP BY p.category
ORDER BY onboard_revenue DESC, p.category ASC
LIMIT 1;""",
        ("category", "onboard_revenue"), (("Dining", "77152.94"),),
    ),
    BenchmarkQuestion(
        "B08", "last_three_voyage_comparison",
        "Show onboard revenue by voyage for Aurora’s most recent three completed voyages, in chronological order.",
        """WITH latest_three_aurora_voyages AS (
    SELECT v.voyage_id, v.voyage_code, v.start_date
    FROM voyages v
    JOIN ships s ON s.ship_id = v.ship_id
    WHERE s.ship_name = 'Aurora' AND v.status = 'completed'
    ORDER BY v.end_date DESC, v.voyage_id DESC
    LIMIT 3
)
SELECT a.voyage_code, a.start_date, ROUND(SUM(cl.line_amount), 2) AS onboard_revenue
FROM latest_three_aurora_voyages a
JOIN reservations r ON r.voyage_id = a.voyage_id
JOIN charge_lines cl ON cl.reservation_id = r.reservation_id
GROUP BY a.voyage_code, a.start_date
ORDER BY a.start_date ASC, a.voyage_code ASC;""",
        ("voyage_code", "start_date", "onboard_revenue"),
        (("VY-20250519-1", "2025-05-19", "69985.52"),
         ("VY-20251006-1", "2025-10-06", "70726.75"),
         ("VY-20260302-1", "2026-03-02", "74687.30")),
        True,
    ),
    BenchmarkQuestion(
        "B09", "repeat_guest_count",
        "How many unique guests sailed on more than one completed voyage?",
        """SELECT COUNT(*) AS repeat_guest_count
FROM (
    SELECT r.guest_id
    FROM reservations r
    JOIN voyages v ON v.voyage_id = r.voyage_id
    WHERE v.status = 'completed'
    GROUP BY r.guest_id
    HAVING COUNT(DISTINCT r.voyage_id) > 1
) repeat_guests;""",
        ("repeat_guest_count",), (("530",),),
    ),
    BenchmarkQuestion(
        "B10", "revenue_per_reservation_by_ship",
        "What was average onboard revenue per reservation for each ship?",
        """SELECT s.ship_name,
       ROUND(SUM(cl.line_amount) / COUNT(DISTINCT r.reservation_id), 2)
           AS average_onboard_revenue_per_reservation
FROM ships s
JOIN voyages v ON v.ship_id = s.ship_id
JOIN reservations r ON r.voyage_id = v.voyage_id
JOIN charge_lines cl ON cl.reservation_id = r.reservation_id
WHERE v.status = 'completed'
GROUP BY s.ship_name
ORDER BY s.ship_name ASC;""",
        ("ship_name", "average_onboard_revenue_per_reservation"),
        (("Aurora", "359.97"), ("Horizon", "375.20"), ("Solstice", "368.04")),
        True,
    ),
)


BENCHMARK_BY_ID = {item.question_id: item for item in BENCHMARK_QUESTIONS}
