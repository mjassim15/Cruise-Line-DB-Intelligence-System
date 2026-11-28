"""Frozen active semantic registry for the Method 2 comparison build.

This is deliberately a small declarative catalog.  The AI router will later be
allowed to select a recipe and fill these named inputs, but never to provide
SQL.  SQL compilation is intentionally deferred to Phase 2.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


SHIPS = ("Aurora", "Horizon", "Solstice")
CATEGORIES = ("Dining", "Beverage", "Retail", "Spa", "Activities")
VOYAGE_WINDOWS = ("all_completed", "latest_completed", "last_n_completed")
LAST_N = (1, 2, 3, 4)


@dataclass(frozen=True)
class ActiveRecipe:
    """One approved business calculation and its bounded input contract."""

    key: str
    plain_english: str
    allowed_inputs: tuple[str, ...]
    views: tuple[str, ...]
    output_columns: Mapping[str, tuple[str, ...]]
    rule: str


ACTIVE_RECIPES = (
    ActiveRecipe(
        key="onboard_revenue",
        plain_english="Sum onboard charge-line revenue within a completed-voyage scope.",
        allowed_inputs=("ship", "category", "voyage_window", "voyage_count", "view"),
        views=("fleet_total", "total", "by_category", "by_voyage", "top_ship", "top_category"),
        output_columns={
            "fleet_total": ("total_onboard_revenue",),
            "total": ("onboard_revenue",),
            "by_category": ("category", "onboard_revenue"),
            "by_voyage": ("voyage_code", "start_date", "onboard_revenue"),
            "top_ship": ("ship_name", "onboard_revenue"),
            "top_category": ("category", "onboard_revenue"),
        },
        rule=(
            "All windows include only completed voyages. latest_completed and "
            "last_n_completed require one named ship; last_n_completed also "
            "requires N from 1 through 4. top_ship is all-completed fleet "
            "revenue only. top_category requires a named ship and a latest or "
            "last-N window. by_voyage requires a named ship and a latest or "
            "last-N window, and returns the selected voyages chronologically."
        ),
    ),
    ActiveRecipe(
        key="top_outlet_by_revenue",
        plain_english="Return the single highest-revenue onboard outlet across all completed voyages.",
        allowed_inputs=("view",),
        views=("top_outlet",),
        output_columns={"top_outlet": ("outlet_name", "onboard_revenue")},
        rule="Fleet-wide completed-voyage revenue only; output is ordered by revenue descending, outlet name ascending, then limited to one row.",
    ),
    ActiveRecipe(
        key="repeat_guest_count",
        plain_english="Count unique guests who sailed on more than one completed voyage.",
        allowed_inputs=("view",),
        views=("repeat_guest_count",),
        output_columns={"repeat_guest_count": ("repeat_guest_count",)},
        rule="Count distinct guests after grouping completed-voyage reservations by guest and retaining counts greater than one.",
    ),
    ActiveRecipe(
        key="revenue_per_reservation_by_ship",
        plain_english="Calculate total onboard revenue divided by distinct reservations for each ship across completed voyages.",
        allowed_inputs=("view",),
        views=("average_per_reservation_by_ship",),
        output_columns={
            "average_per_reservation_by_ship": (
                "ship_name", "average_onboard_revenue_per_reservation"
            )
        },
        rule="Return every ship in alphabetical order; the denominator is distinct reservations, not charge lines.",
    ),
)

ACTIVE_RECIPE_MAP = {recipe.key: recipe for recipe in ACTIVE_RECIPES}


@dataclass(frozen=True)
class BenchmarkRoute:
    benchmark_id: str
    recipe_key: str
    inputs: Mapping[str, str | int]


BENCHMARK_ROUTES = (
    BenchmarkRoute("B01", "onboard_revenue", {"voyage_window": "all_completed", "view": "fleet_total"}),
    BenchmarkRoute("B02", "onboard_revenue", {"voyage_window": "all_completed", "view": "by_category"}),
    BenchmarkRoute("B03", "onboard_revenue", {"voyage_window": "all_completed", "view": "top_ship"}),
    BenchmarkRoute("B04", "top_outlet_by_revenue", {"view": "top_outlet"}),
    BenchmarkRoute("B05", "onboard_revenue", {"ship": "Aurora", "voyage_window": "latest_completed", "view": "total"}),
    BenchmarkRoute("B06", "onboard_revenue", {"ship": "Aurora", "voyage_window": "last_n_completed", "voyage_count": 3, "view": "total"}),
    BenchmarkRoute("B07", "onboard_revenue", {"ship": "Aurora", "voyage_window": "last_n_completed", "voyage_count": 3, "view": "top_category"}),
    BenchmarkRoute("B08", "onboard_revenue", {"ship": "Aurora", "voyage_window": "last_n_completed", "voyage_count": 3, "view": "by_voyage"}),
    BenchmarkRoute("B09", "repeat_guest_count", {"view": "repeat_guest_count"}),
    BenchmarkRoute("B10", "revenue_per_reservation_by_ship", {"view": "average_per_reservation_by_ship"}),
)

BENCHMARK_ROUTE_MAP = {route.benchmark_id: route for route in BENCHMARK_ROUTES}


def recipe_prompt_catalog() -> tuple[dict[str, object], ...]:
    """The exact non-SQL catalog that the later AI router may receive."""
    return tuple(
        {
            "recipe": recipe.key,
            "meaning": recipe.plain_english,
            "allowed_inputs": recipe.allowed_inputs,
            "views": recipe.views,
            "rule": recipe.rule,
        }
        for recipe in ACTIVE_RECIPES
    )
