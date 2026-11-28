# Verified answer contract v1

**Phase:** 1 — shared response contract and interaction rules  
**Status:** initial design for review

Every method ultimately produces the same answer envelope after its database
result has been verified:

```json
{
  "answer_type": "fact | table | comparison | trend | exception | decision_support",
  "headline": "Human-readable answer headline",
  "summary": "Short explanation based only on verified values",
  "data": {
    "columns": [],
    "rows": [],
    "series": []
  },
  "insight": {
    "text": "Optional supported insight",
    "basis": "comparison | trend | threshold | concentration | none",
    "caveat": "Optional limitation"
  },
  "display": {
    "component": "kpi | prose | table | chart | comparison | exception",
    "typing": true
  },
  "evidence": {
    "status": "verified | pending | rejected",
    "source_sql": "...",
    "scope": "...",
    "generated_at": "..."
  }
}
```

## Progressive typing rule

The interface may reveal `headline`, `summary`, and supported `insight.text`
progressively, one short chunk at a time. It must not pretend to type while a
query is still running, and it must show a clear loading state first. Structured
data is rendered as soon as it is available; tables and charts are not converted
into a wall of typed text.

## Insight rule

An answer is required for every successful question. An insight is optional and
must name the evidence basis. A simple total should normally remain a fact; a
comparison, trend, or threshold result may support an insight. The composer may
state what the data shows and what would be useful to examine next, but may not
invent causes or certainty that the result does not establish.

## Non-negotiable evidence boundary

The answer layer cannot edit the database result, SQL, answer key, or validation
status. The admin view must retain the raw SQL and result behind the polished
answer.
