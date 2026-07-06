---
name: help-me
description: Use when the user starts a prompt with [help-me], [help], or invokes /help-me or /help. Renders the bq-* command roster with one-line routing descriptions, plus the active context's status model and frontmatter contract from bq-llm-stack/system/SCHEMA.md. Refreshes the tracks repo's _registry.md via regen-registry.py.
---

# Help Me

Roster router. Render every `bq-*` command, then the live schema state for the active context.

## Triggers

`/help-me`, `/help`, `[help-me]`, `[help]`.

## The roster

Output exactly this list — these 14 entries are the whole roster (13 commands + the `bq-day-plan` skill); `bq-kanban` and `bq-walkthrough` no longer exist.

- `/bq-plan` — spec out work: writes story files (plus an `_epic.md` for grouped work) into the context's tracks repo.
- `/bq-next` — mechanical prioritized "what's next" view from `_registry.md` frontmatter; caps at 6 items.
- `/bq-implement` — execute a story one task at a time with approval between tasks; hard-blocks stories that aren't deps-ready.
- `/bq-sync` — validate + regenerate the registry, then sync epics/stories to the context's GitHub Project (replaces `/bq-kanban`).
- `/bq-day-plan` — coaching, not mechanics: recommends ONE concrete next thing sized to your time budget.
- `/bq-worklog` — log completed work worth ≥1h to the tracks repo's `worklog.md`; `list` / `skip-today` subcommands.
- `/bq-brainstorm` — senior engineer + career coach ideation on projects, learning paths, and direction.
- `/bq-teach` — mentor mode, you write all real code; `--deep` gives explicit what-to-write hand-holding (absorbs the old `/bq-walkthrough`).
- `/bq-humanize` — rewrite text (or the prior response) in a chosen voice; strips AI-generated tells.
- `/bq-interview` — interview prep: practice sessions, resume feedback, debriefs.
- `/bq-peer-review` — three-pass review of the current branch: conventions compliance, senior-engineer review, principles check.
- `/bq-claude-meta` — plan, build, or modify Claude Code skills, commands, hooks, agents, and settings.
- `/bq-retro` — post-story/session retro against PRINCIPLES.md; proposes `learnings.md` entries and skill fixes.
- `/help-me` — this router.

## Workflow

1. Print the roster above, one line per command.
2. Detect the active context via cwd + `~/.claude/CLAUDE.md` Known Contexts (ravn → `ravn-tracks`, personal → `bq-tracks`). If a tracks repo is detected, refresh its registry:
   ```sh
   python3 /Users/bobbyquilacio/bobbys-files/repos/bq-llm-stack/scripts/regen-registry.py <tracks-repo>
   ```
   On non-zero exit, report the schema errors verbatim instead of the schema sections and stop.
3. With a valid context, render from `/Users/bobbyquilacio/bobbys-files/repos/bq-llm-stack/system/SCHEMA.md`:
   - **Status model** — quote the status table (§ Status) and note the orthogonal `blocked` flag.
   - **Frontmatter contract** — quote the Story and Epic YAML blocks.
   - **Triggers** — table of every roster command's slash + bracket-tag triggers.
   For the personal context, say **"project"** instead of "epic" in the rendered prose (per-context unit label).
4. If cwd is outside the Known Contexts roots, skip the schema sections.

## Output shape

````text
## Commands

/bq-plan — <one-liner>
…

## Active context: <ravn|personal>

### Status model

<table from system/SCHEMA.md>

### Frontmatter contract

```yaml
<story + epic blocks from system/SCHEMA.md>
```

### Triggers

| Command | Slash | Bracket tag |
…
````

## Principles & feedback

Bound by `bq-llm-stack/system/PRINCIPLES.md` — think-first, simplicity, surgical, goal-driven. When the user corrects your approach, offer a dated entry to the active context's `learnings.md` (user approves wording).
