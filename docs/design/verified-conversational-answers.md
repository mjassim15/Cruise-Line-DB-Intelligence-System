# Verified conversational answers and insights

**Status:** proposed cross-build direction  
**Recorded:** 2026-08-15

## Why this is needed

The Method 1 pilot currently displays the database result as a raw scalar or
table. That is intentional for the benchmark: the pilot measures whether the
model wrote SQL that produces the independently verified answer. It is not yet
the end-user answer experience.

Returning only a number would make the product little more than a SQL console.
The product layer should explain verified results in useful business language
while preserving the technical evidence underneath.

## Proposed universal pipeline

1. The model interprets the question and writes SQL.
2. The safety validator approves or rejects the SQL.
3. Read-only PostgreSQL executes the approved SQL.
4. The application packages the verified result, question, SQL, scope, and
   business definitions for an answer-composition step.
5. The answer-composition step returns a constrained response object rather
   than arbitrary HTML.
6. The UI renders the response as narrative, KPI, table, chart, comparison, or
   exception card as appropriate.

The model may explain facts, but it must not invent or alter them. The raw SQL,
database result, validation status, and timestamp remain available for admin
review.

## Response contract (initial proposal)

```json
{
  "answer": "Total onboard revenue was $882,560.16.",
  "format": "kpi",
  "insight": "This establishes the overall revenue baseline.",
  "table": null,
  "chart": null,
  "confidence": "verified",
  "source_sql": "..."
}
```

Every question should have an answer. An insight is optional and should only be
shown when the result supports a useful conclusion. Candidate response types
are fact, comparison, trend, exception, and decision support.

## Governance boundary

Leadership does not need to rely on uncontrolled prose. Insight cards can carry
the metric definition, comparison period, threshold, source query, freshness,
and validation status. This keeps the answer conversational for the reader but
auditable for the admin.

This is a design direction, not yet an implementation or a locked model choice.
