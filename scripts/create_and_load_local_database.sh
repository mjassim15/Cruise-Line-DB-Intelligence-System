#!/usr/bin/env bash
set -euo pipefail
PG_BIN="${PG_BIN:-/opt/homebrew/opt/postgresql@17/bin}"
DATABASE="${DATABASE:-cruise_intelligence}"

if "${PG_BIN}/psql" -d postgres -Atqc "SELECT 1 FROM pg_database WHERE datname = '${DATABASE}'" | grep -q 1; then
  echo "Database '${DATABASE}' already exists. Nothing was changed."
  exit 1
fi
[[ -f data/local/full/ships.csv ]] || { echo "Generate local data first."; exit 1; }
"${PG_BIN}/createdb" "${DATABASE}"
"${PG_BIN}/psql" -d "${DATABASE}" -v ON_ERROR_STOP=1 -f db/schema.sql
"${PG_BIN}/psql" -d "${DATABASE}" -v ON_ERROR_STOP=1 -f db/load_local_data.sql
"${PG_BIN}/psql" -d "${DATABASE}" -v ON_ERROR_STOP=1 -f db/validation.sql
"${PG_BIN}/psql" -d "${DATABASE}" -v ON_ERROR_STOP=1 -f db/insight_checks.sql
echo "Database '${DATABASE}' is ready. Refresh TablePlus to see its tables."
