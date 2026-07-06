# bq-llm-stack

The engine for a lean, tracker-agnostic story/epic workflow driven by Claude Code skills.
Inspired by [gstack](https://github.com/garrytan/gstack). Portable and shareable — your plan
*data* lives in separate private repos (`ravn-tracks`, `bq-tracks`), not here.

## What's here

| Dir | Contents |
|---|---|
| `system/` | `SCHEMA.md` (canonical model), `templates/` (epic + story), `provider-contract.md` |
| `scripts/` | all Python 3, stdlib only — see [scripts/README.md](scripts/README.md): `regen-registry.py` (validate + generate `_registry.md`), `new-tracks.py` (scaffold a new context repo), `sync-github.py` (issues + Projects v2 sync), `sync-jira.py` (later) |
| `docs/` | [getting-started.md](docs/getting-started.md) + [runbooks/](docs/runbooks/) (new context, story lifecycle, sync, registry errors) |
| `install/` | `migrate-skills.py` (one-time legacy import → `skills/_legacy/`) + `install.py` (symlink repo → `~/.claude`, `--dry-run`) |
| `skills/` | the versioned `bq-*` tooling — see [skills/README.md](skills/README.md) (12 commands + `bq-day-plan` skill; `_legacy/` holds the pre-overhaul originals) |

## Model in one breath

Work is **stories** (atomic, one file, become tracker issues) optionally grouped into **epics**
(which carry the design doc). Local key is the **slug**; the **tracker owns numeric ids**. Status
is `idea → spec → building → done` + a `blocked` flag. Stories link via `depends_on`. One
auto-generated `_registry.md` per context replaces folder-shuffling. See `system/SCHEMA.md`.

## Quick start

New here? Read [docs/getting-started.md](docs/getting-started.md). The two commands you'll run
constantly:

```sh
python3 scripts/regen-registry.py <tracks-repo>    # validate data + regenerate _registry.md
python3 scripts/new-tracks.py <path> [--label project]   # scaffold a new context repo
```

## Contexts

Skills are context-aware: `ravn → ravn-tracks`, `personal → bq-tracks` (resolved from
`~/.claude/CLAUDE.md`). Each `*-tracks` repo configures its own tracker via `.tracker.env`
(gitignored; sample committed).

## Status

Phases 1–2 complete: schema v1.0.0, templates, provider contract, registry generator, context
scaffolder, docs/runbooks; both data repos migrated (ravn: 39 epics / 213 stories; personal:
6 projects / 85 stories) and retro-synced to their boards (mmci-safety#7, bobby-dq#4); skills
rewritten to the new model with `install.py` deployment. Phase 3 (optional): review personas,
`bq-learn`, `bq-retro`.
