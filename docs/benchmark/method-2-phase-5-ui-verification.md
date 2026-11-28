# Method 2 Phase 5 — local chat UI verification

**Completed:** 2026-08-17  
**Local app:** `http://127.0.0.1:8015`

## What was built

Method 2 now has its own local chat UI, matching the useful behavior of the Method 3 app while preserving its own explanation:

- multiline composer: Enter sends and Shift+Enter adds a line;
- loading and disabled-send state;
- natural-language answer followed by correctly headed database table;
- clear approved-semantic-recipe versus Method 1 fallback route labels;
- New Chat that resets only session counters;
- session question/hit/fallback/token/cost counters;
- evidence drawer with route, recipe, validated inputs, fallback reason, verification status, SQL, raw result, separate router/answer costs, and latency;
- responsive layout with no mobile horizontal overflow.

The shared audit store now has a `semantic_inputs_json` evidence field, so a Method 2 answer can disclose the actual locally validated inputs rather than only the recipe name.

## Real-browser acceptance walkthrough

| Check | Result |
| --- | --- |
| Semantic hit | Passed: fleet-total question returned `$882,560.16`, an AI-written answer, headed table, and recipe evidence. |
| Evidence drawer | Passed: showed `onboard_revenue`, `view=fleet_total`, `voyage_window=all_completed`, SQL, raw result, and separate costs. |
| Method 1 fallback | Passed: ship-by-ship revenue visibly used Method 1 fallback and returned a correctly headed three-ship table. |
| New Chat | Passed: counters reset to zero and earlier audit history remained stored. |
| Mobile | Passed at 390px: viewport width and document width were both 390px; composer controls remained visible. |
| Browser errors | Passed: no console errors. |

## Automated result

- Method 2 page regression checks: 2/2 passed.
- Full local regression suite: **55/55 passed**.

Method 2 is now a usable local demonstration application. The next phase is a fresh frozen B01–B10 benchmark run and comparison report, not more UI work.
