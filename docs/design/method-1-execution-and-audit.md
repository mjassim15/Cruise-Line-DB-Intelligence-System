# Method 1 execution and audit boundary

Phase 5 adds the one-attempt runner and local audit store.

For a run, the provider-neutral client returns model SQL and usage metadata.
The runner validates the SQL, executes only an approved statement through the
`method1_reader` PostgreSQL role, and writes a durable record to the ignored
SQLite audit database at `data/local/method1_audit.sqlite3`.

Recorded outcomes distinguish `success`, `model_error`, `rejected_sql`, and
`database_error`. Each record includes the question, SQL, model/provider,
input/output tokens, estimated cost, timing, result or error, and session ID.

The OpenRouter adapter is present but does not run until a caller explicitly
invokes it with a configured local API key. Tests use a controlled fake model,
so Phase 5 verification does not spend credits.
