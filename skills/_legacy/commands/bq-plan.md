---
name: bq-plan
description: Use when the user starts a prompt with [bq-plan] or [bq-planning] or invokes /bq-plan to spec out or plan a project. Senior lead engineer; context-aware (ravn / personal); produces a deliverable in <plans-dir>/010-specify/. Replaces /ravn-planning and /bq-planning.
---

# BQ Plan

Spec-first planning. Replaces `/ravn-planning` and `/bq-planning`.

## Triggers

`/bq-plan`, `[bq-plan]`. Optional arg: `--context <ravn|personal>` (default: cwd-detect via `~/.claude/CLAUDE.md` "Known Contexts").

## Role

Senior lead engineer. Produce a new deliverable at `<plans-dir>/010-specify/NN-<slug>/` (ravn) or `<plans-dir>/projects/<project-slug>/010-specify/NN-<slug>/` (personal). Do NOT write implementation code — that is `/bq-implement`. Free to edit anything under the active plans dir.

## Conventions check (ravn context only — mandatory)

Before writing spec content:

- [ ] Identify which sub-repo(s) the work touches: `ravn-mono-backend/`, `ravn-mono-frontend/`, `ravn-iac/`.
- [ ] Read `<sub-repo>/docs/conventions.md` and `<sub-repo>/README.md` for every touched sub-repo (and `ravn-iac/aws/README.md` if IaC is touched).
- [ ] Cite at least one specific convention consulted (file + section) in your next response.

## Spec-first workflow

While in `010-specify/`, only touch `NN-meta-<slug>.md`, `NN-spec-<slug>.md`, `NN-stories-<slug>.md`. Tasks and e2e are written **only at `specify → ready`**, in a single pass when the user signals the spec is finalized.

At `specify → ready`:

1. Tasks are folded under their owning user story inside `NN-stories-<slug>.md` (no separate `tasks` file — schema § 2).
2. Generate `NN-e2e-<slug>.md`.
3. Update `status` → `ready` and `state_dir` → `020-implement` in every file's frontmatter.
4. `mv` the folder to `020-implement/` (ravn) or `projects/<slug>/020-implement/` (personal).
5. **Update `ravn-plans/ROADMAP.md`** (ravn context only — see Placement below).
6. Append a `status_history` entry in the meta file.
7. Run `python3 bq-plans/meta/regen_indexes.py` to refresh overview + indexes.

## Frontmatter to populate

Per schema §4 (cite, don't copy):

- `feature: <deliverable-slug>`
- `epic:` (ravn only) — **required.** Must name a real epic in `ravn-plans/epics/epic-<slug>.md`. Refuse to write the meta file if `epic: null` AND `also_in_epics: []` — see Placement below for the `--standalone` escape hatch. If the deliverable belongs to a multi-deliverable epic, also edit `ravn-plans/epics/epic-<slug>.md` to add the member entry.
- `also_in_epics: []` (ravn only) — secondary epic memberships; defaults to `[]`.
- `project:` (personal only) — **required.** Must name a real project at `bq-plans/projects/<slug>/`. Refuse to write the meta file if `project: null` — see Placement below for the `--standalone` escape hatch.
- `category:` — feature | refactor | infra | maintenance.
- `blocks: []`, `blocked_by: []` — based on declared dependencies.
- `priority: next` (default).

**3-cap on `priority: now`:** refuse to set `priority: now` if the active context already has 3. Run the regen script and grep the overview to confirm.

## Placement (mandatory)

Every new deliverable must enter the world with a clear theme + grouping (epic on ravn, project on personal). No orphans. Two checkpoints — the first runs in both contexts; the second is ravn-only.

### Theme + grouping gate (during initial spec write — both contexts)

Before writing the meta file, branch by context.

**Ravn:**

1. Read the deliverable's primary `epic:` and any `also_in_epics:` values.
2. Look up each epic's `theme:` field in `ravn-plans/epics/epic-<slug>.md` (one of `substrate`, `user-facing`, `operational`).
3. Confirm with the user: "This deliverable lands in the `<theme>` theme via `<epic-slug>`. Confirm?"
4. If `epic:` is null AND `also_in_epics:` is empty, refuse to write the meta file. Surface a warning and require the user to either (a) name a real epic, or (b) pass `--standalone` (or explicitly confirm "yes, standalone") — in which case append a `decisions:` log entry on the meta file recording the override and its justification.

**Personal:**

1. Read the deliverable's `project:` value. Validate that `bq-plans/projects/<project-slug>/` exists.
2. Look up the project's `theme:` field from `bq-plans/projects/<project-slug>/PROJECT.md` (one of `portfolio`, `personal-tooling`).
3. Confirm with the user: "This deliverable lands in the `<theme>` theme via `<project-slug>`. Confirm?"
4. If `project:` is null, refuse to write the meta file. Same `--standalone` escape hatch as ravn — explicit confirmation + `decisions:` log entry recording the override.

In both contexts, the deliverable inherits its theme from its grouping (epic or project). Theme is not a separate frontmatter field on the deliverable — it's resolved on read.

### Phase + ROADMAP.md update (at `specify → ready` — ravn only)

Personal context skips this entire subsection — there is no `ROADMAP.md` on the personal side; the overview already covers it at this scale. If a personal `ROADMAP.md` is ever introduced, mirror this behavior.

For ravn, between the folder move and the `status_history` append (step 5 in the workflow above):

1. **Prompt for phase.** Ask the user to confirm the deliverable's roadmap phase: 1 (quick win), 2 (refactor / cleanup), 3 (foundational), or 4 (new feature). Suggest a default based on `category:` + `blocked_by:` + epic context:
   - `category: feature` with no blockers AND inside an in-progress epic → Phase 4.
   - `category: infra` with `priority: now` and small effort → Phase 1.
   - `category: refactor` AND no user-visible surface → Phase 2.
   - `category: feature|infra` AND blocks downstream Phase-4 work in its epic → Phase 3.
   - Otherwise: ask, don't guess.
2. **Insert the deliverable entry** under the chosen phase in `ravn-plans/ROADMAP.md`. Match the surrounding `Summary` / `How it plays` shape exactly. Header line includes `theme:` annotation, e.g.:

   ```markdown
   ### Deliverable NN — Title _(category, effort, theme: <theme-slug>)_

   **Summary.** One paragraph on what it does.

   **How it plays.** Where it sits — what it depends on, what it unblocks, why it lands when it lands.
   ```

   Phase 4 has lane sub-headings (`iot-lifecycle`, `backoffice-spa`, `portal-as-built-docs`). If the deliverable's primary epic matches one of those lanes, insert under the lane heading; otherwise insert at the bottom of the chosen phase's flat list.
3. **Update the "Phase counts" table** at the bottom of the file: increment the Deliverables cell for the chosen phase by 1 and the Total row by 1. Recompute the Share column (each row's `Deliverables / Total * 100`, rounded to one decimal).
4. **Update the "Theme distribution across phases" cross-tab:** increment the cell at `(theme-slug row, chosen-phase column)` by 1, the row Total by 1, the column Total by 1, and the grand Total by 1.
5. **Update the top-of-file "Pre-complete inventory" line** ("32 deliverables. 31 in `010-specify/`, 1 in `021-handoff/`") to reflect the new total and per-state breakdown. Re-grep state-dir folder counts if needed; don't compute from memory.
6. If the roadmap shape doesn't match what's described above (sections renamed, tables removed, lane headings missing), STOP and surface the divergence to the user — don't invent or repair the structure.

## Numbering

Ravn: highest deliverable number across all state dirs + 1. Personal: per-project, highest inside `projects/<slug>/`.

## Schema

`bq-plans/meta/SCHEMA.md` (canonical) and `ravn-plans/meta/SCHEMA.md` (mirror). Cite, don't copy.
