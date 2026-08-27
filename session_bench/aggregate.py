"""Join episode digests with tags and emit ranking tables."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

LOW_N = 8
TASKS = ("build", "debug", "design", "content", "planning", "brainstorm", "review", "other")
PATTERNS = ("goal_constraints", "plan_first", "vague_oneliner", "other")
PATHY = re.compile(r"(/Volumes/|/Users/|~/|Library/|\bENOENT\b|\bEACCES\b|^@/)", re.I)
SKIP_COMPLAINT = (
    "implement the plan as specified",
    "don't stop until you have completed",
    "do not edit the plan file",
)


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line[:-1] if line.endswith("\n") else line
            if line.strip():
                rows.append(json.loads(line))
    return rows


def norm_score(v):
    if v is None or v == "null":
        return None
    try:
        n = int(v)
    except (TypeError, ValueError):
        return None
    return n if 1 <= n <= 5 else None


def model_label(ep: dict) -> str:
    m = ep.get("model") or "unknown"
    if m != "unknown":
        return m
    return {
        "cursor": "cursor-agent",
        "zed": "zed-agent",
        "opencode": "opencode-agent",
        "claude-code": "claude-agent",
        "codex": "codex-agent",
        "factory": "factory-agent",
        "grok-tui": "grok-unknown",
    }.get(ep.get("harness") or "", "unknown")


def cell_stats(rows: list[dict]) -> dict:
    scored = [r for r in rows if r.get("score") is not None]
    n = len(scored)
    if n == 0:
        return {
            "n": 0,
            "n_total": len(rows),
            "avg": None,
            "win_rate": None,
            "pain_rate": None,
            "win_n": 0,
            "pain_n": 0,
            "null_n": len(rows),
            "low_confidence": True,
        }
    avg = sum(r["score"] for r in scored) / n
    win_n = sum(1 for r in scored if r["score"] >= 4)
    pain_n = sum(1 for r in scored if r["score"] <= 2)
    return {
        "n": n,
        "n_total": len(rows),
        "avg": round(avg, 2),
        "win_rate": round(100.0 * win_n / n, 1),
        "pain_rate": round(100.0 * pain_n / n, 1),
        "win_n": win_n,
        "pain_n": pain_n,
        "null_n": len(rows) - n,
        "low_confidence": n < LOW_N,
    }


def group(rows: list[dict], keyfn) -> list[dict]:
    buckets: dict[str, list] = defaultdict(list)
    for r in rows:
        buckets[str(keyfn(r))].append(r)
    out = [{"key": k, **cell_stats(v)} for k, v in buckets.items()]
    out.sort(key=lambda r: (-(r["avg"] or -1), -r["n"]))
    return out


def quote_key(q: str) -> str:
    q = re.sub(r"\s+", " ", (q or "").strip().lower())
    return re.sub(r"[^a-z0-9 ']+", "", q)[:80]


def doom_sessions(rows: list[dict]) -> dict:
    by: dict[str, list] = defaultdict(list)
    for r in rows:
        by[r["session_id"]].append(r)
    n_3plus = recovered = 0
    later_scored = []
    for items in by.values():
        items = sorted(items, key=lambda r: r["episode_index"])
        pain_at = [r["episode_index"] for r in items if r.get("score") is not None and r["score"] <= 2]
        if len(pain_at) < 3:
            continue
        n_3plus += 1
        third = pain_at[2]
        later_scored.extend([r for r in items if r["episode_index"] > third and r.get("score") is not None])
        scored = [r for r in items if r.get("score") is not None]
        last = scored[-1]["score"] if scored else None
        if last is not None and last >= 4:
            recovered += 1
    return {
        "sessions_with_3plus_corrections": n_3plus,
        "sessions_that_ended_win": recovered,
        "recover_rate": round(100.0 * recovered / n_3plus, 1) if n_3plus else None,
        "later_episode_stats": cell_stats(later_scored),
    }


def aggregate(run: Path) -> dict:
    episodes = {r["id"]: r for r in load_jsonl(run / "episodes.jsonl")}
    tags = []
    missing = []
    for path in sorted((run / "tags").glob("tags-*.json")):
        if "audit" in path.name:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data.get("tags") if isinstance(data, dict) else data
        if not isinstance(rows, list):
            missing.append(path.name)
            continue
        tags.extend(rows)
    for p in sorted((run / "batches").glob("batch-*.json")):
        tname = p.name.replace("batch-", "tags-")
        if not (run / "tags" / tname).exists():
            missing.append(tname)

    joined = []
    for t in tags:
        ep = episodes.get(t.get("id"))
        if not ep:
            continue
        rec = dict(ep)
        rec["task"] = t.get("task") if t.get("task") in TASKS else "other"
        rec["score"] = None if not rec.get("scorable") else norm_score(t.get("score"))
        rec["prompt_pattern"] = t.get("prompt_pattern") if t.get("prompt_pattern") in PATTERNS else "other"
        rec["mode"] = t.get("mode") or "unclear"
        rec["complaint_quote"] = t.get("complaint_quote")
        rec["model_label"] = model_label(ep)
        joined.append(rec)

    product = [r for r in joined if r.get("cohort") != "eval"]
    scored_p = [r for r in product if r["score"] is not None]
    first_pat = {}
    for r in product:
        if r.get("is_first"):
            first_pat[r["session_id"]] = r.get("prompt_pattern") or "other"
    for r in product:
        r["session_first_pattern"] = first_pat.get(r["session_id"], r.get("prompt_pattern") or "other")

    complaints = Counter()
    examples = defaultdict(list)
    for r in product:
        q = r.get("complaint_quote")
        if r.get("score") is not None and r["score"] <= 2 and q and str(q).strip().lower() not in {"null", "none"}:
            raw = str(q).strip()
            if PATHY.search(raw) or any(s in raw.lower() for s in SKIP_COMPLAINT):
                continue
            k = quote_key(raw)
            if len(k) < 12:
                continue
            complaints[k] += 1
            if len(examples[k]) < 2:
                examples[k].append(raw[:240])

    def best_for_task(task: str):
        rows = [r for r in scored_p if r["task"] == task]
        if not rows:
            return None
        cells = group(rows, lambda r: f"{r['harness']} · {r['model_label']}")
        confident = [c for c in cells if not c.get("low_confidence")]
        return (confident or cells)[0]

    report = {
        "missing_tag_files": missing,
        "n_tagged": len(joined),
        "n_episodes": len(episodes),
        "n_product": len(product),
        "n_eval": sum(1 for r in joined if r.get("cohort") == "eval"),
        "n_scored_product": len(scored_p),
        "n_null_product": sum(1 for r in product if r["score"] is None),
        "overall": cell_stats(product),
        "by_harness": group(product, lambda r: r["harness"]),
        "by_model": group(product, lambda r: r["model_label"]),
        "by_task": group(product, lambda r: r["task"]),
        "by_pattern": group(product, lambda r: r["prompt_pattern"]),
        "by_session_first_pattern": group(product, lambda r: r["session_first_pattern"]),
        "by_mode": group(product, lambda r: r["mode"]),
        "by_harness_model": group(product, lambda r: f"{r['harness']} · {r['model_label']}"),
        "by_task_harness": group(product, lambda r: f"{r['task']} · {r['harness']}"),
        "best_for_task": {t: best_for_task(t) for t in TASKS},
        "doom": doom_sessions(product),
        "design": {
            "all": cell_stats([r for r in product if r["task"] == "design"]),
            "by_harness": group([r for r in product if r["task"] == "design"], lambda r: r["harness"]),
        },
        "complaints": [{"key": k, "n": n, "example": examples[k][0]} for k, n in complaints.most_common(20)],
        "score_hist": dict(Counter(r["score"] for r in scored_p)),
    }
    (run / "rankings.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
