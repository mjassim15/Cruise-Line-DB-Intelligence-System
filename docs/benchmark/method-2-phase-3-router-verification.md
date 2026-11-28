# Method 2 Phase 3 — AI router verification

**Completed:** 2026-08-17  
**Model role:** choose a recipe and typed inputs only; never write SQL.

## Result

| Gate | Result |
| --- | --- |
| Controlled router/validation tests | 4 / 4 passed |
| Active-registry and SQL compiler regression tests | 10 / 10 passed |
| Live configured-router canonical benchmark questions | 10 / 10 intended semantic hits |
| Live configured-router approved rewordings | 10 / 10 intended semantic hits |

The live acceptance check used the ten frozen questions plus one non-identical
approved rewording for each question family. It asserted the exact recipe key
and validated input object, not merely that the router returned a success.

## Router contract

The router receives a compact, non-SQL catalog of the four approved recipes.
It must return exactly:

```json
{"recipe":"onboard_revenue","inputs":{"ship":"Aurora","voyage_window":"last_n_completed","voyage_count":3,"view":"total"},"confidence":0.95}
```

Local code then checks the recipe, every input, all cross-field rules, and the
N=1–4 boundary. Invalid JSON, unknown recipe, missing required input,
unsupported view, ambiguous selection, and router outage all become visible
Method 1 fallback. The original user question remains unchanged for fallback.

## Boundary after this phase

The AI can now interpret a supported question into a verified calculation
choice. It still does not write SQL. The next phase will connect this route to
the natural-language answer step, audit evidence, and usable Method 2 chat UI.
