# Method 2 — Phase 0 active semantic contract

**Status:** complete and frozen for the Method 2 construction build on 2026-08-17. This contract does not change the frozen B01–B10 questions or independent answer keys.

## What Method 2 is

```text
question -> AI router selects an approved recipe and structured inputs
         -> local validation -> approved recipe SQL -> PostgreSQL
         -> answer-writing AI -> natural-language answer and table
```

The router may understand flexible wording, but it may not write SQL, invent a metric or input value, or bypass local validation. A question that is not safely covered is sent unchanged to Method 1.

## Active build boundary

The finished library will answer B01–B10 and only the approved variations below. This deliberately keeps the first comparison build small enough to test every promise.

| Input | Allowed values |
| --- | --- |
| Ship | Aurora, Horizon, Solstice, or all ships when the view permits it |
| Category | Dining, Beverage, Retail, Spa, Activities, or all categories |
| Voyage window | all completed voyages; latest completed voyage; last N completed voyages |
| N | integer 1–4, only with one named ship |
| View | fleet total; scoped total; by category; by voyage (chronological); highest ship; highest category; highest outlet; average per reservation by ship; repeat guest count |

`latest` is exactly `last N` with N=1. Last-N selection means completed voyages for the named ship, ordered by `end_date DESC, voyage_id DESC`, then limited to N. A voyage table is displayed in chronological order after that selection. Onboard revenue is always `SUM(charge_lines.line_amount)`.

## Active recipe registry to build in Phase 1

| Recipe key | Purpose | B01–B10 coverage |
| --- | --- | --- |
| `onboard_revenue` | Reusable onboard-revenue calculation with ship, category, voyage-window, view, order, and rank inputs | B01, B02, B03, B05, B06, B07, B08 |
| `top_outlet_by_revenue` | Highest-revenue outlet across the approved all-completed fleet scope | B04 |
| `repeat_guest_count` | Unique guests with reservations on more than one completed voyage | B09 |
| `revenue_per_reservation_by_ship` | Total onboard revenue divided by distinct reservations for each completed-voyage ship | B10 |

The existing 18-recipe library remains historical/legacy material. It is not the active comparison registry unless a recipe is explicitly redefined and verified under this contract.

## Frozen benchmark routing map

| ID | Intended route | Recipe and validated inputs |
| --- | --- | --- |
| B01 | semantic hit | `onboard_revenue`: all completed, fleet total |
| B02 | semantic hit | `onboard_revenue`: all completed, by category |
| B03 | semantic hit | `onboard_revenue`: all completed, highest ship |
| B04 | semantic hit | `top_outlet_by_revenue`: all completed, limit 1 |
| B05 | semantic hit | `onboard_revenue`: Aurora, latest completed, total |
| B06 | semantic hit | `onboard_revenue`: Aurora, last 3 completed, total |
| B07 | semantic hit | `onboard_revenue`: Aurora, last 3 completed, highest category |
| B08 | semantic hit | `onboard_revenue`: Aurora, last 3 completed, by voyage, chronological |
| B09 | semantic hit | `repeat_guest_count`: all completed |
| B10 | semantic hit | `revenue_per_reservation_by_ship`: all completed, alphabetical ship table |

## Required fallback behavior

Method 2 visibly uses Method 1 for an unsupported metric/entity, causal explanation, forecast, recommendation, ambiguous required input, invalid N, or a recipe/input combination outside this contract. Fallback preserves the original question and is a valid route, not a failure.

## Phase 0 success criteria

- The active recipe set is limited to four named calculations.
- All B01–B10 have exactly one intended semantic route and answer shape.
- Last-N behavior and the N=1–4 boundary are explicit.
- Existing Method 2 limitations are not represented as implemented capability.
- The shared B01–B10 benchmark and independent PostgreSQL answer keys remain unchanged.
