# Method 1 + Method 3 construction catalog

**Phase 0 status:** complete and frozen on 2026-08-17.

This is the frozen 30-question construction catalog for the shared Method 1 and
Method 3 build. It is not the later 100-question held-out evaluation.

- Five questions cover each locked decision area: fleet/ship revenue, voyage
  performance, product categories, voyage-category mix, revenue per reservation,
  and outlet performance.
- The authoritative machine-readable cards, question wording, approved
  paraphrases, static SQL, and answer-key references are in `method3/cards.py`.
- `scripts/verify_method13_catalog.py` runs every card directly against the
  local PostgreSQL snapshot and compares it with its independent reference query.
- A Method 3 card executes saved reviewed SQL unchanged. A non-match must visibly
  fall back to Method 1; it is never automatically added to the card bank.

## Phase 0 success record

- 30 approved cards passed SQL-safety validation.
- 30/30 cards returned the same result as their direct PostgreSQL reference query.
- 90/90 canonical card questions and approved rewordings selected their intended card.
- The separate 100-question evaluation bank was not created, populated, or run.

The next phase may improve Method 1's general SQL-writing behavior, but it may
not silently alter this catalog, its cards, or its reference answers after
seeing a model result.
