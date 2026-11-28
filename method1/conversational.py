"""Constrained natural-language answers over verified database results."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .answer_composer import compose_verified_answer
from .model_client import ModelClientError, ModelResponse, TextPrompt


SYSTEM = """You explain verified database results to a business user.
Use only the facts in the supplied verified context. Do not change numbers,
invent facts, invent causes, or claim certainty the evidence does not support.
Be concise and conversational. If a table is supplied, introduce it briefly;
do not repeat every row in prose. Do not mention SQL unless asked. Return plain
text only, with no Markdown table and no JSON."""


@dataclass(frozen=True)
class VerifiedContext:
    question: str
    answer_type: str
    columns: list[str]
    rows: list[list[str]]
    raw_result: str
    scope: str = ""

    def as_prompt_text(self) -> str:
        return (f"Question: {self.question}\nAnswer type: {self.answer_type}\n"
                f"Columns: {self.columns}\nVerified rows: {self.rows}\n"
                f"Raw verified result: {self.raw_result}\nScope: {self.scope}")


@dataclass(frozen=True)
class ComposedAnswer:
    text: str
    valid: bool
    source: str
    model: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_cost: float | None = None
    error: str | None = None


def build_text_prompt(context: VerifiedContext) -> TextPrompt:
    return TextPrompt(messages=(
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": context.as_prompt_text()},
    ))


def _numbers(value: str) -> set[str]:
    return {str(round(float(token.replace(",", "")), 6)) for token in re.findall(r"-?\d+(?:\.\d+)?", value)}


def validate_claims(text: str, context: VerifiedContext) -> tuple[bool, str | None]:
    """Reject numeric claims absent from verified context and unsupported causes."""
    allowed = _numbers(context.raw_result)
    for token in _numbers(text):
        if token not in allowed and token not in {str(len(context.rows)), str(len(context.columns))}:
            return False, f"unsupported numeric claim: {token}"
    lowered = text.lower()
    causal_markers = ("because", "due to", "caused by", "as a result of")
    if any(marker in lowered for marker in causal_markers):
        return False, "causal explanation is not established by the verified result"
    return True, None


def fallback_text(context: VerifiedContext) -> str:
    answer = compose_verified_answer(context.question, context.raw_result, answer_type=context.answer_type, columns=context.columns)
    if answer.answer_type == "fact" and answer.data["rows"] and len(answer.data["rows"][0]) == 1:
        return f"The answer is {answer.data['rows'][0][0]}."
    if context.rows:
        return f"I found {len(context.rows)} verified results for your question. The details are shown below."
    return "I couldn't find a verified result for that question."


def compose_answer(context: VerifiedContext, client: Any | None = None) -> ComposedAnswer:
    """Use a language model when configured, with a safe deterministic fallback."""
    if client is None:
        text = fallback_text(context)
        return ComposedAnswer(text, True, "deterministic")
    try:
        response: ModelResponse = client.generate_text(build_text_prompt(context))
        text = response.sql.strip()
        valid, error = validate_claims(text, context)
        if not text or not valid:
            fallback = fallback_text(context)
            return ComposedAnswer(fallback, True, "deterministic", error=error or "empty model answer")
        return ComposedAnswer(text, True, "model", response.model, response.input_tokens, response.output_tokens, response.estimated_cost)
    except ModelClientError as exc:
        return ComposedAnswer(fallback_text(context), True, "deterministic", error=str(exc))
