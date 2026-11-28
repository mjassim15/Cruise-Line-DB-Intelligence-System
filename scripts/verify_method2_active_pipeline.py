"""Live Method 2 smoke test: one approved semantic hit and one M1 fallback."""

from __future__ import annotations

from pathlib import Path

from method1.audit import AuditStore
from method1.config import load_settings
from method1.model_client import OpenRouterClient
from method2.active_runner import run_method2


def verify() -> dict[str, str]:
    settings = load_settings()
    audit = AuditStore(Path("data/local/method2_phase4_acceptance.sqlite3"))
    client = OpenRouterClient(settings)
    hit = run_method2(settings, audit, "phase4-hit", "What is total onboard revenue across all completed voyages?", "phase4", client)
    if hit.route != "method2_semantic_hit" or hit.status not in {"success", "answer_error"} or hit.outcome.result is None:
        raise AssertionError(f"approved hit did not complete: {hit}")
    if hit.outcome.result.rows != (("882560.16",),):
        raise AssertionError(f"approved hit returned the wrong database result: {hit.outcome.result}")
    fallback_question = "Show onboard revenue for each ship across all completed voyages."
    fallback = run_method2(settings, audit, "phase4-fallback", fallback_question, "phase4", client)
    if fallback.route != "method2_fallback":
        raise AssertionError(f"out-of-registry question did not visibly fall back: {fallback}")
    if fallback.status not in {"success", "answer_error"}:
        raise AssertionError(f"Method 1 fallback did not complete: {fallback}")
    rows = audit.all_records()
    if rows[-1]["question"] != fallback_question or rows[-1]["route"] != "method2_fallback":
        raise AssertionError("fallback audit did not preserve the original question and route")
    return {"hit": hit.status, "fallback": fallback.status}


if __name__ == "__main__":
    result = verify()
    print(f"Method 2 active pipeline verified: semantic hit={result['hit']}, Method 1 fallback={result['fallback']}.")
