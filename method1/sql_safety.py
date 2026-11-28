"""Conservative pre-execution checks for model-generated PostgreSQL SQL."""

from __future__ import annotations

import re
from dataclasses import dataclass


_DANGEROUS_WORDS = re.compile(
    r"\b(?:INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|GRANT|REVOKE|"
    r"VACUUM|ANALYZE|REINDEX|COPY|CALL|DO|EXECUTE|PREPARE|DEALLOCATE|SET|RESET|"
    r"SHOW|LISTEN|NOTIFY|LOCK|SECURITY|LOAD|INTO)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SqlValidation:
    allowed: bool
    statement: str
    reason: str | None = None


def validate_sql(sql: str) -> SqlValidation:
    statement = sql.strip()
    if not statement:
        return SqlValidation(False, statement, "empty SQL")
    if "--" in statement or "/*" in statement or "*/" in statement:
        return SqlValidation(False, statement, "SQL comments are not allowed")
    if ";" in statement.rstrip(";"):
        return SqlValidation(False, statement, "multiple SQL statements are not allowed")
    statement = statement.rstrip(";").strip()
    if not re.match(r"^(SELECT|WITH)\b", statement, re.IGNORECASE):
        return SqlValidation(False, statement, "only SELECT or WITH queries are allowed")
    if not re.search(r"\bSELECT\b", statement, re.IGNORECASE):
        return SqlValidation(False, statement, "WITH query must contain a SELECT")
    match = _DANGEROUS_WORDS.search(statement)
    if match:
        return SqlValidation(False, statement, f"keyword '{match.group(0).upper()}' is not allowed")
    return SqlValidation(True, statement)
