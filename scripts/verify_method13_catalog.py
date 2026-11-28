"""Run static Method 3 cards and their independent reference queries locally."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from method1.config import load_settings
from method1.runner import execute_read_only
from method1.sql_safety import validate_sql
from method3.cards import CARDS


def main() -> None:
    settings = load_settings()
    failures = []
    for card in CARDS:
        checked = validate_sql(card.sql)
        if not checked.allowed:
            failures.append(f"{card.card_id}: unsafe SQL: {checked.reason}")
            continue
        result = execute_read_only(settings, checked.statement)
        reference = execute_read_only(settings, card.reference_sql)
        if result != reference:
            failures.append(f"{card.card_id}: result did not match reference")
        else:
            print(f"{card.card_id} PASS {len(result.rows)} row(s)")
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"All {len(CARDS)} Method 1/3 construction cards matched their reference queries.")


if __name__ == "__main__":
    main()
