# Method 3 Phase 3 — local chat UI verification

**Run date:** 2026-08-17  
**Status:** passed

- Added a separate local Method 3 app at `http://127.0.0.1:8014` via `run_method3.py`; Method 1 remains separate and unchanged.
- The chat has multiline input, Enter-to-send, Shift+Enter newline, loading/disabled-send behavior, errors, New chat, tables, responsive layout, and evidence drawers.
- Session counters show questions, card hits, fallbacks, tokens, and cost.
- Browser card-hit walkthrough: T01 returned `$882,560.16`, headed result table, route/card evidence, and zero SQL-writing cost.
- Browser fallback walkthrough: causal Aurora question visibly used Method 1 fallback; evidence showed fallback reason, SQL, raw rows, separate AI costs, and latency.
- New chat reset only the visible session counters; earlier audit data remained preserved.
- At a 390px viewport, page `scrollWidth` equaled `clientWidth` (390); composer controls remained visible.
- Full regression suite: 41/41 tests passed.
