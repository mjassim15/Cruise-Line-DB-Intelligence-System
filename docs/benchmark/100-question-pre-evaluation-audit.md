# 100-question pre-evaluation audit

This is setup verification, not a run of Method 1, 2, or 3. It made no OpenRouter calls.

## Result

- All **100/100** independent reference SQL queries passed the read-only SQL safety check and re-produced their frozen columns and rows.
- Method 2 has **46 semantic-hit** labels and **54 fallback** labels. Every hit’s declared recipe and typed inputs passed the active-registry validator.
- Method 3 has **61 card-hit** labels and **39 fallback** labels when its actual local MiniLM retriever is run against the final question wording.
- The prior 46/46 Method 2/Method 3 count was not a target. The Method 3 labels were corrected to the observed retriever result; no questions, cards, thresholds, or models were changed.

## Question-to-key coverage

| Family | IDs | Keys re-executed | Mismatches |
| --- | --- | ---: | ---: |
| A — ship and fleet | Q001–Q016 | 16 | 0 |
| B — voyage performance | Q017–Q036 | 20 | 0 |
| C — product category | Q037–Q058 | 22 | 0 |
| D — category mix over voyages | Q059–Q074 | 16 | 0 |
| E — monetization and repeat guests | Q075–Q086 | 12 | 0 |
| F — outlets | Q087–Q100 | 14 | 0 |

Detailed machine-readable evidence: [`100-question-route-label-audit.json`](100-question-route-label-audit.json) and [`100-question-answer-key-audit.json`](100-question-answer-key-audit.json).
