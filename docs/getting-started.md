# Getting started

How the pieces fit and how to set up on a fresh machine. Runbooks for day-to-day operations
live in [runbooks/](runbooks/).

## The three-repo picture

| Repo | Role | Visibility |
|---|---|---|
| `bq-llm-stack` (this repo) | The engine — schema, templates, scripts, skills | shareable |
| `ravn-tracks` | Work (ravn) plan data | private |
| `bq-tracks` | Personal plan data (epics presented as *projects*) | private |

The engine holds no plan data; the data repos hold no logic. Each data repo pins the schema
version it targets in `.schema-version`.

## Prerequisites

- `python3` (stdlib only — no pip installs)
- `gh` CLI, authenticated with the `project` scope (`gh auth status` to check)
- The three repos cloned as siblings under one parent directory (scripts and skill docs use
  relative sibling paths like `../ravn-tracks`)

## Setup

1. Clone the engine and your data repos side by side.
2. For each data repo: `cp bq-llm-stack/.tracker.env.example <tracks-repo>/.tracker.env` and
   fill it in (see `system/provider-contract.md` for what each variable means). The canonical
   example lives only in `bq-llm-stack`; `.tracker.env` is gitignored — never commit it.
3. Verify the data parses: `python3 bq-llm-stack/scripts/regen-registry.py <tracks-repo>`
   should print a summary and exit 0. Errors mean the data violates `system/SCHEMA.md` —
   see [runbooks/registry-errors.md](runbooks/registry-errors.md).
4. Install the skills into `~/.claude` with `install/install.py` *(Phase 2 — not built yet)*.

## The model in one breath

Work is **stories** (atomic, one file, become tracker issues) optionally grouped into **epics**
(which carry the design doc). Local key is the **slug**; the **tracker owns numeric ids**
(`gh_issue`/`jira_key`, written back by sync). Status is `idea → spec → building → done` plus an
orthogonal `blocked` flag. Stories chain via `depends_on`. One auto-generated `_registry.md` per
context replaces folder-shuffling. Full rules: `system/SCHEMA.md`.

## Daily flow

1. Pick work: read `_registry.md` — deps-ready (✅), unblocked, highest priority first.
2. Create/refine items from `system/templates/` (see
   [runbooks/story-lifecycle.md](runbooks/story-lifecycle.md)).
3. Edit status/fields in frontmatter — no files move, ever.
4. Regenerate the registry after any frontmatter change.
5. Sync to the board (see [runbooks/sync.md](runbooks/sync.md)).
6. After a story lands (or a session ends): `/bq-retro` — captures learnings into the context's
   `learnings.md` and proposes fixes to the skills themselves (`system/PRINCIPLES.md` § The
   feedback loop).

## Adding a whole new context

See [runbooks/new-context.md](runbooks/new-context.md) — `scripts/new-tracks.py` scaffolds the
repo.
