# Episode tagger

Read `prompts/PROMPT.md`, then the assigned `batches/batch-NN.json`.
Write `tags/tags-NN.json` and stop.

## Output

```json
{
  "batch": 0,
  "tags": [
    {
      "id": "cursor:uuid:001",
      "task": "build",
      "score": 4,
      "score_reason": "next message starts a new task with no rework",
      "prompt_pattern": "goal_constraints",
      "mode": "agent_thinks_user_decides",
      "complaint_quote": null
    }
  ]
}
```

- `tags.length` MUST equal `episodes.length`. Same ids, same order.
- `score` is 1–5 or JSON `null` when `next_user_text` is null.
- Default to 3 or below unless the next user message clearly accepts.
- `complaint_quote`: verbatim from `next_user_text` if score is 1 or 2; else null. Never invent.
