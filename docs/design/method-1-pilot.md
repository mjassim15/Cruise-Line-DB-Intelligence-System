# Method 1 three-model pilot

The pilot runner is `python3 -m method1.pilot`.

It runs the ten fixed benchmark questions against the three locked candidates:

- `openai/gpt-oss-20b`
- `openai/gpt-oss-120b`
- `qwen/qwen3-coder-30b-a3b-instruct`

Every attempt uses the same schema prompt, temperature `0`, provisional
2,000-token ceiling, safety validator, read-only PostgreSQL role, and audit
store. The runner makes no automatic retries or model substitutions. Results
are recorded in the ignored local SQLite audit database for Phase 8 evaluation.
