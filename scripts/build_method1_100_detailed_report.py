"""Render the completed Method 1 Q001–Q100 audit as a readable local HTML report."""

from __future__ import annotations

import html
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/benchmark/method-1-100-question-evaluation.json"
OUTPUT = ROOT / "docs/benchmark/method-1-100-question-detailed-report.html"


def money(value: float | None) -> str:
    return f"${(value or 0):,.8f}"


def main() -> None:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    usage = data["usage"]
    cards = "".join(
        f"<div class='metric'><span>{label}</span><b>{value}</b></div>"
        for label, value in (
            ("Correct database results", f"{data['passed']} / {data['questions_completed']}"),
            ("Total tokens", f"{usage['total_tokens']:,}"),
            ("Total estimated cost", money(usage['total_cost'])),
            ("Summed latency", f"{usage['total_latency_ms'] / 1000:,.1f}s"),
        )
    )
    entries = []
    for run in data["runs"]:
        status = "pass" if run["passed"] else "fail"
        result = {"columns": run["database_columns"], "rows": run["database_rows"]}
        answer = run["answer"] or "No natural-language answer was returned."
        entries.append(f"""
        <article class='run {status}'>
          <header><span class='id'>{html.escape(run['id'])}</span><span class='status'>{'Correct' if run['passed'] else 'Incorrect / failed'}</span><span>{html.escape(run['status'])}</span></header>
          <h2>{html.escape(run['question'])}</h2>
          <section><h3>Natural-language answer</h3><p>{html.escape(answer)}</p></section>
          <details><summary>Evidence and tracking</summary>
            <h3>Generated SQL</h3><pre>{html.escape(run['sql'] or 'No SQL was produced.')}</pre>
            <h3>Database result returned</h3><pre>{html.escape(json.dumps(result, indent=2))}</pre>
            <dl><dt>Answer-key result</dt><dd>{'Matched' if run['database_match'] else 'Did not match'}</dd>
                <dt>Answer present</dt><dd>{'Yes' if run['answer_present'] else 'No'}</dd>
                <dt>SQL-writing AI tokens / cost</dt><dd>{(run['sql_ai']['input_tokens'] or 0) + (run['sql_ai']['output_tokens'] or 0):,} / {money(run['sql_ai']['cost'])}</dd>
                <dt>Answer-writing AI tokens / cost</dt><dd>{(run['answer_ai']['input_tokens'] or 0) + (run['answer_ai']['output_tokens'] or 0):,} / {money(run['answer_ai']['cost'])}</dd>
                <dt>End-to-end latency</dt><dd>{(run['latency_ms'] or 0):,} ms</dd>
                <dt>Audit run ID</dt><dd>{run['audit_run_id']}</dd></dl>
            {f"<h3>Error</h3><pre>{html.escape(run['error'])}</pre>" if run['error'] else ''}
          </details>
        </article>""")
    page = f"""<!doctype html><html><head><meta charset='utf-8'><title>Method 1 — 100-question detailed report</title>
    <style>body{{font-family:system-ui,-apple-system,sans-serif;max-width:1100px;margin:40px auto;padding:0 18px;background:#fcfcfc;color:#202124}}h1{{margin-bottom:4px}}.muted{{color:#60656c}}.metrics{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:24px 0}}.metric,.run{{background:#fff;border:1px solid #dfe3e8;border-radius:10px;padding:16px}}.metric span{{display:block;color:#60656c;font-size:13px}}.metric b{{font-size:22px}}.run{{margin:14px 0;border-left:5px solid #26804a}}.run.fail{{border-left-color:#b74235}}header{{display:flex;gap:12px;align-items:center;color:#60656c;font-size:13px}}.id{{font-weight:750;color:#202124}}.status{{margin-left:auto;font-weight:700;color:#26804a}}.fail .status{{color:#b74235}}h2{{font-size:17px;margin:12px 0}}h3{{font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:#60656c}}p{{white-space:pre-wrap;line-height:1.5}}pre{{white-space:pre-wrap;overflow:auto;background:#f5f6f7;padding:12px;border-radius:6px}}dl{{display:grid;grid-template-columns:220px 1fr;gap:7px}}dt{{font-weight:650}}dd{{margin:0}}@media(max-width:700px){{.metrics{{grid-template-columns:repeat(2,1fr)}}dl{{grid-template-columns:1fr}}}}</style></head><body>
    <h1>Method 1 — 100-question detailed report</h1><p class='muted'>Frozen Q001–Q100 evaluation · {html.escape(data['model'])} · one attempt per question · generated from the stored audit.</p><div class='metrics'>{cards}</div><p class='muted'>Each entry shows the original question, the natural-language answer shown to the user, the actual database result, generated SQL, independent answer-key outcome, and all available usage/latency evidence.</p>{''.join(entries)}</body></html>"""
    OUTPUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUTPUT} with {len(data['runs'])} questions.")


if __name__ == "__main__":
    main()
