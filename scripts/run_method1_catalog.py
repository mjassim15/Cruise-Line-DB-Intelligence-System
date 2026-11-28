"""One fresh live Method 1 attempt for every frozen construction question."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from method1.audit import AuditStore
from method1.config import load_settings
from method1.model_client import OpenRouterClient
from method1.runner import execute_read_only, run_once
from method1.verification import matches_answer_key
from method3.cards import CARDS


def main() -> None:
    settings = load_settings()
    if not settings.has_openrouter_key:
        raise SystemExit("OPENROUTER_API_KEY is not configured in the local .env")
    audit = AuditStore(Path(settings.audit_path))
    session_id = f"method1-catalog-final-{uuid.uuid4().hex[:10]}"
    client = OpenRouterClient(settings)
    print(f"Starting {session_id}: up to {len(CARDS)} one-attempt Method 1 questions using {settings.openrouter_model}; stop at first mismatch")
    for card in CARDS:
        outcome = run_once(settings, audit, card.card_id, card.question, session_id, client)
        expected = execute_read_only(settings, card.reference_sql)
        ordered = card.answer_type == "comparison" or "for each" in card.question.lower() or "trend" in card.question.lower()
        matched = outcome.status == "success" and matches_answer_key(outcome.result, expected, order_sensitive=ordered)
        audit.update_method3_metadata(outcome.audit_run_id, route="method1",
                                      verification_status="verified" if matched else "failed",
                                      answer_key_id=card.card_id)
        print(f"{card.card_id} {'MATCH' if matched else 'MISS'} status={outcome.status} run={outcome.audit_run_id}")
        if not matched:
            raise SystemExit(f"Stopped at first Method 1 mismatch: {card.card_id}")
    print(f"Completed all {len(CARDS)} Method 1 attempts: every result matched.")


if __name__ == "__main__":
    main()
