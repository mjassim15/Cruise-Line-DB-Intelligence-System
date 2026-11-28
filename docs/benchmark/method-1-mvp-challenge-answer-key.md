# Method 1 MVP challenge answer key

**Status:** independently verified 2026-08-16  
**Database:** local PostgreSQL `cruise_intelligence`  
**Source:** direct reference SQL executed against PostgreSQL; not model-generated

The exact reference SQL and returned values are recorded in the companion
implementation notes. These values are the factual oracle for the challenge
run; the conversational answer is evaluated separately.

| ID | Verified result shape |
|---|---|
| C01 | ship + average revenue per reservation + reservation count |
| C02 | ship + product category + ship revenue + category percentage |
| C03 | guest + completed voyage count + total spend |
| C04 | loyalty tier + average reservation spend + repeat-guest percentage |
| C05 | ship + highest category + highest revenue + lowest category + lowest revenue + gap |

## Verified values

- **C01:** Horizon — average revenue per reservation **375.20**, **800** reservations.
- **C02:** Aurora: Activities **22.81%**, Beverage **8.61%**, Dining **35.77%**, Retail **16.26%**, Spa **16.55%**; Horizon: Activities **22.86%**, Beverage **8.83%**, Dining **34.64%**, Retail **13.26%**, Spa **20.42%**; Solstice: Activities **24.63%**, Beverage **8.88%**, Dining **38.99%**, Retail **12.02%**, Spa **15.47%**.
- **C03:** Julian Cole — **4** voyages, **1,597.64**; Theo Hart — **4**, **1,476.91**; Caleb Lopez — **4**, **1,451.71**.
- **C04:** Blue **348.42 / 29.26%**; Gold **396.70 / 25.55%**; Platinum **434.57 / 39.36%**; Silver **370.29 / 30.35%**.
- **C05:** Aurora Dining vs Beverage: **103,018.10 / 24,798.84 / 78,219.26** gap; Horizon **103,966.22 / 26,490.67 / 77,475.55**; Solstice **114,806.05 / 26,139.14 / 88,666.91**.

The raw values and reference SQL are generated and checked by the MVP challenge
runner. No model is used to establish the answer key.
