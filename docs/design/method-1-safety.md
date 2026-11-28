# Method 1 SQL safety boundary

Phase 4 has two protections before any model-generated SQL can run:

1. `method1/sql_safety.py` conservatively permits only one `SELECT` or
   `WITH ... SELECT` statement. It rejects comments, multiple statements,
   writes, DDL, privilege changes, transaction/control commands, and
   `SELECT ... INTO`.
2. PostgreSQL uses the dedicated `method1_reader` role. It is `NOLOGIN`, has
   `SELECT` on the public tables, and cannot create or write database objects.
   The local app uses `SET ROLE method1_reader` for its health/read path.

Rejected SQL is not sent to PostgreSQL. A rejected or failed run will be
recorded as a failure once the audit layer is implemented.
