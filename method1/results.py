"""Structured database results shared by every answer path."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass


@dataclass(frozen=True)
class QueryResult:
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]

    @property
    def raw_text(self) -> str:
        return "\n".join("|".join(row) for row in self.rows)

    def as_dict(self) -> dict[str, list]:
        return {"columns": list(self.columns), "rows": [list(row) for row in self.rows]}


def parse_psql_csv(payload: str) -> QueryResult:
    """Parse psql --csv output without guessing display headers."""
    reader = csv.reader(io.StringIO(payload))
    records = list(reader)
    if not records:
        return QueryResult((), ())
    return QueryResult(tuple(records[0]), tuple(tuple(row) for row in records[1:]))
