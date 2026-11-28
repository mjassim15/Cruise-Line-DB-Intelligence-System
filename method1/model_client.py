"""Provider-neutral OpenRouter model adapter."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from .config import Settings
from .prompt import SqlPrompt


@dataclass(frozen=True)
class ModelResponse:
    sql: str
    model: str
    provider: str | None
    input_tokens: int | None
    output_tokens: int | None
    estimated_cost: float | None


class ModelClientError(RuntimeError):
    pass


@dataclass(frozen=True)
class TextPrompt:
    messages: tuple[dict[str, str], ...]
    temperature: int = 0
    max_output_tokens: int = 600


class OpenRouterClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    def generate(self, prompt: SqlPrompt) -> ModelResponse:
        return self._generate(prompt.messages, prompt.temperature, prompt.max_output_tokens)

    def generate_text(self, prompt: TextPrompt) -> ModelResponse:
        return self._generate(prompt.messages, prompt.temperature, prompt.max_output_tokens)

    def _generate(self, messages: tuple[dict[str, str], ...], temperature: int, max_output_tokens: int) -> ModelResponse:
        if not self.settings.openrouter_api_key:
            raise ModelClientError("OPENROUTER_API_KEY is not configured")
        payload = {
            "model": self.settings.openrouter_model,
            "messages": list(messages),
            "temperature": temperature,
            "max_tokens": max_output_tokens,
        }
        request = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.settings.openrouter_api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise ModelClientError(f"OpenRouter request failed: {type(exc).__name__}") from exc
        try:
            choice = body["choices"][0]
            message = choice["message"]
            usage = body.get("usage") or {}
            content = message.get("content")
            if not isinstance(content, str) or not content.strip():
                raise ModelClientError("model returned no usable content")
            return ModelResponse(
                sql=content.strip(),
                model=str(body.get("model", self.settings.openrouter_model)),
                provider=str(body["provider"]) if body.get("provider") is not None else None,
                input_tokens=usage.get("prompt_tokens"),
                output_tokens=usage.get("completion_tokens"),
                estimated_cost=float(usage["cost"]) if usage.get("cost") is not None else None,
            )
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelClientError("OpenRouter returned an unexpected response") from exc
