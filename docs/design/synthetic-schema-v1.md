# Synthetic Cruise Intelligence Testbed — Schema V1

**Decision date:** 2026-08-15  
**Purpose:** a small, enterprise-shaped synthetic database for testing leadership intelligence questions. It is representative, not any real cruise line's schema.

## Boundary

Schema V1 contains ten connected tables. It represents a ship, its voyages, people, itinerary, and spending without trying to reproduce a full cruise-line system.

```text
ships → voyages → voyage_stops → ports
  │         │
  └→ cabins │
            └→ reservations ← guests
                  │
                  └→ charge_lines ← products ← outlets
```

## Tables

| Table | One row means | Important connections |
|---|---|---|
| `ships` | One ship | Has voyages, cabins, and outlets. |
| `voyages` | One sailing of one ship | Has status, dates, stops, and reservations. |
| `ports` | One port | Is visited through `voyage_stops`. |
| `voyage_stops` | One stop on one voyage | Points to a voyage and port. |
| `cabins` | One cabin on one ship | Can be assigned through a reservation. |
| `guests` | One fictional guest | Has reservations; includes invented first and last names but no real personal data. |
| `reservations` | One guest travelling on one voyage in one cabin | Connects a guest, voyage, and cabin. |
| `outlets` | One place on a ship where something is sold or booked | Belongs to a ship; sells products. |
| `products` | One product, service, or activity | Belongs to an outlet and has a clear business category. |
| `charge_lines` | One individual purchase or charge | Connects a reservation to a product and records amount and time. |

## What this supports

Leadership can ask about voyage performance, passenger spending, product or outlet performance, ships, and itinerary or port patterns. Excursion-specific bookings, spa, crew, loyalty, and inventory are later additions—not Schema V1 requirements.

## Testbed data flow assumption

For this testbed, each completed voyage is treated as a one-way batch of new operational data: **ship source data → sync/ETL → the analytics database → the intelligence layer**. The intelligence layer reads the landed copy and does not write data back to the source. The testbed is frozen in time: it contains completed voyages only, with no in-progress voyage data.

This is a stated prototype assumption, not a claim about any real company's configuration.

## Design rules

- Use readable, synthetic table and column names.
- Keep money in `charge_lines`; calculate summaries from those rows.
- Connect tables with IDs instead of repeating names and details.
- Keep guest data fictional and non-sensitive: invented names are allowed; real contact, identity, and payment data are not.
- Add later business areas as connected tables rather than stretching existing tables beyond their job.
