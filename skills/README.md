# skills/

The versioned `bq-*` tooling. Installed into `~/.claude` as symlinks by `install/install.py`
(so in-place edits here are live immediately; re-run the installer only after add/remove/rename).
Never hand-edit the live `~/.claude` copies.

| Dir | Contents |
|---|---|
| `commands/` | slash commands → `~/.claude/commands/` (13 commands) |
| `skills/` | auto-invocable skills → `~/.claude/skills/` (`bq-day-plan`) |
| `_legacy/` | byte-identical pre-overhaul originals + `MANIFEST.md` — diff baseline, do not edit |

## Roster

Core workflow: `bq-plan` (spec epics/stories) → `bq-implement` (execute tasks; deps hard-block)
→ `bq-sync` (push to the tracker; replaces `bq-kanban`) · `bq-next` (mechanical what's-next from
`_registry.md`) · `bq-day-plan` (coaching what's-next).

Supporting: `bq-worklog`, `bq-brainstorm`, `bq-teach` (`--deep` absorbs the retired
`bq-walkthrough`), `bq-humanize`, `bq-interview`, `bq-peer-review`, `bq-claude-meta`,
`help-me` (roster router).

Feedback loop: every tool binds to `system/PRINCIPLES.md` (think-first, simplicity, surgical,
goal-driven), reads the context's `learnings.md` before substantive work, and offers to log
user corrections there. `bq-retro` closes the loop after a story/session — proposing learnings
entries and, when friction traces to a skill's own instructions, a diff to that skill file.

Retired: `bq-kanban` (→ `bq-sync`), `bq-walkthrough` (→ `bq-teach --deep`). The installer
backs up and removes their live copies.
