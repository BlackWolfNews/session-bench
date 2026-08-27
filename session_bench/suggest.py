"""Private 5-suggestion report. Never copied onto public sheets."""

from __future__ import annotations

import json
from pathlib import Path


def _cell(rows: list[dict], key: str) -> dict | None:
    for r in rows or []:
        if r.get("key") == key:
            return r
    return None


def suggestions(rankings: dict, tokens: dict | None = None) -> list[str]:
    out: list[str] = []
    overall = rankings.get("overall") or {}
    harness = rankings.get("by_harness") or []
    tasks = rankings.get("by_task") or []
    doom = rankings.get("doom") or {}
    modes = rankings.get("by_mode") or []
    patterns = rankings.get("by_session_first_pattern") or []
    best = rankings.get("best_for_task") or {}
    design = (rankings.get("design") or {}).get("all") or {}

    recov = doom.get("recover_rate")
    n3 = doom.get("sessions_with_3plus_corrections") or 0
    if n3 >= 2 and (recov is None or recov < 40):
        out.append(
            f"After the third correction, start a new session. "
            f"{n3} sessions pushed past 3 pain replies; only {recov if recov is not None else '—'}% ended on a 4–5."
        )

    build_cells = [c for c in (rankings.get("by_task_harness") or []) if str(c.get("key") or "").startswith("build ·")]
    build_cells = [c for c in build_cells if (c.get("n") or 0) >= 8]
    if len(build_cells) >= 2:
        best_b = max(build_cells, key=lambda c: c.get("avg") or -1)
        worst_b = min(build_cells, key=lambda c: c.get("avg") or 9)
        if (worst_b.get("pain_rate") or 0) >= 30 and (best_b.get("avg") or 0) > (worst_b.get("avg") or 0) + 0.2:
            out.append(
                f"Implement builds on {best_b['key'].split(' · ')[-1]} "
                f"(avg {best_b.get('avg')}, pain {best_b.get('pain_rate')}%). "
                f"{worst_b['key']} is the pain lane for build ({worst_b.get('pain_rate')}% pain)."
            )

    dbg = _cell(tasks, "debug")
    if dbg and (dbg.get("pain_rate") or 0) >= 20:
        out.append(
            f"Debug is scoring {dbg.get('avg')} with {dbg.get('pain_rate')}% pain. "
            "Paste of an error after an implement turn is a correction, not a win. Kill the chat at three of those."
        )

    goal = _cell(patterns, "goal_constraints")
    vague = _cell(patterns, "vague_oneliner")
    if goal and vague and goal.get("avg") is not None and vague.get("avg") is not None:
        if goal["avg"] > vague["avg"] + 0.15:
            out.append(
                f"Put the goal and constraints in message one. "
                f"Goal+constraints avg {goal['avg']} vs vague one-liners {vague['avg']}."
            )
        elif abs(goal["avg"] - vague["avg"]) < 0.15:
            out.append(
                "First-message pattern barely moved the score on this corpus. "
                "Splitting megasessions and killing correction loops will move it more than polishing the opener."
            )

    think = _cell(modes, "agent_thinks_user_decides")
    taste = _cell(modes, "needs_taste_or_rescue")
    if think and taste and (think.get("avg") or 0) > (taste.get("avg") or 0) + 0.1:
        out.append(
            f"Keep deciding; let the agent propose. "
            f"Agent-thinks-you-decide {think.get('avg')} vs taste/rescue {taste.get('avg')}."
        )

    if design and (design.get("pain_rate") or 0) >= 12:
        out.append(
            "For UI, a screenshot plus a layout plan before any code beats a model swap. "
            f"Design avg {design.get('avg')}, pain {design.get('pain_rate')}%."
        )

    plan = best.get("planning")
    if plan and (plan.get("win_rate") or 0) >= 55:
        out.append(
            f"Plan in the harness that is already winning planning ({plan.get('key')}, "
            f"win {plan.get('win_rate')}%). Don't ask that same chat to also grind the implementation."
        )

    if tokens and tokens.get("session_tokens_est") and tokens.get("analysis_tokens"):
        s, a = tokens["session_tokens_est"], tokens["analysis_tokens"]
        if a and s and a > s * 0.15:
            out.append(
                f"This analysis used ~{a:,} tokens vs ~{s:,} estimated session tokens. "
                "Re-runs (status checks) can tag only new episodes if you keep the previous tags dir."
            )

    # pad / trim to 5
    if not out:
        out.append("Not enough scored episodes yet. Run again after you have 8+ scored turns in a task.")
    while len(out) < 5:
        out.append(
            "Silence is not a win: if you didn't reply, the score stays null. "
            f"Overall avg {overall.get('avg')} · win {overall.get('win_rate')}% · pain {overall.get('pain_rate')}%."
        )
        break
    seen = set()
    unique = []
    for s in out:
        if s in seen:
            continue
        seen.add(s)
        unique.append(s)
    return unique[:5]


def write_private_report(run: Path, rankings: dict, tokens: dict | None = None, delta: dict | None = None) -> Path:
    tips = suggestions(rankings, tokens)
    lines = [
        "# Private session-bench report",
        "",
        "Not for the public sheets. Five next-session moves from *your* scored replies.",
        "",
    ]
    if delta:
        bits = []
        if delta.get("avg") is not None:
            bits.append(f"avg {delta['avg']:+.2f}")
        if delta.get("win_rate") is not None:
            bits.append(f"win {delta['win_rate']:+.1f} pt")
        if delta.get("pain_rate") is not None:
            bits.append(f"pain {delta['pain_rate']:+.1f} pt")
        if bits:
            lines += [f"Since last snapshot ({delta.get('prev_ts') or 'prior run'}): " + ", ".join(bits) + ".", ""]
    lines.append("## Five suggestions")
    lines.append("")
    for i, t in enumerate(tips, 1):
        lines.append(f"{i}. {t}")
        lines.append("")
    if tokens:
        lines += [
            "## Token burn (estimate)",
            "",
            f"- Session logs (extracted text): **{tokens.get('session_tokens_est'):,}** tokens",
            f"- This analysis: **{tokens.get('analysis_tokens'):,}** tokens"
            + (" (reported)" if tokens.get("analysis_tokens_reported") is not None else " (estimated)"),
            f"- Combined: **{tokens.get('total_tokens_est'):,}**",
            "",
        ]
        if tokens.get("total_usd_est") is not None:
            lines.append(f"- USD estimate: ${tokens['total_usd_est']} (SESSION_BENCH_USD_PER_MTOK)")
            lines.append("")
    lines += [
        "---",
        "session-bench · @BlackWolfNews",
        "",
    ]
    path = run / "private-report.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    (run / "suggestions.json").write_text(json.dumps(tips, indent=2), encoding="utf-8")
    return path
