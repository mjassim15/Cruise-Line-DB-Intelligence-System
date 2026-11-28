# Method 2 Phase 1 — Metric Inventory

**Status:** Phase 1 complete on 2026-08-16

This inventory identifies the reusable calculations underneath the existing 10
benchmark questions and 5 challenge questions. It is a design inventory, not a
set of approved SQL recipes. Phase 2 will define and independently verify the
actual calculations.

## How to read this inventory

A **base calculation** produces one kind of business value. Filters, grouping,
sorting, and limits change the question without changing the underlying
meaning.

A **combined calculation** intentionally returns two or more related values
because the question asks for them together. It is written and verified as one
explicit recipe; the system does not invent combinations at question time.

## Reusable calculation families

| Candidate recipe | Type | Plain-English meaning | Main inputs / options | Questions covered |
|---|---|---|---|---|
| `onboard_revenue` | Base | Add onboard charge revenue | ship, voyage, category, outlet, date/status; group by ship, voyage, category, or outlet; sort/limit | Q01, Q02, Q03, Q08, Q10 |
| `outlet_revenue` | Base | Add revenue for each onboard outlet | ship, voyage, outlet, date/status; group or rank by outlet | Q04 |
| `repeat_guest_count` | Base | Count guests who sailed on more than one completed voyage | voyage status; optional loyalty/ship/date filters | Q05 |
| `returning_reservation_share` | Base | Calculate the percentage of reservations belonging to returning guests | voyage status; optional ship/date filters | Q06 |
| `average_charge_amount` | Base | Calculate average charge-line amount | cabin class, ship, voyage, category, date/status; group by cabin class or another allowed dimension | Q07 |
| `completed_voyage_summary` | Base | Count completed voyages and show earliest/latest start dates | ship, date/status; group by ship | Q09 |
| `ship_category_revenue_share` | Combined | Show each ship’s revenue by category and each category’s share of that ship’s revenue | ship, category, date/status; group by ship/category | C02 |
| `ship_revenue_per_reservation` | Combined | Show each ship’s average onboard revenue per reservation and reservation count | ship, date/status; group by ship | C01 |
| `guest_voyage_spend_summary` | Combined | Rank guests by completed-voyage count and show their total spend | top_n, voyage status; sort by voyage count then spend | C03 |
| `loyalty_tier_summary` | Combined | Show average reservation spend and returning-guest percentage for each loyalty tier | loyalty tier, voyage status; group by tier | C04 |
| `ship_category_extremes` | Combined | For each ship, show the highest and lowest revenue category and the gap | ship, date/status; group by ship | C05 |
| `ship_voyage_revenue_ranking` | Derived view of `onboard_revenue` | Rank voyages by onboard revenue and return requested voyage fields | top_n, ship, date/status; sort by revenue | Q08 |

## Question-to-calculation coverage

| ID | Question family | Planned calculation | Inputs or presentation controls | Initial status |
|---|---|---|---|---|
| Q01 | Total onboard revenue | `onboard_revenue` | no grouping; completed voyages | Planned semantic candidate |
| Q02 | Highest-revenue ship | `onboard_revenue` | group by ship; sort descending; limit 1 | Planned semantic candidate |
| Q03 | Revenue by category | `onboard_revenue` | group by category; completed voyages | Planned semantic candidate |
| Q04 | Highest-revenue outlet | `outlet_revenue` | group by outlet; sort descending; limit 1 | Planned semantic candidate |
| Q05 | Repeat-guest count | `repeat_guest_count` | completed voyages | Planned semantic candidate |
| Q06 | Returning reservation percentage | `returning_reservation_share` | completed voyages; percentage output | Planned semantic candidate |
| Q07 | Highest average charge by cabin class | `average_charge_amount` | group by cabin class; sort descending; limit 1 | Planned semantic candidate |
| Q08 | Top three voyages by revenue | `ship_voyage_revenue_ranking` | top 3; sort descending; requested voyage fields | Planned semantic candidate |
| Q09 | Voyage count and date range by ship | `completed_voyage_summary` | group by ship; count/min/max output | Planned semantic candidate |
| Q10 | Revenue by ship and category | `onboard_revenue` | group by ship/category; completed voyages | Planned semantic candidate |
| C01 | Highest average revenue per reservation by ship | `ship_revenue_per_reservation` | group by ship; sort descending; average and reservation count | Planned combined candidate |
| C02 | Category percentage within each ship | `ship_category_revenue_share` | group by ship/category; percentage output | Planned combined candidate |
| C03 | Guests with most voyages and total spend | `guest_voyage_spend_summary` | top 3; sort by completed-voyage count | Planned combined candidate |
| C04 | Spend and repeat percentage by loyalty tier | `loyalty_tier_summary` | group by loyalty tier; two output measures | Planned combined candidate |
| C05 | Highest/lowest category and revenue gap by ship | `ship_category_extremes` | group by ship; highest, lowest, gap output | Planned combined candidate |

## Design conclusions from the inventory

1. The library should not contain one separate recipe for every category name.
   Category should usually be an allowed input to `onboard_revenue` or a
   grouping option.
2. One base calculation can answer many question wordings by changing filters,
   grouping, sorting, and limits.
3. The five challenge questions expose four explicit combined calculations and
   one derived revenue-ranking calculation. These should be verified as named
   recipes rather than assembled freely by the AI helper.
4. The inventory is large enough to test reuse, but it is still small enough to
   audit before the 100-question comparison.
5. A question is not automatically a semantic hit just because it appears in
   this inventory. It becomes a hit only after Phase 2 defines, verifies, and
   approves its recipe.

## Leadership-informed expansion candidates

Industry leadership commonly watches occupancy/capacity, yield, onboard spend
per passenger day, guest satisfaction, repeat behavior, and operational or
financial efficiency. Cruise-industry terminology defines occupancy using
Passenger Cruise Days divided by Available Passenger Cruise Days, and describes
net yield as revenue after important variable costs per available passenger
cruise day. Our synthetic dataset does not contain every field needed for the
full industry definitions, so the candidates below are labelled honestly.

| Candidate family | Leadership question it supports | Fields available in this dataset | Coverage judgment |
|---|---|---|---|
| `onboard_revenue_per_guest_day` | Which ship earns the most onboard revenue per guest day? | `charge_lines`, reservations, voyage start/end dates | Supported as a synthetic onboard-spend rate |
| `capacity_utilization_proxy` | Which ships or voyages use the most available guest capacity? | reservation counts, `ships.guest_capacity`, voyage dates | Supported as a proxy; not the full industry occupancy definition |
| `product_price_realization` | Are products selling near list price, and where are discounts largest? | `products.list_price`, charge-line quantity and unit amount | Supported |
| `category_mix` | What share of each ship’s revenue comes from each category? | charge lines, products, ships | Supported; overlaps with the existing share recipe |
| `booking_lead_time` | How far in advance are guests booking each voyage or ship? | `reservations.booked_on`, voyage start date | Supported |
| `guest_segment_value` | Which loyalty tiers, regions, or cabin classes spend and return most? | guest loyalty/home region, cabin class, reservations, charges | Supported |
| `port_call_spend_profile` | How much spending occurs during port calls versus other voyage time? | charge timestamps, voyage stops, ports, voyages | Supported as a descriptive comparison, not proof that a port caused spending |
| `ship_age_performance` | Do newer or older ships produce more revenue per guest/capacity? | ship launch year, revenue, capacity, voyage dates | Supported as a descriptive comparison |
| `itinerary_port_performance` | Which ports or regions appear in the strongest-performing itineraries? | voyage stops, ports, voyage revenue | Supported as an association/ranking |

### Important limits

This dataset cannot currently calculate true net yield or profit because it has
no ticket revenue, commissions, operating costs, fuel, crew data, maintenance
records, guest-satisfaction scores, complaints, or safety events. Those are
valuable future metric families, but adding them now would require changing the
synthetic data model rather than merely adding semantic functions.

## How missing inputs will work

Each recipe will declare which inputs are required and which are optional.

Example:

```text
onboard_revenue(
    category,       optional
    ship,           optional
    voyage,         optional
    date_range,     optional
    group_by,       optional
    sort,           optional
    limit           optional
)
```

The constrained AI helper parses the wording into those inputs. It does not
write SQL. The application then validates the parsed inputs and applies safe
defaults where the definition allows them.

Examples:

- “Entertainment revenue” → category = Entertainment; all completed voyages;
  one total.
- “Onboard revenue by category” → no single category; group by all categories.
- “Aurora entertainment revenue” → category = Entertainment, ship = Aurora;
  all completed voyages.
- “Aurora entertainment revenue over the last two voyages” → category, ship,
  and voyage count are supplied; the date/status default remains completed.
- If a recipe genuinely requires an input that is missing, the system asks a
  clarification question or uses Method 1 fallback. It does not guess silently.

## Dataset validation and decisions

The proposed expansion families were checked against the live synthetic
PostgreSQL database rather than accepted from the table names alone.

| Family | What the database showed | Decision |
|---|---|---|
| `onboard_revenue_per_guest_day` | All 12 voyages are 7 days; ship-level rates differ: Aurora 51.42, Horizon 53.60, Solstice 52.58 | **Add now** — useful commercial comparison |
| `capacity_utilization_proxy` | Each ship averages 200 reservations per 240 guest-capacity units per voyage: 83.33% for all three ships | **Defer for now** — computable, but no variation in this dataset |
| `product_price_realization` | Charge-to-list-price averages are almost identical by category (about 95%); observed ratios range roughly 70%–147% | **Defer for now** — the data does not create a clear leadership comparison and values above 100% need business interpretation |
| `category_mix` | Five categories have substantial charge-line and revenue coverage across all three ships | **Add now** — already represented by the revenue-share recipes |
| `booking_lead_time` | Every reservation has a lead time from 21 to 180 days; ship averages differ modestly (99.5–102.4 days) | **Add as a secondary family** |
| `guest_segment_value` | All four loyalty tiers and all four home regions have guests; tier spend per reservation varies from 348.42 to 434.57 | **Add now** |
| `port_call_spend_profile` | 8,786 charge lines occur during port-call windows and 21,379 outside them; both groups have revenue | **Add as descriptive analysis** — not proof that a port caused spending |
| `ship_age_performance` | Ships launched in 2018, 2020, and 2022 have different revenue totals and ages | **Add as descriptive comparison** — only three ships, so evidence is limited |
| `itinerary_port_performance` | All 12 voyages have 36 port stops connected to named ports and regions | **Add as a ranking family** — association, not causation |

## Phase 2 library decision

The first expanded library will include the existing core recipes plus these
validated additions:

```text
onboard_revenue_per_guest_day
booking_lead_time
guest_segment_value
port_call_spend_profile
ship_age_performance
itinerary_port_performance
```

Capacity utilization and product-price realization remain documented candidates
but are deferred until the synthetic data contains meaningful variation or the
business meaning of the values is clarified. True occupancy, net yield, profit,
fuel efficiency, crew performance, guest satisfaction, maintenance risk, and
complaints remain out of scope because the required fields are absent.

## Phase 1 success check

- All 15 questions have a planned route: **passed**.
- Reusable calculation families were identified instead of duplicating every
  category as a separate function: **passed**.
- Composite questions have explicit combined-recipe candidates: **passed**.
- Required inputs, grouping, sorting, and result shapes are recorded: **passed**.
- SQL has not yet been written or approved; that belongs to Phase 2: **passed**.
