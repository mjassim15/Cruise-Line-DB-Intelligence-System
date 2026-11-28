# Method 1 independently verified answer key

**Status:** Phase 1 verification record  
**Verified against:** local PostgreSQL database `cruise_intelligence` on 2026-08-15  
**Important:** these are reference answers, not model-generated SQL.

## Q01 — Total onboard charge revenue

**Answer:** `882,560.16`

```sql
SELECT ROUND(SUM(line_amount), 2) AS total_revenue
FROM charge_lines;
```

## Q02 — Highest-revenue ship

**Answer:** `Horizon — 300,156.37`

```sql
SELECT s.ship_name, ROUND(SUM(cl.line_amount), 2) AS revenue
FROM charge_lines cl
JOIN reservations r USING (reservation_id)
JOIN voyages v USING (voyage_id)
JOIN ships s USING (ship_id)
GROUP BY s.ship_name
ORDER BY revenue DESC, s.ship_name
LIMIT 1;
```

## Q03 — Revenue by product category

| Category | Revenue |
|---|---:|
| Activities | 206,827.64 |
| Beverage | 77,428.65 |
| Dining | 321,790.37 |
| Retail | 122,001.25 |
| Spa | 154,512.25 |

## Q04 — Highest-revenue outlet

**Answer:** `Harbor Kitchen — 321,790.37`

## Q05 — Returning guests

**Answer:** `530 unique guests`

The live database is the source of truth here. An older research note says 600; that older figure is not used for this benchmark answer key.

## Q06 — Reservation share belonging to returning guests

**Answer:** `47.08%` (`1,130 of 2,400 reservations`)

## Q07 — Highest average charge-line amount by cabin class

**Answer:** `Balcony — 34.18 average`

Reference averages: Interior `25.44`, Oceanview `29.24`, Balcony `34.18`. Suite has no charge-line observations in this generated snapshot and is therefore not treated as a zero.

## Q08 — Three highest-revenue voyages

| Rank | Voyage code | Ship | Start date | Revenue |
|---:|---|---|---|---:|
| 1 | VY-20250217-2 | Horizon | 2025-02-17 | 76,855.57 |
| 2 | VY-20251124-2 | Horizon | 2025-11-24 | 75,881.20 |
| 3 | VY-20260112-3 | Solstice | 2026-01-12 | 75,123.46 |

## Q09 — Voyage count and date range by ship

| Ship | Completed voyages | Earliest start | Latest start |
|---|---:|---|---|
| Aurora | 4 | 2025-01-06 | 2026-03-02 |
| Horizon | 4 | 2025-02-17 | 2026-04-20 |
| Solstice | 4 | 2025-04-07 | 2026-06-01 |

## Q10 — Revenue by ship and product category

| Ship | Activities | Beverage | Dining | Retail | Spa |
|---|---:|---:|---:|---:|---:|
| Aurora | 65,675.98 | 24,798.84 | 103,018.10 | 46,814.19 | 47,668.59 |
| Horizon | 68,628.70 | 26,490.67 | 103,966.22 | 39,789.86 | 61,280.92 |
| Solstice | 72,522.96 | 26,139.14 | 114,806.05 | 35,397.20 | 45,562.74 |

## Verification notes

- The answer key was computed with direct PostgreSQL aggregate and join queries against the local database.
- No OpenRouter model was used to produce or verify these answers.
- The benchmark should not be considered frozen until Jassim reviews and approves the English wording.
