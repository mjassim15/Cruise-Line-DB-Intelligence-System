"""Persistent local audit records for benchmark runs."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class AuditRecord:
    question_id: str
    question: str
    session_id: str
    status: str
    sql: str | None = None
    result: str | None = None
    result_columns: tuple[str, ...] = ()
    result_rows: tuple[tuple[str, ...], ...] = ()
    error: str | None = None
    model: str | None = None
    provider: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_cost: float | None = None
    elapsed_ms: int | None = None
    answer_text: str | None = None
    answer_source: str | None = None
    answer_valid: bool | None = None
    answer_model: str | None = None
    answer_input_tokens: int | None = None
    answer_output_tokens: int | None = None
    answer_estimated_cost: float | None = None
    answer_error: str | None = None
    route: str | None = None
    metric: str | None = None
    definition_version: str | None = None
    verification_status: str | None = None
    answer_key_id: str | None = None
    card_id: str | None = None
    similarity_score: float | None = None
    retrieval_ms: int | None = None
    fallback_reason: str | None = None
    semantic_inputs_json: str | None = None


class AuditStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS benchmark_runs (
                    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    question_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    sql TEXT,
                    result TEXT,
                    result_columns_json TEXT,
                    result_rows_json TEXT,
                    error TEXT,
                    model TEXT,
                    provider TEXT,
                    input_tokens INTEGER,
                    output_tokens INTEGER,
                    estimated_cost REAL,
                    elapsed_ms INTEGER,
                    answer_text TEXT,
                    answer_source TEXT,
                    answer_valid INTEGER,
                    answer_model TEXT,
                    answer_input_tokens INTEGER,
                    answer_output_tokens INTEGER,
                    answer_estimated_cost REAL,
                    answer_error TEXT,
                    route TEXT,
                    metric TEXT,
                    definition_version TEXT,
                    verification_status TEXT,
                    answer_key_id TEXT,
                    card_id TEXT,
                    similarity_score REAL,
                    retrieval_ms INTEGER,
                    fallback_reason TEXT,
                    semantic_inputs_json TEXT
                )"""
            )
            for column, definition in (
                ("answer_text", "TEXT"), ("answer_source", "TEXT"), ("answer_valid", "INTEGER"),
                ("answer_model", "TEXT"), ("answer_input_tokens", "INTEGER"),
                ("answer_output_tokens", "INTEGER"), ("answer_estimated_cost", "REAL"),
                ("answer_error", "TEXT"), ("route", "TEXT"), ("metric", "TEXT"),
                ("definition_version", "TEXT"),
                ("result_columns_json", "TEXT"), ("result_rows_json", "TEXT"),
                ("verification_status", "TEXT"), ("answer_key_id", "TEXT"),
                ("card_id", "TEXT"), ("similarity_score", "REAL"),
                ("retrieval_ms", "INTEGER"), ("fallback_reason", "TEXT"),
                ("semantic_inputs_json", "TEXT"),
            ):
                try:
                    connection.execute(f"ALTER TABLE benchmark_runs ADD COLUMN {column} {definition}")
                except sqlite3.OperationalError:
                    pass

    def record(self, item: AuditRecord) -> int:
        with sqlite3.connect(self.path) as connection:
            cursor = connection.execute(
                """INSERT INTO benchmark_runs
                (created_at, question_id, question, session_id, status, sql,
                 result, result_columns_json, result_rows_json, error, model, provider, input_tokens, output_tokens,
                 estimated_cost, elapsed_ms, answer_text, answer_source, answer_valid,
                 answer_model, answer_input_tokens, answer_output_tokens,
                 answer_estimated_cost, answer_error, route, metric, definition_version,
                 verification_status, answer_key_id, card_id, similarity_score, retrieval_ms, fallback_reason, semantic_inputs_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    datetime.now(timezone.utc).isoformat(), item.question_id,
                    item.question, item.session_id, item.status, item.sql,
                    item.result, json.dumps(item.result_columns), json.dumps(item.result_rows), item.error, item.model, item.provider,
                    item.input_tokens, item.output_tokens, item.estimated_cost,
                    item.elapsed_ms, item.answer_text, item.answer_source,
                    int(item.answer_valid) if item.answer_valid is not None else None,
                    item.answer_model, item.answer_input_tokens, item.answer_output_tokens,
                    item.answer_estimated_cost, item.answer_error, item.route, item.metric,
                    item.definition_version, item.verification_status, item.answer_key_id,
                    item.card_id, item.similarity_score, item.retrieval_ms, item.fallback_reason,
                    item.semantic_inputs_json,
                ),
            )
            return int(cursor.lastrowid)

    def update_answer(self, run_id: int, *, text: str, source: str, valid: bool,
                      model: str | None = None, input_tokens: int | None = None,
                      output_tokens: int | None = None, estimated_cost: float | None = None,
                      error: str | None = None) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """UPDATE benchmark_runs SET answer_text=?, answer_source=?, answer_valid=?,
                   answer_model=?, answer_input_tokens=?, answer_output_tokens=?,
                   answer_estimated_cost=?, answer_error=? WHERE run_id=?""",
                (text, source, int(valid), model, input_tokens, output_tokens, estimated_cost, error, run_id),
            )

    def update_route(self, run_id: int, *, route: str, metric: str | None = None,
                     definition_version: str | None = None) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                "UPDATE benchmark_runs SET route=?, metric=?, definition_version=? WHERE run_id=?",
                (route, metric, definition_version, run_id),
            )

    def update_method3_metadata(self, run_id: int, *, route: str, verification_status: str | None = None,
                                answer_key_id: str | None = None, card_id: str | None = None,
                                similarity_score: float | None = None, retrieval_ms: int | None = None,
                                fallback_reason: str | None = None) -> None:
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """UPDATE benchmark_runs SET route=?, verification_status=?, answer_key_id=?, card_id=?,
                   similarity_score=?, retrieval_ms=?, fallback_reason=? WHERE run_id=?""",
                (route, verification_status, answer_key_id, card_id, similarity_score,
                 retrieval_ms, fallback_reason, run_id),
            )

    def update_verification(self, run_id: int, *, status: str, answer_key_id: str) -> None:
        """Attach an answer-key result without implying a Method 2/3 route."""
        with sqlite3.connect(self.path) as connection:
            connection.execute("UPDATE benchmark_runs SET verification_status=?, answer_key_id=? WHERE run_id=?", (status, answer_key_id, run_id))

    def add_usage(self, run_id: int, *, input_tokens: int = 0,
                  output_tokens: int = 0, estimated_cost: float = 0.0) -> None:
        """Add router usage to an existing fallback audit row."""
        with sqlite3.connect(self.path) as connection:
            connection.execute(
                """UPDATE benchmark_runs SET input_tokens=COALESCE(input_tokens,0)+?,
                   output_tokens=COALESCE(output_tokens,0)+?,
                   estimated_cost=COALESCE(estimated_cost,0)+? WHERE run_id=?""",
                (input_tokens, output_tokens, estimated_cost, run_id),
            )

    def session_totals(self, session_id: str) -> dict[str, float | int]:
        with sqlite3.connect(self.path) as connection:
            row = connection.execute(
                """SELECT COUNT(*), COALESCE(SUM(input_tokens), 0),
                          COALESCE(SUM(output_tokens), 0),
                          COALESCE(SUM(estimated_cost), 0),
                          COALESCE(SUM(answer_input_tokens), 0),
                          COALESCE(SUM(answer_output_tokens), 0),
                          COALESCE(SUM(answer_estimated_cost), 0)
                   FROM benchmark_runs WHERE session_id = ?""",
                (session_id,),
            ).fetchone()
        return {"runs": row[0], "input_tokens": row[1] + row[4], "output_tokens": row[2] + row[5], "estimated_cost": row[3] + row[6]}

    def all_records(self) -> list[dict]:
        with sqlite3.connect(self.path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute("SELECT * FROM benchmark_runs ORDER BY run_id").fetchall()
        return [dict(row) for row in rows]
