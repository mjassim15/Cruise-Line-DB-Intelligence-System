#!/usr/bin/env bash
set -euo pipefail
PG_BIN="${PG_BIN:-/opt/homebrew/opt/postgresql@17/bin}"
DATABASE="${DATABASE:-cruise_intelligence}"
"${PG_BIN}/psql" -d "${DATABASE}" -v ON_ERROR_STOP=1 -f db/validation.sql
