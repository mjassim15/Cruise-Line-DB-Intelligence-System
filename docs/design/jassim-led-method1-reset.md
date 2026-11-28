# Jassim-led Method 1 reset

**Status:** controlling build brief. Jassim leads the product decisions; the
assistant implements only the agreed design.

## The goal

Build a small, correct, explainable natural-language-to-SQL system over the
synthetic cruise database. Basic useful insights are enough. Correct answers are
more important than broad or clever answers.

## Method 1 pipeline

```text
Jassim asks a business question in the UI
        ↓
SQL-writing AI receives the question plus the approved table/column information
        ↓
It writes one SQL query to fetch the answer
        ↓
The local PostgreSQL database runs that query read-only
        ↓
Answer-writing AI receives the original question plus the database result
        ↓
It writes a clear natural-language answer using only those returned facts
        ↓
The UI shows the answer and the useful supporting result
```

In plain language: the first AI decides *how to ask the database*; the database
provides the facts; the second AI explains those facts clearly.

## Non-negotiable rules

- Jassim is the pilot. The assistant must explain and obtain approval for any
  material scope, pipeline, or product decision before implementing it.
- Do not add retrieval, semantic recipes, retries, hidden fallback behavior,
  extra UI features, or benchmark machinery to Method 1 unless Jassim approves.
- The SQL-writing AI receives only the question and approved schema information;
  it does not receive answer keys, saved SQL examples, or raw database rows.
- The answer-writing AI receives the question and database result, not permission
  to change the facts. It must not invent causes, forecasts, recommendations, or
  numbers not in the result.
- The database result is the source of truth. A fluent answer is never evidence
  by itself.
- The two AI calls are recorded separately: SQL-writing cost and answer-writing
  cost. This keeps the method explainable and comparable later.
- Continue through ordinary code, test, configuration, and service errors:
  diagnose, fix, rerun the relevant check, and report the resolution to Jassim.
  Pause only for a material product decision, a safety/privacy risk, a
  destructive action, or a blocker that cannot be resolved safely.

## Flexibility versus what we claim

The two AI layers are allowed to think broadly. A user is not limited to five
templates or simple totals.

- The SQL-writing AI may use the full approved schema: joins, CTEs, grouping,
  ranking, comparisons, date filters, averages, and other read-only PostgreSQL
  techniques needed to answer a complex question.
- The answer-writing AI may explain comparisons, ordered results, changes across
  returned periods, and important limitations in clear English.
- Neither AI may invent data, silently change the question, or claim a cause,
  forecast, or recommendation not established by the database result.

The **proven comparison scope** is separate. It is the smaller set of question
families that we test carefully, measure in the 100-question evaluation, and
claim as demonstrated capability. It does not prevent a user from asking a
broader question in the interactive UI.

For each proven question family, define:

1. what users may ask in ordinary English;
2. what database result is needed;
3. what a correct answer must establish; and
4. what result should trigger a clarification or an honest limitation.

The assistant may propose the proven scope, but Jassim chooses it.

## Testing: enough to trust it, not enough to bury the build

### Before implementation

- Confirm the approved question scope.
- Write direct PostgreSQL reference queries for the approved examples.
- Confirm those reference queries return the expected facts.

### During implementation

- Test SQL safety and read-only database access.
- Test that the SQL-writing AI receives the question and schema, then produces
  one query.
- Test that the answer-writing AI receives only the question and database result.
- Test that the UI can submit a question and show the resulting answer.

### After implementation

- Run the approved questions end to end.
- Compare the database facts with the reference facts.
- Check that the natural-language answer faithfully states those facts.
- Record SQL, result, two AI costs, timing, and failures so Jassim can explain
  what happened.

Testing exists to prove the simple pipeline works. It is not a second product.

## What Jassim should be able to say tomorrow

> “I ask a question in English. One AI turns it into SQL using the database
> structure. PostgreSQL returns the facts. A second AI explains those facts in
> plain English. We test the result against known database answers so a polished
> sentence is not mistaken for a correct answer.”

## Current instruction

Treat this document as the reset point. Preserve useful existing database and UI
work only when it supports this pipeline. Do not continue the earlier expanded
Method 1 plan until Jassim approves the new small question scope.
