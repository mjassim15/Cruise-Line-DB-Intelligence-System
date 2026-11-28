# Method 2 Phase 4 — live pipeline and audit verification

**Completed:** 2026-08-17  
**Audit:** `data/local/method2_phase4_acceptance.sqlite3`

## Live acceptance result

| Path | Question | Result |
| --- | --- | --- |
| Semantic hit | “What is total onboard revenue across all completed voyages?” | Correct database value `882560.16`; answer-writing AI returned “The total onboard revenue across all completed voyages is $882,560.16.” |
| Method 1 fallback | “Show onboard revenue for each ship across all completed voyages.” | Method 2 found no active recipe, preserved the original question, and Method 1 completed successfully. |

The semantic-hit record contains the approved recipe name, validated inputs, executed SQL, headed raw rows, router use, answer-writing use, route, and latency. It is labelled `not_independently_verified` in ordinary interactive use: a chat answer is not presented as a benchmark comparison.

The fallback record retains Method 1's SQL-generation and answer-writing usage, then adds Method 2 router usage to that same record. Its evidence includes `method2_fallback` and the router reason.

## Automated result

The focused active Method 2 suite passed **12/12** checks: registry/benchmark routing, safe SQL and independent-reference structure, router validation and safe decline, semantic answer recording, and unchanged-question fallback.

## Boundary after this phase

```text
question -> AI router -> local input validation -> approved SQL or Method 1
         -> PostgreSQL -> answer-writing AI -> structured audited outcome
```

The next phase is presentation only: replace the legacy Method 2 page with the same natural browser experience and evidence clarity as the finished Method 3 chat.
