---
name: help-me
description: Use when the user starts a prompt with [help-me], [help], or invokes /help-me or /help. Auto-renders the live state of every command, skill, state, and frontmatter field by reading ~/.claude/commands/, the available-skills list, and the active context's meta/SCHEMA.md. Also writes a static snapshot to <plans-dir>/meta/REFERENCE.md.
---

# Help Me

Auto-render the live state of every command, skill, state, and frontmatter field.

## Triggers

`/help-me`, `/help`, `[help-me]`.

## Workflow

1. List every file in `~/.claude/commands/*.md`. For each, read the frontmatter `description:` (or H1 + first body line if no frontmatter). Output as `/name — description`.
2. List every skill from the available-skills list. Output `description:` for each.
3. Detect active context via cwd + `~/.claude/CLAUDE.md` Known Contexts. If a planning repo is detected, render:
   - **State machine** — quote the table from `meta/SCHEMA.md` § 3.
   - **Frontmatter contract** — quote the YAML block from `meta/SCHEMA.md` § 4.
   - **Triggers** — list every `bq-*` slash command's triggers (slash + bracket-tag).
4. After rendering, write the same content to `<plans-dir>/meta/REFERENCE.md` so the user can commit a static snapshot.

## Output shape

````text
## Commands

/bq-plan — <description>
/bq-implement — <description>
…

## Skills

bq-day-plan — <description>
…

## Active context: <ravn|personal>

### State machine

<table from SCHEMA.md>

### Frontmatter contract

```yaml
<block from SCHEMA.md>
```

### Triggers

| Command | Slash | Bracket tag |
…
````

If no planning repo is detected (cwd outside Known Contexts roots), skip the planning sections.

## Header on REFERENCE.md

`Auto-update via /help-me. Last regenerated: <today>.`
