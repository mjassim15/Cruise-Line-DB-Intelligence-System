# Verified conversational answer iteration plan

**Purpose:** add a useful ChatGPT-style answer layer without weakening the
database verification and audit trail.

## Phase 1 — Shared response contract and interaction rules

Define the response object shared by all three methods. Specify answer types,
insight rules, evidence fields, table/chart payloads, caveats, and the
progressive typing behavior. No production UI change is required in this phase.

**Success:** every method can be evaluated against the same contract; a fact,
table, comparison, trend, and exception each have an unambiguous format; the
typing effect is defined as presentation behavior rather than fabricated model
output.

## Phase 2 — Answer composer (**complete**)

The implementation now has a bounded language-composition step after verified
database execution, plus a deterministic fallback. The language model receives
only verified result context; it does not write SQL or become the fact oracle.
Numeric and unsupported-causation checks validate its prose before display.

**Success:** a natural-language answer is produced when the composer is
available, a deterministic answer is used when it is not, the raw result and
evidence are preserved, structured rows remain structured, and invalid claims
fall back safely. Covered by automated unit tests.

## Phase 3 — Renderer and progressive answer display (**complete**)

The local UI now reveals verified prose progressively, like ChatGPT, while
rendering multi-cell results as controlled HTML tables. Loading and error states
remain explicit, and failed/pending results are not presented as verified.

**Success:** render smoke tests confirm the typing behavior and structured-table
markup without adding a model call.

## Phase 4 — Insight rules and business framing (**complete**)

The first rules are deterministic and evidence-bound: comparison winner, trend
direction, and threshold exception. Every generated insight carries its basis
and a caveat. Simple facts receive no forced insight, and causal explanations
are not generated.

**Success:** automated tests confirm supported comparison insights and confirm
that simple facts receive no forced insight.

## Phase 5 — Cross-method evaluation

Run the same question set through all three methods and score both retrieval
correctness and answer usefulness. Keep the raw SQL/result benchmark visible as
the technical evidence.

**Success:** the comparison reports correctness, format quality, insight
justification, tokens, cost, time, and where the model operated.

## Phase 6 — Leadership review iteration

Review representative answers as a leadership user and revise wording,
formats, and insight thresholds. This phase is where Jassim decides what feels
useful rather than merely technically impressive.

**Success:** the answer is understandable without SQL knowledge and an admin
can trace it back to the verified evidence.
