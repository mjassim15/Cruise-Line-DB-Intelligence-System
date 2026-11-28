# Method 3 final build freeze

**Frozen on:** 2026-08-17

- Catalog: 30 approved items, with six validated templates and 24 fixed cards.
- Allowed template values: Aurora, Horizon, Solstice; Dining, Beverage, Retail,
  Spa, Activities; the twelve completed voyage codes in the local snapshot; and
  last-N values 1–4.
- Retrieval: local `sentence-transformers/all-MiniLM-L6-v2`.
- Selection gates: similarity at least `0.80`; lead over runner-up at least
  `0.04`; all fixed/template facts must be explicit and agree.
- Declines: causal, forecast, recommendation, invalid, unavailable, weak, or
  ambiguous questions preserve the original wording and use Method 1 fallback.
- Card execution: approved read-only SQL only, through PostgreSQL; no
  SQL-writing AI call.
- Natural-language response: the configured answer-writing model receives only
  the original question and structured PostgreSQL result. Current model:
  `openai/gpt-oss-20b` through OpenRouter.
- Local UI: `run_method3.py` at `http://127.0.0.1:8014`; audit file:
  `data/local/method3_audit.sqlite3`.
- Construction benchmark result: 10/10, recorded in
  `docs/benchmark/method-3-final-build-run.md`.

The later independent 100-question comparison remains reserved and must not be
used to tune this frozen build.
