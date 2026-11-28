# Method 2 Build Plan — Custom Semantic Library + Method 1 Fallback

> **Superseded build state, 2026-08-17:** this earlier plan documents the first Method 2 prototype. The current comparison-build contract is `docs/design/method-2-phase-0-contract.md`. Its four-recipe active registry, B01–B10 route map, exact last-N behavior, natural-language response, and Method 1 fallback rules supersede earlier 18-recipe implementation claims for new work. The historical prototype remains preserved.

## Purpose

Build a small, testable semantic-library approach on top of the existing Method
1 sandbox. Method 2 should answer the same benchmark questions as Method 1,
but reuse approved business calculations instead of asking a model to invent SQL
for every question.

The implementation is a prototype, not a production enterprise semantic
platform. The database remains the independent source of truth. Existing Method
1 verification, read-only execution, audit logging, and answer-key conventions
are reused wherever possible.

## Phase status

| Phase | Status |
|---|---|
| 0. Confirm scope and Method 1 baseline | **Complete** — see `docs/benchmark/method-2-scope.md` |
| 1. Inventory candidate metrics | **Complete** — see `docs/benchmark/method-2-metric-inventory.md` |
| 2. Build and verify semantic registry | **Complete** — 18 recipes passed independent PostgreSQL verification; see `docs/benchmark/method-2-phase-2-results.json` |
| 3. Match questions and extract inputs | **Complete** — 16 matcher cases passed; see `docs/benchmark/method-2-phase-3-results.json` |
| 4. Execute approved recipes safely | **Complete** — 5 semantic execution cases passed; see `docs/benchmark/method-2-phase-4-results.json` |
| 5. Add Method 1 fallback and promotion | **Complete** — 6 hybrid routing checks passed; see `docs/benchmark/method-2-phase-5-results.json` |
| 6. Integrate presentation and audit logging | **Complete** — 7 audit/UI checks passed; see `docs/benchmark/method-2-phase-6-results.json` |
| 7. Run controlled Method 2 benchmark | Not started |
| 8. Review and decide next scope | Not started |

## Locked comparison boundary

Method 2 must use the same:

- PostgreSQL database and synthetic dataset;
- question wording and question scope used for the Method 1 comparison;
- independently verified answer key;
- read-only database role;
- correctness criteria;
- audit fields for tokens, cost, latency, SQL, and result;
- user-facing answer contract, where applicable.

Method 2 may add semantic hits, fallback status, metric name, and definition
version to the audit record. It may not use Method 4 retrieval cards during the
Method 2 benchmark. That would make the comparison unfair.

## What counts as a semantic function

In this plan, a “function” means an approved business recipe, not necessarily a
PostgreSQL function. Each recipe has:

```text
metric name
plain-English meaning
calculation definition
SQL or query builder logic
expected grain
allowed filters and dimensions
aliases and example phrasings
edge cases
independent verification query
answer shape
version and approval status
```

Example:

```text
Metric: entertainment_revenue
Meaning: total charge-line revenue assigned to entertainment
Inputs: ship, voyage_count, date_range, voyage_status
Output: currency total, optionally grouped by ship or voyage
```

## Phase 0 — Confirm scope and Method 1 baseline

### Work

- Read the Method 1 benchmark plan, question set, answer key, safety rules, and
  audit schema.
- Confirm the exact questions and result shapes that Method 2 will inherit.
- Record any question that is outside Method 2’s initial metric scope.
- Define what a semantic hit, fallback, rejection, and verified answer mean.

### Success metrics

- Every Method 2 benchmark question has an ID matching a Method 1 question ID.
- The Method 1 answer key can be loaded without modification.
- The comparison rules are written before Method 2 results are examined.
- No Method 4 retrieval cards or Method 1-only improvements are mixed into the
  Method 2 path.

### Deliverable

This plan plus a Method 2 scope/configuration file.

## Phase 1 — Inventory candidate metrics

### Work

- Group the shared questions by business calculation.
- Identify which questions can be answered by one reusable metric with filters.
- Identify questions requiring a new metric, multiple metrics, or Method 1
  fallback.
- Start with a deliberately small set, such as revenue by ship, revenue by
  category, average spend, and repeat guests.
- The library may grow beyond the initial examples. Prefer reusable metrics
  with inputs and grouping options over a separate recipe for every category.
- Before the 100-question comparison, freeze the library, record its size, and
  report its build/verification effort separately from question-time cost.

### Success metrics

- Each proposed metric has a plain-English definition and owner/approval status.
- Each benchmark question is classified as `planned_hit`, `planned_fallback`, or
  `out_of_scope`.
- No metric is accepted solely because its name sounds correct; its intended
  grain, joins, and edge cases are recorded.

### Deliverable

Metric inventory and question-to-metric coverage table.

## Phase 2 — Build and independently verify the semantic registry

### Work

- Implement the registry in a simple version-controlled format such as Python,
  JSON, or YAML.
- Define the first approved recipes and their parameters.
- Write a reference SQL query for each recipe independently of the execution
  implementation.
- Run both the recipe query and reference query against PostgreSQL.
- Compare results, including empty results, duplicate-sensitive joins, nulls,
  zero denominators, and grouped outputs.
- Include the dataset-validated expansion families recorded in
  `docs/benchmark/method-2-metric-inventory.md`; do not implement deferred
  families merely because they are computable.

### Success metrics

- 100% of initial recipes have a reference verification query.
- 100% of initial recipes match the reference result on the test dataset.
- Every recipe has at least one test with a filter and one test without a filter.
- No recipe is marked approved when its joins or grain are ambiguous.

### Deliverable

Versioned semantic registry plus automated metric verification tests. **Completed
2026-08-16:** `method2/recipes.py` contains 18 approved recipes (12 core/
combined families and 6 dataset-validated leadership additions). The runner
executes each recipe and a separately authored reference query under the
read-only role and compares the outputs row-for-row. Result: **18/18 passed**.
The presentation `method-2-phase-2-verification.pptx` shows representative
examples. Capacity utilization and price realization remain deferred per the
Phase 1 dataset decision.

## Phase 3 — Match questions to metrics and extract inputs

### Work

- Map ordinary wording to metric names using aliases and simple, inspectable
  matching rules first.
- Extract parameters such as ship, voyage count, category, date range, and
  completed status.
- Produce a structured request before executing anything.
- Reject or route to fallback when the metric or required parameter is unclear.

Example structured request:

```json
{
  "metric": "entertainment_revenue",
  "filters": {"ship": "Aurora", "voyage_count": 2, "status": "completed"},
  "group_by": []
}
```

### Success metrics

- Every intended semantic-hit question maps to the correct metric.
- Every extracted filter matches the answer-key interpretation.
- Ambiguous wording does not silently execute the wrong recipe.
- The router explains whether it selected a metric, requested clarification, or
  used fallback.

### Deliverable

Metric router and parameter-extraction tests. **Completed 2026-08-16:**
`method2/matcher.py` defines the constrained helper contract, approved aliases,
input extraction, allowlist validation, and explicit `semantic_hit`,
`clarification`, and `method1_fallback` outcomes. Sixteen benchmark/challenge
wording cases passed, including filters, grouping, top-N limits, and combined
recipes. An unsupported “best performing route” question correctly routes to
fallback. The parser may be replaced by an OpenRouter helper later; it may only
return the structured request and never SQL.

## Phase 4 — Execute approved recipes safely

### Work

- Connect the registry to the existing read-only PostgreSQL executor.
- Generate SQL only from approved recipe logic and validated parameters.
- Reuse Method 1 SQL safety checks and database-role protections.
- Return a structured result suitable for the existing answer composer and UI.

### Success metrics

- Semantic-hit queries execute through the read-only role.
- Write statements and unsafe SQL are rejected.
- The returned result matches the independently verified answer key for every
  covered benchmark question.
- No raw database rows are sent to an external model.

### Deliverable

Working semantic-hit execution path. **Completed 2026-08-16:**
`method2/executor.py` accepts only validated `semantic_hit` requests, compiles
approved SQL (including allow-listed ship/category filters for
`onboard_revenue`), executes through the `method1_reader` PostgreSQL role, and
returns structured rows plus the exact SQL. Five cases passed against the live
database: total revenue, category grouping, a Horizon filter, repeat guests, and
revenue per guest day. Unknown metrics, unknown filter values, and fallback
routes were rejected before database execution. The broader parameter matrix
will expand as later phases integrate the runtime and audit layer.

## Phase 5 — Add Method 1 fallback and controlled promotion

### Work

- Route unknown or unsupported metric requests to the existing Method 1 path.
- Make the route visible in the result: `semantic_hit` or
  `method1_fallback` (plus `clarification` or `rejected` where applicable).
- Mark every run as `semantic_hit`, `method1_fallback`, `clarification`, or
  `rejected`.
- Store candidate fallback SQL separately from approved recipes.
- Add a review step before a candidate becomes a new semantic recipe.
- Version every approved recipe change.

### Success metrics

- Known metric questions do not unnecessarily invoke Method 1.
- Unknown questions still receive the same safe Method 1 treatment.
- No fallback result is silently promoted into the semantic registry.
- A reviewed, verified candidate can be promoted reproducibly under a new
  definition version.

### Deliverable

Hybrid Method 2 router with reviewable promotion workflow. **Completed
2026-08-16:** `method2/hybrid.py` routes semantic hits to the approved executor
and misses to the existing Method 1 runner, with explicit route labels. It holds
unverified candidates and requires an approved recipe key plus a review note
before a candidate is ready for review. Six checks passed, including proof that
semantic hits do not call the fallback model. The test used a local fake
fallback client and made no OpenRouter request.

## Phase 6 — Integrate answer presentation and audit logging

### Work

- Reuse Method 1’s conversational answer contract and renderer where possible.
- Show the selected metric, definition version, filters, SQL evidence, result,
  and fallback status in the audit/evidence view.
- Record model calls, input/output tokens, estimated cost, latency, correctness,
  metric hit/miss, and definition version.
- Keep the raw verified result distinct from the natural-language presentation.

### Success metrics

- Every run has a complete audit record.
- A reviewer can reconstruct why a metric was selected and which SQL ran.
- The answer presentation does not change the underlying verified facts.
- Token and cost fields distinguish semantic-hit work from fallback model work.

### Deliverable

Method 2 interface and audit trail using the shared Method 1 evidence pattern.
**Completed 2026-08-16:** audit records now store `route`, `metric`, and
`definition_version` alongside SQL, result, model, tokens, cost, and latency.
The local server exposes `/method2`; its answer view shows one clean latest
answer, labels semantic hits versus fallback, discloses SQL/raw results, and
shows per-question plus resettable session token/cost totals. The live path now
uses OpenRouter as the structured intent router; its tokens and cost are logged
alongside fallback SQL-generation usage. The local validation layer still owns
the recipe allowlist, parameters, and SQL safety. Seven checks passed before
the live-router wiring, and live smoke tests confirmed both semantic routing
and fallback behavior. The benchmark is intentionally deferred until the user
is ready.

## Phase 7 — Run the controlled Method 2 benchmark (deferred)

### Work

- Run the shared Method 1 question set through Method 2.
- Include semantic hits, deliberate misses, filter variations, and at least one
  unsupported or ambiguous question.
- Compare Method 2 with the already-recorded Method 1 results.
- Freeze the semantic library before the comparison; do not add a recipe merely
  because a benchmark question missed.
- Do not add or modify recipes based on unseen benchmark results until the test
  run is frozen.

### Success metrics

- Every benchmark question has a recorded route and outcome.
- Correctness is evaluated against the same independent answer key.
- Report semantic-hit rate, fallback rate, accuracy, average tokens, total cost,
  latency, and clarification/rejection counts.
- Report setup cost separately from query-time cost.
- Report library size and semantic-hit rate so a larger library is not treated
  as free invisible work.

### Deliverable

Method 2 evaluation report and comparison table.

## Phase 8 — Review, learn, and decide the next scope

### Work

- Inspect failures and distinguish bad metric definitions, bad matching, bad
  parameter extraction, database errors, and presentation errors.
- Decide whether to add more recipes, improve matching, or leave the question to
  Method 1 fallback.
- Record which parts should remain custom and which parts might later be replaced
  by an enterprise tool such as Cube or dbt.

### Success metrics

- Every failure has a documented cause and owner.
- No new feature is added without a stated problem it solves.
- The final recommendation states where Method 2 is stronger and where Method 1
  remains necessary.
- The next experiment is chosen from evidence, not from feature enthusiasm.

### Deliverable

Method 2 decision memo and updated project logs.

## Explicit non-goals for the current Method 2 build

- Cube or dbt installation.
- MCP or GraphQL integration.
- Autonomous multi-step exploration.
- Automatic promotion of fallback queries.
- Open-ended “best” or causation insights without an explicit metric definition.
- Mixing retrieval cards into the semantic benchmark.
- Claiming that this prototype is client-agnostic production software.

## Final Method 2 success definition

Method 2 is successful when it can answer the shared benchmark questions through
approved semantic recipes where covered, safely fall back to Method 1 where not
covered, preserve independent PostgreSQL verification, and produce auditable
evidence showing whether semantic reuse lowers model calls, tokens, cost, or
latency without lowering correctness.
