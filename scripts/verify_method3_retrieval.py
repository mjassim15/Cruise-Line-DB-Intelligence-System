"""Acceptance gate for real local Method 3 embedding retrieval."""

from __future__ import annotations

from method3.catalog import CARDS
from method3.retrieval import CardRetriever


TEMPLATE_EXAMPLES = {
    "T05": ("How much onboard revenue did Aurora generate on its most recent completed voyage?", "What did Horizon generate on its last voyage?", "Give Solstice's most recent voyage revenue."),
    "T06": ("How much onboard revenue did Aurora generate across its last 3 completed voyages?", "What was Horizon's revenue over its past 2 voyages?", "Give total revenue for Solstice's last 4 voyages."),
    "T07": ("For Aurora's last 3 voyages, which product category generated the most revenue?", "What was Horizon's top category over its past 2 voyages?", "Find the highest-revenue category for Solstice's last 4 voyages."),
    "T08": ("Show onboard revenue by voyage for Aurora's last 3 completed voyages in chronological order.", "Show Horizon's revenue trend over its past 2 voyages.", "List voyage revenue chronologically for Solstice's last 4 voyages."),
    "T29": ("How much Activities revenue did Aurora generate across its last 3 completed voyages?", "What was Spa revenue for Horizon over its past 2 voyages?", "Show Retail spend on Solstice's last 4 voyages."),
    "T30": ("Rank onboard outlets by revenue on Aurora voyage VY-20260302-1.", "Show outlet revenue for Aurora voyage VY-20251006-1.", "Rank outlets on Solstice's VY-20260601-3 voyage."),
}
FALLBACK_QUESTIONS = (
    "Why did Aurora's onboard revenue change?",
    "Forecast revenue for Aurora's next voyage.",
    "Show Horizon's last 5 completed voyages.",
)


def verify() -> dict[str, int]:
    retriever, hits = CardRetriever(), 0
    for card in CARDS:
        questions = TEMPLATE_EXAMPLES[card.card_id] if card.is_template else (card.question, *card.paraphrases)
        for question in questions:
            match = retriever.match(question)
            if match.card is None or match.card.card_id != card.card_id:
                raise AssertionError(f"expected {card.card_id} for {question!r}; got {match.card.card_id if match.card else 'fallback'} ({match.reason})")
            hits += 1
    fallbacks = 0
    for question in FALLBACK_QUESTIONS:
        match = retriever.match(question)
        if match.card is not None:
            raise AssertionError(f"expected fallback for {question!r}; got {match.card.card_id}")
        fallbacks += 1
    return {"hits": hits, "fallbacks": fallbacks}


if __name__ == "__main__":
    result = verify()
    print(f"Method 3 retrieval verified: {result['hits']} approved hits; {result['fallbacks']} safe fallbacks.")
