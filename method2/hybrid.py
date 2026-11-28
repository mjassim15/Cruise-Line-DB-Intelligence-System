"""Phase 5: semantic-first routing with controlled Method 1 fallback."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from method1.audit import AuditStore
from method1.runner import RunOutcome, run_once
from method2.executor import SemanticExecution, execute_semantic
from method2.matcher import StructuredRequest, match_question, validate_request
from method2.recipes import RECIPE_MAP
from method2.router import RouterUsage, route as ai_route


@dataclass(frozen=True)
class HybridOutcome:
    route: str
    status: str
    question: str
    request: StructuredRequest
    semantic: SemanticExecution | None = None
    fallback: RunOutcome | None = None
    error: str | None = None
    router_usage: RouterUsage = RouterUsage()


def run_hybrid(settings, audit: AuditStore, question_id: str, question: str,
               session_id: str, model_client=None) -> HybridOutcome:
    router_usage = RouterUsage()
    if model_client is not None and hasattr(model_client, "generate_text"):
        try:
            request, router_usage = ai_route(question, model_client)
        except Exception as exc:
            # A router outage must never become a false semantic answer.
            request = StructuredRequest("method1_fallback", reason=f"AI router unavailable: {exc}")
    else:
        request = validate_request(match_question(question), set(RECIPE_MAP))
    if request.route == "semantic_hit":
        semantic = execute_semantic(request)
        return HybridOutcome("semantic_hit", semantic.status, question, request, semantic=semantic,
                             error=semantic.error, router_usage=router_usage)
    if request.route == "clarification":
        return HybridOutcome("clarification", "needs_input", question, request, error=request.reason, router_usage=router_usage)
    if model_client is None:
        return HybridOutcome("method1_fallback", "fallback_required", question, request,
                             error="Method 1 fallback requires a model client.", router_usage=router_usage)
    fallback = run_once(settings, audit, question_id, question, session_id, model_client)
    return HybridOutcome("method1_fallback", fallback.status, question, request, fallback=fallback,
                         error=fallback.error, router_usage=router_usage)


def promote_candidate(*, verified: bool, recipe_key: str | None, review_note: str) -> dict[str, Any]:
    """Require an explicit independent verification before promotion."""
    if not verified:
        return {"status": "held", "reason": "Candidate has no independent verification."}
    if not recipe_key or recipe_key not in RECIPE_MAP:
        return {"status": "held", "reason": "Recipe key is not in the approved registry."}
    if not review_note.strip():
        return {"status": "held", "reason": "A review note is required."}
    return {"status": "ready_for_review", "recipe": recipe_key, "review_note": review_note.strip()}
