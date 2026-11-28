# 100-question three-method evaluation bank — final wording

**Status:** final question wording, frozen on 2026-08-17. This is questions
only; independent PostgreSQL answer keys and expected Method 2/3 routes must
be added before methods are run.

## Fairness contract

- Every method receives only the exact **Question** text below.
- `Onboard revenue` means `SUM(charge_lines.line_amount)`; every question uses completed voyages only.
- `Latest` and `last N` refer to a ship's own completed-voyage history; N is 1–4.
- Levels are evaluation-design notes, not model input: 1 = direct KPI, 2 = comparison/ranking, 3 = scoped multi-step view.
- Each question is a factual founder-level insight request—not a causal, forecast, profit, recommendation, or unsupported growth request.

## A. Fleet and ship revenue — revenue base and asset hierarchy (Q001–Q016)

| ID | Level | Question |
| --- | --- | --- |
| Q001 | 1 | What is total onboard revenue across all completed voyages? |
| Q002 | 1 | Show onboard revenue for each ship across all completed voyages. |
| Q003 | 1 | Which ship generated the most onboard revenue, and how much? |
| Q004 | 2 | Which ship generated the least onboard revenue, and how much? |
| Q005 | 1 | How much onboard revenue did Aurora generate across all completed voyages? |
| Q006 | 1 | How much onboard revenue did Horizon generate across all completed voyages? |
| Q007 | 1 | How much onboard revenue did Solstice generate across all completed voyages? |
| Q008 | 2 | Rank all ships by onboard revenue across all completed voyages, highest first. |
| Q009 | 2 | Show total onboard revenue for Aurora, Horizon, and Solstice in alphabetical ship order. |
| Q010 | 2 | Which two ships generated the most onboard revenue across all completed voyages? |
| Q011 | 2 | Which ship ranked second in onboard revenue across all completed voyages? |
| Q012 | 2 | Give the highest-revenue ship and the next-highest-revenue ship, with both totals. |
| Q013 | 2 | Show total onboard revenue for each ship, highest first. |
| Q014 | 3 | Show each ship's total onboard revenue and rank it from highest to lowest. |
| Q015 | 3 | Between Aurora and Horizon, which ship generated more onboard revenue, and by how much? |
| Q016 | 3 | Give the voyage code, ship name, and total revenue for the voyage with the highest revenue. |

## B. Voyage performance — current performance and recent voyage pattern (Q017–Q036)

| ID | Level | Question |
| --- | --- | --- |
| Q017 | 1 | How much onboard revenue did Aurora generate on its most recent completed voyage? |
| Q018 | 1 | How much onboard revenue did Horizon generate on its most recent completed voyage? |
| Q019 | 1 | How much onboard revenue did Solstice generate on its most recent completed voyage? |
| Q020 | 2 | How much onboard revenue did Aurora generate across its last two completed voyages? |
| Q021 | 2 | How much onboard revenue did Horizon generate across its last two completed voyages? |
| Q022 | 2 | How much onboard revenue did Solstice generate across its last two completed voyages? |
| Q023 | 2 | How much onboard revenue did Aurora generate across its last three completed voyages? |
| Q024 | 2 | How much onboard revenue did Horizon generate across its last three completed voyages? |
| Q025 | 2 | How much onboard revenue did Solstice generate across its last three completed voyages? |
| Q026 | 3 | Show onboard revenue by voyage for Aurora's last three completed voyages in chronological order. |
| Q027 | 3 | Show onboard revenue by voyage for Horizon's last three completed voyages in chronological order. |
| Q028 | 3 | Show onboard revenue by voyage for Solstice's last three completed voyages in chronological order. |
| Q029 | 3 | Which of Aurora's last three completed voyages generated the most onboard revenue? |
| Q030 | 3 | Which of Horizon's last three completed voyages generated the most onboard revenue? |
| Q031 | 3 | Which of Solstice's last three completed voyages generated the most onboard revenue? |
| Q032 | 3 | Show onboard revenue by voyage for Aurora's last four completed voyages in chronological order. |
| Q033 | 3 | Show onboard revenue by voyage for Horizon's last four completed voyages in chronological order. |
| Q034 | 3 | Show onboard revenue by voyage for Solstice's last four completed voyages in chronological order. |
| Q035 | 2 | How much onboard revenue did Aurora generate on voyage VY-20260302-1? |
| Q036 | 2 | How much onboard revenue did Horizon generate on voyage VY-20260420-2? |

## C. Product-category performance — what guests buy and where category leaders sit (Q037–Q058)

| ID | Level | Question |
| --- | --- | --- |
| Q037 | 1 | What is onboard revenue by product category across all completed voyages? |
| Q038 | 1 | Which product category generated the most onboard revenue across all completed voyages? |
| Q039 | 2 | Which product category generated the least onboard revenue across all completed voyages? |
| Q040 | 1 | How much Dining revenue was generated across all completed voyages? |
| Q041 | 1 | How much Beverage revenue was generated across all completed voyages? |
| Q042 | 1 | How much Retail revenue was generated across all completed voyages? |
| Q043 | 1 | How much Spa revenue was generated across all completed voyages? |
| Q044 | 1 | How much Activities revenue was generated across all completed voyages? |
| Q045 | 2 | Show Aurora's onboard revenue by product category across all completed voyages. |
| Q046 | 2 | Show Horizon's onboard revenue by product category across all completed voyages. |
| Q047 | 2 | Show Solstice's onboard revenue by product category across all completed voyages. |
| Q048 | 3 | For Aurora's last three completed voyages, which product category generated the most revenue? |
| Q049 | 3 | For Horizon's last three completed voyages, which product category generated the most revenue? |
| Q050 | 3 | For Solstice's last three completed voyages, which product category generated the most revenue? |
| Q051 | 3 | How much Dining revenue did Aurora generate across its last three completed voyages? |
| Q052 | 3 | How much Beverage revenue did Horizon generate across its last three completed voyages? |
| Q053 | 3 | How much Spa revenue did Solstice generate across its last three completed voyages? |
| Q054 | 3 | How much Activities revenue did Aurora generate on its most recent completed voyage? |
| Q055 | 3 | How much Retail revenue did Horizon generate on its most recent completed voyage? |
| Q056 | 3 | How much Dining revenue did Solstice generate across its last two completed voyages? |
| Q057 | 3 | For Aurora's last four completed voyages, show onboard revenue by product category. |
| Q058 | 3 | For Horizon's last four completed voyages, show onboard revenue by product category. |

## D. Voyage-category mix — how the commercial mix differs from voyage to voyage (Q059–Q074)

| ID | Level | Question |
| --- | --- | --- |
| Q059 | 3 | For each of Aurora's last three completed voyages, show onboard revenue by product category. |
| Q060 | 3 | For each of Horizon's last three completed voyages, show onboard revenue by product category. |
| Q061 | 3 | For each of Solstice's last three completed voyages, show onboard revenue by product category. |
| Q062 | 3 | For each of Aurora's last two completed voyages, show Dining revenue by voyage in chronological order. |
| Q063 | 3 | For each of Horizon's last two completed voyages, show Beverage revenue by voyage in chronological order. |
| Q064 | 3 | For each of Solstice's last two completed voyages, show Spa revenue by voyage in chronological order. |
| Q065 | 2 | On Aurora's most recent completed voyage, show onboard revenue by product category. |
| Q066 | 2 | On Horizon's most recent completed voyage, show onboard revenue by product category. |
| Q067 | 2 | On Solstice's most recent completed voyage, show onboard revenue by product category. |
| Q068 | 3 | Which category generated the most revenue on Aurora voyage VY-20260302-1? |
| Q069 | 3 | Which category generated the most revenue on Horizon voyage VY-20260420-2? |
| Q070 | 3 | Which category generated the most revenue on Solstice voyage VY-20260601-3? |
| Q071 | 3 | How much Dining revenue did Aurora generate on voyage VY-20260302-1? |
| Q072 | 3 | How much Beverage revenue did Horizon generate on voyage VY-20260420-2? |
| Q073 | 3 | How much Spa revenue did Solstice generate on voyage VY-20260601-3? |
| Q074 | 3 | For each of Aurora's last four completed voyages, show onboard revenue by product category. |

## E. Revenue per reservation and repeat guests — monetization quality (Q075–Q086)

| ID | Level | Question |
| --- | --- | --- |
| Q075 | 1 | What was average onboard revenue per reservation for each ship? |
| Q076 | 2 | Which ship had the highest average onboard revenue per reservation? |
| Q077 | 2 | Which ship had the lowest average onboard revenue per reservation? |
| Q078 | 2 | What was Aurora's average onboard revenue per reservation across all completed voyages? |
| Q079 | 2 | What was Horizon's average onboard revenue per reservation across all completed voyages? |
| Q080 | 2 | What was Solstice's average onboard revenue per reservation across all completed voyages? |
| Q081 | 3 | What was Aurora's average onboard revenue per reservation across its last three completed voyages? |
| Q082 | 3 | What was Horizon's average onboard revenue per reservation across its last three completed voyages? |
| Q083 | 3 | What was Solstice's average onboard revenue per reservation across its last three completed voyages? |
| Q084 | 3 | What was average onboard revenue per reservation on Aurora's most recent completed voyage? |
| Q085 | 3 | Compare onboard revenue per reservation across Aurora's last three completed voyages in chronological order. |
| Q086 | 2 | How many unique guests sailed on more than one completed voyage? |

## F. Outlet performance — the commercial outlet portfolio (Q087–Q100)

| ID | Level | Question |
| --- | --- | --- |
| Q087 | 1 | Which onboard outlet generated the most revenue across all completed voyages, and how much? |
| Q088 | 2 | Which onboard outlet generated the least revenue across all completed voyages, and how much? |
| Q089 | 2 | Rank all onboard outlets by revenue across all completed voyages, highest first. |
| Q090 | 2 | Show Aurora's onboard outlets by revenue across all completed voyages. |
| Q091 | 2 | Show Horizon's onboard outlets by revenue across all completed voyages. |
| Q092 | 2 | Show Solstice's onboard outlets by revenue across all completed voyages. |
| Q093 | 3 | Rank Aurora's onboard outlets by revenue across its last three completed voyages. |
| Q094 | 3 | Rank Horizon's onboard outlets by revenue across its last three completed voyages. |
| Q095 | 3 | Rank Solstice's onboard outlets by revenue across its last three completed voyages. |
| Q096 | 3 | Which outlet generated the most revenue on Aurora voyage VY-20260302-1? |
| Q097 | 3 | Which outlet generated the most revenue on Horizon voyage VY-20260420-2? |
| Q098 | 3 | Which outlet generated the most revenue on Solstice voyage VY-20260601-3? |
| Q099 | 2 | How much revenue did Harbor Kitchen generate across all completed voyages? |
| Q100 | 3 | Show the top three onboard outlets by revenue across all completed voyages. |

## Required next step before evaluation

1. Write an independent PostgreSQL answer key for every Q001–Q100 question.
2. Pre-label each question's expected Method 2 semantic hit/fallback and Method 3 card hit/fallback route.
3. Do not change any question wording after keys and route labels are frozen.
4. Run each method once per question and score database facts, route, tokens, cost, latency, and failures.
