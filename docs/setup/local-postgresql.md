# Local PostgreSQL Setup

**Installed:** 2026-08-15  
**Version:** PostgreSQL 17.11 (Homebrew, Apple Silicon)  
**Status:** running locally and set to start at sign-in.

## What exists now

- PostgreSQL server software is installed.
- A blank local PostgreSQL cluster exists outside this repository at `/opt/homebrew/var/postgresql@17`.
- No Cruise Intelligence project database, tables, or synthetic data have been created yet.

## Connect when building begins

```sh
/opt/homebrew/opt/postgresql@17/bin/psql -d postgres
```

The next implementation action will be to create a dedicated project database, then create Schema V1 inside it.
