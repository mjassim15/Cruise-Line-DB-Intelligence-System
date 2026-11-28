"""Read-only PostgreSQL health checks for the local foundation."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass

from .config import Settings


@dataclass(frozen=True)
class DatabaseHealth:
    ok: bool
    database: str
    user: str | None = None
    error: str | None = None


def check_database(settings: Settings) -> DatabaseHealth:
    sql = "SELECT current_database(), current_user;"
    if settings.database_role:
        sql = f"SET ROLE {settings.database_role}; {sql}"
    command = [settings.psql_bin, "-d", settings.database, "-Atqc", sql]
    if settings.database_user:
        command[1:1] = ["-U", settings.database_user]
    if settings.database_host:
        command[1:1] = ["-h", settings.database_host]
    if settings.database_port:
        command[1:1] = ["-p", settings.database_port]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return DatabaseHealth(False, settings.database, error=type(exc).__name__)
    if result.returncode != 0:
        # Return a useful category, never connection secrets or environment values.
        error = result.stderr.strip().splitlines()[-1] if result.stderr.strip() else "psql exited with an error"
        return DatabaseHealth(False, settings.database, error=error[:240])
    parts = result.stdout.strip().split("|", 1)
    return DatabaseHealth(True, parts[0], parts[1] if len(parts) == 2 else None)
