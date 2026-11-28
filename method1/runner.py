"""One-attempt benchmark execution and audit recording."""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass

from .answer_prompt import build_answer_prompt
from .audit import AuditRecord, AuditStore
from .config import Settings
from .model_client import ModelClientError, ModelResponse
from .prompt import build_sql_prompt
from .results import QueryResult, parse_psql_csv
from .scope import scope_clarification
from .sql_safety import validate_sql


@dataclass(frozen=True)
class RunOutcome:
    status: str
    audit_run_id: int
    answer: str | None = None
    error: str | None = None
    result: QueryResult | None = None


def execute_read_only(settings: Settings, sql: str) -> QueryResult:
    command = [settings.psql_bin, "-d", settings.database, "-q", "--csv", "-P", "footer=off", "-P", "pager=off", "-c"]
    if settings.database_user:
        command[1:1] = ["-U", settings.database_user]
    if settings.database_host:
        command[1:1] = ["-h", settings.database_host]
    if settings.database_port:
        command[1:1] = ["-p", settings.database_port]
    protected_sql = f"SET ROLE {settings.database_role}; {sql}"
    result = subprocess.run(command + [protected_sql], capture_output=True, text=True, timeout=30, check=False)
    if result.returncode != 0:
        message = result.stderr.strip().splitlines()[-1] if result.stderr.strip() else "database query failed"
        raise RuntimeError(message[:240])
    return parse_psql_csv(result.stdout)


def run_once(settings: Settings, audit: AuditStore, question_id: str, question: str,
             session_id: str, client, answer_client=None) -> RunOutcome:
    """Run exactly one SQL-writing attempt, then explain its actual DB result.

    `answer_client` defaults to the SQL client so the configured model can be
    used twice while still producing separately audited calls.
    """
    started = time.monotonic()
    answer_client = answer_client or client
    clarification = scope_clarification(question)
    if clarification:
        elapsed = int((time.monotonic() - started) * 1000)
        run_id = audit.record(AuditRecord(question_id, question, session_id, "clarification",
                                           error=clarification, elapsed_ms=elapsed,
                                           route="scope_guard"))
        return RunOutcome("clarification", run_id, error=clarification)
    prompt = build_sql_prompt(question)
    response: ModelResponse | None = None
    try:
        response = client.generate(prompt)
    except ModelClientError as exc:
        elapsed = int((time.monotonic() - started) * 1000)
        run_id = audit.record(AuditRecord(question_id, question, session_id, "model_error", error=str(exc), elapsed_ms=elapsed))
        return RunOutcome("model_error", run_id, error=str(exc))

    validation = validate_sql(response.sql)
    if not validation.allowed:
        elapsed = int((time.monotonic() - started) * 1000)
        run_id = audit.record(AuditRecord(
            question_id, question, session_id, "rejected_sql", sql=response.sql,
            error=validation.reason, model=response.model, provider=response.provider,
            input_tokens=response.input_tokens, output_tokens=response.output_tokens,
            estimated_cost=response.estimated_cost, elapsed_ms=elapsed,
        ))
        return RunOutcome("rejected_sql", run_id, error=validation.reason)

    try:
        result = execute_read_only(settings, validation.statement)
    except (OSError, subprocess.TimeoutExpired, RuntimeError) as exc:
        answer, result, status, error = None, None, "database_error", str(exc)
        elapsed = int((time.monotonic() - started) * 1000)
        run_id = audit.record(AuditRecord(
            question_id, question, session_id, status, sql=validation.statement,
            result=None, error=error, model=response.model, provider=response.provider,
            input_tokens=response.input_tokens, output_tokens=response.output_tokens,
            estimated_cost=response.estimated_cost, elapsed_ms=elapsed,
        ))
        return RunOutcome(status, run_id, answer=answer, error=error, result=result)

    answer_response: ModelResponse | None = None
    try:
        answer_response = answer_client.generate_text(build_answer_prompt(question, result))
        answer = answer_response.sql
        status, error = "success", None
    except (ModelClientError, ValueError) as exc:
        answer = None
        status, error = "answer_error", f"answer-writing AI failed: {exc}"
    elapsed = int((time.monotonic() - started) * 1000)
    run_id = audit.record(AuditRecord(
        question_id, question, session_id, status, sql=validation.statement,
        result=result.raw_text, result_columns=result.columns if result else (), result_rows=result.rows if result else (),
        error=error, model=response.model, provider=response.provider,
        input_tokens=response.input_tokens, output_tokens=response.output_tokens,
        estimated_cost=response.estimated_cost, elapsed_ms=elapsed,
        answer_text=answer, answer_source="answer_ai" if answer_response else None,
        answer_valid=None, answer_model=answer_response.model if answer_response else None,
        answer_input_tokens=answer_response.input_tokens if answer_response else None,
        answer_output_tokens=answer_response.output_tokens if answer_response else None,
        answer_estimated_cost=answer_response.estimated_cost if answer_response else None,
        answer_error=error if status == "answer_error" else None,
    ))
    return RunOutcome(status, run_id, answer=answer, error=error, result=result)
