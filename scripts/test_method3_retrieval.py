"""Check every canonical Method 3 question and approved paraphrase locally."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from method3.cards import CARDS
from method3.retrieval import CardRetriever


def main() -> None:
    retriever = CardRetriever()
    failures = []
    for card in CARDS:
        for question in (card.question, *card.paraphrases):
            match = retriever.match(question)
            if match.card is None or match.card.card_id != card.card_id:
                failures.append(f"{card.card_id}: {question!r} -> {match.card.card_id if match.card else match.reason}")
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"All {sum(1 + len(card.paraphrases) for card in CARDS)} canonical questions/paraphrases retrieved their approved cards.")


if __name__ == "__main__":
    main()
