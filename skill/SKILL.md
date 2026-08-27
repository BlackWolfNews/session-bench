---
name: session-bench
description: >
  Run the personal agent-session benchmark on local CLI logs (Claude Code,
  Cursor, Grok TUI, Codex, Factory/Droid, Zed, OpenCode). Extract episodes,
  tag in batches of ~40, audit for score inflation, write public HTML sheets
  and PNG X-cards branded @BlackWolfNews, a private 5-suggestion report,
  token burn (session vs analysis), and a history snapshot for status checks.
  Use when the user runs /session-bench, asks to score their agent sessions,
  check if they are improving, or generate session-bench sheets/cards.
---

# session-bench

Repo root is the working tree that contains `session_bench/` (this skill's project), or `python3 -m session_bench` from a clone.

Do not need InfoBlocks. Do not upload `episodes.jsonl` or batch files. Public files are `sheets.html` and `cards/*.png`. Private is `private-report.md`.

## Steps

1. **Extract**
   ```bash
   python3 -m session_bench extract -o ./run
   ```
   Read `run/manifest.json`. Tell the user harness counts. If zero episodes, stop.

2. **Tag** in batches of 40. For each `run/batches/batch-NN.json`, write `run/tags/tags-NN.json` using `prompts/TAGGER.md` and `prompts/PROMPT.md`. Spawn workers if available (one batch per worker). Harsh rubric: no reply = JSON `null`.

3. **Audit** a sample of ~40 episodes (e.g. first 10 of batches 00, 08, 16, 24). If audit mean is ≥0.35 below tagger mean or win rate ≥8 points lower, re-tag all batches with “default to 3 or below unless the next message clearly accepts.”

4. **Finish**
   ```bash
   python3 -m session_bench finish -o ./run --handle @BlackWolfNews
   ```
   Pass `--analysis-tokens N` if the host reported usage for this run.

5. **Show the user**
   - `run/sheets.html` (shareable)
   - `run/cards/` PNG cards (X)
   - `run/private-report.md` (five suggestions — say it is private)
   - token line from `run/tokens.json`
   - `run/submit.json` (optional to publish; no quotes)

6. Later `/session-bench status` → `python3 -m session_bench status` (improvement vs last snapshot).

Brand public HTML and PNG footers `@BlackWolfNews`. Do not put the five suggestions on the sheets.
