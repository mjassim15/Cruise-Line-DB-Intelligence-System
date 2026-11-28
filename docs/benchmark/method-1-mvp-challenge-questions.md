# Method 1 MVP challenge questions

These questions extend the original ten-question regression suite. They are
harder, but each still has one clear analytical target so its answer can be
independently verified with one PostgreSQL reference query.

| ID | Difficulty | Question | Expected shape |
|---|---|---|---|
| C01 | Advanced | Which ship had the highest average onboard revenue per reservation, and what were its average revenue and reservation count? | One ship, average, count |
| C02 | Advanced | For each ship, what percentage of that ship's onboard revenue came from each product category? | Fifteen ship/category rows with percentages |
| C03 | Advanced | Which three guests sailed on the most completed voyages, and how much did each spend across all of those voyages? | Three ordered guest rows |
| C04 | Advanced | For each loyalty tier, what was the average spend per reservation and what percentage of guests in that tier sailed on more than one completed voyage? | Tier-level metrics |
| C05 | Advanced | For each ship, which product category generated the most revenue, which generated the least, and what was the revenue gap? | Three ship-level comparison rows |

## Evaluation boundary

These remain single-question/single-SQL tests. They test richer grouping,
percentages, joins, ranking, and comparison without adding query decomposition.
The original Q01–Q10 suite remains the regression baseline.
