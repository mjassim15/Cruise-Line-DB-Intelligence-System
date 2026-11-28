"""Prompt boundary for Method 1's database-result explanation layer."""

from __future__ import annotations

import json

from .model_client import TextPrompt
from .results import QueryResult


SYSTEM_INSTRUCTIONS = """You explain a PostgreSQL database result to a business user.

Use only the facts in the supplied question and returned result. Give a clear,
concise natural-language answer first. Include the important names, dates, and
numbers that directly answer the question. You may describe comparisons or an
ordering that is present in the result.

Do not invent missing facts, causes, forecasts, recommendations, calculations,
or definitions. Do not mention SQL, prompts, answer keys, or that you are an
AI. If the result has no rows, say that no matching records were returned.
"""


def build_answer_prompt(question: str, result: QueryResult, *, max_output_tokens: int = 400) -> TextPrompt:
    cleaned = question.strip()
    if not cleaned:
        raise ValueError("question must not be empty")
    if max_output_tokens < 1:
        raise ValueError("max_output_tokens must be positive")
    result_payload = json.dumps(result.as_dict(), ensure_ascii=False)
    return TextPrompt(
        messages=(
            {"role": "system", "content": SYSTEM_INSTRUCTIONS},
            {"role": "user", "content": f"Original question:\n{cleaned}\n\nReturned database result:\n{result_payload}"},
        ),
        temperature=0,
        max_output_tokens=max_output_tokens,
    )
