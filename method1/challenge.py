"""Reference verification and pilot execution for the Method 1 MVP challenge set."""

from __future__ import annotations

import json
import subprocess
from dataclasses import replace
from pathlib import Path

from .audit import AuditStore
from .config import Settings, load_settings
from .conversational import VerifiedContext, compose_answer
from .model_client import OpenRouterClient
from .pilot import MODELS
from .runner import run_once


CHALLENGE_QUESTIONS = (
    ("C01", "Which ship had the highest average onboard revenue per reservation, and what were its average revenue and reservation count?"),
    ("C02", "For each ship, what percentage of that ship's onboard revenue came from each product category?"),
    ("C03", "Which three guests sailed on the most completed voyages, and how much did each spend across all of those voyages?"),
    ("C04", "For each loyalty tier, what was the average spend per reservation and what percentage of guests in that tier sailed on more than one completed voyage?"),
    ("C05", "For each ship, which product category generated the most revenue, which generated the least, and what was the revenue gap?"),
)

REFERENCE_SQL = {
    "C01": """WITH per_reservation AS (
  SELECT r.reservation_id, v.ship_id, SUM(cl.line_amount) AS revenue
  FROM reservations r JOIN voyages v ON v.voyage_id = r.voyage_id
  JOIN charge_lines cl ON cl.reservation_id = r.reservation_id
  GROUP BY r.reservation_id, v.ship_id
), ship_stats AS (
  SELECT s.ship_name, AVG(p.revenue) AS average_revenue, COUNT(*) AS reservation_count
  FROM per_reservation p JOIN ships s ON s.ship_id = p.ship_id
  GROUP BY s.ship_name
)
SELECT ship_name, ROUND(average_revenue::numeric, 2), reservation_count
FROM ship_stats ORDER BY average_revenue DESC LIMIT 1;""",
    "C02": """WITH category_revenue AS (
  SELECT s.ship_name, p.category, SUM(cl.line_amount) AS category_revenue
  FROM charge_lines cl JOIN products p ON p.product_id = cl.product_id
  JOIN outlets o ON o.outlet_id = p.outlet_id JOIN ships s ON s.ship_id = o.ship_id
  GROUP BY s.ship_name, p.category
), totals AS (
  SELECT ship_name, SUM(category_revenue) AS ship_revenue
  FROM category_revenue GROUP BY ship_name
)
SELECT c.ship_name, c.category, ROUND(c.category_revenue::numeric, 2),
       ROUND((100 * c.category_revenue / t.ship_revenue)::numeric, 2)
FROM category_revenue c JOIN totals t USING (ship_name)
ORDER BY c.ship_name, c.category;""",
    "C03": """SELECT g.first_name || ' ' || g.last_name AS guest_name,
       COUNT(DISTINCT r.voyage_id) AS completed_voyages,
       ROUND(SUM(cl.line_amount)::numeric, 2) AS total_spend
FROM guests g JOIN reservations r ON r.guest_id = g.guest_id
JOIN charge_lines cl ON cl.reservation_id = r.reservation_id
GROUP BY g.guest_id, g.first_name, g.last_name
ORDER BY completed_voyages DESC, total_spend DESC, guest_name
LIMIT 3;""",
    "C04": """WITH guest_voyages AS (
  SELECT g.guest_id, g.loyalty_tier, COUNT(DISTINCT r.voyage_id) AS voyage_count
  FROM guests g JOIN reservations r ON r.guest_id = g.guest_id
  GROUP BY g.guest_id, g.loyalty_tier
), reservation_spend AS (
  SELECT g.loyalty_tier, r.reservation_id, SUM(cl.line_amount) AS spend
  FROM guests g JOIN reservations r ON r.guest_id = g.guest_id
  JOIN charge_lines cl ON cl.reservation_id = r.reservation_id
  GROUP BY g.loyalty_tier, r.reservation_id
)
SELECT g.loyalty_tier,
       ROUND(AVG(rs.spend)::numeric, 2),
       ROUND((100.0 * COUNT(*) FILTER (WHERE g.voyage_count > 1) / COUNT(*))::numeric, 2)
FROM guest_voyages g JOIN reservation_spend rs ON rs.loyalty_tier = g.loyalty_tier
GROUP BY g.loyalty_tier ORDER BY g.loyalty_tier;""",
    "C05": """WITH category_revenue AS (
  SELECT s.ship_name, p.category, SUM(cl.line_amount) AS revenue
  FROM charge_lines cl JOIN products p ON p.product_id = cl.product_id
  JOIN outlets o ON o.outlet_id = p.outlet_id JOIN ships s ON s.ship_id = o.ship_id
  GROUP BY s.ship_name, p.category
), ranked AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY ship_name ORDER BY revenue DESC, category) AS high_rank,
            ROW_NUMBER() OVER (PARTITION BY ship_name ORDER BY revenue ASC, category) AS low_rank
  FROM category_revenue
)
SELECT ship_name,
       MAX(category) FILTER (WHERE high_rank = 1),
       ROUND(MAX(revenue) FILTER (WHERE high_rank = 1)::numeric, 2),
       MAX(category) FILTER (WHERE low_rank = 1),
       ROUND(MAX(revenue) FILTER (WHERE low_rank = 1)::numeric, 2),
       ROUND((MAX(revenue) FILTER (WHERE high_rank = 1) - MAX(revenue) FILTER (WHERE low_rank = 1))::numeric, 2)
FROM ranked GROUP BY ship_name ORDER BY ship_name;""",
}


def execute_reference(settings: Settings, sql: str) -> str:
    command = [settings.psql_bin, "-d", settings.database, "-Atq", "-P", "pager=off", "-c", sql]
    if settings.database_user:
        command[1:1] = ["-U", settings.database_user]
    if settings.database_host:
        command[1:1] = ["-h", settings.database_host]
    if settings.database_port:
        command[1:1] = ["-p", settings.database_port]
    result = subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip()[-240:])
    return result.stdout.strip()


def verify_answer_key(settings: Settings) -> dict[str, dict[str, str]]:
    return {qid: {"question": question, "sql": REFERENCE_SQL[qid], "result": execute_reference(settings, REFERENCE_SQL[qid])}
            for qid, question in CHALLENGE_QUESTIONS}


def run_challenge(settings: Settings, model: str = "openai/gpt-oss-20b") -> str:
    audit = AuditStore(Path(settings.audit_path))
    session = "challenge-mvp-20260816"
    client = OpenRouterClient(replace(settings, openrouter_model=model))
    records = verify_answer_key(settings)
    output = []
    for qid, question in CHALLENGE_QUESTIONS:
        outcome = run_once(replace(settings, openrouter_model=model), audit, qid, question, session, client)
        row = next(r for r in audit.all_records() if r["run_id"] == outcome.audit_run_id)
        if outcome.status == "success":
            raw = row.get("result") or ""
            context = VerifiedContext(question, "comparison", [], [line.split("|") for line in raw.splitlines() if line], raw)
            composed = compose_answer(context, client)
            audit.update_answer(outcome.audit_run_id, text=composed.text, source=composed.source, valid=composed.valid,
                                model=composed.model, input_tokens=composed.input_tokens, output_tokens=composed.output_tokens,
                                estimated_cost=composed.estimated_cost, error=composed.error)
        output.append({"id": qid, "status": outcome.status, "run_id": outcome.audit_run_id,
                       "expected": records[qid]["result"], "actual": row.get("result"),
                       "answer": composed.text if outcome.status == "success" else None})
    return json.dumps(output, indent=2)


if __name__ == "__main__":
    settings = load_settings()
    print(json.dumps(verify_answer_key(settings), indent=2))
