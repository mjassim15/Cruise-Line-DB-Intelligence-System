# Method 1 MVP challenge evaluation

**Run date:** 2026-08-16  
**Model:** `openai/gpt-oss-20b`  
**Reference:** independently executed PostgreSQL answer key

## Results

| ID | SQL execution | Fact result | Conversational answer | Notes |
|---|---|---|---|---|
| C01 | Success | Match | Model-composed | Correct ship, average, and count |
| C02 | Success | Match | Model-composed | Correct 15 ship/category percentages |
| C03 | Success | Match | Safe fallback | Verified rows preserved; fallback used when prose did not pass validation |
| C04 | Success | Match | Safe fallback / pending composition record | Verified tier metrics; answer layer remains factual |
| C05 | Success | Match | Safe fallback | Verified highest/lowest categories and gaps |

## Interpretation

The important MVP result is that the fact layer remains independently verifiable
even when the language layer falls back. The model is useful for prose when its
claims pass validation, but it is not allowed to become the answer key.

The current MVP model selection is `openai/gpt-oss-20b`, based on the original
30-run pilot (10/10 answer-key matches and 10/10 successful executions) plus the
challenge run. This is a sandbox decision, not a production claim.
