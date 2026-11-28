"""Small Method 2 evidence UI and audit adapter for the local server."""
from __future__ import annotations

import html
import time
from pathlib import Path

from method1.audit import AuditRecord, AuditStore
from .hybrid import run_hybrid


DEFINITION_VERSION = "method2-current"


def _result_text(outcome) -> str | None:
    if outcome.semantic and outcome.semantic.rows:
        return "\n".join("|".join(row) for row in outcome.semantic.rows)
    if outcome.fallback:
        return outcome.fallback.answer
    return None


def run_and_audit(settings, audit: AuditStore, question_id: str, question: str,
                  session_id: str, model_client=None):
    started = time.monotonic()
    outcome = run_hybrid(settings, audit, question_id, question, session_id, model_client)
    elapsed = int((time.monotonic() - started) * 1000)
    if outcome.fallback is not None:
        audit.update_route(outcome.fallback.audit_run_id, route=outcome.route,
                           metric=outcome.request.metric, definition_version=DEFINITION_VERSION)
        audit.add_usage(outcome.fallback.audit_run_id,
                        input_tokens=outcome.router_usage.input_tokens,
                        output_tokens=outcome.router_usage.output_tokens,
                        estimated_cost=outcome.router_usage.estimated_cost)
        return outcome
    if outcome.semantic is not None:
        semantic = outcome.semantic
        audit.record(AuditRecord(
            question_id, question, session_id, semantic.status,
            sql=semantic.sql, result=_result_text(outcome), error=semantic.error,
            model=f"recipe:{semantic.metric}", provider=(outcome.router_usage.provider or "semantic-router"),
            input_tokens=outcome.router_usage.input_tokens, output_tokens=outcome.router_usage.output_tokens,
            estimated_cost=outcome.router_usage.estimated_cost, elapsed_ms=elapsed,
            route=outcome.route, metric=semantic.metric, definition_version=DEFINITION_VERSION,
        ))
        return outcome
    audit.record(AuditRecord(
        question_id, question, session_id, outcome.status, error=outcome.error,
        model=None, provider="semantic-router", input_tokens=0, output_tokens=0,
        estimated_cost=0.0, elapsed_ms=elapsed, route=outcome.route,
        metric=outcome.request.metric, definition_version=DEFINITION_VERSION,
    ))
    return outcome


def render_method2_page(audit: AuditStore, session_id: str, notice: str = "") -> str:
    records = [r for r in audit.all_records() if r["session_id"] == session_id]
    totals = audit.session_totals(session_id)
    cards = []
    # Keep the screen focused on the latest answer; the audit store still keeps
    # every run for accurate session totals.
    for row in reversed(records[-1:]):
        route = row.get("route") or ("method1_fallback" if row.get("provider") not in {"semantic", "semantic-router"} else "semantic_hit")
        route_class = "semantic" if route == "semantic_hit" else "fallback"
        raw = row.get("result") or row.get("error") or "No result"
        parts = raw.splitlines()
        if len(parts) == 1 and "|" not in parts[0]:
            answer = f"The answer is {parts[0]}"
        elif parts and all("|" not in p for p in parts):
            answer = f"I found {len(parts)} matching results for your question."
        else:
            answer = f"I found {len(parts)} structured results for your question."
        table = ""
        if len(parts) > 1 and any("|" in p for p in parts):
            width = max(len(p.split("|")) for p in parts)
            headers = ["Value" if i == 0 else f"Column {i+1}" for i in range(width)]
            table = "<table><thead><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in headers) + "</tr></thead><tbody>"
            table += "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in p.split("|")) + "</tr>" for p in parts[:200]) + "</tbody></table>"
        elif len(parts) > 1:
            table = "<ul>" + "".join(f"<li>{html.escape(p)}</li>" for p in parts[:200]) + "</ul>"
        evidence = ""
        if row.get("sql"):
            evidence = f"<details><summary>Show SQL and raw result</summary><pre>{html.escape(row.get('sql') or '')}\n\n{html.escape(row.get('result') or '')}</pre></details>"
        cards.append(f"<article class='run'><div class='run-head'><span class='route {route_class}'>{html.escape(route)}</span><span class='metric'>{html.escape(row.get('metric') or '—')}</span><span class='status'>{html.escape(row['status'])}</span></div><div class='question'>{html.escape(row['question'])}</div><div class='answer'>{html.escape(answer)}</div>{table}{evidence}<div class='meta'>This question · tokens: {(row.get('input_tokens') or 0)+(row.get('output_tokens') or 0):,} · cost: ${(row.get('estimated_cost') or 0):.6f} · model: {html.escape(row.get('model') or 'none')}</div></article>")
    note = f"<div class='notice'>{html.escape(notice)}</div>" if notice else ""
    return f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Method 2 · Semantic + Fallback</title><style>
:root{{--bg:#100d1f;--panel:#1b1630;--line:#3c3158;--ink:#f8f4ff;--muted:#b9aecf;--mint:#8de2c5;--purple:#a78bfa;--amber:#f5c56b}}
*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(circle at 80% -10%,#3b245d,#100d1f 45%);color:var(--ink);font:15px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}}main{{max-width:980px;margin:0 auto;padding:42px 24px 130px}}.eyebrow,.meta,.status,.metric{{font:11px ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--muted);letter-spacing:.06em}}h1{{font:500 42px Georgia,serif;letter-spacing:-.04em;margin:10px 0}}.lede{{color:var(--muted);font-size:18px;line-height:1.5;max-width:700px}}.summary{{display:flex;gap:12px;flex-wrap:wrap;margin:28px 0}}.stat{{background:var(--panel);border:1px solid var(--line);border-radius:13px;padding:13px 16px;min-width:150px}}.stat strong{{display:block;font-size:22px;margin-top:4px}}.run{{background:linear-gradient(145deg,#241b3e,#181328);border:1px solid var(--line);border-radius:16px;padding:20px;margin:18px 0;box-shadow:0 13px 28px #0003}}.run-head{{display:flex;gap:12px;align-items:center;flex-wrap:wrap}}.route{{padding:6px 9px;border-radius:999px;font:11px ui-monospace,SFMono-Regular,Menlo,monospace}}.route.semantic{{color:var(--mint);background:#10342b;border:1px solid #2b6d5b}}.route.fallback{{color:var(--amber);background:#352613;border:1px solid #735326}}.question{{font-size:20px;margin:16px 0 12px}}.answer{{background:#110d1d;border:1px solid #2d2444;border-radius:10px;padding:14px;white-space:pre-wrap;line-height:1.45}}details{{margin-top:13px;color:var(--purple)}}summary{{cursor:pointer}}pre{{white-space:pre-wrap;overflow:auto;background:#0b0911;padding:12px;border-radius:8px;color:#d8d0e9;font:11px ui-monospace,SFMono-Regular,Menlo,monospace}}.meta{{margin-top:13px;letter-spacing:0}}.notice{{background:#342614;border:1px solid #745426;color:var(--amber);padding:12px;border-radius:10px;margin:15px 0}}form{{position:fixed;bottom:0;left:0;right:0;padding:20px 24px;background:linear-gradient(transparent,#100d1f 25%);backdrop-filter:blur(12px)}}.composer{{max-width:930px;margin:0 auto;display:flex;gap:10px}}input{{flex:1;background:#211934;border:1px solid var(--line);border-radius:13px;color:var(--ink);padding:14px;font:15px inherit}}button{{background:linear-gradient(145deg,#a78bfa,#7c3aed);border:0;border-radius:11px;color:#fff;padding:0 20px;font-weight:700}}a{{color:var(--purple)}}
</style></head><body><main><div class='eyebrow'>METHOD 2 · ANSWER VIEW</div><h1>Semantic first. Fallback when needed.</h1><p class='lede'>One clean answer at a time. The session meter keeps token and cost totals; the evidence drawer shows how the answer was produced.</p>{note}<div class='summary'><div class='stat'><span class='eyebrow'>Session questions</span><strong>{totals['runs']}</strong></div><div class='stat'><span class='eyebrow'>Session tokens</span><strong>{(totals['input_tokens']+totals['output_tokens']):,}</strong></div><div class='stat'><span class='eyebrow'>Session cost</span><strong>${totals['estimated_cost']:.6f}</strong></div></div>{''.join(cards) or "<p class='lede'>Ask a question below to start a Method 2 run.</p>"}</main><form method='post' action='/method2/reset' style='bottom:78px;background:none;padding:0 24px'><div class='composer' style='justify-content:flex-end'><button type='submit' style='padding:10px 14px;background:#30264b;border:1px solid #5c4b84'>Reset session meter</button></div></form><form method='post' action='/method2/run'><div class='composer'><input name='question' required placeholder='Ask a question about the cruise database…'><input type='hidden' name='question_id' value='interactive'><button>Run →</button></div></form></body></html>"""
