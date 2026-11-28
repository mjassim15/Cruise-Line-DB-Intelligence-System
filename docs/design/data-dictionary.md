# Data dictionary — the Cruise Intelligence sandbox

Every row is fictional. Guest names are invented; there is no real personal or payment information.

## Reference tables: things that exist

| Table | One row means | Important details |
|---|---|---|
| `ships` | one ship | Its name, code, capacity, and launch year. |
| `ports` | one destination port | Its fictional name and region. |
| `cabins` | one cabin on one ship | Its number, class, and capacity. |
| `guests` | one fictional traveller | First and last name, loyalty tier, and broad home region. |
| `outlets` | one place onboard that sells or books something | Dining, beverage, retail, spa, or activities. |
| `products` | one thing offered by an outlet | Its name, category, and list price. |

## Event tables: things that happened

| Table | One row means | It points to |
|---|---|---|
| `voyages` | one completed 7-day sailing | one ship. |
| `voyage_stops` | one port stop during one voyage | one voyage and one port. |
| `reservations` | one guest travelling on one voyage in one cabin | one guest, voyage, and cabin. |
| `charge_lines` | one individual onboard purchase | one reservation and one product. |

## Walk one purchase

Start with a row in `charge_lines`. Its `reservation_id` finds the person and voyage in `reservations`. Its `product_id` finds what was bought in `products`. That product points to an `outlet`. The reservation points to a `guest`, `cabin`, and `voyage`; the voyage points to a `ship`.

That is what “relational” means here: a small ID lets tables talk without repeating every detail on every purchase row.
