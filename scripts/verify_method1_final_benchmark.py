"""Verify frozen Method 1 construction answer keys against PostgreSQL."""

from __future__ import annotations

from method1.config import load_settings
from method1.final_benchmark import BENCHMARK_QUESTIONS
from method1.runner import execute_read_only


def main() -> int:
    settings = load_settings()
    failures: list[str] = []
    for item in BENCHMARK_QUESTIONS:
        result = execute_read_only(settings, item.reference_sql)
        if result.columns != item.expected_columns or result.rows != item.expected_rows:
            failures.append(
                f"{item.question_id}: expected {item.expected_columns} {item.expected_rows}; "
                f"got {result.columns} {result.rows}"
            )
        else:
            print(f"{item.question_id}: PASS")
    if failures:
        print("\\n".join(failures))
        return 1
    print(f"All {len(BENCHMARK_QUESTIONS)} frozen answer keys passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
