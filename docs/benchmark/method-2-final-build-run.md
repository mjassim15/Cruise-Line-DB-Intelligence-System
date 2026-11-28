# Method 2 final build benchmark run

**Run date:** 2026-08-17  
**Session:** `method2-final-benchmark-b8d731383fce`  
**Result:** **10/10 correct**

This is the frozen B01–B10 construction benchmark used by Methods 1 and 3.
Every returned database result was compared with its independent PostgreSQL
answer key. All ten questions were approved Method 2 semantic hits; none fell
back to Method 1.

| ID | Recipe | Correct | Tokens | Cost | Latency |
| --- | --- | ---: | ---: | ---: | ---: |
| B01 | onboard_revenue | yes | 1,332 | $0.00008092 | 5,241 ms |
| B02 | onboard_revenue | yes | 1,360 | $0.00007062 | 4,531 ms |
| B03 | onboard_revenue | yes | 1,293 | $0.00006703 | 4,500 ms |
| B04 | top_outlet_by_revenue | yes | 1,334 | $0.00007833 | 10,180 ms |
| B05 | onboard_revenue | yes | 1,196 | $0.00006105 | 3,495 ms |
| B06 | onboard_revenue | yes | 1,261 | $0.00006374 | 4,025 ms |
| B07 | onboard_revenue | yes | 1,459 | $0.00009155 | 6,236 ms |
| B08 | onboard_revenue | yes | 1,694 | $0.00011630 | 7,822 ms |
| B09 | repeat_guest_count | yes | 1,192 | $0.00005620 | 5,208 ms |
| B10 | revenue_per_reservation_by_ship | yes | 1,214 | $0.00005964 | 2,834 ms |

**Totals:** 13,335 tokens; **$0.00074538** estimated cost; **54,072 ms** summed per-request latency.

## Run integrity

The local execution environment stopped the original process after B01–B06.
Those six completed rows were already verified correct. The same frozen
session was then resumed for B07–B10 only; no completed question was rerun,
and no recipe, prompt, question, answer key, or threshold changed between the
two execution segments. The official audit contains exactly one row for each
B01–B10 question.

## What this result means

It proves that the Method 2 router selected the correct approved semantic
recipe and inputs for this small construction-stage proof set, and that each
recipe returned the independently verified facts. It does not claim broad
unlimited question coverage or predict the later frozen 100-question
three-method evaluation.
