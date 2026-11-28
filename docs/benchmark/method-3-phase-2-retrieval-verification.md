# Method 3 Phase 2 — retrieval and fallback verification

**Run date:** 2026-08-17  
**Status:** passed

- Local `all-MiniLM-L6-v2` retrieval selected the intended card/template for 90 approved canonical questions and rewordings.
- Three deliberate causal, forecast, or unavailable-scope questions declined safely for Method 1 fallback.
- Fixed-card eligibility now requires every fixed fact to be explicit in the question; template values must pass the real snapshot allow-list.
- A mismatched ship/voyage combination is refused before SQL execution.
- A live T01 card hit ran approved PostgreSQL SQL, then the answer-writing AI. Its SQL-writing usage was zero tokens and $0; the answer call used 227 input tokens and cost $0.00003176.
- Full local regression suite: 39/39 tests passed.

No card hit calls the SQL-writing AI. A declined match preserves the original question and enters the existing Method 1 path.
