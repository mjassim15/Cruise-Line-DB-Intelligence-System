"""Live Method 2 pipeline: AI-routed recipe or visible Method 1 fallback."""

from __future__ import annotations

import time
import json
from dataclasses import dataclass

from method1.answer_prompt import build_answer_prompt
from method1.audit import AuditRecord, AuditStore
from method1.model_client import ModelClientError, ModelResponse
from method1.runner import RunOutcome, execute_read_only, run_once
from method1.scope import scope_clarification
from method1.sql_safety import validate_sql

from .active_router import ActiveRouteDecision, ActiveRouterUsage, route_question
from .semantic_sql import render_sql


DEFINITION_VERSION = "method2-active-v1"


@dataclass(frozen=True)
class Method2Outcome:
    route: str
    status: str
    outcome: RunOutcome
    decision: ActiveRouteDecision
    router_usage: ActiveRouterUsage
    fallback_reason: str | None = None


def run_method2(settings, audit: AuditStore, question_id: str, question: str, session_id: str,
                router_client, answer_client=None, method1_client=None) -> Method2Outcome:
    """Run a verified recipe hit, or pass the untouched question to Method 1."""
    started = time.monotonic()
    answer_client = answer_client or router_client
    method1_client = method1_client or router_client
    clarification = scope_clarification(question)
    if clarification:
        run_id = audit.record(AuditRecord(question_id, question, session_id, "clarification", error=clarification,
                                           elapsed_ms=int((time.monotonic() - started) * 1000), route="scope_guard",
                                           fallback_reason="impossible voyage count"))
        decision = ActiveRouteDecision(question, "clarification", reason="Shared voyage-scope guard")
        return Method2Outcome("scope_guard", "clarification", RunOutcome("clarification", run_id, error=clarification), decision, ActiveRouterUsage(), "impossible voyage count")

    decision, router_usage = route_question(question, router_client)
    if decision.route != "semantic_hit":
        fallback = run_once(settings, audit, question_id, question, session_id, method1_client, answer_client)
        audit.update_method3_metadata(fallback.audit_run_id, route="method2_fallback", fallback_reason=decision.reason)
        audit.update_route(fallback.audit_run_id, route="method2_fallback", metric=None, definition_version=DEFINITION_VERSION)
        audit.add_usage(fallback.audit_run_id, input_tokens=router_usage.input_tokens,
                        output_tokens=router_usage.output_tokens, estimated_cost=router_usage.estimated_cost)
        return Method2Outcome("method2_fallback", fallback.status, fallback, decision, router_usage, decision.reason)

    try:
        sql = render_sql(decision.recipe_key or "", decision.inputs or {})
        validation = validate_sql(sql)
        if not validation.allowed:
            raise RuntimeError(f"approved recipe failed SQL safety: {validation.reason}")
        result = execute_read_only(settings, validation.statement)
    except Exception as exc:
        elapsed = int((time.monotonic() - started) * 1000)
        run_id = audit.record(AuditRecord(question_id, question, session_id, "database_error", error=str(exc),
                                           model=f"recipe:{decision.recipe_key}", provider="semantic-router",
                                           input_tokens=router_usage.input_tokens, output_tokens=router_usage.output_tokens,
                                           estimated_cost=router_usage.estimated_cost, elapsed_ms=elapsed,
                                           route="method2_semantic_hit", metric=decision.recipe_key,
                                           definition_version=DEFINITION_VERSION, verification_status="not_independently_verified"))
        return Method2Outcome("method2_semantic_hit", "database_error", RunOutcome("database_error", run_id, error=str(exc)), decision, router_usage)

    answer_response: ModelResponse | None = None
    try:
        answer_response = answer_client.generate_text(build_answer_prompt(question, result))
        answer, status, error = answer_response.sql, "success", None
    except (ModelClientError, ValueError) as exc:
        answer, status, error = None, "answer_error", f"answer-writing AI failed: {exc}"
    elapsed = int((time.monotonic() - started) * 1000)
    run_id = audit.record(AuditRecord(
        question_id, question, session_id, status, sql=validation.statement, result=result.raw_text,
        result_columns=result.columns, result_rows=result.rows, error=error,
        model=f"recipe:{decision.recipe_key}", provider="semantic-router",
        input_tokens=router_usage.input_tokens, output_tokens=router_usage.output_tokens,
        estimated_cost=router_usage.estimated_cost, elapsed_ms=elapsed, answer_text=answer,
        answer_source="answer_ai" if answer_response else None,
        answer_model=answer_response.model if answer_response else None,
        answer_input_tokens=answer_response.input_tokens if answer_response else None,
        answer_output_tokens=answer_response.output_tokens if answer_response else None,
        answer_estimated_cost=answer_response.estimated_cost if answer_response else None,
        answer_error=error if status == "answer_error" else None, route="method2_semantic_hit",
        metric=decision.recipe_key, definition_version=DEFINITION_VERSION,
        verification_status="not_independently_verified",
        semantic_inputs_json=json.dumps(decision.inputs, sort_keys=True),
    ))
    return Method2Outcome("method2_semantic_hit", status, RunOutcome(status, run_id, answer=answer, error=error, result=result), decision, router_usage)
