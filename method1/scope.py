"""Small shared guard for the explicitly impossible voyage scope."""

from __future__ import annotations

import re


_LAST_N = re.compile(r"\b(?:last|past|most recent)\s+(\d+)\s+(?:completed\s+)?voyages?\b", re.IGNORECASE)


def scope_clarification(question: str) -> str | None:
    match = _LAST_N.search(question)
    if match and int(match.group(1)) > 4:
        return "This snapshot has only four completed voyages for each ship. Please ask for the last one through four voyages."
    return None
