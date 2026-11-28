# Method 1 benchmark — locked design

## Purpose

Measure the baseline cost and quality of **pure Text-to-SQL** on the same fixed questions later used by the semantic and retrieval methods.

This is a benchmark application, not a production client-data deployment.

## What happens for one benchmark question

```text
fixed English question
        ↓
cloud model receives question + schema/relationship map
        ↓
model writes one fresh read-only PostgreSQL query
        ↓
local PostgreSQL executes it
        ↓
application records result, tokens, estimated cost, and elapsed time
```

The database calculates the answer. The model writes the query; it does not receive all database rows.

## Locked boundaries

- No saved question-to-SQL cards.
- No named business-metric recipes.
- No automatic retrieval of past examples.
- One model attempt per benchmark question; a failed query is recorded, not silently repaired.
- No human approval pause in benchmark mode.
- PostgreSQL is protected by a dedicated read-only application account.
- The interface records a persistent audit trail. A visible **reset meter** starts a new test session; it does not delete prior records.

## What the app records

For every run: question, generated SQL, database result, provider-reported input/output tokens, estimated model cost, elapsed time, success/failure, and test-session identifier.

For fixed reference questions only: the app or review process compares the result with a separately verified PostgreSQL answer key. Correctness is not guessed by the model.

## Interface

A small local web page. It should show the answer and the current session's total tokens and estimated cost. SQL can be available as an audit detail; reading SQL is not required to operate the benchmark.

## Model boundary

The application uses a provider-neutral cloud-model adapter. The weekend model can be a hosted open-weight model. Later, the same adapter can point to an organization-hosted open-weight model running on its own server.

The specific provider/model and numerical spend cap are configuration choices, not architecture changes.
