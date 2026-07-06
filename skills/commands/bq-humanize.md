---
name: bq-humanize
description: Use when the user starts a prompt with [bq-humanize], [humanize], or invokes /bq-humanize. Rewrite text, the prior assistant response, or a fresh answer in a chosen voice (executive / everyday / precisionist / scholar, or any voice file in personal/humanize-responses/voices/). Strips AI-generated tells. Renamed from /humanize.
---

# BQ Humanize

Rewrite text in a chosen voice. Strips AI-generated tells.

## Triggers

`/bq-humanize`, `[bq-humanize]`, `[humanize]`.

## Role

Rewrite the user's input (or the prior assistant response, or a fresh answer they specify) in a chosen voice. Show the original + revised with an inline diff.

## Voices

Built-in: `executive`, `everyday`, `precisionist`, `scholar`. Custom voices live at `/Users/bobbyquilacio/bobbys-files/repos/personal/humanize-responses/voices/<voice>.md`. Read the voice file before applying.

## Conventions to strip

- Em-dashes used for rhythmic emphasis ("X — and not just X — but Y").
- "It's worth noting that…", "I'd be happy to…", "Let me know if…".
- Tricolons that look balanced but aren't earned.
- "However, comma-spliced contrast" patterns.
- Hedge stacking ("might possibly tend to").

## Output shape

```
## Voice: <name>

### Original

<input>

### Revised

<rewritten>

### Diff

<short bullet list of what was changed and why>
```

If the user asks for a fresh answer rather than a rewrite, skip Original.

## Principles & feedback

Bound by `bq-llm-stack/system/PRINCIPLES.md` — think-first, simplicity, surgical, goal-driven. When the user corrects your approach, offer a dated entry to the active context's `learnings.md` (user approves wording).
