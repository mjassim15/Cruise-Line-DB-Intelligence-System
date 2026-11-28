"""Local, conservative retrieval over the approved Method 3 catalog."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from math import sqrt
from typing import Protocol, Sequence

from .catalog import CATEGORIES, CARDS, CatalogCard, SHIPS

MIN_SIMILARITY = 0.80
MIN_LEAD = 0.04
_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4}
_OUT_OF_SCOPE = re.compile(r"\b(?:why|cause|caused|forecast|predict|prediction|recommend|recommendation|next\s+voyage)\b", re.IGNORECASE)


class Embedder(Protocol):
    def encode(self, texts: Sequence[str]) -> Sequence[Sequence[float]]: ...


class LocalMiniLMEmbedder:
    """Lazy local model loader; it never makes an embedding API request."""
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name, self._model = model_name, None

    def encode(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise RuntimeError("Method 3 local embeddings are unavailable. Install sentence-transformers first.") from exc
            self._model = SentenceTransformer(self.model_name)
        return self._model.encode(list(texts), normalize_embeddings=True).tolist()


@dataclass(frozen=True)
class RetrievalMatch:
    card: CatalogCard | None
    values: dict[str, str | int]
    score: float | None
    runner_up_score: float | None
    elapsed_ms: int
    reason: str | None = None


def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
    denominator = sqrt(sum(v * v for v in left)) * sqrt(sum(v * v for v in right))
    return sum(a * b for a, b in zip(left, right)) / denominator if denominator else 0.0


def facts_from_question(question: str) -> dict[str, str | int]:
    lowered, facts = question.lower(), {}
    for ship in SHIPS:
        if re.search(rf"\b{ship.lower()}\b", lowered): facts["ship"] = ship
    for category in CATEGORIES:
        if re.search(rf"\b{category.lower()}\b", lowered): facts["category"] = category
    voyage = re.search(r"\bVY-\d{8}-\d\b", question, re.IGNORECASE)
    if voyage: facts["voyage"] = voyage.group(0).upper()
    count = re.search(r"\b(?:last|past|recent|most recent)\s+(\d+|one|two|three|four)\s+(?:completed\s+)?voyages?\b", lowered)
    if count:
        raw = count.group(1); facts["n"] = _NUMBER_WORDS.get(raw, int(raw) if raw.isdigit() else raw)
    return facts


def normalize_for_retrieval(text: str) -> str:
    normalized = text.lower()
    for ship in SHIPS: normalized = re.sub(rf"\b{ship.lower()}\b", "[ship]", normalized)
    for category in CATEGORIES: normalized = re.sub(rf"\b{category.lower()}\b", "[category]", normalized)
    normalized = re.sub(r"\bvy-\d{8}-\d\b", "[voyage]", normalized)
    normalized = re.sub(r"\b(?:last|past|recent|most recent)\s+(?:\d+|one|two|three|four)\s+(?:completed\s+)?voyages?\b", "last [n] voyages", normalized)
    return " ".join(normalized.split())


def _eligible(card: CatalogCard, asked: dict[str, str | int]) -> bool:
    fixed = dict(card.fixed); supported = set(card.parameters) | set(fixed)
    for key, value in asked.items():
        if key not in supported or (key in fixed and fixed[key] != value): return False
    if not all(name in asked for name in card.parameters): return False
    if not all(name in asked for name in fixed): return False
    try:
        card.render(asked)
    except ValueError:
        return False
    return True


class CardRetriever:
    def __init__(self, cards: Sequence[CatalogCard] = CARDS, embedder: Embedder | None = None):
        self.cards, self.embedder, self._vectors = tuple(cards), embedder or LocalMiniLMEmbedder(), None
        self._exact = {}
        for card in self.cards:
            for text in (card.question, *card.paraphrases):
                self._exact.setdefault(normalize_for_retrieval(text), []).append(card)

    def _ensure_index(self) -> None:
        if self._vectors is None:
            self._vectors = [list(self.embedder.encode(tuple(normalize_for_retrieval(text) for text in (card.question, *card.paraphrases)))) for card in self.cards]

    def match(self, question: str) -> RetrievalMatch:
        started, asked = time.monotonic(), facts_from_question(question)
        if _OUT_OF_SCOPE.search(question):
            return RetrievalMatch(None, {}, None, None, int((time.monotonic() - started) * 1000), "question asks for a cause, forecast, or recommendation outside the approved card scope")
        candidates = [(card, index) for index, card in enumerate(self.cards) if _eligible(card, asked)]
        elapsed = lambda: int((time.monotonic() - started) * 1000)
        if not candidates: return RetrievalMatch(None, {}, None, None, elapsed(), "no approved card supports the explicit request details")
        normalized = normalize_for_retrieval(question)
        exact_cards = self._exact.get(normalized, [])
        candidate_cards = {id(card) for card, _ in candidates}
        exact = next((card for card in exact_cards if id(card) in candidate_cards), None)
        if exact is not None: return RetrievalMatch(exact, asked, 1.0, 0.0, elapsed())
        self._ensure_index(); query = self.embedder.encode((normalized,))[0]
        ranked = sorted(((max(_cosine(query, vector) for vector in self._vectors[index]), card) for card, index in candidates), key=lambda item: item[0], reverse=True)
        best_score, best_card = ranked[0]; runner_up = ranked[1][0] if len(ranked) > 1 else 0.0
        if best_score < MIN_SIMILARITY: return RetrievalMatch(None, {}, best_score, runner_up, elapsed(), "no card met the similarity threshold")
        if best_score - runner_up < MIN_LEAD: return RetrievalMatch(None, {}, best_score, runner_up, elapsed(), "the two closest cards were too similar")
        return RetrievalMatch(best_card, asked, best_score, runner_up, elapsed())
