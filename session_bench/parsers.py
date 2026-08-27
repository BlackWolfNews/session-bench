"""Pair user turns with following assistant text. No catalog / InfoBlock imports."""

from __future__ import annotations

import json
import re
from pathlib import Path


def extract_text_blocks(content) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for b in content:
            if isinstance(b, dict) and b.get("type") == "text":
                parts.append(b.get("text") or "")
            elif isinstance(b, dict) and b.get("text"):
                parts.append(str(b.get("text")))
        return "\n".join(parts)
    if isinstance(content, dict):
        return extract_text_blocks(content.get("text") or content.get("content"))
    return str(content)


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def real_user_text_grok(obj: dict) -> str | None:
    if obj.get("type") != "user":
        return None
    if obj.get("synthetic_reason"):
        return None
    text = extract_text_blocks(obj.get("content"))
    m = re.search(r"<user_query>\s*(.*?)\s*</user_query>", text, re.S)
    if m:
        return m.group(1).strip()
    stripped = text.strip()
    if not stripped:
        return None
    if stripped.startswith("<system-reminder>"):
        return None
    if stripped.startswith("<user_info>") and "<user_query>" not in text:
        return None
    if "You are a Grok" in stripped[:80]:
        return None
    return stripped


def pair_grok(rows: list[dict]) -> list[dict]:
    pairs = []
    pending = None
    answers: list[str] = []
    tools: list[str] = []
    pending_date = None

    def flush():
        if pending is None:
            return
        pairs.append(
            {
                "question": pending,
                "answer": "\n".join(answers).strip(),
                "tools": tools[:],
                "date": pending_date,
                "answer_chars": sum(len(a) for a in answers),
            }
        )

    for obj in rows:
        q = real_user_text_grok(obj)
        if q is not None:
            flush()
            pending = q
            m = re.search(r"Today's date:\s*(\d{4}-\d{2}-\d{2})", extract_text_blocks(obj.get("content")))
            pending_date = m.group(1) if m else None
            answers, tools = [], []
            continue
        if pending is None:
            continue
        if obj.get("type") == "assistant":
            c = obj.get("content")
            if isinstance(c, str) and c.strip():
                answers.append(c.strip())
            for tc in obj.get("tool_calls") or []:
                n = (tc.get("name") or "").strip()
                if n:
                    tools.append(n.lower())
    flush()
    return [p for p in pairs if p["question"].strip()]


def clean_cursor_user(text: str) -> str:
    text = re.sub(r"<timestamp>.*?</timestamp>\s*", "", text, flags=re.S)
    m = re.search(r"<user_query>\s*(.*?)\s*</user_query>", text, re.S)
    if m:
        return m.group(1).strip()
    text = re.sub(r"<manually_attached_skills>.*?</manually_attached_skills>", "", text, flags=re.S)
    return text.strip()


def pair_cursor(rows: list[dict]) -> list[dict]:
    pairs = []
    pending = None
    asst: list[str] = []
    tools: list[str] = []
    pending_date = None

    def flush():
        if pending is None:
            return
        pairs.append(
            {
                "question": pending,
                "answer": "\n".join(t for t in asst if t).strip(),
                "tools": tools[:],
                "date": pending_date,
                "answer_chars": sum(len(t) for t in asst if t),
            }
        )

    for row in rows:
        role = row.get("role")
        msg = row.get("message") or {}
        content = msg.get("content")
        if role == "user":
            flush()
            raw = extract_text_blocks(content)
            m = re.search(
                r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2}),\s+(20\d{2})",
                raw,
            )
            pending_date = None
            if m:
                months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
                pending_date = f"{m.group(3)}-{months.index(m.group(1))+1:02d}-{int(m.group(2)):02d}"
            pending = clean_cursor_user(raw)
            asst, tools = [], []
        elif role == "assistant":
            asst.append(extract_text_blocks(content))
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name"):
                        tools.append(str(block["name"]))
    flush()
    return [p for p in pairs if (p.get("question") or "").strip()]


def pair_generic_jsonl(rows: list[dict]) -> list[dict]:
    """Claude / Codex-ish: role user|assistant."""
    pairs = []
    pending = None
    answers: list[str] = []
    tools: list[str] = []

    def flush():
        if pending:
            pairs.append(
                {
                    "question": pending,
                    "answer": "\n".join(answers),
                    "tools": tools[:],
                    "date": None,
                    "answer_chars": sum(len(a) for a in answers),
                }
            )

    for row in rows:
        role = row.get("role") or row.get("type")
        text = extract_text_blocks(row.get("content") or row.get("message") or row.get("text"))
        if role in {"user", "human"}:
            flush()
            pending = text.strip()
            answers, tools = [], []
        elif role in {"assistant", "ai"} and pending is not None:
            if text:
                answers.append(text)
    flush()
    return [p for p in pairs if p.get("question")]
