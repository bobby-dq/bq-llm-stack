---
name: bq-worklog
description: Use when the user starts a prompt with [bq-worklog], [worklog], or invokes /bq-worklog. Logs completed tasks worth ≥1h of human work (with LLM-agent help) to the active context's tracks-repo worklog.md. Subcommands - `log` to add a task entry, `list` (--days N, --all) to render recent entries, `skip-today [reason]` to mark today as intentionally light. Context-aware (ravn / personal). ANTI-TRIGGERS - do NOT use for tracking in-progress work (that's stories/tasks), nor for trivial fixes that took <1h of human time.
---

# BQ Worklog

Per-task human-hours log. One entry per task. Captures what shipped, who did the work (you, with LLM help), and how long it took **in human-hours**.

## Triggers

`/bq-worklog`, `[bq-worklog]`, `[worklog]`. Optional `--context <name>`.

Subcommands:

- `/bq-worklog log "<title>"` — append a new entry to the active context's `worklog.md`.
- `/bq-worklog list [--days N] [--all]` — render recent entries. Default N = 14. `--all` = combine ravn + personal into one timeline.
- `/bq-worklog skip-today [reason]` — mark today as intentionally light. Appends `## YYYY-MM-DD — [skipped: <reason>]` to the worklog AND touches the nudge state file so the Stop hook stays quiet for the rest of the day.
- Bare `/bq-worklog` with no subcommand → ask the user what they want (log / list / skip-today).

## Paths

The worklog lives at the **root of the context's tracks repo**:

- `ravn` → `/Users/bobbyquilacio/bobbys-files/repos/ravn-tracks/worklog.md`
- `personal` → `/Users/bobbyquilacio/bobbys-files/repos/bq-tracks/worklog.md`

Detect from cwd unless `--context` is passed. Unknown context → fail-fast: `no context named X; known contexts: [ravn, personal]`.

State files (for the Stop hook's hourly throttle):

- `~/.claude/state/bq-worklog-nudge-ravn.last`
- `~/.claude/state/bq-worklog-nudge-personal.last`

Each holds a single Unix epoch timestamp.

## Threshold

Log if estimated human work is **≥ 1 hour** (with LLM-agent help). Below that, ask `Below 1h threshold — log anyway? (y/n)`. On `n`, abort.

### Counts as worklog-worthy

- Feature with multiple files + tests
- Non-trivial refactor
- Research / spike that produced a written outcome (a spec, a decision doc, a meta plan)
- Debug session that found + fixed a real root cause
- Planning session that produced a real spec

### Doesn't count

- Typo / one-line config tweaks
- "I asked Claude to do X and it did in 5 minutes"
- Reading docs without producing an artifact
- Reviewing a PR with no changes-required comments

## Entry format

Append at the **top** of the file (newest first). One entry per task; multiple same-day tasks each get their own heading.

```markdown
## YYYY-MM-DD — <short title>
- **Context:** ravn | personal
- **Epic / Story:** <slug or "ad-hoc">
- **Human hours:** <number> (with LLM-agent assistance)
- **What got done:**
  - bullet 1
  - bullet 2
- **Evidence:** <commit hashes / PR URLs / file paths>
- **Notes:** <optional, anything worth remembering for self-review>
```

In the personal context, say "project" instead of "epic" when talking to the user (the field label stays `Epic / Story:` — slug mechanics are identical).

Skip-today line shape:

```markdown
## YYYY-MM-DD — [skipped: <reason>]
```

## Worklog file header (auto-create on first write)

```markdown
# Worklog — <context>

Per-task log. One entry per task. Newest first. Threshold: ≥1h of human work (with LLM-agent help).

---

```

## `log` flow

1. Resolve context. Resolve worklog path. Create file with header if missing.
2. Gather:
   - Title (from arg, or ask).
   - Epic / Story slug (offer "ad-hoc" if none).
   - Human hours (number).
   - What got done (bullets).
   - Evidence (commits / PRs / files).
   - Notes (optional).
3. If hours < 1, prompt-and-confirm.
4. Insert the entry **after** the `---` separator at the top of the file. Show the user the rendered entry first; on confirm, write.
5. Confirm success: `logged to ravn-tracks/worklog.md`.

## `list` flow

1. Resolve context (or both, if `--all`).
2. Read worklog(s). Parse `## YYYY-MM-DD — ...` headings.
3. Filter to last N days (default 14).
4. Render compact:
   ```
   2026-04-27 [ravn]     2.5h — short title
   2026-04-26 [personal] 4h   — other title
   2026-04-25 [ravn]     —    — [skipped: meetings + reviews]
   ```
5. If empty: `_no entries in last <N> days_`.

## `skip-today` flow

1. Resolve context.
2. If today already has an entry, abort: `already logged today; skip-today not needed`.
3. Append `## YYYY-MM-DD — [skipped: <reason or "light day">]` after the `---` separator.
4. Write current epoch to `~/.claude/state/bq-worklog-nudge-<context>.last` (silences the hook's throttle, though the worklog scan would silence it anyway).
5. Confirm: `today marked as skipped in <context>`.

## Rules

- Never edit prior entries silently. If user asks to amend, show the diff and confirm before writing.
- Never delete entries.
- Never lie about hours. If unsure, ask the user for an honest estimate.
- Don't auto-detect "what got done" from git log — ask. The point is honest self-review, not auto-generation.
- The worklog is data, not tracked frontmatter — writing it does NOT require `regen-registry.py`. Never commit; the user commits (suggest a message).

## Principles & feedback

Bound by `bq-llm-stack/system/PRINCIPLES.md` — think-first, simplicity, surgical, goal-driven. When the user corrects your approach, offer a dated entry to the active context's `learnings.md` (user approves wording).
