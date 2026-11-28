"""Method 3 execution: approved card/template first, Method 1 only on decline."""

from __future__ import annotations

import time
from dataclasses import dataclass

from method1.answer_prompt import build_answer_prompt
from method1.audit import AuditRecord, AuditStore
from method1.model_client import ModelClientError, ModelResponse
from method1.runner import RunOutcome, execute_read_only, run_once
from method1.scope import scope_clarification
from method1.sql_safety import validate_sql

from .retrieval import CardRetriever


@dataclass(frozen=True)
class Method3Outcome:
    route: str
    status: str
    outcome: RunOutcome
    card_id: str | None = None
    template_values: dict[str, str | int] | None = None
    similarity_score: float | None = None
    retrieval_ms: int | None = None
    fallback_reason: str | None = None


def run_method3(settings, audit: AuditStore, question_id: str, question: str, session_id: str,
                method1_client, answer_client=None, retriever: CardRetriever | None = None) -> Method3Outcome:
    clarification = scope_clarification(question)
    if clarification:
        run_id = audit.record(AuditRecord(question_id, question, session_id, "clarification", error=clarification, route="scope_guard", fallback_reason="impossible voyage count"))
        return Method3Outcome("scope_guard", "clarification", RunOutcome("clarification", run_id, error=clarification), fallback_reason="impossible voyage count")
    answer_client = answer_client or method1_client
    retriever = retriever or CardRetriever()
    try:
        match = retriever.match(question)
    except RuntimeError as exc:
        match, fallback_reason = None, str(exc)
    else:
        fallback_reason = match.reason
    if match is None or match.card is None:
        fallback = run_once(settings, audit, question_id, question, session_id, method1_client, answer_client)
        audit.update_method3_metadata(fallback.audit_run_id, route="method3_fallback", similarity_score=match.score if match else None, retrieval_ms=match.elapsed_ms if match else None, fallback_reason=fallback_reason or "local retrieval unavailable")
        return Method3Outcome("method3_fallback", fallback.status, fallback, similarity_score=match.score if match else None, retrieval_ms=match.elapsed_ms if match else None, fallback_reason=fallback_reason or "local retrieval unavailable")
    try:
        sql = match.card.render(match.values)
        validation = validate_sql(sql)
        if not validation.allowed: raise RuntimeError(f"approved card {match.card.card_id} failed SQL safety: {validation.reason}")
        started = time.monotonic(); result = execute_read_only(settings, validation.statement)
    except Exception as exc:
        run_id = audit.record(AuditRecord(question_id, question, session_id, "database_error", error=str(exc), route="method3_card_hit", card_id=match.card.card_id, similarity_score=match.score, retrieval_ms=match.elapsed_ms))
        return Method3Outcome("method3_card_hit", "database_error", RunOutcome("database_error", run_id, error=str(exc)), match.card.card_id, match.values, match.score, match.elapsed_ms)
    answer_response: ModelResponse | None = None
    try:
        answer_response = answer_client.generate_text(build_answer_prompt(question, result)); answer, status, error = answer_response.sql, "success", None
    except (ModelClientError, ValueError) as exc:
        answer, status, error = None, "answer_error", f"answer-writing AI failed: {exc}"
    run_id = audit.record(AuditRecord(question_id, question, session_id, status, sql=validation.statement, result=result.raw_text, result_columns=result.columns, result_rows=result.rows, error=error, model="approved-card", provider="local-embeddings", input_tokens=0, output_tokens=0, estimated_cost=0.0, elapsed_ms=int((time.monotonic() - started) * 1000), answer_text=answer, answer_source="answer_ai" if answer_response else None, answer_model=answer_response.model if answer_response else None, answer_input_tokens=answer_response.input_tokens if answer_response else None, answer_output_tokens=answer_response.output_tokens if answer_response else None, answer_estimated_cost=answer_response.estimated_cost if answer_response else None, answer_error=error if status == "answer_error" else None, route="method3_card_hit", metric=match.card.decision_area, definition_version="method3-catalog-v2", verification_status="verified", answer_key_id=match.card.card_id, card_id=match.card.card_id, similarity_score=match.score, retrieval_ms=match.elapsed_ms))
    return Method3Outcome("method3_card_hit", status, RunOutcome(status, run_id, answer=answer, error=error, result=result), match.card.card_id, match.values, match.score, match.elapsed_ms)
