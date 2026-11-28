# Method 2 Phase 0 — Inherited Scope and Baseline

**Status:** Phase 0 complete on 2026-08-16

## Inherited Method 1 boundary

Method 2 uses the exact same local PostgreSQL database, synthetic completed-
voyage dataset, ten benchmark questions, independently verified answer key,
read-only database role, correctness rules, and audit fields as Method 1.

Method 2 does not inherit Method 4 retrieval cards, and it does not change the
Method 1 answer key based on model output.

## Question coverage candidates

These are coverage candidates for Phase 1 metric inventory. They are not yet
approved semantic definitions.

| ID | Method 1 question family | Candidate semantic recipe | Initial route expectation |
|---|---|---|---|
| Q01 | Total onboard revenue | `onboard_revenue` | Semantic candidate |
| Q02 | Revenue by ship / top ship | `onboard_revenue` grouped by ship | Semantic candidate |
| Q03 | Revenue by product category | `onboard_revenue` grouped by category | Semantic candidate |
| Q04 | Revenue by outlet / top outlet | `outlet_revenue` | Semantic candidate |
| Q05 | Unique repeat guests | `repeat_guest_count` | Semantic candidate |
| Q06 | Returning-guest reservation share | `returning_reservation_share` | Semantic candidate |
| Q07 | Average charge by cabin class | `average_charge_amount` grouped by cabin class | Semantic candidate |
| Q08 | Top voyages by revenue | `onboard_revenue` grouped by voyage, ordered and limited | Semantic candidate |
| Q09 | Voyage count and date range by ship | `completed_voyage_summary` | Semantic candidate |
| Q10 | Revenue by ship and category | `onboard_revenue` grouped by ship and category | Semantic candidate |

The same underlying recipe may support multiple questions through dimensions,
filters, ordering, and limits. Phase 1 decides which candidates become actual
approved recipes and whether any should remain Method 1 fallback cases.

## Method 1 testing layers to preserve

The word “testing” referred to several separate layers:

1. **Synthetic database validation** — the generated PostgreSQL dataset was
   checked for relationships, dates, and repeatability.
2. **Independent answer-key verification** — direct PostgreSQL reference
   queries calculated the correct answers without OpenRouter or a model.
3. **SQL safety testing** — only one read-only `SELECT` or `WITH ... SELECT`
   could run; writes, multiple statements, comments, and unsafe commands were
   rejected.
4. **Database permission testing** — execution used the restricted
   `method1_reader` role rather than a write-capable application account.
5. **Application/unit tests** — prompts, empty inputs, audit records, answer
   composition, insight rules, browser rendering, and reset behavior were
   tested with local fakes.
6. **Three-model pilot** — 10 fixed questions × 3 models = 30 runs, using the
   same prompt boundary and temperature 0. Results were compared to the answer
   key; failures were not silently repaired.
7. **MVP challenge** — five additional challenge questions tested fact
   correctness separately from conversational answer composition. The verified
   database result remained authoritative even when prose used a safe fallback.

## Phase 0 success check

- All 10 Method 1 question IDs are inherited unchanged: **passed**.
- The independent answer key is available for Method 2: **passed**.
- Method 2 has a documented candidate coverage map: **passed**.
- Method 2 does not use retrieval cards or alter the Method 1 benchmark: **passed**.
- A remaining user decision is required before starting Phase 1: **none for
  the initial prototype scope**. Phase 1 will propose and verify the first
  recipes; it will not assume every candidate is automatically approved.
