"""Small, dependency-free environment configuration loader."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """Load simple KEY=VALUE entries without printing or exposing secrets."""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    database: str
    database_user: str
    database_role: str
    database_host: str
    database_port: str
    psql_bin: str
    openrouter_api_key: str
    openrouter_model: str
    audit_path: str

    @property
    def has_openrouter_key(self) -> bool:
        return bool(self.openrouter_api_key)


def load_settings(project_root: Path | None = None) -> Settings:
    root = project_root or Path(__file__).resolve().parents[1]
    _load_dotenv(root / ".env")
    return Settings(
        host=os.getenv("METHOD1_HOST", "127.0.0.1"),
        port=int(os.getenv("METHOD1_PORT", "8000")),
        database=os.getenv("DATABASE", "cruise_intelligence"),
        database_user=os.getenv("DATABASE_USER", ""),
        database_role=os.getenv("DATABASE_ROLE", "method1_reader"),
        database_host=os.getenv("DATABASE_HOST", ""),
        database_port=os.getenv("DATABASE_PORT", ""),
        psql_bin=os.getenv("PSQL_BIN", "/opt/homebrew/opt/postgresql@17/bin/psql"),
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),
        openrouter_model=os.getenv("OPENROUTER_MODEL", "openai/gpt-oss-20b"),
        audit_path=os.getenv("METHOD1_AUDIT_PATH", str(root / "data/local/method1_audit.sqlite3")),
    )
