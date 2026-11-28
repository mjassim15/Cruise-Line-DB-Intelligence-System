"""Focused local browser UI for the reset Method 1 pipeline."""

from __future__ import annotations

import html
import json
import re
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from .audit import AuditStore
from .config import Settings
from .database import check_database
from .final_benchmark import BENCHMARK_QUESTIONS
from .model_client import OpenRouterClient
from .results import QueryResult
from .runner import run_once
from .verification import matches_answer_key


_BENCHMARK_BY_QUESTION = {" ".join(item.question.lower().split()): item for item in BENCHMARK_QUESTIONS}


def _record_result(row: dict) -> QueryResult:
    try:
        return QueryResult(tuple(json.loads(row.get("result_columns_json") or "[]")), tuple(tuple(item) for item in json.loads(row.get("result_rows_json") or "[]")))
    except (TypeError, json.JSONDecodeError):
        return QueryResult((), ())


def _benchmark_item(question: str):
    return _BENCHMARK_BY_QUESTION.get(" ".join(question.lower().split()))


def _verify_benchmark_result(audit: AuditStore, run_id: int, question: str, result: QueryResult | None) -> None:
    item = _benchmark_item(question)
    if item is None or result is None:
        return
    expected = QueryResult(item.expected_columns, item.expected_rows)
    audit.update_verification(run_id, status="verified" if matches_answer_key(result, expected, order_sensitive=item.order_sensitive) else "failed", answer_key_id=item.question_id)


def _table_markup(result: QueryResult) -> str:
    if not result.columns:
        return ""
    header = "".join(f"<th>{html.escape(column)}</th>" for column in result.columns)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(value)}</td>" for value in row) + "</tr>" for row in result.rows)
    return f"<div class='table-wrap'><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>"


def _plain_answer(text: str) -> str:
    """Keep answer-model wording readable without rendering arbitrary Markdown."""
    return re.sub(r"(\*\*|__|`)", "", text).strip()


def _answer_markup(row: dict) -> str:
    result = _record_result(row)
    status = row.get("status") or "unknown"
    if status not in {"success", "answer_error"}:
        return f"<div class='error'>{html.escape(row.get('error') or 'No answer was produced.')}</div>"
    if status == "success" and row.get("answer_text"):
        headline = html.escape(_plain_answer(row["answer_text"]))
    elif status == "answer_error":
        headline = "The database returned the facts below, but the explanation step failed."
    elif result.rows:
        headline = "The database returned the facts below."
    else:
        headline = "No matching records were returned."
    warning = f"<div class='answer-warning'>{html.escape(row.get('answer_error') or row.get('error') or '')}</div>" if status == "answer_error" else ""
    sql_tokens = (row.get("input_tokens") or 0) + (row.get("output_tokens") or 0)
    answer_tokens = (row.get("answer_input_tokens") or 0) + (row.get("answer_output_tokens") or 0)
    sql_cost, answer_cost = row.get("estimated_cost") or 0, row.get("answer_estimated_cost") or 0
    details = (("Run status", status.replace("_", " ")), ("SQL-writing AI", f"{sql_tokens:,} tokens · ${sql_cost:.6f}"), ("Answer-writing AI", f"{answer_tokens:,} tokens · ${answer_cost:.6f}"), ("Total", f"{sql_tokens + answer_tokens:,} tokens · ${sql_cost + answer_cost:.6f} · {row.get('elapsed_ms') or 0} ms"))
    evidence = "".join(f"<dt>{html.escape(label)}</dt><dd>{html.escape(value)}</dd>" for label, value in details)
    return f"<div class='answer-head'>{headline}</div>{warning}{_table_markup(result)}<details><summary>Show evidence</summary><dl>{evidence}</dl><h4>SQL executed</h4><pre>{html.escape(row.get('sql') or 'No SQL executed.')}</pre><h4>Raw database result</h4><pre>{html.escape(row.get('result') or '')}</pre></details>"


def render_page(settings: Settings, audit: AuditStore, session_id: str, notice: str = "") -> str:
    totals = audit.session_totals(session_id)
    records = [row for row in audit.all_records() if row["session_id"] == session_id]
    transcript = "".join(f"<article class='message user'><div class='avatar'>You</div><div class='content'><div class='meta'>Question</div><div class='question'>{html.escape(row['question'])}</div></div></article><article class='message assistant'><div class='avatar assistant-avatar'>AI</div><div class='content'><div class='meta'>Method 1 · {html.escape((row.get('status') or '').replace('_', ' '))}</div><div class='answer'>{_answer_markup(row)}</div></div></article>" for row in records[-12:])
    notice_html = f"<div class='notice'>{html.escape(notice)}</div>" if notice else ""
    body = transcript or "<div class='empty'><h2>What would you like to know?</h2><p>Ask a question about revenue, voyages, categories, reservations, or outlets.</p></div>"
    return f"""<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Cruise Intelligence · Method 1</title><style>
:root{{--bg:#101018;--panel:#181720;--panel2:#211e2b;--line:#393543;--ink:#f4f1fa;--muted:#aaa4b4;--accent:#9e8cff;--red:#ffb4be}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}.app{{display:flex;min-height:100vh}}aside{{width:270px;background:#15141d;border-right:1px solid var(--line);padding:16px;display:flex;flex-direction:column;gap:16px}}.brand{{font:600 18px Georgia,serif}}.brand small{{display:block;color:var(--muted);font:12px sans-serif;margin-top:5px}}button{{font:inherit;cursor:pointer}}.new{{background:transparent;color:var(--ink);border:1px solid #514960;border-radius:10px;padding:11px;text-align:left}}.stats{{margin-top:auto;background:var(--panel2);border:1px solid var(--line);padding:13px;border-radius:12px}}.stats h3,.meta,h4{{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin:0 0 10px}}.stat{{display:flex;justify-content:space-between;border-top:1px solid #ffffff10;padding:8px 0;font-size:13px}}.stat span{{color:var(--muted)}}main{{flex:1;min-width:0}}header{{height:68px;border-bottom:1px solid var(--line);display:flex;align-items:center;padding:0 30px;background:#15141dcc}}h1{{font:500 20px Georgia,serif;margin:0}}header p{{margin:3px 0 0;color:var(--muted);font-size:12px}}.conversation{{width:min(860px,100%);margin:0 auto;padding:35px 28px 170px}}.empty{{text-align:center;margin:110px 0;color:var(--muted)}}.empty h2{{font:500 34px Georgia,serif;color:var(--ink);margin:0 0 10px}}.notice{{background:#2e2618;border:1px solid #705326;color:#f2c56e;padding:11px 13px;border-radius:10px;margin-bottom:16px}}.message{{display:flex;gap:12px;margin:26px 0}}.avatar{{width:34px;height:34px;flex:0 0 34px;border-radius:9px;display:grid;place-items:center;background:#e6e0ff;color:#3e3272;font-size:11px;font-weight:700}}.assistant-avatar{{background:#d7f5e9;color:#16795c}}.content{{min-width:0;flex:1}}.question,.answer{{line-height:1.55}}.answer-head{{font:500 17px Georgia,serif;margin-bottom:8px;white-space:pre-wrap}}.verification,.answer-warning{{font-size:12px;padding:7px 9px;border-radius:7px;margin:9px 0 12px}}.verified{{background:#13352b;color:#a6f0d3}}.unverified,.answer-warning{{background:#372917;color:#f2c56e}}.failed,.error{{color:var(--red);background:#391d25;border:1px solid #70313e;padding:11px;border-radius:9px}}.table-wrap{{overflow-x:auto;border:1px solid var(--line);border-radius:10px;margin:12px 0}}table{{width:100%;border-collapse:collapse;min-width:max-content;background:#15141d;font-size:13px}}th,td{{padding:9px 10px;text-align:left;border-bottom:1px solid #ffffff0d;white-space:nowrap}}th{{color:var(--muted);font:10px ui-monospace,SFMono-Regular,monospace;text-transform:uppercase;letter-spacing:.06em}}tr:last-child td{{border-bottom:0}}details{{margin-top:12px;color:var(--muted);font-size:12px}}summary{{cursor:pointer;color:#b9a7ff}}dl{{display:grid;grid-template-columns:max-content 1fr;gap:5px 12px;margin:12px 0}}dt{{color:var(--muted)}}dd{{margin:0;color:var(--ink)}}pre{{margin:0;background:#0d0c12;padding:10px;border-radius:7px;color:#dcd5ea;white-space:pre-wrap;overflow:auto;font:11px ui-monospace,SFMono-Regular,monospace}}.composer-wrap{{position:fixed;bottom:0;left:270px;right:0;padding:32px 28px 22px;background:linear-gradient(transparent,var(--bg) 30%)}}.composer{{width:min(860px,100%);margin:0 auto;position:relative}}textarea{{width:100%;min-height:64px;max-height:190px;resize:vertical;border:1px solid #514960;border-radius:14px;padding:15px 58px 15px 15px;background:#201d2b;color:var(--ink);font:15px inherit;outline:none}}textarea:focus{{border-color:var(--accent);box-shadow:0 0 0 3px #9e8cff22}}.send{{position:absolute;right:10px;bottom:14px;width:36px;height:36px;border:0;border-radius:10px;background:var(--accent);color:#fff;font-weight:700}}.send:disabled{{opacity:.55;cursor:wait}}.loading{{display:none;margin:0 0 9px;padding:9px 12px;color:#a9efd5;background:#123129;border:1px solid #286753;border-radius:9px;font-size:13px}}.loading.show{{display:block}}.hint{{font-size:11px;color:var(--muted);margin:8px 2px 0}}@media(max-width:720px){{aside{{display:none}}.composer-wrap{{left:0;padding:24px 14px 14px}}header{{padding:0 15px}}.conversation{{padding:24px 15px 150px}}h1{{font-size:17px}}}}
</style></head><body><div class='app'><aside><div class='brand'>Cruise Intelligence<small>Method 1 · completed-voyage database</small></div><form method='post' action='/reset'><button class='new' type='submit'>＋ New chat</button></form><div class='stats'><h3>This session</h3><div class='stat'><span>Questions</span><strong>{totals['runs']}</strong></div><div class='stat'><span>Tokens</span><strong>{totals['input_tokens'] + totals['output_tokens']:,}</strong></div><div class='stat'><span>Cost</span><strong>${totals['estimated_cost']:.6f}</strong></div><div class='stat'><span>Model</span><strong>{'ready' if settings.has_openrouter_key else 'needs API key'}</strong></div></div></aside><main><header><div><h1>Ask the cruise database</h1><p>Method 1 · fresh SQL for each question</p></div></header><section class='conversation'>{notice_html}{body}</section><div class='composer-wrap'><div class='composer'><div id='loading' class='loading'>Writing SQL, querying the database, then explaining the result…</div><form id='run-form' method='post' action='/run'><input type='hidden' name='question_id' value='interactive'><textarea id='question' name='question' required placeholder='Ask a question about the cruise database…'></textarea><button class='send' type='submit' aria-label='Send question'>↑</button><div class='hint'>Enter to send · Shift+Enter for a new line</div></form></div></div></main></div><script>const form=document.getElementById('run-form'),question=document.getElementById('question');question.addEventListener('keydown',event=>{{if(event.key==='Enter'&&!event.shiftKey){{event.preventDefault();form.requestSubmit();}}}});form.addEventListener('submit',event=>{{document.getElementById('loading').classList.add('show');event.currentTarget.querySelector('.send').disabled=true;}});</script></body></html>"""


def make_handler(settings: Settings, audit: AuditStore | None = None, client=None) -> type[BaseHTTPRequestHandler]:
    store, model_client, state = audit or AuditStore(Path(settings.audit_path)), client or OpenRouterClient(settings), {"session_id": uuid.uuid4().hex}

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, content_type: str, body: str) -> None:
            encoded = body.encode("utf-8"); self.send_response(status); self.send_header("Content-Type", content_type); self.send_header("Content-Length", str(len(encoded))); self.end_headers(); self.wfile.write(encoded)
        def _json(self, status: int, payload: dict) -> None: self._send(status, "application/json; charset=utf-8", json.dumps(payload, sort_keys=True))
        def do_GET(self) -> None:
            if self.path == "/": self._send(200, "text/html; charset=utf-8", render_page(settings, store, state["session_id"])); return
            if self.path == "/health":
                health = check_database(settings); self._json(200 if health.ok else 503, {"app": "method1", "status": "ok" if health.ok else "degraded", "database": {"connected": health.ok, "name": health.database, "user": health.user, "error": health.error}, "model_configured": bool(settings.openrouter_model), "api_key_configured": settings.has_openrouter_key}); return
            if self.path == "/runs": self._json(200, {"session_id": state["session_id"], "runs": store.all_records()}); return
            self._json(404, {"error": "not found"})
        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0")); values = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True)
            if self.path == "/reset": state["session_id"] = uuid.uuid4().hex; self._send(200, "text/html; charset=utf-8", render_page(settings, store, state["session_id"], "New session started. Earlier audit records were preserved.")); return
            if self.path != "/run": self._json(404, {"error": "not found"}); return
            question = values.get("question", [""])[0].strip()
            if not question: self._send(400, "text/html; charset=utf-8", render_page(settings, store, state["session_id"], "Enter a question first.")); return
            item = _benchmark_item(question); outcome = run_once(settings, store, item.question_id if item else "interactive", question, state["session_id"], model_client)
            _verify_benchmark_result(store, outcome.audit_run_id, question, outcome.result)
            self._send(200, "text/html; charset=utf-8", render_page(settings, store, state["session_id"], f"Method 1 · {outcome.status.replace('_', ' ')}"))
        def log_message(self, format: str, *args: object) -> None: return
    return Handler


def serve(settings: Settings) -> None:
    server = ThreadingHTTPServer((settings.host, settings.port), make_handler(settings)); print(f"Cruise Intelligence Method 1 listening on http://{settings.host}:{settings.port}"); server.serve_forever()
