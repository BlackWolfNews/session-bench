# session-bench — scoring prompt

Inspired by [@nkgoutham](https://x.com/nkgoutham). Built by @BlackWolfNews.

Does **not** need InfoBlocks or any other catalog. Live logs are enough.

## Stores (adjust to the tools on this machine)

| Harness | Typical path | Keep | Drop |
|---|---|---|---|
| Claude Code | `~/.claude/projects` | parent transcripts | subagent jsonl |
| Factory / Droid | `~/.factory/sessions` | sessions you typed | empty |
| Codex | `~/.codex/sessions` | parent | empty |
| Grok CLI / TUI | `~/.grok/sessions/<cwd>/<id>/chat_history.jsonl` | `session_kind` absent or parent | `subagent`, `subagent_resume` |
| Cursor | `~/.cursor/projects/*/agent-transcripts/<uuid>/<uuid>.jsonl` | parent jsonl | `.../subagents/` |
| Zed | `~/Library/Application Support/Zed/threads/threads.db` | user threads | empty |
| OpenCode | `~/.local/share/opencode/opencode.db` | `parent_id` null | child sessions |
| Windsurf / others | App Support | if transcripts exist | caches |

## Unit

Score **episodes**: one user-authored prompt + agent output until the next user-authored prompt. Score from the **next** user message.

## Rubric (harsh)

Judge **only** `next_user_text`. Silence is JSON `null`, never a 4/5.

| Score | When |
|---|---|
| **5** | Explicit accept, or a new unrelated task with zero rework |
| **4** | Additive next message, does not undo the last output |
| **3** | Same task, material change, not a rebuke |
| **2** | Correction, interrupt, re-explain |
| **1** | Frustration, kill, restart |
| **null** | No next user message |

Win = 4–5. Pain = 1–2. Cells with n<8 scored episodes are low-confidence (★).

Task: `build` `debug` `design` `content` `planning` `brainstorm` `review` `other`.
Prompt pattern: `goal_constraints` `plan_first` `vague_oneliner` `other`.
Mode: `agent_thinks_user_decides` `needs_taste_or_rescue` `unclear`.

## Process

1. Extract episode digests (user text only, truncated).
2. Tag in batches of ~40.
3. Audit a sample for score inflation; re-tag if mean drops ≥0.35 or win rate ≥8 points.
4. Aggregate harness / model / task. Flag n<8.
5. Public `sheets.html` + PNG cards. Private `private-report.md` (5 suggestions). History snapshot for the next status check. Optional stripped `submit.json`.
