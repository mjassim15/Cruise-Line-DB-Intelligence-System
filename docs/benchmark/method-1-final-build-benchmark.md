# Method 1 final build benchmark

**Status:** frozen on 2026-08-17.  
**Purpose:** the ten-question construction gate for the Method 1 build.  
**Not this:** the later, separate 100-question three-method comparison.

## What this proves

This small set checks five useful kinds of business question without limiting
what a user may ask in the live Method 1 UI. Each answer key was written and
run directly in PostgreSQL before Method 1 is tested.

| Type | IDs | Questions |
|---|---|---|
| Total and grouped revenue | B01–B02 | Total revenue; revenue by product category |
| Ranking | B03–B04 | Highest-revenue ship; highest-revenue outlet |
| Ship and voyage time window | B05–B06 | Aurora's latest voyage; Aurora's latest three voyages |
| Comparison over a selected scope | B07–B08 | Highest category across Aurora's latest three voyages; revenue by each of those voyages in chronological order |
| Guest and reservation behavior | B09–B10 | Repeat guests; average revenue per reservation by ship |

## Frozen questions and answer-key results

| ID | Question | Direct PostgreSQL result |
|---|---|---|
| B01 | What is total onboard revenue across all completed voyages? | `882560.16` |
| B02 | What is onboard revenue by product category across all completed voyages? | Activities `206827.64`; Beverage `77428.65`; Dining `321790.37`; Retail `122001.25`; Spa `154512.25` |
| B03 | Which ship generated the most onboard revenue, and how much? | Horizon, `300156.37` |
| B04 | Which onboard outlet generated the most revenue, and how much? | Harbor Kitchen, `321790.37` |
| B05 | How much onboard revenue did Aurora generate on its most recent completed voyage? | `74687.30` |
| B06 | How much onboard revenue did Aurora generate across its most recent three completed voyages? | `215399.57` |
| B07 | For Aurora’s most recent three voyages, which product category generated the most revenue? | Dining, `77152.94` |
| B08 | Show onboard revenue by voyage for Aurora’s most recent three completed voyages, in chronological order. | VY-20250519-1 `69985.52`; VY-20251006-1 `70726.75`; VY-20260302-1 `74687.30` |
| B09 | How many unique guests sailed on more than one completed voyage? | `530` |
| B10 | What was average onboard revenue per reservation for each ship? | Aurora `359.97`; Horizon `375.20`; Solstice `368.04` |

## Comparison rules

- Currency values compare at two decimal places.
- Returned column names and requested dimensions must match the answer key.
- B08 and B10 have required ordering because their English wording requests a
  chronological or per-ship view. B02 may be ordered by category or revenue;
  the question asks for all category values, not a presentation order. B03,
  B04, and B07 use explicit tie-break ordering in their reference SQL.
- An answer key may require only facts the English question asks for. B05 asks
  for Aurora's revenue amount, so voyage code and dates are helpful optional
  context—not correctness requirements.
- A valid SQL query is not a correct benchmark answer unless its structured
  PostgreSQL result matches the frozen answer key.
- The natural-language answer is reviewed against the returned facts; it cannot
  rescue an incorrect database result.

## Authoritative artifacts

- `method1/final_benchmark.py` contains each exact question, independent
  reference SQL, expected columns, expected rows, and ordering rule.
- This document is the human-readable record.
- The local `cruise_intelligence` PostgreSQL snapshot is the underlying source
  of truth.
