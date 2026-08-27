"""Save and compare run snapshots for status checks."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


def history_path() -> Path:
    p = Path.home() / ".session-bench"
    p.mkdir(parents=True, exist_ok=True)
    return p / "history.jsonl"


def snapshot(run: Path, rankings: dict, tokens: dict) -> dict:
    rec = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "run": str(run.resolve()),
        "n_scored": rankings.get("n_scored_product"),
        "overall": rankings.get("overall"),
        "by_harness": rankings.get("by_harness"),
        "by_task": rankings.get("by_task"),
        "doom": rankings.get("doom"),
        "tokens": {
            "session_tokens_est": tokens.get("session_tokens_est"),
            "analysis_tokens": tokens.get("analysis_tokens"),
            "total_tokens_est": tokens.get("total_tokens_est"),
        },
    }
    path = history_path()
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    (run / "snapshot.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return rec


def load_history() -> list[dict]:
    path = history_path()
    if not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def delta(cur: dict | None, prev: dict | None) -> dict | None:
    if not cur or not prev:
        return None
    co = (cur.get("overall") or {})
    po = (prev.get("overall") or {})
    def d(a, b):
        if a is None or b is None:
            return None
        return round(a - b, 2)
    return {
        "avg": d(co.get("avg"), po.get("avg")),
        "win_rate": d(co.get("win_rate"), po.get("win_rate")),
        "pain_rate": d(co.get("pain_rate"), po.get("pain_rate")),
        "n_scored": d(cur.get("n_scored"), prev.get("n_scored")),
        "prev_ts": prev.get("ts"),
    }


def latest_two() -> tuple[dict | None, dict | None]:
    rows = load_history()
    if not rows:
        return None, None
    if len(rows) == 1:
        return rows[-1], None
    return rows[-1], rows[-2]
