# 100-question evaluation setup — frozen before execution

**Question bank:** `100-question-evaluation-bank.md`  
**Independent answer keys and route labels:** `100-question-answer-keys.json`

## What is frozen

- Exact wording for Q001–Q100.
- One independently authored, read-only PostgreSQL fact-table reference query
  and headed expected result for every question.
- Expected route label for Method 2: `semantic_hit` or `method1_fallback`.
- Expected route label for Method 3: `card_hit` or `method1_fallback`.

The answer-key builder does not call any of the three methods, an AI model, a
router, or retrieval. It directly ran all 100 reference queries against the
synthetic PostgreSQL snapshot. All 100 were SQL-safe and returned non-empty,
headed result sets.

## Expected route mix

| Method | Expected own-mechanism hits | Expected Method 1 fallbacks |
| --- | ---: | ---: |
| Method 2 | 46 | 54 |
| Method 3 | 61 | 39 |

These are pre-run expectations, not scoring adjustments. Method 3's value was
measured using its actual deterministic local matcher on the final frozen
wording; see `100-question-pre-evaluation-audit.md`. During the evaluation,
actual route is recorded separately. A route that differs from its expectation
is evidence about coverage or routing quality; database-result correctness is
still scored independently against the same answer key.

## Next execution rule

Run each method once per frozen question. Do not change question wording, keys,
route labels, prompts, cards, recipes, or thresholds after observing results.
