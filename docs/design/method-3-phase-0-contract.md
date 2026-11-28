# Method 3 Phase 0 — locked construction contract

**Status:** complete on 2026-08-17.  
**Purpose:** define exactly what will be built before SQL cards, retrieval, or
the Method 3 UI are changed.

## The method, in one sentence

Method 3 first tries to match a question to a reviewed SQL card; if it cannot
do so safely, it gives the original question to Method 1.

```text
question
  -> local variable validation + local embedding retrieval
  -> approved card/template SQL OR Method 1 fallback
  -> read-only PostgreSQL
  -> answer-writing AI
  -> local Method 3 chat
```

A card hit never calls the SQL-writing AI.  It may call the answer-writing AI
after PostgreSQL returns the facts.  A fallback uses the existing full Method 1
pipeline unchanged.

## Shared rules

- Database: the existing local `cruise_intelligence` PostgreSQL snapshot.
- Revenue: `SUM(charge_lines.line_amount)`.
- Voyage history: completed voyages ordered by `end_date DESC, voyage_id DESC`.
- `last N`: N is 1, 2, 3, or 4.  Each ship has four completed voyages.
- The only accepted ships are Aurora, Horizon, and Solstice.  The only accepted
  categories are Dining, Beverage, Retail, Spa, and Activities.
- A selected voyage code must exist and must belong to the stated ship when a
  ship is also named.
- Unsupported, ambiguous, weak, or invalid requests go to Method 1.  Method 3
  never changes a ship, category, voyage, N, measure, or answer shape to force
  a card hit.

## The 30 approved library items

Every item will have a canonical wording, at least two approved rewordings,
approved SQL or a trusted template, expected columns/order, and an independent
PostgreSQL reference query.

### Ten benchmark-aligned card families

| ID | Question family | Variables | Output |
| --- | --- | --- | --- |
| T01 | Total onboard revenue across all completed voyages | none | one revenue value |
| T02 | Onboard revenue by product category across all completed voyages | none | category/revenue table |
| T03 | Highest-revenue ship across all completed voyages | none | ship/revenue row |
| T04 | Highest-revenue outlet across all completed voyages | none | outlet/revenue row |
| T05 | A ship's most recent completed-voyage revenue | ship | one revenue value |
| T06 | A ship's combined onboard revenue over its last N completed voyages | ship, N | one revenue value |
| T07 | Highest-revenue product category over a ship's last N completed voyages | ship, N | category/revenue row |
| T08 | Onboard revenue for each of a ship's last N completed voyages, chronological | ship, N | voyage/date/revenue table |
| T09 | Unique guests who sailed more than one completed voyage | none | one count |
| T10 | Average onboard revenue per reservation for each ship | none | ship/average table |

T05–T08 are parameterized templates.  They accept only typed, validated
values from the allow-lists above.  The SQL renderer receives normalized values
only; it never interpolates raw question text.

### Eighteen additional fixed cards and two additional templates

| ID | Exact approved question | Output |
| --- | --- | --- |
| C11 | Show onboard revenue by ship across all completed voyages. | ship/revenue table |
| C12 | Give the voyage code, ship name, and total revenue for the highest-revenue voyage. | voyage/ship/revenue row |
| C13 | How much onboard revenue did Aurora generate across all completed voyages? | one revenue value |
| C14 | How much onboard revenue did Horizon generate across all completed voyages? | one revenue value |
| C15 | How much onboard revenue did Solstice generate across all completed voyages? | one revenue value |
| C16 | Show Aurora's onboard revenue by product category across all completed voyages. | category/revenue table |
| C17 | Show Horizon's onboard revenue by product category across all completed voyages. | category/revenue table |
| C18 | Show Solstice's onboard revenue by product category across all completed voyages. | category/revenue table |
| C19 | For each of Aurora's last three completed voyages, show onboard revenue by product category. | voyage/category/revenue table |
| C20 | For each of Horizon's last three completed voyages, show onboard revenue by product category. | voyage/category/revenue table |
| C21 | For each of Solstice's last four completed voyages, show onboard revenue by product category. | voyage/category/revenue table |
| C22 | How much Dining revenue did Aurora generate across its last three completed voyages? | one revenue value |
| C23 | How much Beverage revenue did Horizon generate across its last three completed voyages? | one revenue value |
| C24 | How much Spa revenue did Solstice generate across its last three completed voyages? | one revenue value |
| C25 | Rank onboard outlets by revenue on Aurora's last three completed voyages. | outlet/revenue table |
| C26 | Rank onboard outlets by revenue on Horizon voyage VY-20260420-2. | outlet/revenue table |
| C27 | What was Aurora's average onboard revenue per reservation across all completed voyages? | one average value |
| C28 | What was Horizon's average onboard revenue per reservation across all completed voyages? | one average value |
| T29 | How much revenue did a named product category generate for a ship across its last N completed voyages? | ship, category, N → one revenue value |
| T30 | Rank onboard outlets by revenue on a named ship's selected completed voyage. | ship, voyage → outlet/revenue table |

T05–T08, T29, and T30 are parameterized templates.  The eighteen fixed cards
do not become templates in this build.  A changed detail in a fixed-card
question falls back to Method 1 unless it is covered by one of those six
templates.
That is intentional: a card library grows through separately reviewed additions,
not silent generalization.

## Retrieval and fallback decision

1. Extract explicit allowed values from the question and validate them.
2. Normalize valid variable values to slots before embedding comparison.
3. Retrieve against card wordings and approved rewordings with local
   `all-MiniLM-L6-v2` embeddings.
4. Use a card only when similarity is at least `0.80`, its lead over the next
   eligible card is at least `0.04`, and all explicit facts agree.
5. Otherwise record the reason and run the original question through Method 1.

## Phase 0 success criteria

Phase 0 is successful only if all of these are true:

1. The Method 1 frozen ten-question benchmark is named as the shared Method 3
   construction benchmark and its answer keys are unchanged.
2. The full 30-item library is named, including the six template families and
   their allowed variables.
3. Variable validation, retrieval gates, and fallback behavior are explicit.
4. The user-facing Method 3 deliverable is a separate local chat app with
   natural-language answers, route evidence, token/cost counters, and session
   reset; it is not a change to the Method 1 app.
5. The later 100-question three-method evaluation remains unfrozen and is not
   used to tune this construction build.

## What Phase 0 does not do

It does not create or execute new SQL cards, download/load the embedding model,
call OpenRouter, change the existing Method 1 app, or claim any benchmark
score.  Those are Phase 1 onward.
