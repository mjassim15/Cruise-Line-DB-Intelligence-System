"""Canonical Method 1 prompt boundary.

This module deliberately contains schema knowledge only. It must not grow a
catalogue of answers, SQL examples, raw rows, or semantic/retrieval context.
"""

from __future__ import annotations

from dataclasses import dataclass


SCHEMA_MAP = """Database: PostgreSQL. The database is a fixed historical snapshot of completed fictional voyages.

Tables and grain:
- ships: one ship (ship_id PK; ship_code, ship_name, guest_capacity, launched_year)
- ports: one destination port (port_id PK; port_code, port_name, country, region)
- voyages: one completed sailing (voyage_id PK; voyage_code, ship_id FK, start_date, end_date, status)
- voyage_stops: one port stop on a voyage (voyage_stop_id PK; voyage_id FK, port_id FK, stop_order, arrival_at, departure_at)
- cabins: one cabin on one ship (cabin_id PK; ship_id FK, cabin_number, cabin_class, capacity)
- guests: one fictional guest (guest_id PK; first_name, last_name, loyalty_tier, home_region)
- reservations: one guest's completed reservation on one voyage (reservation_id PK; reservation_code, guest_id FK, voyage_id FK, cabin_id FK, booked_on, reservation_status)
- outlets: one onboard outlet on one ship (outlet_id PK; ship_id FK, outlet_code, outlet_name, outlet_type)
- products: one product offered by an outlet (product_id PK; outlet_id FK, product_code, product_name, category, list_price)
- charge_lines: one onboard purchase line (charge_line_id PK; charge_code, reservation_id FK, product_id FK, charged_at, quantity, unit_amount, line_amount)

Relationships:
- voyages.ship_id -> ships.ship_id
- voyage_stops.voyage_id -> voyages.voyage_id
- voyage_stops.port_id -> ports.port_id
- cabins.ship_id -> ships.ship_id
- reservations.guest_id -> guests.guest_id
- reservations.voyage_id -> voyages.voyage_id
- reservations.cabin_id -> cabins.cabin_id
- outlets.ship_id -> ships.ship_id
- products.outlet_id -> outlets.outlet_id
- charge_lines.reservation_id -> reservations.reservation_id
- charge_lines.product_id -> products.product_id

Business constraints:
- voyages.status is always 'completed' in this snapshot.
- reservations.reservation_status is always 'completed' in this snapshot.
- charge_lines.line_amount is the stored generated value quantity * unit_amount.
- A guest may have multiple reservations on different voyages.
- A reservation belongs to one voyage and one guest.
- Exact categorical values in this snapshot are case-sensitive: products.category
  is one of Dining, Beverage, Retail, Spa, Activities; outlets.outlet_type uses
  those same values; guests.loyalty_tier is one of Blue, Silver, Gold, Platinum;
  ships.ship_code is one of AUR, HOR, SOL and ship names are Aurora, Horizon,
  Solstice; cabins.cabin_class values must be read from the database rather than
  guessed.
- To connect a purchase to ship, voyage, guest, cabin, product, or outlet, follow the relationships above.
- Onboard revenue means SUM(charge_lines.line_amount).
- For "last N completed voyages" of one ship, first select that ship's voyages
  ordered by end_date DESC, voyage_id DESC, then keep N. Use a CTE for that
  selection before aggregating revenue. The snapshot has exactly four completed
  voyages per ship; requests for more than four require clarification.
- For revenue per reservation, calculate SUM(charge_lines.line_amount) divided
  by COUNT(DISTINCT reservations.reservation_id) over the requested scope. Do
  not return one row per reservation unless the user explicitly asks for a list
  of reservations.
- "Revenue by product category" aggregates the selected voyage scope by category.
  Only group by both voyage and category when the user explicitly says "for each
  voyage", "voyage by voyage", or equivalent.
- Answers about a ship must return ship_name, not only ship_code, unless the user
  explicitly requests a code. To connect reservations to a ship, use
  reservations.voyage_id -> voyages.ship_id -> ships.ship_id; reservations has
  no ship_id column.
- Include every dimension the user explicitly requests. For a voyage result this
  includes voyage_code and any requested dates; for outlet results use
  outlet_name and outlet_type unless the user asks for another identifier.
- When combining voyage stops/routes with charge-line revenue, aggregate revenue
  by voyage in a separate subquery or CTE before joining to voyage stops. Do not
  sum charge lines after joining to multiple stop rows, or revenue and route
  labels will be duplicated.
- A successful SQL execution is not automatically a verified answer for an
  ad-hoc question; only fixed benchmark questions have independent reference
  verification.
"""


SYSTEM_INSTRUCTIONS = """You write one PostgreSQL query for a fixed synthetic cruise analytics database.

Return only one read-only SQL statement, with no Markdown fences and no explanation.
The statement must be a SELECT or a WITH query whose final statement is SELECT.
Never write or suggest INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, TRUNCATE,
GRANT, REVOKE, transaction control, or multiple statements.
Use only tables and columns in the schema map. Answer the user's question at the
requested level of detail and include the requested dimensions and ordering.
Use exact categorical values from the schema map. Do not change their
capitalization or invent a value; if a requested value is not listed, say that
the question needs clarification rather than returning an empty result.
For ordered voyage views, show the final result chronologically by start_date
unless the user explicitly asks for a ranking. Do not silently substitute a
different ship, category, voyage count, or definition of revenue.
"""


@dataclass(frozen=True)
class SqlPrompt:
    messages: tuple[dict[str, str], ...]
    temperature: int = 0
    # A generous provisional ceiling; the pilot can tune this after observing
    # real SQL lengths. It is deliberately not a benchmark conclusion.
    max_output_tokens: int = 2000


def build_sql_prompt(question: str, max_output_tokens: int = 2000) -> SqlPrompt:
    cleaned = question.strip()
    if not cleaned:
        raise ValueError("question must not be empty")
    if max_output_tokens < 1:
        raise ValueError("max_output_tokens must be positive")
    user_content = f"Schema and relationship map:\n\n{SCHEMA_MAP}\n\nUser question:\n{cleaned}"
    return SqlPrompt(
        messages=(
            {"role": "system", "content": SYSTEM_INSTRUCTIONS},
            {"role": "user", "content": user_content},
        ),
        max_output_tokens=max_output_tokens,
    )
