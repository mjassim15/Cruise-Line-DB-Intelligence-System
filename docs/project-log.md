# Project log

This is the running decision and execution log for the Cruise Line DB
Intelligence System. Detailed technical records remain in the phase documents,
benchmark answer key, pilot evaluation, and local SQLite audit store.

## 2026-08-15

- Completed the Method 1 three-model pilot: 10 fixed questions × 3 models (30
  runs), using temperature 0, the same schema/prompt boundary, SQL safety
  validation, a read-only PostgreSQL role, and audit logging.
- Completed answer-key evaluation against the independently verified PostgreSQL
  results. `gpt-oss-20b` is the current leading candidate; Jassim has not yet
  selected the winner for the full benchmark.
- Added the live model-comparison presentation at `/presentation`, showing each
  question, database result, and evaluation state.
- Clarified the product distinction: the raw pilot result is evidence for SQL
  correctness, not the final user-facing answer.
- Proposed a universal **verified conversational answers and insights** layer:
  verified database facts are passed to a constrained answer composer, and the
  UI renders narrative, KPI, table, chart, comparison, or exception formats.
  This is a proposed direction pending Jassim's iteration decision.
- Updated the local audit inventory: 31 stored records total, consisting of 30
  pilot records in session `pilot-4b514c9e8e76` and one earlier foundation run.
- Documentation integrity check (`git diff --check`) passes. A later local unit
  test rerun was environment-limited: this sandbox could not bind a test HTTP
  socket and did not expose the local PostgreSQL fixture; no application code
  was changed by that check.

## Current open decision

Choose the model for the full Method 1 benchmark and decide whether to implement
the conversational-answer layer as the next iteration before building the other
two approaches.

## 2026-08-16 — Method 2 planning and review notes

- A design-review call raised ideas such as MCP tools, API contracts, caching,
  output compression, local-model hosting, and supporting more than one business
  domain. These remain research directions, not implemented features.
- Method 2 Phase 0 is complete: it inherits Method 1’s 10-question benchmark,
  independently verified answer key, read-only execution boundary, and audit
  conventions.
- Method 2 Phase 1 is complete: all 15 existing benchmark/challenge questions
  were mapped to reusable base, derived, or explicit combined calculation
  families.
- Read-only PostgreSQL checks validated the proposed leadership families. The
  expanded library will include onboard revenue per guest day, booking lead
  time, guest segment value, port-call spending, ship-age performance, and
  itinerary/port ranking. Capacity utilization and price realization are
  deferred because the current synthetic data does not provide useful variation
  or clear business meaning.
- Method 2’s selected runtime is semantic match first, then Method 1 fallback on
  a miss. A constrained AI helper may choose an approved recipe and extract
  inputs, but it may not write SQL or invent a recipe.
- The next implementation step is to write and independently verify the Method 2
  recipe definitions. The cross-method 100-question comparison remains pending.

## 2026-08-16 — Method 2 Phase 2 recipe verification completed

- Implemented the approved semantic registry in `method2/recipes.py` with 18
  named, parameterizable families: core revenue, guest, voyage, and combined
  calculations plus six dataset-validated leadership additions.
- Ran every recipe against the live `cruise_intelligence` PostgreSQL database
  using the read-only role. Each recipe was compared row-for-row with a
  separately authored reference SQL calculation; **18 of 18 passed**.
- Corrected two aggregation hazards during verification: guest-day rates must
  use average voyage duration rather than multiplying reservations by the sum of
  voyage days, and port-call tagging must use an existence test rather than
  joining every stop to every charge line. This is exactly the kind of grain
  check Phase 2 is meant to catch.
- Created the user-facing presentation
  `method-2-phase-2-verification.pptx` with the verification flow and examples
  from each family. Phase 3 (natural-language matching and input extraction) is
  now the next build step; the 100-question comparison remains pending.
- Reworked the same material into a standalone HTML presentation at
  `docs/presentations/method-2-phase-2-verification.html`, using the earlier A1
  research document’s explanatory style: one running question, plain-language
  definitions, worked examples, explicit limits, and a clear next-step slide.
  The local server can serve it at `/phase2-presentation`.

## 2026-08-16 — Method 2 Phase 3 matcher completed

- Implemented the constrained helper contract and application-side matcher in
  `method2/matcher.py`. The helper is limited to selecting an approved recipe
  and extracting allow-listed filters, grouping, sorting, and limits; it cannot
  return SQL or invent a metric.
- Tested all 10 inherited benchmark wordings, all 5 combined challenge
  wordings, and one filtered variation: **16/16 passed**. Unsupported wording
  (“best performing route”) routes to `method1_fallback`, and a helper response
  containing an SQL field is rejected.
- The prototype uses transparent rules as the test implementation so routing is
  inspectable. An OpenRouter helper can later supply the same structured JSON
  contract without changing recipe execution or safety.
- Phase 4 is next: execute validated semantic requests through the read-only
  recipe runner and return a visible route label.

## 2026-08-16 — Method 2 Phase 4 semantic execution completed

- Connected validated `semantic_hit` requests to `method2/executor.py`. The
  executor selects only approved recipe logic, applies allow-listed filters,
  and runs through the `method1_reader` PostgreSQL role.
- Live checks passed for total revenue, revenue by category, Horizon-filtered
  revenue, repeat guests, and revenue per guest day (**5/5**). The results
  matched the known database values: total revenue $882,560.16, repeat guests
  530, and Horizon revenue per guest day $53.60.
- Unknown metrics, unknown ship values, and `method1_fallback` requests were
  rejected before PostgreSQL execution. The executor returns the exact SQL and
  structured rows, which is the evidence Phase 5 will attach to the hybrid
  route and audit record.

## 2026-08-16 — Method 2 Phase 5 hybrid routing completed

- Implemented `method2/hybrid.py`: semantic match first; unsupported or
  ambiguous wording goes to the existing Method 1 runner; clarification and
  rejected states remain visible rather than being silently converted.
- Added a promotion gate: a fallback candidate is held unless it has an
  independent verification, an approved recipe key, and a review note.
- Six checks passed using a local fake fallback model: semantic hits did not
  call the fallback model, unsupported wording used `method1_fallback`, a
  missing fallback client was explicit, and unverified promotion was held.
  No OpenRouter call was made during this phase.
- Phase 6 is next: integrate route labels, SQL evidence, token/cost fields, and
  the audit/UI layer.

## 2026-08-16 — Method 2 Phase 6 audit and UI integration completed

- Extended the shared audit store with `route`, `metric`, and
  `definition_version` fields. Semantic runs record zero model tokens/cost and
  the approved recipe SQL; Method 1 fallbacks retain their actual model,
  provider, tokens, cost, and latency.
- Added the Method 2 evidence view at `/method2`, showing the selected route,
  recipe, answer, SQL/raw-result disclosure, definition version, and cost data.
- Seven integration checks passed, including a semantic run, a fallback run,
  route labels, SQL evidence, and separate token accounting. No OpenRouter call
  was required for the semantic test.
- Phase 7 is next: run the controlled Method 2 benchmark and compare it with
  the locked Method 1 results.

### Sun 16 Aug — Phase 6 presentation correction completed

The first Phase 6 screen exposed too much run history and raw database-shaped
output. The final screen now presents only the latest answer in a clean
conversational wrapper; the audit store still retains the records needed for
session totals and SQL evidence. Each answer shows its own token count and
estimated cost, while a reset button starts a fresh session meter. The visible
“ad hoc” label was removed and replaced with “interactive question.” Phase 6
passed 7/7 checks again. The 100-question comparison remains deliberately
paused.

### Sun 16 Aug — Method 2 false semantic match corrected

Smoke testing exposed a real routing defect: “specific trip … highest revenue
in a single trip” was incorrectly matched to the total onboard-revenue recipe,
returning $882,560.16 with no trip or ship. The matcher now recognizes this
wording as a one-row voyage-revenue ranking request, and the executor safely
applies `LIMIT 1`. A read-only PostgreSQL check returned voyage `VY-20250217-2`,
ship `Horizon`, revenue `$76,855.57`. Method 2 matcher, executor, and Phase 6
checks still pass (16/16, 5/5, and 7/7).

### Sun 16 Aug — OpenRouter AI router connected to live Method 2

The final Method 2 path now calls OpenRouter for structured intent routing.
The router receives the approved recipe catalog and returns only a metric,
filters, grouping, sorting, limit, and confidence; it never writes SQL. Local
validation remains authoritative, and router usage is added to the per-question
token/cost audit. A live semantic smoke test selected `onboard_revenue`, and
the previously failing single-trip question selected
`ship_voyage_revenue_ranking`, returning `VY-20250217-2`, `Horizon`, and
`$76,855.57`. Empty-field and structured-sort variations from the model are
normalized safely. Method 2 is now ready for the 15-question functional test.

### Sun 16 Aug — Live 15-question Method 2 functional test

The live OpenRouter-backed test ran all 10 baseline questions plus the five
conversational challenge questions. It recorded 15 outcomes, 27,364 total
tokens, and an estimated cost of `$0.00134396`. Five questions completed through
semantic recipes, five used the Method 1 fallback, four were safely rejected
because their current fixed recipes do not yet accept the requested parameters,
and one exposed a router sort-shape bug (now normalized). This was a functional
routing/execution test, not the formal independent correctness benchmark.

### Sun 16 Aug — General executor retest completed

The unchanged 15-question set was rerun after broadening the shared fixed-recipe
executor to support compatible top-N limits and declared grouping parameters.
The result improved to **10 semantic successes, 4 Method 1 fallbacks, and 1
rejection** (Q07 before its final shared `cabin_class` grouping declaration).
The run used 25,944 tokens at an estimated `$0.00127932`; a follow-up live Q07
check then succeeded with Balcony and `$34.18`. These changes expand general
recipe capability and do not alter the questions or answer keys.

### Sun 16 Aug — Generalization rule recorded after functional test

The test must drive reusable improvements rather than question-specific patches.
The next engineering work is therefore defined at the layer level: normalize
valid structured sort/filter representations in the router adapter; validate
the complete intent against each recipe’s supported parameter surface; and
route unsupported combinations safely to Method 1. No new rule should be added
solely because one wording appeared in the test.

### Mon 17 Aug — Common comparison scope and exact-value boundary added

The fallback empty-result incident exposed a general need: the SQL-writing path
must know exact categorical database values rather than guessing capitalization.
The shared prompt now lists the snapshot's allowed category, outlet type,
loyalty tier, ship, and code values and instructs the model not to invent them.
We also locked a common comparison scope covering the existing 10 baseline and
five challenge questions. All three solution options will use the same wording,
database snapshot, answer keys, and correctness criteria; extra interactive
features are explicitly outside the comparison claim. Regression checks remain
green (5/5 executor and 7/7 Phase 6).

### Mon 17 Aug — Scope reduced across all three methods

Jassim decided that a small, defensible comparison matters more than a broad
system he cannot confidently explain. The formal scope for Methods 1, 2, and 3
is now six shared capabilities: total revenue, revenue by ship, revenue by
category, highest-revenue voyage and ship, repeat-guest count, and average
revenue per reservation by ship. The same questions, database snapshot,
independent answer keys, and correctness criteria will be used for every method.
Additional features may remain exploratory but are outside the comparison claim.

### Mon 17 Aug — Method 3 handoff prepared

Wrote a private handoff prompt (not included in this repository) with project history, working
rules, current Method 1/2 architecture, the locked six-question scope,
comparison rules, testing explanation, and the next-phase instructions. The
next chat should begin with Method 3 planning rather than modifying Method 2.

### Mon 17 Aug — Shared scope revised around recent completed voyages

Jassim clarified that broad labels such as “revenue by ship” are not useful
enough for leadership questions. The final shared comparison contract now uses
six decision areas the synthetic snapshot can answer honestly: fleet/ship
revenue, voyage performance, product-category performance, voyage-category mix,
revenue per reservation, and outlet performance. Revenue questions may use
all completed voyages, one selected voyage, or **last N completed voyages** for
a selected ship; for this four-voyage-per-ship snapshot, N is restricted to 1–4
and is defined by voyage end date. “Fastest-growing category,” causal
explanations, and forecasts are explicitly deferred. The current Method 2
executor must implement and independently verify the N-voyage filter before the
three methods can be benchmarked under this contract.

### Mon 17 Aug — Outlet performance replaces repeat-guest behavior

Jassim rejected a bare repeat-guest count as insufficiently decision-useful for
this first intelligence scope. The sixth decision area is now outlet performance:
where onboard spending occurred, with the same all-voyages, one-voyage, or last-N
scope where applicable. Product category answers what guests bought; outlet
performance answers where they spent. Repeat/loyalty analysis remains available
in the synthetic data but is deferred from the formal comparison.

### Mon 17 Aug — Phase 0 construction catalog frozen

The shared Method 1/Method 3 construction catalog is fixed at 30 questions:
five across each of the six decision areas. Each question has an approved static
Method 3 card and a direct PostgreSQL reference query. Phase 0 passed 30/30
card-versus-reference checks and 90/90 canonical-question/paraphrase retrieval
checks. The separate 100-question statistical evaluation was not touched.

### Mon 17 Aug — Jassim-led Method 1 reset recorded

Jassim reset Method 1 to an explainable two-AI-layer pipeline: a SQL-writing AI
uses the question plus approved schema information; PostgreSQL returns the
facts; an answer-writing AI turns only those facts into a clear natural-language
answer. The new controlling brief makes Jassim the product decision-maker,
prohibits unapproved complexity, separates SQL and answer-writing costs, and
requires work to stop and return to him when a test fails.
# 2026-08-17 — Method 1 reset: Phase 0 complete

- Jassim approved and froze a new ten-question Method 1 construction benchmark
  across five types: revenue, ranking, latest-voyage scope, comparison, and
  guest/reservation behavior.
- Wrote independent PostgreSQL reference SQL and ran all ten queries directly
  against the local `cruise_intelligence` snapshot.
- All 10/10 reference queries executed successfully. The machine-readable key
  is `method1/final_benchmark.py`; the human-readable record is
  `docs/benchmark/method-1-final-build-benchmark.md`.
- Confirmed Question B10's denominator: all 800 reservations per ship have
  charge lines in this snapshot, so all-reservation and charged-reservation
  averages are identical.
- The separate later 100-question three-method evaluation remains untouched.

# 2026-08-17 — Working rule clarified

- Jassim clarified that ordinary implementation and test errors are not a
  reason to pause work. Diagnose, fix, rerun, and report the resolution.
- Pause only for a material product decision, safety/privacy risk, destructive
  action, or an unresolved blocker.

# 2026-08-17 — Method 1 reset: Phase 1 complete

- Implemented the approved runtime: question → SQL-writing AI → read-only
  PostgreSQL → answer-writing AI.
- The two AI calls are stored separately in the audit record, including their
  tokens and costs. The answer-writing prompt gets only the original question
  plus structured database columns and rows; it gets neither schema nor answer
  keys.
- Automated regression suite: 28/28 passed.
- Live B01 smoke check returned the correct database value (`882560.16`) and
  the answer layer accurately stated `$882,560.16`. The SQL model used an
  equivalent column alias, so the semantic answer-key comparator marked the
  result as correct.
- The browser still uses its older fixed summary. Phase 3 will make it display
  the answer-writing AI text.

# 2026-08-17 — Method 1 reset: Phase 2 complete

- Completed the reliability and measurement pass for the two-AI pipeline.
- Corrected the audit evidence field so it retains raw PostgreSQL rows rather
  than replacing them with the answer AI's sentence. `answer_text` remains the
  separate natural-language field.
- Added coverage for SQL-model failure, unsafe SQL, database failure, and
  answer-model failure. An answer call does not run if SQL generation or the
  database step fails; a successful database result is retained if only the
  answer layer fails.
- Automated regression suite: 29/29 passed. Frozen PostgreSQL answer keys:
  10/10 passed.
- Live B01 evidence check passed: raw database result `882560.16`, faithful
  answer text, and separate SQL-writing / answer-writing tokens and costs were
  recorded.

# 2026-08-17 — Method 1 reset: Phase 3 complete

- Replaced the shared method-selector screen with a focused Method 1 chat UI.
- The browser now presents the answer-writing AI's sentence first, followed by
  a correctly headed database table and an expandable evidence drawer with SQL,
  raw database result, verification state, and separate call costs/tokens.
- Added clear answer-layer failure handling: preserved database facts stay
  visible if only the explanation call fails.
- Final checks: 31/31 automated tests passed; frozen PostgreSQL answer keys
  passed 10/10; live browser B01 showed a clean verified answer and evidence;
  mobile width had no horizontal overflow.

# 2026-08-17 — Method 1 reset: Phase 4 complete

- Completed the formal pre-benchmark gate: 31/31 automated tests passed, all
  ten frozen PostgreSQL answer-key checks passed, and the local health check
  confirmed the configured model and restricted `method1_reader` role are ready.
- Method 1 is ready for one clean, unrepaired ten-question benchmark run.

# 2026-08-17 — Method 1 reset: Phase 5 benchmark complete

- Ran the frozen ten questions once each with no retries. Strict frozen-key
  result: 7/10. Two misses (B02 ordering and B05 extra fields) returned the
  correct facts but exposed answer-key wording/shape mismatches; B07 was a real
  aggregate-grain error.
- Total run usage: 21,785 tokens, $0.00135839 estimated cost, and 67,542 ms.
- The immutable result and its diagnosis are recorded in
  `docs/benchmark/method-1-final-build-run.md`. No benchmark question, key, or
  prompt was changed after seeing the outcomes.

# 2026-08-17 — Method 1 benchmark rule correction

- Jassim corrected the benchmark rule: correctness must reflect the English
  question, not unrequested ordering or extra fields added by an answer key.
- B02 now passes because all requested category totals were correct; B05 now
  passes because the requested revenue amount was correct. The authoritative
  Method 1 score is **9/10**. B07 remains the one genuine aggregation-grain
  failure.
- The original 7/10 strict result remains documented as superseded audit
  history. No AI call or database query was rerun.

# 2026-08-17 — Method 1 reset: Phase 6 demonstration acceptance complete

- Completed a fresh live browser walkthrough using the corrected benchmark
  rules: category revenue, highest-revenue ship, Aurora's chronological
  last-three-voyage revenue, and repeat guests each returned a verified answer.
- Confirmed evidence disclosure, an impossible last-five-voyage response, and
  New Chat session reset.
- Method 1 is complete as the defined local demonstration build. Its official
  construction-benchmark score is 9/10; the separate 100-question three-method
  comparison remains later work.

# 2026-08-17 — Method 3: Phase 0 contract complete

- Locked the Method 3 build contract in `docs/design/method-3-phase-0-contract.md`.
- The build will use a 30-item hybrid library: ten benchmark-aligned families,
  eighteen reviewed fixed cards, and six safe parameterized templates.
- Templates support only validated ships, categories, selected voyage codes,
  and last-N values (1–4). Weak, ambiguous, invalid, or unsupported questions
  preserve the original wording and visibly fall back to Method 1.
- Method 3 will be a separate local chat app. Card hits use local MiniLM
  retrieval and approved SQL, then the answer-writing AI; they do not call the
  SQL-writing AI. The frozen ten-question construction benchmark and later
  100-question comparison remain unchanged.

# 2026-08-17 — Method 3: Phase 1 approved catalog complete

- Built the new reviewed Method 3 catalog: 30 unique items, comprising 24 fixed cards and six safe parameterized templates.
- The templates widen prepared coverage for validated ship, category, selected voyage, and last-N values without adding an AI routing layer or allowing SQL generation from user text.
- Direct PostgreSQL gate passed: all 135 permitted SQL renderings were safe, executable, and exactly matched separately authored reference SQL; T01–T10 also matched the independent B01–B10 benchmark keys.
- Full local regression suite passed: 35/35 tests. See `docs/benchmark/method-3-phase-1-catalog-verification.md`.

# 2026-08-17 — Method 3: Phase 2 retrieval and fallback complete

- Replaced the earlier static retrieval code with conservative local MiniLM matching over the approved Phase 1 catalog.
- Real acceptance test passed: 90 approved question/rewording hits selected their intended card/template; three causal, forecast, or unavailable-scope requests declined safely to Method 1.
- Card hits render only validated approved SQL, query PostgreSQL, and use the answer-writing AI. They make no SQL-writing AI call; fallback preserves the original question for Method 1.
- Live T01 card-hit evidence recorded zero SQL-writing tokens/cost and one answer-writing call. Full suite passed 39/39. See `docs/benchmark/method-3-phase-2-retrieval-verification.md`.

# 2026-08-17 — Method 3: Phase 3 separate chat UI complete

- Added the separate local Method 3 chat app and launcher at `http://127.0.0.1:8014`; Method 1 remains untouched.
- The UI visibly distinguishes approved-card hits from Method 1 fallback and includes evidence, correct tables, session hit/fallback/token/cost counters, errors, keyboard controls, New chat, and responsive layout.
- Real-browser walkthrough passed a card hit, a fallback, evidence disclosure, and session reset. A 390px mobile check had no horizontal overflow.
- Full local regression suite passed 41/41. See `docs/benchmark/method-3-phase-3-ui-verification.md`.

# 2026-08-17 — Method 3: Phase 4 benchmark and final freeze complete

- Ran the frozen shared B01–B10 construction benchmark once, without retries or post-run tuning.
- Method 3 scored **10/10** correct against the independent PostgreSQL answer keys. All ten questions were approved-card/template hits; no Method 1 fallback occurred.
- Total benchmark usage: 3,768 tokens, $0.00027951 estimated cost, and 23,127 ms summed latency.
- Froze the Method 3 catalog, variables, local embedding model, thresholds, fallback policy, UI endpoint, audit path, and configured answer-writing model. The later 100-question three-method evaluation remains untouched.

# 2026-08-17 — Method 2: Phase 0 semantic contract complete

- Froze the Method 2 comparison-build boundary in `docs/design/method-2-phase-0-contract.md`.
- Method 2 will use an AI router to choose one of four named semantic recipes and validated inputs; it will never let the router write SQL.
- All B01–B10 are explicitly planned semantic hits. One reusable `onboard_revenue` recipe covers seven questions through approved ship, category, voyage-window, and view inputs; three narrow sister recipes cover top outlet, repeat guests, and revenue per reservation by ship.
- Exact latest/last-N completed-voyage behavior is now locked: N is 1–4, selected newest-first by end date and voyage ID, with voyage tables re-sorted chronologically for display.
- Unsupported or unclear requests retain their original wording and fall back to Method 1. No benchmark questions or answer keys were changed.

# 2026-08-17 — Method 2: Phase 1 active registry complete

- Added `method2/active_registry.py` as the single non-SQL source of truth for the new comparison build.
- The active library has exactly four reusable recipes: `onboard_revenue`, `top_outlet_by_revenue`, `repeat_guest_count`, and `revenue_per_reservation_by_ship`.
- One revenue recipe covers seven B01–B10 cases through constrained views and inputs rather than seven copied calculations. The fleet-wide total’s distinct answer-key label is explicitly represented instead of being guessed later.
- Added a structural regression test that confirms all ten frozen benchmark questions map once to an approved recipe and that declared output columns exactly match their frozen answer-key shape. It passed 3/3.
- No router, SQL executor, database result, UI, benchmark question, or answer key changed. Those are later phases.

# 2026-08-17 — Method 2: Phase 2 recipe SQL verification complete

- Added safe active-recipe SQL compilation and separately authored reference SQL, including exact completed-voyage latest/last-N selection and chronological voyage display behavior.
- Direct PostgreSQL gate passed: all **152** approved recipe/input renderings were safe, executable, and exactly matched their independent reference result.
- All **10/10** frozen B01–B10 answers matched their independent answer keys with the new recipe SQL.
- This phase made no model calls and did not alter the benchmark, answer keys, legacy Method 2 prototype, router, or UI. See `docs/benchmark/method-2-phase-2-active-registry-verification.md`.

# 2026-08-17 — Method 2: Phase 3 AI router complete

- Added the constrained active router: it receives only the four non-SQL recipe definitions and returns a recipe key plus typed inputs.
- Local validation remains the authority. Invalid JSON, missing/invalid inputs, unknown recipes, ambiguity, or router trouble all safely retain the original question and route to Method 1.
- Controlled router validation passed 4/4. The live configured router correctly selected the exact intended recipe and input object for all 10 frozen B01–B10 questions and 10 approved rewordings.
- The router still cannot write SQL and has not yet been connected to the new answer/audit/UI path. See `docs/benchmark/method-2-phase-3-router-verification.md`.

# 2026-08-17 — Method 2: Phase 4 live pipeline and audit complete

- Connected the validated AI router to approved recipe SQL, read-only PostgreSQL, the answer-writing AI, and structured audit evidence.
- A semantic-hit smoke test correctly returned `$882,560.16` for fleet onboard revenue and recorded its recipe, SQL, headed raw result, route, router usage, answer usage, cost, and latency.
- A ship-by-ship revenue question intentionally outside the active semantic registry visibly fell back to Method 1, preserved its original wording, and completed successfully.
- The focused active Method 2 test suite passed 12/12. The browser UI is deliberately still the next phase. See `docs/benchmark/method-2-phase-4-pipeline-verification.md`.

# 2026-08-17 — Method 2: Phase 5 local chat UI complete

- Added the separate Method 2 browser app at `http://127.0.0.1:8015`; it uses the completed active semantic pipeline rather than the legacy Method 2 page.
- The chat UI provides a multiline composer, loading state, natural-language answers, headed tables, session counters, New Chat, responsive layout, and evidence that clearly distinguishes approved recipe hits from Method 1 fallbacks.
- Added validated semantic inputs to audit evidence, so the UI can show the recipe inputs actually checked by local code.
- Real-browser walkthrough passed a semantic hit, evidence, a successful fallback, session reset, and a 390px mobile no-overflow check; browser console had no errors.
- Full local regression suite passed **55/55**. See `docs/benchmark/method-2-phase-5-ui-verification.md`.

# 2026-08-17 — Method 2: Phase 6 final construction benchmark complete

- Ran the frozen B01–B10 benchmark through the complete live Method 2 pipeline and compared every database result with its independent PostgreSQL key.
- Method 2 scored **10/10 correct**. All ten questions were approved semantic recipe hits; none used Method 1 fallback.
- Total benchmark usage: **13,335 tokens**, **$0.00074538** estimated cost, and **54,072 ms** summed latency.
- The environment stopped the first execution after six completed verified rows. The exact same frozen session was resumed for only B07–B10; no question was retried and no configuration, prompt, recipe, answer key, or threshold changed. The official audit has one row per benchmark question.
- See `docs/benchmark/method-2-final-build-run.md` and `data/local/method2_final_benchmark_audit.sqlite3`. The later 100-question comparison remains untouched.

# 2026-08-17 — Draft 100-question evaluation bank created

- Created `docs/benchmark/100-question-evaluation-bank.md` with 100 unique, consecutively numbered candidate questions across fleet/ship revenue, voyage performance, category performance, voyage-category mix, spend per reservation, repeat guests, and outlet performance.
- Included the requested highest-revenue-voyage style question and deliberately excluded causal, forecast, recommendation, profit, and other out-of-contract requests.
- The bank contains questions only. It is not yet frozen and has no answer keys; independent PostgreSQL keys and expected Method 2/3 hit-or-fallback labels must be prepared before any 100-question result is run.

# 2026-08-17 — 100-question evaluation bank wording finalized

- Replaced the initial technically valid draft with the final founder-level bank in `docs/benchmark/100-question-evaluation-bank.md`.
- All 100 questions remain precise enough for fair NL-to-SQL, semantic-recipe, and retrieval evaluation, while covering revenue base, asset hierarchy, recent voyage performance, category and voyage mix, monetization per reservation, repeat guests, and outlet portfolio performance.
- The bank deliberately includes direct KPIs, comparisons/rankings, and scoped multi-step questions. Levels and section headings are evaluation notes only; the methods receive only each exact question.
- Question wording is frozen. Independent answer keys and pre-run Method 2/3 route labels remain required before the evaluation is executed.

# 2026-08-17 — 100-question independent keys and expected routes frozen

- Built `docs/benchmark/100-question-answer-keys.json`: one independently authored PostgreSQL reference query, expected headed result, and pre-run Method 2/3 expected route label for every Q001–Q100 question.
- All 100 references ran directly against the synthetic PostgreSQL snapshot, passed SQL safety, and returned non-empty headed results. No method, AI model, router, or retrieval layer was called.
- Expected route mix is 46 Method 2 semantic hits / 54 Method 1 fallbacks and 46 Method 3 card hits / 54 Method 1 fallbacks. These labels are evaluation expectations, not input to the methods and not a substitute for correctness scoring.
- The bank, keys, and route labels are now frozen before the three-method 100-question run. See `docs/benchmark/100-question-evaluation-setup.md`.

# 2026-08-17 — 100-question pre-evaluation audit corrected route labels

- Re-ran all **100/100** independent PostgreSQL reference queries and compared their headed rows with the frozen materialized answer keys: all matched exactly and all passed the read-only SQL safety check.
- Audited Method 2 route labels against the active recipe validator: its **46** declared semantic hits are valid; the remaining 54 are expected fallbacks.
- Audited Method 3 against the actual deterministic local MiniLM retriever using the final question wording. It has **61** observed card hits and **39** expected fallbacks. The earlier 46/46 Method 3 count was a manual baseline, not a requested target; it has been corrected before the evaluation.
- This was setup verification only: no live AI model call, no Method 1/2/3 answer run, no cards, questions, thresholds, or answer keys changed. Evidence: `docs/benchmark/100-question-pre-evaluation-audit.md`.
