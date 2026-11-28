# Method 1 local interface

Phase 6 adds a dependency-free local browser page at `http://127.0.0.1:8000/`.
The page uses a ChatGPT-inspired conversation layout with a left context panel,
token progress meter, cost summary, message cards, and a visible loading state.

The page accepts a question ID and English question, runs one benchmark attempt,
shows the status/result or error, and displays current-session run, token, and
estimated-cost totals. `/runs` exposes the audit records locally and the reset
action starts a new session meter without deleting audit history.

With no local API key, the page reports a recorded `model_error`; it does not
silently use a substitute model or spend credits.
