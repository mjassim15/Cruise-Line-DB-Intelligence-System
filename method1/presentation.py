"""Self-contained HTML review presentation for the model pilot."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

from .audit import AuditStore
from .pilot import MODELS, QUESTIONS


EXPECTED = {
    "Q01": ("882560.16",),
    "Q02": ("horizon", "300156.37"),
    "Q03": ("206827.64", "77428.65", "321790.37", "122001.25", "154512.25"),
    "Q04": ("harbor kitchen", "321790.37"),
    "Q05": ("530",),
    "Q06": ("47.08",),
    "Q07": ("balcony", "34.18"),
    "Q08": ("vy-20250217-2", "76855.57", "vy-20251124-2", "75881.20", "vy-20260112-3", "75123.46"),
    "Q09": ("aurora", "2025-01-06", "2026-03-02", "horizon", "2025-02-17", "2026-04-20", "solstice", "2025-04-07", "2026-06-01"),
    "Q10": ("65675.98", "24798.84", "103018.10", "46814.19", "47668.59", "68628.70", "26490.67", "103966.22", "39789.86", "61280.92", "72522.96", "26139.14", "114806.05", "35397.20", "45562.74"),
}


def _evaluate(question_id: str, row: dict | None) -> tuple[str, str]:
    if not row:
        return "not_run", "This model has not been run for this question yet."
    if row["status"] != "success":
        return "failed", f"Run status: {row['status']}. {row.get('error') or ''}".strip()
    answer = (row.get("result") or "").lower()
    missing = []
    numeric_values = [float(value) for value in re.findall(r"\d+(?:\.\d+)?", answer)]
    for token in EXPECTED.get(question_id, ()):
        if token in answer:
            continue
        try:
            expected_number = float(token)
        except ValueError:
            missing.append(token)
            continue
        if not any(abs(value - expected_number) <= 0.011 for value in numeric_values):
            missing.append(token)
    if not missing:
        return "correct", "The database result contains all expected reference values."
    return "pending", "Needs review against the verified answer key; missing reference values: " + ", ".join(missing[:4])


def build_presentation(audit_path: str | Path) -> str:
    records = AuditStore(Path(audit_path)).all_records()
    pilot_records = [row for row in records if row["session_id"].startswith("pilot-")]
    latest_session = pilot_records[-1]["session_id"] if pilot_records else ""
    pilot_records = [row for row in pilot_records if row["session_id"] == latest_session]
    data = []
    for model in MODELS:
        model_rows = {row["question_id"]: row for row in pilot_records if row.get("model") == model}
        data.append({
            "model": model,
            "runs": sum(1 for row in model_rows.values() if row.get("status") == "success"),
            "total": len(model_rows),
            "questions": [
                {"id": question_id, "text": question, "row": model_rows.get(question_id), "evaluation": _evaluate(question_id, model_rows.get(question_id))}
                for question_id, question in QUESTIONS
            ],
        })
    payload = json.dumps(data, ensure_ascii=True)
    return f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>Method 1 Pilot Review</title><style>
:root{{--bg:#100d18;--panel:#191426;--card:#211a32;--line:#3a2e54;--ink:#f7f2ff;--muted:#aaa1bc;--purple:#a78bfa;--mint:#67e8c1;--amber:#f7c77d;--red:#fb8c9a}}
*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(circle at 78% -10%,#39255c,#100d18 45%);color:var(--ink);font:15px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}}
.wrap{{max-width:1080px;margin:0 auto;padding:46px 26px 80px}}.eyebrow{{font:11px monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--mint)}}h1{{font:500 42px Georgia,serif;letter-spacing:-.04em;margin:10px 0 8px}}.lede{{color:var(--muted);max-width:680px;line-height:1.55}}
.tabs{{display:flex;gap:8px;margin:30px 0 18px;flex-wrap:wrap}}.tab{{background:#1a1528;border:1px solid var(--line);color:var(--muted);border-radius:999px;padding:10px 15px;cursor:pointer}}.tab.active{{background:#4b347b;color:#fff;border-color:#8f6ee1;box-shadow:0 7px 18px #6d42c744}}
.summary{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:24px}}.metric{{background:#1a1528;border:1px solid var(--line);border-radius:13px;padding:13px 16px;min-width:150px}}.metric b{{display:block;font-size:22px;margin-top:4px}}.metric span{{color:var(--muted);font:11px monospace;text-transform:uppercase;letter-spacing:.08em}}
.question{{display:none;background:linear-gradient(145deg,#251b3a,#1b1529);border:1px solid var(--line);border-radius:17px;padding:24px;box-shadow:0 16px 34px #0000003d}}.question.active{{display:block}}.qhead{{display:flex;justify-content:space-between;gap:20px;align-items:start}}.qid{{font:11px monospace;color:var(--purple);letter-spacing:.1em}}h2{{font:21px Georgia,serif;font-weight:500;line-height:1.25;margin:8px 0 0}}.status{{font:11px monospace;border-radius:999px;padding:6px 9px;white-space:nowrap}}.status.correct{{background:#123b32;color:var(--mint)}}.status.pending{{background:#45331b;color:var(--amber)}}.status.failed{{background:#48232e;color:var(--red)}}.status.not_run{{background:#30293b;color:var(--muted)}}
.answer{{margin-top:22px;background:#171221;border:1px solid #302641;border-radius:12px;padding:16px;white-space:pre-wrap;overflow:auto;line-height:1.5}}.label{{font:11px monospace;color:var(--muted);letter-spacing:.08em;text-transform:uppercase;margin-bottom:8px}}.evaluation{{margin-top:16px;color:var(--muted);line-height:1.45}}.evaluation strong{{color:var(--ink)}}.nav{{display:flex;justify-content:space-between;align-items:center;margin-top:18px}}button.next{{background:var(--purple);color:#130d20;border:0;border-radius:9px;padding:9px 13px;cursor:pointer;font-weight:650}}
</style></head><body><main class='wrap'><div class='eyebrow'>Method 1 · evidence review</div><h1>Three models. One question set.</h1><p class='lede'>Toggle between the pilot models to inspect the question, the database result, and the current answer-key evaluation. Unrun questions remain visible so the pilot’s coverage is clear.</p><div id='tabs' class='tabs'></div><div id='summary' class='summary'></div><div id='questions'></div></main>
<script>const DATA={payload};let modelIndex=0,questionIndex=0;const tabs=document.getElementById('tabs'),summary=document.getElementById('summary'),questions=document.getElementById('questions');
function esc(s){{return String(s??'').replace(/[&<>\"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}}[c]))}}
function render(){{const model=DATA[modelIndex];tabs.innerHTML=DATA.map((m,i)=>`<button class='tab ${{i===modelIndex?'active':''}}' data-i='${{i}}'>${{esc(m.model)}}</button>`).join('');tabs.querySelectorAll('.tab').forEach(b=>b.onclick=()=>{{modelIndex=+b.dataset.i;questionIndex=0;render()}});summary.innerHTML=`<div class='metric'><span>Model</span><b>${{esc(model.model.split('/').pop())}}</b></div><div class='metric'><span>Successful runs</span><b>${{model.runs}} / ${{model.total}}</b></div><div class='metric'><span>Questions</span><b>${{model.questions.length}}</b></div>`;questions.innerHTML=model.questions.map((q,i)=>{{const [state,explanation]=q.evaluation;const row=q.row;return `<article class='question ${{i===questionIndex?'active':''}}'><div class='qhead'><div><div class='qid'>${{q.id}}</div><h2>${{esc(q.text)}}</h2></div><span class='status ${{state}}'>${{state.replace('_',' ')}}</span></div><div class='answer'><div class='label'>Model / database result</div>${{esc(row?.result||row?.error||'Not run yet')}}</div><div class='evaluation'><div class='label'>Evaluation</div><strong>${{esc(explanation)}}</strong></div><div class='nav'><button class='next' data-dir='-1'>← Previous</button><span class='subtle'>${{i+1}} of ${{model.questions.length}}</span><button class='next' data-dir='1'>Next →</button></div></article>`}}).join('');questions.querySelectorAll('.next').forEach(b=>b.onclick=()=>{{questionIndex=(questionIndex+Number(b.dataset.dir)+model.questions.length)%model.questions.length;render()}})}}render();</script></body></html>"""
