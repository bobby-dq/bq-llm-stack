---
name: bq-sync
description: Use when the user starts a prompt with [bq-sync] or invokes /bq-sync. Validates the active context's tracks repo (regen-registry.py — hard stop on schema errors), then pushes epics/stories to the context's GitHub Project via sync-github.py. Reports created/updated counts and reminds the user to commit gh_issue write-backs. Supports --dry-run, --only <slugs>, --retro. Context-aware (ravn / personal). Replaces /bq-kanban; [gh-ravn-kanban] <num> is a deprecated alias.
---

# BQ Sync

GitHub Project sync. Validates the tracks repo, then invokes the sync engine. All board work goes through `sync-github.py` — **never call `gh` directly** for issues, labels, or Projects v2 fields.

## Triggers

`/bq-sync`, `[bq-sync]`. Optional args pass through to the script: `--dry-run`, `--only <slug> ...`, `--retro`.

**Deprecated alias:** `[gh-ravn-kanban] <num>` and `/bq-kanban` redirect here. The `<num>` argument is dead — there are no numeric deliverable ids anymore. If the user supplies one, ask which epic/story slug they mean (or run unscoped) and note the alias is deprecated.

## Context targets

| Context  | Tracks repo                                              | Board                              |
| -------- | -------------------------------------------------------- | ---------------------------------- |
| ravn     | `/Users/bobbyquilacio/bobbys-files/repos/ravn-tracks`    | GitHub Project mmci-safety#7 "ravn-tracks" |
| personal | `/Users/bobbyquilacio/bobbys-files/repos/bq-tracks`      | GitHub Project bobby-dq#4 "bq-tracks"      |

Detect context from cwd; `--context <name>` overrides. Fail-fast on unknown context. In user-facing output for the personal context, say **"project"** instead of "epic" (mechanics identical).

## Workflow

1. **Validate + regenerate the registry:**
   ```sh
   python3 /Users/bobbyquilacio/bobbys-files/repos/bq-llm-stack/scripts/regen-registry.py <tracks-repo>
   ```
   Non-zero exit = schema errors = **HARD STOP**. Surface the stderr violations verbatim and stop — do not sync, do not "fix" data silently.
2. **Choose flags** before running the sync:
   - `--dry-run` **first** whenever the user changed taxonomy/schema-level things — `themes.md` edits, category changes, epic membership moves, slug renames. Show the dry-run output, get approval, then run for real.
   - `--only <slug> ...` for scoped syncs (an epic slug pulls in its member stories).
   - `--retro` only when backfilling `done` items as closed issues.
3. **Run the sync:**
   ```sh
   python3 /Users/bobbyquilacio/bobbys-files/repos/bq-llm-stack/scripts/sync-github.py <tracks-repo> [flags]
   ```
   Do not retry on failure without surfacing the error.
4. **Report:** created vs updated counts and the resulting issue URLs.
5. **Remind the user to commit** the `gh_issue` write-backs in the tracks repo (the script's last step per item). **Never commit yourself** — suggest a commit message.

## What the script handles (do not reimplement)

Conventions that used to live in this skill are now enforced by `sync-github.py`:

- **Epics** → tracking issues titled `[Epic] <title>` whose body includes a generated "Tracked stories" checklist of `- [ ] #N` lines — GitHub auto-ticks them as issues close, so the body is self-maintaining.
- **Stories** → one issue each, title verbatim (no prefix), body = the story file with Acceptance/Tasks rendering as native checklists, headed by epic + `Depends on: #N` references.
- **Labels** `epic:` / `category:` / `theme:` (+ `blocked`), created as needed.
- **Board fields** Status (idea/spec→Todo, building→In Progress, done→Done), Priority, Category, Theme, Epic, Kind.
- **Idempotency:** matches frontmatter `gh_issue` first, then the `<!-- bq-slug: … -->` body marker, then creates. Safe to re-run.
- Tracker ids are written back by the script — never invent or hand-edit `gh_issue`.

## Principles & feedback

Bound by `bq-llm-stack/system/PRINCIPLES.md` — think-first, simplicity, surgical, goal-driven. When the user corrects your approach, offer a dated entry to the active context's `learnings.md` (user approves wording).
