# Method 2 Phase 2 — active recipe SQL verification

**Completed:** 2026-08-17  
**Database:** local synthetic `cruise_intelligence` PostgreSQL snapshot  
**Model calls:** none

## Result

| Gate | Result |
| --- | --- |
| Active recipe/input renderings compiled | 152 |
| Renderings accepted by read-only SQL safety validation | 152 / 152 |
| Renderings executed against PostgreSQL | 152 / 152 |
| Operational SQL results equal independently authored reference SQL | 152 / 152 |
| Frozen B01–B10 answer keys matched | 10 / 10 |

The verification command was:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 scripts/verify_method2_active_registry.py
```

## What was checked

The `onboard_revenue` recipe was checked across every active approved
combination: fleet/ship/category totals, by-category views, latest completed
voyage, each last-N value from 1 through 4, top-category views, and
chronological voyage views. The top-outlet, repeat-guest, and average-revenue-
per-reservation recipes were also directly checked.

Each operational query aggregates through its approved joins. Each reference
query separately constructs a scoped fact table (or completed-reservations
set for repeat guests) before calculating the result. This prevents the test
from merely comparing a query to a copy of itself.

## Boundary after this phase

The approved calculations now exist and are directly verified. They are not
yet connected to the live AI router or the new Method 2 chat UI; those are the
next phases. No benchmark question or independent answer key was changed.
