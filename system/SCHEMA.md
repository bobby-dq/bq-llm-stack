# bq-llm-stack — Tracking Schema (canonical)

This is the single source of truth for the tracking model. The `*-tracks` data repos
(`ravn-tracks`, `bq-tracks`) hold data conforming to this schema and pin the version below.
Skills and sync scripts read this file's rules; do not duplicate them per-context.

**Schema version:** 1.0.0

---

## Units

Two tracked units. **No "deliverable."**

- **Story** — the atomic unit of work. One markdown file. Has tasks. Becomes one tracker issue.
- **Epic** — an optional grouping that also carries the design/architecture thinking for a
  cluster of related stories. One `_epic.md` file. Becomes one tracker tracking-issue.

A story MAY belong to an epic (`epic: <slug>`) or stand alone (`epic: null`).

Hierarchy: `theme (optional tag) → epic (optional) → story → task (checkbox)`.

**Per-context unit label.** A context may relabel "epic" for humans — the **personal** context
calls them **projects** (each personal project = one epic folder; `epics/nimue/` IS the nimue
project). This is presentation only: directory names, frontmatter fields (`epic:`), and sync
mechanics are identical everywhere. Skills MUST use the context's label in user-facing output
(the label is declared in the context repo's README).

---

## Identity

- **Local key = `slug`** (kebab-case, unique within its context repo). Never a generated number.
- **Tracker owns numeric ids.** `gh_issue` / `jira_key` start `null` and are written back by the
  sync script after the item is created on the board. Only ONE provider id is authoritative per
  context (the context's configured tracker); the others stay `null`.

Slug rules: `^[a-z0-9]+(-[a-z0-9]+)*$`, ≤ 60 chars, stable once synced (renaming after sync
requires re-linking — avoid).

---

## Status

Four states, plus an orthogonal `blocked` flag.

| status | meaning |
|---|---|
| `idea` | captured, not yet specified |
| `spec` | being specified (acceptance + tasks being written) |
| `building` | actively implemented (covers old ready/in-progress/verify) |
| `done` | shipped + verified |

- **Stories** carry their own `status`.
- **Epic `status` is derived**, not hand-set: the least-advanced non-`done` state among its member
  stories, or `done` when all members are `done` (empty epic ⇒ `idea`).
- `blocked: true` is orthogonal to status; requires `blocked_reason` (short string). Replaces the
  old `handoff` status.

---

## Dependencies

- `depends_on: [<slug>, …]` on a story lists the stories it is "built on top of" (same context).
- A story is **deps-ready** when every slug in `depends_on` is `status: done`.
- `bq-implement` hard-blocks starting a story that is not deps-ready (escape hatch TBD, mirror the
  old `--force-blocked-by` audit-log pattern).
- Dependencies are within a context; cross-context deps are not modeled in v1.

---

## Categories (hard-walled)

| category | definition |
|---|---|
| `feature` | adds a user-visible capability or surface |
| `refactor` | restructures existing code without changing behavior (absorbs `tech-debt`) |
| `infra` | IaC, deployment, build, runtime, or test/CI substrate |
| `maintenance` | operational hygiene — docs, dep bumps, log/archival cleanup |

Category lives on **stories**. Epics do not carry a category.

---

## Themes

`theme` is an **optional coarse grouping tag** on epics (and standalone stories). The theme
taxonomy is **per-context and defined in that context's `themes.md`** — it is NOT fixed here and
is (re)designed during migration. A `theme:` value MUST exist in the context's `themes.md`.
`theme: null` is allowed.

---

## Frontmatter — Epic (`epics/<slug>/_epic.md`)

```yaml
---
slug: <kebab>              # required, unique in context
title: <string>           # required
theme: <theme-slug|null>  # must exist in themes.md, or null
status: <derived>          # idea|spec|building|done — DERIVED from member stories, not hand-set
priority: now|next|later  # default: next
gh_issue: <int|null>      # tracker id (written back); null until synced
jira_key: <string|null>
updated: <YYYY-MM-DD>      # required
---
```

Body sections (all optional but recommended, in order):
`## Goal` · `## Context` · `## Architecture` · `## Stories` (auto-listed member links) · `## Decisions` (dated bullets).

---

## Frontmatter — Story (`epics/<slug>/<slug>.md` or `stories/<slug>.md`)

```yaml
---
slug: <kebab>                 # required, unique in context
title: <string>              # required
epic: <epic-slug|null>       # membership; null = standalone
status: idea|spec|building|done   # required
blocked: false               # + blocked_reason when true
blocked_reason: null
priority: now|next|later     # default: next
category: feature|refactor|infra|maintenance   # required
theme: <theme-slug|null>     # standalone stories only; epic'd stories inherit epic.theme
depends_on: []               # list of story slugs (same context)
gh_issue: <int|null>         # tracker id (written back)
jira_key: <string|null>
updated: <YYYY-MM-DD>        # required
---
```

Body sections (in order):
`## Story` (As a <role>, I want <action>, so that <outcome>) · `## Acceptance` (`- [ ]` criteria) ·
`## Tasks` (`- [ ]` items → become the tracker issue's checklist) · `## Smoke` (optional manual check) ·
`## Notes` (optional).

---

## Context repo layout

```
<context>-tracks/
├── epics/<epic-slug>/
│   ├── _epic.md
│   └── <story-slug>.md        # stories belonging to this epic
├── stories/<story-slug>.md    # epic-less stories
├── themes.md                  # the context's theme taxonomy (slug + one-line description each)
├── _registry.md               # AUTO-GENERATED — do not hand-edit
├── worklog.md                 # human-effort log (≥1h entries)
├── learnings.md               # accumulated corrections — skills read before working, append
│                              #   (user-approved) when corrected; see system/PRINCIPLES.md
├── .tracker.env               # gitignored — real tracker config (canonical example:
│                              #   bq-llm-stack/.tracker.env.example — copy + fill in)
└── .schema-version            # pins the bq-llm-stack SCHEMA version this data targets
```

Numbering note: there is no numbering. Ordering/priority come from `priority` + `depends_on` +
`updated`, surfaced by `_registry.md`.

---

## `_registry.md` (auto-generated)

A single generated overview replacing per-state index files and folder-moving. Columns:

`slug | kind (epic|story) | status | priority | epic | theme | category | blocked | deps-ready? | tracker-id`

Plus a per-epic rollup (member count by status) and a per-theme rollup. Regenerated by `bq-sync`
(and `bq-next`/`help-me`) from the frontmatter on disk. `deps-ready?` is computed: true iff every
`depends_on` slug resolves to a `done` story.
