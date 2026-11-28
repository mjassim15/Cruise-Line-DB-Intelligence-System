# Method 3 Phase 1 — approved catalog verification

**Run date:** 2026-08-17  
**Status:** passed

- 30 unique approved Method 3 cards/templates in `method3/catalog.py`.
- 135 permitted SQL renderings across reusable templates and fixed cards.
- Every rendering passed read-only SQL safety and ran directly against the local PostgreSQL snapshot.
- Every operational card/template result exactly matched a separately authored reference query that first builds a scoped purchase-fact table and then performs the requested aggregation.
- T01–T10 matched the frozen independent Method 1 answer keys B01–B10.
- Full local regression suite: 35 tests passed.

This is a construction verification, not a live Method 3 benchmark run. No embedding retrieval, OpenRouter request, or Method 3 UI was used; the later 100-question evaluation remains untouched.
