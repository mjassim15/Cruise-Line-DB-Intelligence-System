# Common comparison scope — final contract

**Status:** locked for the current three-method comparison on 2026-08-17.

This contract defines the shared *question capability*, not merely six isolated
sentences. Methods 1, 2, and 3 must receive the same exact evaluation questions,
use the same PostgreSQL snapshot and answer keys, and be judged by the same
correctness rules.

## Voyage scope

`Last N completed voyages for a ship` means:

1. Select that ship's completed voyages.
2. Order them by `end_date` descending, then `voyage_id` descending if dates tie.
3. Keep the most recent **N** voyages.

For the current synthetic snapshot, N is an integer from **1 through 4** because
each ship has four completed voyages. A request for more than four must say that
the snapshot has only four completed voyages for that ship; it must not quietly
pretend that four is the requested number.

The formal revenue questions may use one of three voyage scopes:

```text
all completed voyages
one selected completed voyage
the last N completed voyages for one selected ship
```

This is relative to the ship's own completed-voyage history, not to the current
calendar date. `Onboard revenue` always means `SUM(charge_lines.line_amount)`.

## Included decision areas

Every formal question belongs to one of these six decision areas. They are
useful business questions the current snapshot can answer honestly; they are
not six arbitrary SQL patterns. The evaluation bank will contain multiple exact
questions from every area, with the wording and answer key frozen before testing.

| Decision area | The leadership question it answers | Safe examples in this contract |
| --- | --- | --- |
| 1. Fleet and ship revenue | Where is onboard revenue being generated? | “How much onboard revenue did each ship generate across all completed voyages?” |
| 2. Voyage performance | How has a ship performed voyage by voyage, and which voyage performed best? | “Show Aurora's onboard revenue for each of its last three completed voyages.” “Which of Horizon's last three voyages generated the most?” |
| 3. Product-category performance | What are guests buying in a selected voyage scope? | “How much Dining revenue did Aurora generate across its last three completed voyages?” “Show Aurora's revenue by product category.” |
| 4. Voyage-category mix | How did the category mix change from voyage to voyage? | “For each of Aurora's last three completed voyages, show onboard revenue by product category.” |
| 5. Spend per reservation | Is revenue changing once the number of reservations is taken into account? | “What was onboard revenue per reservation for each ship?” |
| 6. Outlet performance | Where on the ship is onboard spending occurring? | “Which onboard outlets generated the most revenue on Aurora's last three completed voyages?” |

The question language in the bank is constructed from a small, explicit set of
inputs rather than treated as open-ended magic:

```text
measure:       onboard revenue | onboard revenue per reservation
ship:          Aurora | Horizon | Solstice | all ships, where the question allows it
voyage scope:  all completed voyages | one selected voyage | last N completed voyages for one ship
category:      Dining | Beverage | Retail | Spa | Activities, when the question allows it
outlet:        one onboard outlet | all onboard outlets, when the question allows it
view:          total | grouped table | chronological voyage table | highest-ranked result
```

`Trend` means the ordered voyage-by-voyage numbers. It does not mean a causal
explanation, forecast, or automatic claim that revenue is growing or falling.
“Highest category” is an allowed ranking of a category result. “Fastest growing
category” is not.

## Explicitly outside this comparison

The following may be explored later but are not part of the formal comparison:

- “fastest-growing category” (requires a separately approved definition of
  growth, comparison period, percentage versus dollar change, and zero baseline
  handling);
- profit, margins, causes, forecasts, occupancy, or recommendations;
- in-progress voyages or live operational data;
- requests for more completed voyages than exist in the synthetic snapshot.

## Method-specific behavior

| Method | How it answers an included question |
| --- | --- |
| Method 1 | One model writes fresh read-only SQL from the question and schema map. |
| Method 2 | A constrained router selects an approved semantic recipe and validated inputs; otherwise it visibly falls back to Method 1. |
| Method 3 | It retrieves an approved question-to-SQL card when there is a safe match; otherwise it visibly falls back to Method 1. |

No method may silently change N, the selected ship, the selected category, the
definition of revenue, or the answer shape.

## Evaluation rules

- Every exact evaluation question has a direct PostgreSQL reference query and
  answer key written independently of the method being tested.
- The 100-question evaluation bank will use only the six families above and
  will be frozen before results are examined.
- Method 3 cards are created and approved separately from the evaluation bank.
  The evaluation must label expected retrieval hits and expected fallbacks before
  it is run.
- Record correctness, route, SQL, tokens, cost, latency, and failure state.
- A successful SQL execution is not enough: the returned values and requested
  grain must match the independently verified answer key.

## Implementation consequence

The current Method 2 executor does not yet apply `voyage_count`; it must not
claim support for these families until that filter is implemented and checked
against independent PostgreSQL reference queries. This document is the shared
contract to implement and test, not evidence that all three methods already
support it.
