"""Session vs analysis token estimates."""

from __future__ import annotations

import json
import os
from pathlib import Path


def chars_to_tokens(n: int) -> int:
    return max(0, int(round(n / 4)))


def session_tokens_from_episodes(run: Path) -> dict:
    user = answer = 0
    n = 0
    path = run / "episodes.jsonl"
    if not path.exists():
        return {"session_tokens_est": 0, "user_chars": 0, "answer_chars": 0, "episodes": 0}
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line[:-1] if line.endswith("\n") else line
            if not line.strip():
                continue
            rec = json.loads(line)
            n += 1
            user += int(rec.get("user_char_len") or 0)
            answer += int(rec.get("answer_char_len") or 0)
    return {
        "session_tokens_est": chars_to_tokens(user + answer),
        "user_chars": user,
        "answer_chars": answer,
        "episodes": n,
        "method": "chars/4 on extracted episode text (assistant text may be truncated in the digest)",
    }


def analysis_tokens_from_run(run: Path, reported: int | None = None) -> dict:
    digest = 0
    for p in sorted((run / "batches").glob("batch-*.json")):
        digest += p.stat().st_size
    tags = 0
    tdir = run / "tags"
    if tdir.exists():
        for p in tdir.glob("tags-*.json"):
            if "audit" in p.name:
                continue
            tags += p.stat().st_size
    # One read of tagging batches + one write of tag files.
    est = chars_to_tokens(digest + tags)
    reported = reported if reported is not None else _env_int("SESSION_BENCH_ANALYSIS_TOKENS")
    return {
        "analysis_tokens_est": est,
        "analysis_tokens_reported": reported,
        "analysis_tokens": reported if reported is not None else est,
        "digest_bytes": digest,
        "tag_bytes": tags,
        "method": "reported LLM usage if set, else chars/4 on batch JSON + tag JSON",
    }


def _env_int(name: str) -> int | None:
    v = os.environ.get(name)
    if not v:
        return None
    try:
        return int(v)
    except ValueError:
        return None


def usd_estimate(tokens: int) -> float | None:
    per_m = os.environ.get("SESSION_BENCH_USD_PER_MTOK")
    if not per_m:
        return None
    try:
        return round(tokens / 1_000_000 * float(per_m), 4)
    except ValueError:
        return None


def write_tokens(run: Path, reported_analysis: int | None = None) -> dict:
    sess = session_tokens_from_episodes(run)
    anal = analysis_tokens_from_run(run, reported_analysis)
    total = sess["session_tokens_est"] + anal["analysis_tokens"]
    rec = {
        **sess,
        **anal,
        "total_tokens_est": total,
        "session_usd_est": usd_estimate(sess["session_tokens_est"]),
        "analysis_usd_est": usd_estimate(anal["analysis_tokens"]),
        "total_usd_est": usd_estimate(total),
        "brand": "@BlackWolfNews",
    }
    (run / "tokens.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return rec
