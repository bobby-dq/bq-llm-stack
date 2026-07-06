---
name: bq-retro
description: Use when the user starts a prompt with [bq-retro] or invokes /bq-retro, typically after finishing a story, an epic, or a work session. Reviews what happened against system/PRINCIPLES.md, proposes dated learnings.md entries for the active context, and — when friction traces to a skill's own instructions — proposes a diff to that skill file in bq-llm-stack. Context-aware (ravn / personal).
---

# BQ Retro

Close the feedback loop after work finishes. Output is small and actionable: learnings entries
and (sometimes) a skill fix — not a ceremony document.

## Triggers

`/bq-retro [<story-or-epic-slug>]`, `[bq-retro]`. Optional `--context <ravn|personal>`.
No slug → retro the current session's work.

## Inputs to review

1. The story/epic file(s) — spec vs what actually shipped (unticked tasks, scope creep, missing
   `## Notes` audit entries).
2. `git log` + diffs of the relevant code repo since the story started (surgical? every changed
   line traceable?).
3. The conversation itself — corrections the user had to give, rewrites, wrong assumptions,
   verification that was skipped and had to be backfilled.
4. The context's `learnings.md` — was an existing entry violated? That's the highest-value
   finding: the loop failed, say so plainly.

## Output shape (keep it under ~20 lines)

```text
## Retro: <slug or "session"> (<context>)

**Went well:** <1-3 bullets>
**Friction:** <1-3 bullets — each tagged with the principle it maps to (think-first /
simplicity / surgical / goal-driven), or "process">
**Proposed learnings:** <0-3 draft entries in learnings.md format>
**Skill fixes:** <0-2: "friction X traces to <skill file> — proposed diff below" — or "none">
```

## Actions (each needs explicit user approval)

- **Append learnings:** add approved entries to `<tracks-repo>/learnings.md` (append-only,
  dated, user approves wording — don't log praise or one-off trivia, only things that change
  future behavior).
- **Fix a skill:** when the same friction would recur for anyone following the skill's
  instructions, propose a surgical diff to the file under `bq-llm-stack/skills/` (symlinked —
  approved edits are live immediately). Route bigger redesigns through `/bq-claude-meta`.
- **Data hygiene:** if the retro exposes stale frontmatter (wrong status, missing `depends_on`),
  fix it, then run
  `python3 /Users/bobbyquilacio/bobbys-files/repos/bq-llm-stack/scripts/regen-registry.py <tracks-repo>`
  — non-zero exit = HARD STOP.

## Rules

- Never commit — suggest one commit message covering the retro's writes.
- No invented friction: every finding cites something concrete (a diff, a message, a file).
  Nothing worth logging is a fine outcome — say "clean run, no entries" and stop.
- In the personal context say "project", not "epic".
