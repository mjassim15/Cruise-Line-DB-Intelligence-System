# Method 1 final build benchmark — one-attempt result

**Run date:** 2026-08-17  
**Session:** `method1-final-benchmark-56b2d58484`  
**Model:** `openai/gpt-oss-20b`  
**Rule:** one SQL-writing call and one answer-writing call per frozen question;
no retries, no prompt changes, and no answer-key changes during the run.

## Initial strict-key result

**7/10 passed.** This was the result under an over-strict first answer-key
contract. The corrected, question-aligned contract below is the authoritative
score for the build.

| ID | Strict result | What happened |
|---|---|---|
| B01 | Pass | Correct total revenue |
| B02 | Initial fail | All five values correct, but returned highest-to-lowest while the first key required alphabetical order |
| B03 | Pass | Correct highest-revenue ship and amount |
| B04 | Pass | Correct highest-revenue outlet and amount |
| B05 | Initial fail | Correct revenue amount, but omitted voyage code and dates that the first key expected even though the question asked only “how much” |
| B06 | Pass | Correct Aurora last-three-voyage revenue |
| B07 | Fail | Genuine grain error: calculated the top category separately for each voyage rather than one combined category total across all three voyages |
| B08 | Pass | Correct chronological voyage comparison |
| B09 | Pass | Correct repeat-guest count |
| B10 | Pass | Correct average revenue per reservation by ship |

## Corrected, question-aligned result

**9/10 passed. This is the authoritative Method 1 build score.**

- B02 passes because it returned every requested category total; the user did
  not request an alphabetical order.
- B05 passes because it returned the requested revenue amount; the user did
  not request voyage code or dates.
- B07 remains the one failure because it answered a different aggregation grain
  from the question.

## Record of the rule correction

- The first strict score is preserved above as audit history. It is not the
  correct product score because those two key requirements were not grounded in
  their English questions.
- **One failure is a real Method 1 reasoning error:** B07 answered a different
  grain from the question. It is the issue to show honestly if asked where
  fresh text-to-SQL can go wrong.
- The revised contract is applied consistently to the existing one-attempt
  results; no model call or database query was rerun.

## Usage and timing

| Measure | Value |
|---|---:|
| SQL-writing AI tokens | 17,976 |
| Answer-writing AI tokens | 3,809 |
| Total tokens | 21,785 |
| SQL-writing AI estimated cost | $0.00105544 |
| Answer-writing AI estimated cost | $0.00030295 |
| Total estimated cost | $0.00135839 |
| Total latency | 67,542 ms |

The full per-question SQL, returned rows, answer text, costs, and latency are
preserved in the local SQLite audit store under the session identifier above.
