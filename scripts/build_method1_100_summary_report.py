"""Render a compact executive HTML summary for Method 1's frozen 100-question run."""

from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/benchmark/method-1-100-question-evaluation.json"
OUTPUT = ROOT / "docs/benchmark/method-1-100-question-summary.html"
FAMILIES = (
    ("Ship & fleet revenue", 1, 16), ("Voyage performance", 17, 36),
    ("Category performance", 37, 58), ("Voyage-category mix", 59, 74),
    ("Monetization & repeat guests", 75, 86), ("Outlet performance", 87, 100),
)

def money(value: float) -> str: return f"${value:,.5f}"

def main() -> None:
    data = json.loads(SOURCE.read_text())
    runs, usage = data["runs"], data["usage"]
    by_id = {run["id"]: run for run in runs}
    correct = data["passed"]
    cards = (("Correct database answers", f"{correct} / 100", f"{correct}% accuracy"),
             ("Total AI tokens", f"{usage['total_tokens']:,}", "SQL generation + answer writing"),
             ("Estimated AI cost", money(usage["total_cost"]), "Entire 100-question run"),
             ("Average latency", f"{usage['total_latency_ms'] / 100 / 1000:.1f}s", "Per question, summed timing / 100"))
    card_html = "".join(f"<section class='metric'><div>{title}</div><strong>{value}</strong><small>{note}</small></section>" for title, value, note in cards)
    family_rows = []
    for name, first, last in FAMILIES:
        members = [by_id[f"Q{i:03d}"] for i in range(first, last + 1)]
        score = sum(run["passed"] for run in members)
        family_rows.append(f"<tr><td>{name}</td><td>{score} / {len(members)}</td><td>{score / len(members):.0%}</td></tr>")
    failed = [run for run in runs if not run["passed"]]
    failures = "".join(f"<tr><td>{run['id']}</td><td>{html.escape(run['question'])}</td><td>{'Database result differed from answer key' if not run['database_match'] else (run['error'] or 'No answer returned')}</td></tr>" for run in failed)
    page = f"""<!doctype html><html><head><meta charset='utf-8'><title>Method 1 — 100-question evaluation</title><style>
    :root{{color-scheme:light;font-family:Inter,ui-sans-serif,system-ui,sans-serif;color:#172033;background:#f6f7f9}}*{{box-sizing:border-box}}body{{max-width:1080px;margin:0 auto;padding:42px 22px}}h1{{font-size:30px;margin:0 0 8px}}h2{{font-size:18px;margin:36px 0 12px}}p{{line-height:1.55;color:#52606d}}.eyebrow{{font-size:12px;font-weight:750;letter-spacing:.1em;text-transform:uppercase;color:#5274a8}}.hero{{background:#fff;border:1px solid #dce2e9;border-radius:14px;padding:26px}}.metrics{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:20px}}.metric{{background:#fff;border:1px solid #dce2e9;border-radius:10px;padding:16px}}.metric div,.metric small{{display:block;color:#607080;font-size:12px}}.metric strong{{font-size:23px;display:block;margin:7px 0}}table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid #dce2e9;border-radius:10px;overflow:hidden}}th,td{{padding:12px 14px;border-bottom:1px solid #e7ebef;text-align:left;vertical-align:top}}th{{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:#607080;background:#fafbfc}}tr:last-child td{{border-bottom:0}}.callout{{border-left:4px solid #5274a8;padding:3px 0 3px 14px;margin:18px 0}}.foot{{font-size:13px;margin-top:28px}}@media(max-width:760px){{.metrics{{grid-template-columns:repeat(2,1fr)}}td:nth-child(2){{max-width:270px}}}}</style></head><body>
    <div class='eyebrow'>Cruise Line DB Intelligence · Method 1</div><h1>100-question evaluation</h1>
    <p>Natural language → AI-written SQL → read-only PostgreSQL → AI-written natural-language answer.</p>
    <div class='hero'><strong>Headline result: {correct}% correct database answers.</strong><p class='callout'>This is a one-attempt evaluation against independently authored, frozen PostgreSQL answer keys. It measures the current small-scope NL-to-SQL build; it is not a claim of universal NL-to-SQL reliability.</p><div class='metrics'>{card_html}</div></div>
    <h2>Where it performed best</h2><table><thead><tr><th>Decision area</th><th>Correct</th><th>Accuracy</th></tr></thead><tbody>{''.join(family_rows)}</tbody></table>
    <h2>Questions that missed the independent answer key</h2><p>These are the exact failures to discuss honestly. The detailed raw SQL, database rows, model answer, token split, and audit ID for all 100 questions remain in the separate detailed report and JSON audit.</p><table><thead><tr><th>ID</th><th>Question</th><th>What happened</th></tr></thead><tbody>{failures}</tbody></table>
    <p class='foot'>Model: {html.escape(data['model'])}. Stored evaluation session: {html.escape(data['session_id'])}. Natural-language answers were generated for successful runs after their database query completed.</p>
    </body></html>"""
    OUTPUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUTPUT}")

if __name__ == "__main__": main()
