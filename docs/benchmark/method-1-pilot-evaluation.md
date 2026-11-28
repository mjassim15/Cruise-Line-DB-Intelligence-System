# Method 1 pilot evaluation

**Pilot session:** `pilot-4b514c9e8e76`  
**Coverage:** 30 runs — 10 fixed questions × 3 models  
**Evaluation source:** independently verified PostgreSQL answer key from Phase 1
**MVP selection:** `openai/gpt-oss-20b` selected for the Method 1 MVP on 2026-08-16

## Summary

| Model | Successful executions | Answer-key matches | Pending review | Rejected SQL | Input tokens | Output tokens | Estimated cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| `openai/gpt-oss-20b` | 10/10 | 10/10 | 0 | 0 | 7,218 | 3,126 | $0.000648 |
| `openai/gpt-oss-120b` | 10/10 | 9/10 | 1 | 0 | 7,193 | 3,090 | $0.001098 |
| `qwen/qwen3-coder-30b-a3b-instruct` | 7/10 | 7/10 | 0 | 3 | 6,712 | 1,171 | $0.000791 |

The answer-key match check accepts normal numeric precision differences (for
example, an unrounded average that rounds to the verified two-decimal answer).
It does not repair SQL or infer an answer from a failed run.

## Interpretation

- `gpt-oss-20b` produced the strongest pilot result in this run: every question executed and matched the reference values.
- `gpt-oss-120b` executed every question, but one result needs review against the answer key.
- Qwen used fewer output tokens, but three questions were rejected by the safety validator, so its usable answer rate was lower.

`gpt-oss-20b` is selected for the Method 1 MVP. The selection is based on this
small synthetic benchmark and is not a production claim; it can be revisited
after the cross-method comparison.
