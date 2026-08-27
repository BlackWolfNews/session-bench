"""Stripped JSON others can share or send back. No quotes, no transcripts."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from session_bench import BRAND, NAME, __version__


def stripped_rankings(rankings: dict) -> dict:
    keep_cell = ("key", "n", "avg", "win_rate", "pain_rate", "low_confidence")

    def cells(rows):
        out = []
        for r in rows or []:
            out.append({k: r.get(k) for k in keep_cell})
        return out

    return {
        "n_scored": rankings.get("n_scored_product"),
        "n_null": rankings.get("n_null_product"),
        "overall": {k: (rankings.get("overall") or {}).get(k) for k in ("n", "avg", "win_rate", "pain_rate")},
        "by_harness": cells(rankings.get("by_harness")),
        "by_task": cells(rankings.get("by_task")),
        "by_mode": cells(rankings.get("by_mode")),
        "doom": {
            "sessions_with_3plus_corrections": (rankings.get("doom") or {}).get("sessions_with_3plus_corrections"),
            "recover_rate": (rankings.get("doom") or {}).get("recover_rate"),
        },
    }


def write_submit(run: Path, rankings: dict, tokens: dict | None = None, handle: str | None = None) -> Path:
    rec = {
        "schema": f"{NAME}/v1",
        "tool_version": __version__,
        "brand": BRAND,
        "ts": datetime.now(timezone.utc).isoformat(),
        "handle": handle,
        "quotes_included": False,
        "transcripts_included": False,
        "rankings": stripped_rankings(rankings),
        "tokens": {
            "session_tokens_est": (tokens or {}).get("session_tokens_est"),
            "analysis_tokens": (tokens or {}).get("analysis_tokens"),
            "analysis_tokens_reported": (tokens or {}).get("analysis_tokens_reported"),
            "total_tokens_est": (tokens or {}).get("total_tokens_est"),
            "session_usd_est": (tokens or {}).get("session_usd_est"),
            "analysis_usd_est": (tokens or {}).get("analysis_usd_est"),
        },
    }
    path = run / "submit.json"
    path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return path
