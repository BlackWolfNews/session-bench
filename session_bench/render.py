"""Public HTML sheets. Brand @BlackWolfNews. No private suggestions."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

from session_bench import BRAND, NAME

FOOT = f"{NAME} · {BRAND}"
PATHY = re.compile(r"(/Volumes/|/Users/|~/|Library/|\bENOENT\b|\bEACCES\b|^@/)", re.I)

CSS = """
:root {
  --bg: #16191d; --card: #1c2026; --text: #f3eee4; --muted: #8b939c;
  --line: #2a3038; --teal: #6ee7d8; --coral: #f08a7a; --star: #e6c56e;
}
* { box-sizing: border-box; }
html, body { margin: 0; background: var(--bg); color: var(--text); }
body { font-family: "Source Sans 3", "Segoe UI", Helvetica, sans-serif; padding: 48px 28px 80px; }
.sheet {
  max-width: 980px; margin: 0 auto 56px; padding: 36px 40px 28px;
  background: var(--card); border: 1px solid var(--line); border-radius: 18px;
}
.sheet.card-page {
  margin: 0; max-width: none; min-height: 100vh; border-radius: 0; border: none;
  display: flex; flex-direction: column;
}
.sheet.card-page .foot { margin-top: auto; }
.kicker { font-size: 12px; letter-spacing: 0.18em; text-transform: uppercase; color: var(--teal); font-weight: 600; margin-bottom: 10px; }
h1 { font-family: Palatino, "Iowan Old Style", Georgia, serif; font-weight: 600; font-size: 34px; line-height: 1.15; margin: 0 0 18px; }
.lede { color: var(--muted); font-size: 15.5px; line-height: 1.55; margin: 0 0 28px; }
table { width: 100%; border-collapse: collapse; }
th { text-align: left; font-size: 11px; letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted); padding: 0 8px 10px 0; border-bottom: 1px solid var(--line); }
td { padding: 13px 8px 13px 0; border-bottom: 1px solid var(--line); vertical-align: middle; font-size: 15px; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
.bars { display: flex; gap: 8px; align-items: center; min-width: 180px; }
.bar { height: 8px; border-radius: 99px; display: inline-block; }
.bar.win { background: var(--teal); }
.bar.pain { background: var(--coral); }
.pct { color: var(--muted); font-size: 13px; font-variant-numeric: tabular-nums; min-width: 72px; }
.star { color: var(--star); font-size: 12px; margin-left: 4px; }
.statrow { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 14px; margin: 8px 0 22px; }
.stat { background: #14171b; border: 1px solid var(--line); border-radius: 12px; padding: 18px 16px; }
.stat .n { font-size: 36px; font-family: Palatino, Georgia, serif; color: var(--coral); }
.stat .n.teal { color: var(--teal); }
.stat .l { color: var(--muted); font-size: 13px; margin-top: 6px; line-height: 1.4; }
.note { color: var(--muted); font-size: 13.5px; margin-top: 18px; line-height: 1.5; }
.foot { color: #6d757e; font-size: 12px; margin-top: 22px; text-align: right; }
.pair { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 8px; }
.box { background: #14171b; border: 1px solid var(--line); border-radius: 12px; padding: 18px; }
.box h2 { margin: 0 0 10px; font-size: 34px; font-family: Palatino, Georgia, serif; color: var(--teal); }
.box p { margin: 0; color: var(--muted); font-size: 14px; }
.quote { font-style: italic; color: #d7d0c4; }
ul.play { padding-left: 18px; }
ul.play li { margin: 8px 0; line-height: 1.45; }
pre.prompt {
  background: #14171b; border: 1px solid var(--line); border-radius: 12px;
  padding: 18px 16px; white-space: pre-wrap; font-size: 13.2px; line-height: 1.5;
  color: #d7d0c4; overflow-wrap: anywhere; font-family: ui-monospace, Menlo, Consolas, monospace;
}
"""

STEAL = """Go through my local AI-agent session logs. Adjust to the tools I actually use.

Common locations: ~/.claude/projects · ~/.factory/sessions · ~/.codex/sessions · ~/.grok/sessions · ~/.cursor/projects/*/agent-transcripts · Zed threads.db · ~/.local/share/opencode/opencode.db

1. Parse every session into a digest. Drop agent-spawned sub-sessions. Split long chats into episodes. Score from my NEXT message.
2. Tag task (build/debug/design/content/planning/brainstorm/review/other) and score 1–5 from my replies only. No reply = null.
3. Batches of ~40. Audit a sample for score inflation.
4. Rank harness, model, task by avg / win (4–5) / pain (1–2). ★ if n<8.
5. Public HTML sheets + PNG cards. Private 5-suggestion report. History snapshot for the next status check.

No InfoBlocks required. Silence is not a win.
"""


def star(cell):
    return ' <span class="star">★</span>' if cell and cell.get("low_confidence") else ""


def bars(cell):
    if not cell or not cell.get("n"):
        return ""
    w, p = cell.get("win_rate") or 0, cell.get("pain_rate") or 0
    return (
        f'<div class="bars"><span class="bar win" style="width:{max(w,2)}px"></span>'
        f'<span class="bar pain" style="width:{max(p,2)}px"></span>'
        f'<span class="pct">{int(round(w))} / {int(round(p))}</span></div>'
    )


def avg(cell):
    if not cell or cell.get("avg") is None:
        return "—"
    return f'{cell["avg"]:.2f}{star(cell)}'


def nfmt(cell):
    return str(cell.get("n") or 0) if cell else "—"


def looks_like_path(text: str) -> bool:
    t = (text or "").strip()
    return (not t) or bool(PATHY.search(t)) or (t.count("/") >= 3)


def sheet_quotes(complaints, limit=10):
    out, seen = [], set()
    for c in complaints or []:
        ex = (c.get("example") or "").strip()
        if looks_like_path(ex):
            continue
        key = re.sub(r"\s+", " ", ex.lower())
        if key in seen or len(key) < 12:
            continue
        seen.add(key)
        out.append(ex)
        if len(out) >= limit:
            break
    return out


def sheet(num, kicker, title, body, card=False):
    cls = "sheet card-page" if card else "sheet"
    return f'<section class="{cls}" id="s{num}"><div class="kicker">{num} · {kicker}</div><h1>{title}</h1>{body}<div class="foot">{FOOT}</div></section>'


def wrap(inner: str, card=False) -> str:
    pad = "padding:0;" if card else ""
    return f"<!doctype html><html lang='en'><head><meta charset='utf-8'/><title>session-bench</title><style>{CSS}</style></head><body style='{pad}'>{inner}</body></html>"


def pages(data: dict, tokens: dict | None = None, delta: dict | None = None) -> list[tuple[str, str, str, str]]:
    """List of (num, kicker, title, body)."""
    overall = data.get("overall") or {}
    harness = data.get("by_harness") or []
    tasks = data.get("by_task") or []
    patterns = data.get("by_session_first_pattern") or []
    modes = data.get("by_mode") or []
    doom = data.get("doom") or {}
    design = data.get("design") or {}
    best = data.get("best_for_task") or {}
    complaints = data.get("complaints") or []
    h_avgs = [c for c in harness if c.get("avg") is not None]
    spread = round(max(c["avg"] for c in h_avgs) - min(c["avg"] for c in h_avgs), 2) if len(h_avgs) >= 2 else 0.0
    pat_map = {c["key"]: c for c in patterns}
    clear, vague = pat_map.get("goal_constraints") or {}, pat_map.get("vague_oneliner") or {}
    pat_delta = None
    if clear.get("avg") is not None and vague.get("avg") is not None:
        pat_delta = round(clear["avg"] - vague["avg"], 2)

    tok = tokens or {}
    tok_line = ""
    if tok.get("session_tokens_est") is not None:
        tok_line = (
            f" Token burn (est.): session logs {tok.get('session_tokens_est'):,} · "
            f"this analysis {tok.get('analysis_tokens'):,} · total {tok.get('total_tokens_est'):,}."
        )

    status_line = ""
    if delta:
        bits = []
        if delta.get("avg") is not None:
            bits.append(f"avg {delta['avg']:+.2f}")
        if delta.get("win_rate") is not None:
            bits.append(f"win {delta['win_rate']:+.1f} pt")
        if delta.get("pain_rate") is not None:
            bits.append(f"pain {delta['pain_rate']:+.1f} pt")
        if bits:
            status_line = " Since last snapshot: " + ", ".join(bits) + "."

    p01 = f"""
    <p class="lede">{data.get("n_scored_product") or 0} scored product episodes
    ({data.get("n_null_product") or 0} null: no reply).{status_line}{tok_line}</p>
    <table>
      <tr><th>Cut</th><th>What the logs showed</th></tr>
      <tr><td>Corrections</td><td>3+ pain sessions: {doom.get("sessions_with_3plus_corrections") or 0}.
        Ended on a 4–5: {doom.get("recover_rate") if doom.get("recover_rate") is not None else "—"}%</td></tr>
      <tr><td>Harness spread</td><td>{spread} points between best and worst CLI.</td></tr>
      <tr><td>First message</td><td>Clear vs vague: {pat_delta if pat_delta is not None else "—"} points.</td></tr>
      <tr><td>Scoring</td><td>Avg {avg(overall)}. Win {overall.get("win_rate")}% / pain {overall.get("pain_rate")}%.</td></tr>
    </table>
    """

    rows02 = []
    for t in ("planning", "brainstorm", "build", "review", "debug", "design", "content", "other"):
        cell = best.get(t)
        if not cell:
            continue
        rows02.append(f"<tr><td>{t}</td><td>{html.escape(str(cell['key']))}{star(cell)}</td><td class='num'>{avg(cell)}</td><td>{bars(cell)}</td></tr>")
    p02 = f"""<p class="lede">Best CLI + model for the job. ★ means under 8 scored episodes.</p>
    <table><tr><th>If the task is…</th><th>Best for me</th><th class="num">Rating /5</th><th>Win vs pain</th></tr>{''.join(rows02)}</table>"""

    rows03 = []
    for key in ("goal_constraints", "plan_first", "vague_oneliner", "other"):
        cell = pat_map.get(key)
        if not cell:
            continue
        rows03.append(f"<tr><td>{key.replace('_',' ')}</td><td class='num'>{nfmt(cell)}</td><td class='num'>{avg(cell)}</td><td>{bars(cell)}</td></tr>")
    hrows = "".join(f"<tr><td>{html.escape(c['key'])}</td><td class='num'>{avg(c)}</td><td class='num'>{nfmt(c)}</td></tr>" for c in harness)
    p03 = f"""<p class="lede">First-message pattern vs CLI choice on this corpus.</p>
    <table><tr><th>Session first-message</th><th class="num">Scored</th><th class="num">Rating /5</th><th>Win vs pain</th></tr>{''.join(rows03)}</table>
    <div class="pair" style="margin-top:22px">
      <div class="box"><h2>{spread}</h2><p>points between best and worst harness.</p><table style="margin-top:12px">{hrows}</table></div>
      <div class="box"><h2>{pat_delta if pat_delta is not None else "—"}</h2><p>clear vs vague. Goal+constraints {avg(clear)} · vague {avg(vague)}.</p></div>
    </div>"""

    later = doom.get("later_episode_stats") or {}
    p04 = f"""<p class="lede">After the third correction, restart. Session grain.</p>
    <div class="statrow">
      <div class="stat"><div class="n">{doom.get("recover_rate") if doom.get("recover_rate") is not None else "—"}%</div>
        <div class="l">of 3+ correction sessions still ended on a 4–5</div></div>
      <div class="stat"><div class="n teal">{doom.get("sessions_with_3plus_corrections") or 0}</div>
        <div class="l">sessions that pushed past 3 pain replies</div></div>
      <div class="stat"><div class="n">{later.get("avg") if later.get("avg") is not None else "—"}</div>
        <div class="l">avg after the third correction</div></div>
    </div>"""

    d_h = (design.get("by_harness") or [])
    drows = "".join(f"<tr><td>{html.escape(c['key'])}</td><td class='num'>{nfmt(c)}</td><td class='num'>{avg(c)}</td><td class='num'>{c.get('pain_rate')}%</td></tr>" for c in d_h)
    quotes = sheet_quotes(complaints)
    design_q = next((q for q in quotes if any(w in q.lower() for w in ("design", "layout", "blank", "column", "spacing", "taste", "slop"))), None)
    qhtml = f"<p class='quote'>“{html.escape(design_q)}”</p>" if design_q else ""
    p05 = f"""<p class="lede">Design / UI only. A screenshot + layout plan before code beats a model swap.</p>
    <table><tr><th>On…</th><th class="num">Scored</th><th class="num">Rating /5</th><th class="num">Pain</th></tr>
    {drows or "<tr><td colspan='4'>No design-tagged episodes.</td></tr>"}</table>{qhtml}"""

    think = next((c for c in modes if c["key"] == "agent_thinks_user_decides"), None)
    taste = next((c for c in modes if c["key"] == "needs_taste_or_rescue"), None)
    trows = "".join(f"<tr><td>{html.escape(c['key'])}</td><td class='num'>{nfmt(c)}</td><td class='num'>{avg(c)}</td><td>{bars(c)}</td></tr>" for c in sorted(tasks, key=lambda x: -(x.get("avg") or -1)))
    p06 = f"""<p class="lede">Agent thinks, I decide {avg(think)}. Needs taste or a rescue {avg(taste)}.</p>
    <table><tr><th>Task</th><th class="num">Scored</th><th class="num">Rating /5</th><th>Win vs pain</th></tr>{trows}</table>"""

    hist = data.get("score_hist") or {}
    hist_s = ", ".join(f"{k}→{hist[k]}" for k in sorted(hist, key=lambda x: int(x))) if hist else "—"
    p07 = f"""<p class="lede">Good and bad were decided by my own replies. No reply = no score.</p>
    <ul class="play">
      <li><b>Win (4–5):</b> next message accepted, or a new task with no rework.</li>
      <li><b>Pain (1–2):</b> I corrected, interrupted, re-explained, or got frustrated.</li>
      <li><b>Null:</b> {data.get("n_null_product") or 0} episodes. Silence was not treated as “it worked”.</li>
      <li><b>Harsh:</b> overall {avg(overall)}. Histogram: {hist_s}.</li>
    </ul>"""

    clist = "".join(f"<li>“{html.escape(q)}”</li>" for q in quotes)
    p08 = f"""<p class="lede">Repeated complaint quotes (path dumps stripped). Five next-session moves stay in the private report.</p>
    <ul class="play quote">{clist or "<li>No complaint quotes in the 1–2 scored replies.</li>"}</ul>
    <p class="note">Private file: private-report.md — not for blogs or X.</p>"""

    tok_body = f"""<p class="lede">Estimated from extracted text (session) and digest/tag JSON (analysis). Set SESSION_BENCH_ANALYSIS_TOKENS if you have a real usage number.</p>
    <div class="statrow">
      <div class="stat"><div class="n teal">{tok.get("session_tokens_est") or 0:,}</div><div class="l">session tokens (est.) from your logs</div></div>
      <div class="stat"><div class="n">{tok.get("analysis_tokens") or 0:,}</div><div class="l">analysis tokens {"(reported)" if tok.get("analysis_tokens_reported") is not None else "(est.)"}</div></div>
      <div class="stat"><div class="n teal">{tok.get("total_tokens_est") or 0:,}</div><div class="l">combined for this run</div></div>
    </div>
    <p class="note">USD blanks unless SESSION_BENCH_USD_PER_MTOK is set. Same numbers go in tokens.json and the optional submit.json.</p>"""

    p_steal = f"""<p class="lede">Your logs are already on disk. No InfoBlocks required. {BRAND}</p>
    <pre class="prompt">{html.escape(STEAL)}</pre>
    <p class="note">Inspired by @nkgoutham. Silence is not a win. ★ on cells under 8 scored episodes.</p>"""

    items = [
        ("01", "what's in this report", f"{data.get('n_scored_product') or 0} scored agent episodes.", p01),
        ("02", "start with the task", "The CLI + model I accepted depended on the job.", p02),
        ("03", "first message vs CLI", "First message vs the tool, on this corpus.", p03),
        ("04", "the correction doom loop", "After the third correction, restart.", p04),
        ("05", "design deep-dive", "Taste is not a model swap.", p05),
        ("06", "what scored high vs low", "Planning vs debug vs design.", p06),
        ("07", "how scoring worked", "Good and bad were decided by my own replies.", p07),
        ("08", "quotes", "What I actually typed when it hurt.", p08),
        ("09", "token burn", "Session tokens vs analysis tokens.", tok_body),
        ("10", "steal this", "If you wanted to run this on your own logs.", p_steal),
    ]
    return items


def render_html(data: dict, tokens: dict | None = None, delta: dict | None = None) -> str:
    parts = [sheet(n, k, t, b) for n, k, t, b in pages(data, tokens, delta)]
    return wrap("".join(parts))


def write_sheets(run: Path, data: dict, tokens: dict | None = None, delta: dict | None = None) -> Path:
    html_out = render_html(data, tokens, delta)
    path = run / "sheets.html"
    path.write_text(html_out, encoding="utf-8")
    cdir = run / "card-html"
    cdir.mkdir(exist_ok=True)
    for n, k, t, b in pages(data, tokens, delta):
        (cdir / f"card-{n}.html").write_text(wrap(sheet(n, k, t, b, card=True), card=True), encoding="utf-8")
    return path
