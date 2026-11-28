"""Run the locked three-model Method 1 pilot."""

from __future__ import annotations

import uuid
import os
from dataclasses import replace

from .audit import AuditStore
from .config import load_settings
from .model_client import OpenRouterClient
from .runner import run_once


QUESTIONS = (
    ("Q01", "What is the total onboard charge revenue across all completed voyages?"),
    ("Q02", "Which ship generated the most onboard charge revenue, and how much did it generate?"),
    ("Q03", "What was the total onboard charge revenue by product category?"),
    ("Q04", "Which onboard outlet generated the most revenue, and how much did it generate?"),
    ("Q05", "How many unique guests sailed on more than one completed voyage?"),
    ("Q06", "What percentage of all reservations belonged to guests who sailed on more than one completed voyage?"),
    ("Q07", "Which cabin class had the highest average charge-line amount, and what was the average?"),
    ("Q08", "Which three completed voyages generated the most onboard charge revenue? Include voyage code, ship, start date, and revenue."),
    ("Q09", "How many completed voyages did each ship have, and what were each ship's earliest and latest voyage start dates?"),
    ("Q10", "For each ship, what was its onboard charge revenue by product category?"),
)

MODELS = (
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3-coder-30b-a3b-instruct",
)


def main() -> None:
    settings = load_settings()
    if not settings.has_openrouter_key:
        raise SystemExit("OPENROUTER_API_KEY is not configured in the local .env")
    audit = AuditStore(__import__("pathlib").Path(settings.audit_path))
    session_id = os.getenv("METHOD1_PILOT_SESSION", f"pilot-{uuid.uuid4().hex[:12]}")
    existing = {
        (row["model"], row["question_id"])
        for row in audit.all_records()
        if row["session_id"] == session_id
    }
    print(f"Starting Method 1 pilot session {session_id}: {len(MODELS)} models × {len(QUESTIONS)} questions")
    for model in MODELS:
        model_settings = replace(settings, openrouter_model=model)
        client = OpenRouterClient(model_settings)
        for question_id, question in QUESTIONS:
            if (model, question_id) in existing:
                print(f"{model} {question_id} already recorded; skipping", flush=True)
                continue
            outcome = run_once(model_settings, audit, question_id, question, session_id, client)
            print(f"{model} {question_id} {outcome.status} run={outcome.audit_run_id}", flush=True)
    totals = audit.session_totals(session_id)
    print(f"Pilot complete: {totals}")


if __name__ == "__main__":
    main()
