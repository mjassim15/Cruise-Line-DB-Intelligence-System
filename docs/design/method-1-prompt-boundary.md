# Method 1 prompt boundary

The canonical prompt is implemented in `method1/prompt.py`.

For every request, the model receives only:

- the fixed PostgreSQL schema and relationship map;
- the English question;
- the instruction to return one read-only PostgreSQL statement.

It does not receive raw database rows, answer-key values, previous model SQL,
saved question-to-SQL cards, named semantic metrics, or retrieval examples.

The pilot uses temperature `0` and a provisional, configurable 2,000-token
output ceiling for every model. The ceiling is intentionally generous and may
be tuned after observing real SQL lengths; it is not a final benchmark result.
The same prompt builder and ceiling are used for every candidate model.
