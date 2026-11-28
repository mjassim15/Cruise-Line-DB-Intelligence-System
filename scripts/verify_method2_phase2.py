#!/usr/bin/env python3
"""Run Phase 2 semantic recipes and compare each with an independent query."""
import argparse
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from method2.recipes import RECIPES

PSQL = "/opt/homebrew/opt/postgresql@17/bin/psql"


def run_sql(sql: str):
    wrapped = "SET ROLE method1_reader; SET statement_timeout = '10s';\n" + sql
    proc = subprocess.run(
        [PSQL, "-d", "cruise_intelligence", "-At", "-F", "\t", "-v", "ON_ERROR_STOP=1", "-c", wrapped],
        capture_output=True, text=True, check=False,
        env={**os.environ, "PGOPTIONS": "-c statement_timeout=10000"},
    )
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip() or "psql failed")
    rows = []
    for line in proc.stdout.splitlines():
        if not line or line.strip() in {"SET", "BEGIN", "COMMIT"}:
            continue
        values = next(csv.reader([line], delimiter="\t"))
        rows.append(values)
    return rows


def as_dicts(recipe, rows):
    return [dict(zip(recipe.output_columns, row)) for row in rows]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(ROOT / "docs/benchmark/method-2-phase-2-results.json"))
    args = parser.parse_args()
    results = []
    for recipe in RECIPES:
        try:
            recipe_rows = run_sql(recipe.sql)
            reference_rows = run_sql(recipe.reference_sql)
            passed = recipe_rows == reference_rows
            results.append({
                "key": recipe.key,
                "family": recipe.family,
                "plain_english": recipe.plain_english,
                "example_question": recipe.example_question,
                "passed": passed,
                "recipe_rows": as_dicts(recipe, recipe_rows),
                "reference_rows": as_dicts(recipe, reference_rows),
                "recipe_sql": recipe.sql,
                "reference_sql": recipe.reference_sql,
                "error": None if passed else "Recipe output differs from independent reference output",
            })
        except Exception as exc:
            results.append({
                "key": recipe.key, "family": recipe.family,
                "plain_english": recipe.plain_english,
                "example_question": recipe.example_question,
                "passed": False, "recipe_rows": [], "reference_rows": [],
                "recipe_sql": recipe.sql, "reference_sql": recipe.reference_sql,
                "error": str(exc),
            })
    payload = {
        "phase": "Method 2 Phase 2",
        "database": "cruise_intelligence",
        "verification": "Each approved recipe was executed in PostgreSQL and compared row-for-row with an independently written reference query.",
        "recipe_count": len(results),
        "passed_count": sum(1 for r in results if r["passed"]),
        "failed_count": sum(1 for r in results if not r["passed"]),
        "results": results,
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({k: payload[k] for k in ("recipe_count", "passed_count", "failed_count")}, indent=2))
    for r in results:
        print(f"{'PASS' if r['passed'] else 'FAIL'} {r['key']}")
    if payload["failed_count"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
