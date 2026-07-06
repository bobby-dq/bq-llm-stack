---
name: bq-kanban
description: Use when the user starts a prompt with [bq-kanban] <num> or [gh-bq-kanban] <num> or invokes /bq-kanban. Reads NN-stories-<slug>.md, creates story issues + a per-deliverable tracking card on the active context's project board, applies type: + feature: + epic: + theme: + category: labels, and sets Projects v2 Epic (ravn) + Theme single-select fields. Supports --retro-label mode for idempotent backfill of existing issues. Context-aware (ravn / personal).
---

# BQ Kanban

GitHub Project sync. Reads `NN-stories-<slug>.md`, creates story issues + one deliverable tracking card, adds them to the active context's Project board, applies labels, and sets Projects v2 single-select fields.

## Triggers

`/bq-kanban <deliverable-num>`, `[bq-kanban] <deliverable-num>`, `[gh-bq-kanban] <deliverable-num>`. Optional `--retro-label` (no `<num>` arg) for idempotent backfill of theme/epic labels across all existing issues — see Retro-label mode.

## Context targets

| Context  | Repo                                | Project    | Project node ID            |
| -------- | ----------------------------------- | ---------- | -------------------------- |
| ravn     | `mmci-safety/ravn-project-tracker`  | Project 5  | `PVT_kwDOCC4Bic4BUohl`     |
| personal | `bobby-dq/<repo>` (per-project)     | Project 3  | `PVT_kwHOA97lIs4BV0Wc`     |

Project 3 URL: https://github.com/users/bobby-dq/projects/3. For personal, the repo target is the project's own GitHub repo — read it from PROJECT.md or ask the user. Fail-fast on unknown context.

## Card types

Every card on the board carries exactly one `type:` label identifying what it is:

| Label              | Card                                        |
| ------------------ | ------------------------------------------- |
| `type:story`       | every story card (replaces `user-story`)    |
| `type:deliverable` | one tracking card per deliverable           |
| `type:epic`        | reserved — not created by this skill (yet)  |
| `type:theme`       | reserved — not created by this skill (yet)  |

All four `type:*` labels are created on first run (reserved ones too — keeps the schema discoverable). Suggested colors: `type:story` `#0075CA`, `type:deliverable` `#5319E7`, `type:epic` `#7B61FF`, `type:theme` `#0E8A16`.

**Clean break:** `user-story` is replaced by `type:story` going forward. No migration — burn-and-rebuild on both boards.

## Issue title rule

Story title = story title verbatim. **No `[US-N]` or `US-N:` prefix.** The deliverable-local US number stays in the stories file; it does not leak to GitHub.

Tracking card title: `[Deliverable NN] <deliverable-title-from-frontmatter>`.

## Issue body

### Story card body

```
<full story text from "**As** a [role], **I want** [action], **so that** [outcome]." line>

## Acceptance criteria

<bullet list, verbatim from stories file>

---
Deliverable: <deliverable-num>-<deliverable-slug>
```

### Tracking card body

```
Tracking card for deliverable NN-<slug>. Lives on the timeline / roadmap view; filtered out of kanban via -label:type:deliverable.

Deliverable: <plans-dir>/<state>/NN-<slug>/

Stories
- [ ] #<issue-num> <story-title>
- [ ] #<issue-num> <story-title>
...
```

Created AFTER the story issues so the checklist references real issue numbers. GitHub auto-ticks `- [ ] #N` checkboxes when issue N closes — body is self-maintaining.

## Labels

### Story card labels

- `type:story` — always.
- `feature:<deliverable-slug>` — always.
- `epic:<epic-slug>` — when the deliverable's frontmatter has `epic:` set (ravn-only).
- `project:<project-slug>` — when personal context.
- `theme:<theme-slug>` — context-aware; applied alongside the grouping label (epic on ravn, project on personal):
  - **ravn:** derive from the primary epic's `theme:` field in `ravn-plans/epics/epic-<epic-slug>.md`. Skip if the deliverable has no resolvable epic.
  - **personal:** derive from the deliverable's `project:` → `bq-plans/projects/<project-slug>/PROJECT.md`'s `theme:` field. If `PROJECT.md` is missing the `theme:` field, surface the gap and skip the label rather than guessing a default.
- `category:<category>` — always.

### Tracking card labels

Same as story labels, but `type:deliverable` instead of `type:story`. Personal context still skips `epic:`; ravn context still skips `project:`.

### Label creation

Create labels if they don't exist. Ensure all four `type:*` labels exist on first run (reserved `type:epic` / `type:theme` included — keeps schema discoverable). Suggested colors:

- `type:story` `#0075CA`
- `type:deliverable` `#5319E7`
- `type:epic` `#7B61FF`
- `type:theme` `#0E8A16`

## Projects v2 fields

After `gh project item-add`, set these single-select fields on every item (stories AND tracking card) via `gh api graphql` (`updateProjectV2ItemFieldValue` mutation):

- `Epic` ← resolved epic slug. **Ravn only** — skip on personal.
- `Theme` ← resolved theme slug.

Do NOT set `Start date` or `Target date` — those are filled in manually on tracking cards as the user schedules work.

Fetch field IDs + single-select option IDs once per run via `gh api graphql` against `node(id: "<project-node-id>")` (Project 5 / Project 3 from the context table). Cache in-process; never persist.

## Status column

Match deliverable status to project Status column for **story cards**:

- `ready` / `in-progress` → "In progress" or "Todo" (per board defaults).
- `verify` → "In review" or equivalent.
- `complete` → "Done" (issue created closed).
- `handoff` → label `blocked:handoff`, leave open.

**Tracking card status:** defaults to "Todo" / `ready` on creation. The user moves it manually as scheduling progresses (alongside Start/Target dates).

## Workflow

1. Read the stories file. Verify each story has acceptance criteria.
2. Resolve the deliverable's grouping + theme. Branch by context:
   - **ravn:** read frontmatter `epic:` + look up that epic's `theme:` in `ravn-plans/epics/epic-<epic-slug>.md`.
   - **personal:** read frontmatter `project:` + look up that project's `theme:` in `bq-plans/projects/<project-slug>/PROJECT.md`.

   Surface the resolved grouping + theme in the preview either way.
3. Fetch Projects v2 field IDs + single-select option IDs once via `gh api graphql` against the project node ID. Required fields: `Status`, `Epic` (ravn only), `Theme`. Cache in-process.
4. Print a preview block: N story payloads (with `type:story` and full label set) + 1 tracking-card payload (with `type:deliverable` and the story checklist) + a note that `Epic` (ravn only) + `Theme` Projects v2 fields will be set to `<resolved-values>` on every card. Wait for approval.
5. On approval, run `gh issue create` per story; capture issue numbers.
6. Create the tracking-card issue with body referencing the captured story numbers.
7. Add all (N+1) issues to the project board via `gh project item-add`.
8. Set Status column on each via `gh api graphql` (Projects v2 mutation): per-story rules above; tracking card → "Todo".
9. Set `Epic` (ravn only) + `Theme` Projects v2 fields on each item via `updateProjectV2ItemFieldValue`.
10. Apply labels (creating any missing label definitions first, including the four `type:*` labels).
11. Print resulting issue URLs (stories first, tracking card last).

Do not retry on failure without surfacing the error.

## View filters

Canonical filter strings (work on both project boards):

- Kanban view: `label:type:story`
- Roadmap / timeline view: `label:type:deliverable`
- Epic detail view (ravn): `label:epic:<slug>` (returns deliverable bar + its stories)
- Project detail view (personal): `label:project:<slug>`
- All rollups: `label:type:deliverable label:type:epic label:type:theme`

## Retro-label mode (`--retro-label`)

One-shot backfill for existing issues created before the theme-label dimension. Context-aware — runs against the active context's project board.

### Ravn context (Project 5)

Walk every issue on Project 5 with `label:user-story`. For each:

1. Resolve the issue's deliverable from the existing `feature:<slug>` label (which equals the deliverable slug).
2. Look up that deliverable's primary epic via `ravn-plans/00-overview-and-quick-reference.md`. If unknown, skip the issue and report it at the end of the run.
3. If the issue carries `epic:auth-hardening`, replace it with `epic:auth-foundation` (one-time rename from the 2026-04-30 restructure).
4. If the issue is missing the correct `epic:<slug>` label for its current epic, apply it. Create the label definition if it doesn't yet exist.
5. Apply `theme:<slug>` derived from the epic's `theme:` field. Create the label definition if it doesn't yet exist.

### Personal context (Project 3)

Walk every issue on Project 3 with `label:user-story`. For each:

1. Resolve the issue's deliverable from the existing `feature:<slug>` label.
2. Look up that deliverable's `project:` value via `bq-plans/00-overview-and-quick-reference.md`. If unknown, skip and report.
3. Read the project's `theme:` from `bq-plans/projects/<project-slug>/PROJECT.md`. If missing, skip and report.
4. Apply `theme:<slug>`. Create the label definition if it doesn't yet exist.

The personal walk has no `epic:` reconciliation step — there is no `epic:` on the personal side — and no auth-hardening rename (that was a ravn-side, one-time event).

### Idempotency + reporting

**Idempotent in either context.** A second run is a no-op — re-applying an existing label is fine; the auth-hardening replacement only triggers when that label is actually present.

Print a summary at the end: issues touched, labels created, issues skipped (with reason).

