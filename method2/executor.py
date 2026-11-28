"""Phase 4: execute validated semantic requests through read-only PostgreSQL."""
from __future__ import annotations

import csv
import os
import subprocess
from dataclasses import dataclass
from typing import Any

from .matcher import StructuredRequest
from .recipes import RECIPE_MAP

PSQL = "/opt/homebrew/opt/postgresql@17/bin/psql"
ALLOWED_SHIPS = {"Aurora", "Horizon", "Solstice"}
ALLOWED_CATEGORIES = {"Dining", "Beverage", "Retail", "Spa", "Activities"}


@dataclass(frozen=True)
class SemanticExecution:
    status: str
    route: str
    metric: str | None
    sql: str | None = None
    columns: tuple[str, ...] = ()
    rows: tuple[tuple[str, ...], ...] = ()
    error: str | None = None


def _lit(value: str) -> str:
    """Quote a value after it has already passed an allowlist check."""
    return "'" + value.replace("'", "''") + "'"


def _onboard_sql(request: StructuredRequest) -> tuple[str, tuple[str, ...]]:
    groups = request.group_by
    if any(g not in {"ship", "category"} for g in groups) or len(groups) > 2:
        raise ValueError("onboard_revenue supports only ship/category grouping")
    filters = request.filters
    clauses = ["v.status = 'completed'"]
    if "ship" in filters:
        if filters["ship"] not in ALLOWED_SHIPS:
            raise ValueError("ship is not in the approved database value list")
        clauses.append(f"s.ship_name = {_lit(filters['ship'])}")
    if "category" in filters and filters["category"] not in ALLOWED_CATEGORIES:
        raise ValueError("category is not in the approved database value list")
    if "category" in filters:
        clauses.append(f"p.category = {_lit(filters['category'])}")
    where = " AND ".join(clauses)
    select = []
    group = []
    if "ship" in groups:
        select.append("s.ship_name")
        group.append("s.ship_name")
    if "category" in groups:
        select.append("p.category")
        group.append("p.category")
    if not select:
        return (f"SELECT ROUND(SUM(cl.line_amount), 2) AS revenue FROM charge_lines cl "
                f"JOIN products p ON p.product_id=cl.product_id "
                f"JOIN reservations r ON r.reservation_id=cl.reservation_id "
                f"JOIN voyages v ON v.voyage_id=r.voyage_id JOIN ships s ON s.ship_id=v.ship_id "
                f"WHERE {where}", ("revenue",))
    select_sql = ", ".join(select + ["ROUND(SUM(cl.line_amount), 2) AS revenue"])
    group_sql = ", ".join(group)
    return (f"SELECT {select_sql} FROM charge_lines cl JOIN products p ON p.product_id=cl.product_id "
            f"JOIN reservations r ON r.reservation_id=cl.reservation_id "
            f"JOIN voyages v ON v.voyage_id=r.voyage_id JOIN ships s ON s.ship_id=v.ship_id "
            f"WHERE {where} GROUP BY {group_sql} ORDER BY revenue DESC", tuple(select + ["revenue"]))


def build_sql(request: StructuredRequest) -> tuple[str, tuple[str, ...]]:
    if request.route != "semantic_hit":
        raise ValueError("only semantic_hit requests may reach the recipe executor")
    if request.metric not in RECIPE_MAP:
        raise ValueError("metric is not approved")
    if request.limit is not None and not 1 <= request.limit <= 10:
        raise ValueError("limit must be between 1 and 10")
    # The first executable slice supports parameterized revenue plus the fully
    # verified fixed recipes. Unsupported parameter combinations are rejected,
    # never silently ignored.
    if request.metric == "onboard_revenue":
        sql, cols = _onboard_sql(request)
        if request.limit:
            sql += f" LIMIT {int(request.limit)}"
        return sql, cols
    recipe = RECIPE_MAP[request.metric]
    # Fixed recipes are approved queries from Phase 2. They accept only their
    # documented default status in this first execution slice.
    unsupported = set(request.filters) - {"status"}
    grouped_metrics = {
        "completed_voyage_summary": {"ship"},
        "average_charge_amount": {"cabin_class"},
        "ship_category_revenue_share": {"ship", "category"},
        "loyalty_tier_summary": {"loyalty_tier"},
        "ship_category_extremes": {"ship"},
    }
    # Fixed recipes already contain their approved grouping and ordering. The
    # router may request a compatible top-N slice, which we apply generically
    # below rather than adding a branch for each question.
    allowed_rank = request.sort in {None, "desc"} and (request.limit is None or 1 <= request.limit <= 10)
    groups_ok = not request.group_by or set(request.group_by).issubset(grouped_metrics.get(request.metric, set()))
    if unsupported or not groups_ok or ((request.sort or request.limit) and not allowed_rank):
        raise ValueError(f"{request.metric} has no executable parameter variation yet: {sorted(unsupported)}")
    sql = recipe.sql
    if request.limit is not None:
        import re
        if re.search(r"\bLIMIT\s+\d+\s*$", sql, flags=re.I):
            sql = re.sub(r"\bLIMIT\s+\d+\s*$", f"LIMIT {int(request.limit)}", sql, flags=re.I)
        else:
            sql = sql.rstrip().rstrip(";") + f" LIMIT {int(request.limit)}"
    return sql, tuple(recipe.output_columns)


def _run_sql(sql: str) -> list[tuple[str, ...]]:
    wrapped = "SET ROLE method1_reader; SET statement_timeout = '10s';\n" + sql
    proc = subprocess.run([PSQL, "-d", "cruise_intelligence", "-At", "-F", "\t",
                           "-v", "ON_ERROR_STOP=1", "-c", wrapped], capture_output=True,
                          text=True, check=False, env={**os.environ, "PGOPTIONS": "-c statement_timeout=10000"})
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip() or "PostgreSQL execution failed")
    rows = []
    for line in proc.stdout.splitlines():
        if line and line.strip() not in {"SET", "BEGIN", "COMMIT"}:
            rows.append(tuple(next(csv.reader([line], delimiter="\t"))))
    return rows


def execute_semantic(request: StructuredRequest) -> SemanticExecution:
    try:
        sql, columns = build_sql(request)
        rows = _run_sql(sql)
        return SemanticExecution("success", "semantic_hit", request.metric, sql,
                                 columns, tuple(rows))
    except ValueError as exc:
        return SemanticExecution("rejected", request.route, request.metric, error=str(exc))
    except Exception as exc:
        return SemanticExecution("error", "semantic_hit", request.metric, error=str(exc))
