"""Extract episode digests from local agent logs."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

from session_bench.parsers import load_jsonl, pair_cursor, pair_generic_jsonl, pair_grok

USER_CAP = 1500
NEXT_CAP = 1500
TAIL_CAP = 600
BATCH = 40
EVAL_MARKERS = ("eval-tui", "build-crew-eval", "grok-tool-probe")


def clip(text: str | None, n: int) -> str | None:
    if text is None:
        return None
    text = text.strip()
    if not text:
        return None
    return text if len(text) <= n else text[: n - 1] + "…"


def project_from_path(path: str) -> str:
    p = path.replace("\\", "/").rstrip("/")
    name = Path(p).name or "unknown"
    return name[:80]


def cohort_for(path: str) -> str:
    return "eval" if any(m in path for m in EVAL_MARKERS) else "product"


def episode(**kwargs) -> dict:
    user_text = kwargs.get("user_text") or ""
    nxt = kwargs.get("next_user_text")
    rec = {
        "id": f"{kwargs['harness']}:{kwargs['session_id']}:{kwargs['episode_index']:03d}",
        "harness": kwargs["harness"],
        "model": kwargs.get("model") or "unknown",
        "effort": kwargs.get("effort") or "unknown",
        "project": kwargs.get("project") or "unknown",
        "date": kwargs.get("date"),
        "session_id": kwargs["session_id"],
        "session_title": (kwargs.get("session_title") or "")[:120],
        "episode_index": kwargs["episode_index"],
        "episode_count": kwargs["episode_count"],
        "cohort": kwargs.get("cohort") or "product",
        "is_first": kwargs["episode_index"] == 1,
        "user_text": clip(user_text, USER_CAP) or "",
        "next_user_text": clip(nxt, NEXT_CAP),
        "assistant_tail": clip(kwargs.get("assistant_tail") or "", TAIL_CAP),
        "user_char_len": len(user_text),
        "answer_char_len": int(kwargs.get("answer_char_len") or 0),
        "scorable": bool(nxt and str(nxt).strip()),
        "source": kwargs.get("source") or "",
    }
    return rec


def emit_pairs(harness, model, effort, project, date, session_id, title, cohort, pairs, source, extra=None):
    out = []
    n = len(pairs)
    extra = extra or {}
    for i, pair in enumerate(pairs, 1):
        nxt = pairs[i]["question"] if i < n else None
        rec = episode(
            harness=harness,
            model=model,
            effort=effort,
            project=project,
            date=pair.get("date") or date,
            session_id=session_id,
            session_title=title,
            episode_index=i,
            episode_count=n,
            cohort=cohort,
            user_text=pair["question"],
            next_user_text=nxt,
            assistant_tail=pair.get("answer") or "",
            answer_char_len=pair.get("answer_chars") or len(pair.get("answer") or ""),
            source=source,
        )
        rec.update(extra)
        out.append(rec)
    return out


def grok_episodes(home: Path) -> list[dict]:
    gs = home / ".grok" / "sessions"
    if not gs.exists():
        return []
    out = []
    for ws in sorted(gs.iterdir()):
        if not ws.is_dir():
            continue
        cwd = unquote(ws.name)
        for sdir in sorted(ws.iterdir()):
            hist = sdir / "chat_history.jsonl"
            if not hist.is_file():
                continue
            meta = {}
            sm = sdir / "summary.json"
            if sm.is_file():
                try:
                    meta = json.loads(sm.read_text(encoding="utf-8") or "{}")
                except json.JSONDecodeError:
                    meta = {}
            if meta.get("session_kind") in {"subagent", "subagent_resume"}:
                continue
            pairs = pair_grok(load_jsonl(hist))
            if not pairs:
                continue
            out.extend(
                emit_pairs(
                    "grok-tui",
                    meta.get("current_model_id") or "unknown",
                    meta.get("reasoning_effort") or "unknown",
                    project_from_path(meta.get("git_root_dir") or cwd),
                    (meta.get("created_at") or "")[:10] or None,
                    sdir.name,
                    (meta.get("generated_title") or meta.get("session_summary") or sdir.name)[:120],
                    cohort_for(cwd + " " + (meta.get("git_root_dir") or "")),
                    pairs,
                    str(hist),
                    {"agent_name": meta.get("agent_name") or "unknown"},
                )
            )
    return out


def cursor_episodes(home: Path) -> list[dict]:
    cp = home / ".cursor" / "projects"
    if not cp.exists():
        return []
    out = []
    for path in sorted(cp.rglob("*.jsonl")):
        if "agent-transcripts" not in path.parts or "subagents" in path.parts:
            continue
        pairs = pair_cursor(load_jsonl(path))
        if not pairs:
            continue
        sid = path.stem
        title = (pairs[0]["question"].splitlines()[0] if pairs else sid)[:120]
        out.extend(
            emit_pairs(
                "cursor",
                "unknown",
                "unknown",
                project_from_path(str(path)),
                pairs[0].get("date"),
                sid,
                title,
                "product",
                pairs,
                str(path),
            )
        )
    return out


def zed_episodes(home: Path) -> list[dict]:
    zed = home / "Library/Application Support/Zed/threads/threads.db"
    if not zed.exists():
        return []
    try:
        import compression.zstd as zstd
    except ImportError:
        return []
    out = []
    con = sqlite3.connect(f"file:{zed}?mode=ro", uri=True)
    for tid, summary, updated, blob in con.execute(
        "SELECT id, summary, updated_at, data FROM threads"
    ):
        if not blob:
            continue
        try:
            data = json.loads(zstd.decompress(blob))
        except Exception:
            continue
        messages = data.get("messages") or []
        pairs = []
        pending = None
        answers: list[str] = []

        def flush():
            if pending:
                pairs.append({"question": pending, "answer": "\n".join(answers), "tools": [], "date": None, "answer_chars": sum(len(a) for a in answers)})

        for m in messages:
            if "User" in m:
                flush()
                parts = []
                for block in (m.get("User") or {}).get("content") or []:
                    if isinstance(block, dict) and "Text" in block:
                        parts.append(block["Text"])
                pending = "\n".join(parts).strip()
                answers = []
            elif "Agent" in m and pending is not None:
                for block in (m.get("Agent") or {}).get("content") or []:
                    if isinstance(block, dict) and "Text" in block:
                        answers.append(block["Text"] if isinstance(block["Text"], str) else str(block["Text"]))
        flush()
        pairs = [p for p in pairs if p.get("question")]
        if not pairs:
            continue
        out.extend(
            emit_pairs(
                "zed",
                "unknown",
                "unknown",
                project_from_path(" ".join(str(x) for x in (data.get("folder_paths") or []))),
                (updated or "")[:10] or None,
                tid,
                (data.get("title") or summary or tid)[:120],
                "product",
                pairs,
                str(zed),
            )
        )
    return out


def opencode_episodes(home: Path) -> list[dict]:
    db = home / ".local/share/opencode/opencode.db"
    if not db.exists():
        return []
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)

    def jload(val):
        if val is None:
            return {}
        if isinstance(val, bytes):
            val = val.decode("utf-8", "replace")
        if isinstance(val, str):
            try:
                return json.loads(val)
            except json.JSONDecodeError:
                return {}
        return val if isinstance(val, dict) else {}

    out = []
    for sid, title, directory, parent_id, t0 in con.execute(
        "SELECT id, title, directory, parent_id, time_created FROM session ORDER BY time_created"
    ):
        if parent_id:
            continue
        msgs = con.execute(
            "SELECT id, data FROM message WHERE session_id=? ORDER BY time_created", (sid,)
        ).fetchall()
        pending = None
        answers: list[str] = []
        pairs = []

        def flush():
            if pending:
                pairs.append({"question": pending, "answer": "\n".join(answers), "tools": [], "date": None, "answer_chars": sum(len(a) for a in answers)})

        for mid, raw in msgs:
            meta = jload(raw)
            texts = []
            for (praw,) in con.execute(
                "SELECT data FROM part WHERE message_id=? ORDER BY time_created", (mid,)
            ):
                o = jload(praw)
                if isinstance(o, dict) and o.get("type") == "text" and o.get("text"):
                    texts.append(o["text"])
            text = "\n".join(texts).strip()
            if meta.get("role") == "user":
                flush()
                pending = text
                answers = []
            elif meta.get("role") == "assistant" and pending is not None and text:
                answers.append(text)
        flush()
        pairs = [p for p in pairs if p.get("question")]
        if not pairs:
            continue
        date = None
        if t0:
            try:
                date = datetime.fromtimestamp(int(t0) / 1000, tz=timezone.utc).date().isoformat()
            except Exception:
                date = str(t0)[:10]
        out.extend(
            emit_pairs(
                "opencode",
                "unknown",
                "unknown",
                project_from_path(directory or ""),
                date,
                sid,
                (title or sid)[:120],
                "product",
                pairs,
                str(db),
            )
        )
    return out


def jsonl_tree_episodes(home: Path, harness: str, root: Path, skip_parts: tuple[str, ...]) -> list[dict]:
    if not root.exists():
        return []
    out = []
    for path in sorted(root.rglob("*.jsonl")):
        if any(s in path.parts for s in skip_parts):
            continue
        pairs = pair_generic_jsonl(load_jsonl(path))
        if not pairs:
            continue
        sid = path.stem
        out.extend(
            emit_pairs(
                harness,
                "unknown",
                "unknown",
                project_from_path(str(path)),
                None,
                sid,
                (pairs[0]["question"].splitlines()[0] if pairs else sid)[:120],
                cohort_for(str(path)),
                pairs,
                str(path),
            )
        )
    return out


def extract(home: Path | None = None) -> tuple[list[dict], dict]:
    home = home or Path.home()
    sources = [
        ("grok-tui", grok_episodes),
        ("cursor", cursor_episodes),
        ("zed", zed_episodes),
        ("opencode", opencode_episodes),
    ]
    episodes = []
    stats = {}
    for name, fn in sources:
        rows = fn(home)
        stats[name] = {
            "episodes": len(rows),
            "sessions": len({r["session_id"] for r in rows}),
            "scorable": sum(1 for r in rows if r["scorable"]),
        }
        episodes.extend(rows)
    claude = jsonl_tree_episodes(home, "claude-code", home / ".claude" / "projects", ("subagents", "subagent"))
    stats["claude-code"] = {
        "episodes": len(claude),
        "sessions": len({r["session_id"] for r in claude}),
        "scorable": sum(1 for r in claude if r["scorable"]),
    }
    episodes.extend(claude)
    for harness, root in (
        ("codex", home / ".codex" / "sessions"),
        ("factory", home / ".factory" / "sessions"),
    ):
        rows = jsonl_tree_episodes(home, harness, root, ("subagents",))
        stats[harness] = {
            "episodes": len(rows),
            "sessions": len({r["session_id"] for r in rows}),
            "scorable": sum(1 for r in rows if r["scorable"]),
        }
        episodes.extend(rows)
    episodes.sort(key=lambda r: (r.get("date") or "9999", r["harness"], r["session_id"], r["episode_index"]))
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "episode_count": len(episodes),
        "batch_size": BATCH,
        "stats": stats,
        "harness": dict(Counter(r["harness"] for r in episodes)),
        "scorable": sum(1 for r in episodes if r["scorable"]),
        "unscored_null": sum(1 for r in episodes if not r["scorable"]),
    }
    return episodes, manifest


def write_run(out: Path, episodes: list[dict], manifest: dict) -> int:
    out.mkdir(parents=True, exist_ok=True)
    (out / "episodes.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in episodes) + ("\n" if episodes else ""),
        encoding="utf-8",
    )
    bdir = out / "batches"
    bdir.mkdir(exist_ok=True)
    for old in bdir.glob("batch-*.json"):
        old.unlink()
    n = 0
    for i in range(0, len(episodes), BATCH):
        chunk = episodes[i : i + BATCH]
        (bdir / f"batch-{n:02d}.json").write_text(
            json.dumps({"batch": n, "count": len(chunk), "episodes": chunk}, ensure_ascii=False),
            encoding="utf-8",
        )
        n += 1
    manifest["batch_count"] = n
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (out / "tags").mkdir(exist_ok=True)
    return n
