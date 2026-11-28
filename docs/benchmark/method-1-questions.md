# Method 1 benchmark question set

**Status:** Phase 1 draft, ready for Jassim's review  
**Dataset:** local `cruise_intelligence` synthetic completed-voyage snapshot  
**Use:** run the exact same questions against each candidate model

These questions are intentionally fixed. Model-generated SQL is not stored here; it belongs in the run audit. The answer key is stored separately and is verified directly against the actual local PostgreSQL database, `cruise_intelligence`, rather than guessed by a model or copied from an older note.

## Questions

| ID | Difficulty | English question | Expected answer shape |
|---|---|---|---|
| Q01 | Introductory | What is the total onboard charge revenue across all completed voyages? | One currency total |
| Q02 | Introductory | Which ship generated the most onboard charge revenue, and how much did it generate? | One ship and currency total |
| Q03 | Intermediate | What was the total onboard charge revenue by product category? | Five category totals |
| Q04 | Intermediate | Which onboard outlet generated the most revenue, and how much did it generate? | One outlet and currency total |
| Q05 | Intermediate | How many unique guests sailed on more than one completed voyage? | One integer |
| Q06 | Intermediate | What percentage of all reservations belonged to guests who sailed on more than one completed voyage? | One percentage, two decimals |
| Q07 | Intermediate | Which cabin class had the highest average charge-line amount, and what was the average? | One cabin class and currency average |
| Q08 | Advanced | Which three completed voyages generated the most onboard charge revenue? Include voyage code, ship, start date, and revenue. | Three ordered rows |
| Q09 | Advanced | How many completed voyages did each ship have, and what were each ship's earliest and latest voyage start dates? | Three grouped rows |
| Q10 | Advanced | For each ship, what was its onboard charge revenue by product category? | Fifteen grouped rows |

## Fixed evaluation rules

- Currency values are compared after rounding to two decimal places.
- Percentages are compared after rounding to two decimal places.
- Ordered lists must preserve the specified ordering; ties must be reported rather than silently discarded.
- A result is correct only if it answers the requested grain and includes the requested dimensions.
- A syntactically valid query with the wrong business result is incorrect.
- A failed, unsafe, or non-executed query is recorded as a failure, not repaired during the benchmark.
