# bq-llm-stack

The engine for a lean, tracker-agnostic story/epic workflow driven by Claude Code skills.
Inspired by [gstack](https://github.com/garrytan/gstack). Portable and shareable — your plan
*data* lives in separate private repos (`ravn-tracks`, `bq-tracks`), not here.

## What's here

| Dir | Contents |
|---|---|
| `system/` | `SCHEMA.md` (canonical model), `templates/` (epic + story), `provider-contract.md` |
| `scripts/` | tracker sync scripts — `sync-github.*` (now), `sync-jira.*` (later) |
| `install/` | `migrate-skills.*` (one-time import of existing skills) + `install`/upgrade (repo → `~/.claude`) |
| `skills/` | the versioned `bq-*` skills |

## Model in one breath

Work is **stories** (atomic, one file, become tracker issues) optionally grouped into **epics**
(which carry the design doc). Local key is the **slug**; the **tracker owns numeric ids**. Status
is `idea → spec → building → done` + a `blocked` flag. Stories link via `depends_on`. One
auto-generated `_registry.md` per context replaces folder-shuffling. See `system/SCHEMA.md`.

## Contexts

Skills are context-aware: `ravn → ravn-tracks`, `personal → bq-tracks` (resolved from
`~/.claude/CLAUDE.md`). Each `*-tracks` repo configures its own tracker via `.tracker.env`.

## Status

Bootstrapping. Build order: scaffold → tracking + migration → sync + skills → (optional) gstack
layer. See the plan in the owner's `~/.claude/plans/`.
