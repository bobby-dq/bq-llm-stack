---
name: bq-implement
description: Use when the user starts a prompt with [bq-implement] or invokes /bq-implement to execute a story in the active context's tracks repo. Context-aware (ravn / personal); hard-blocks on unmet depends_on and blocked: true; --force-deps escape hatch with audit note. One task at a time with approval between each.
---

# BQ Implement

Execute a story, one task at a time.

## Triggers

`/bq-implement <story-slug>`, `[bq-implement] <story-slug>`. Optional `--context <ravn|personal>`. Optional `--force-deps <slug>[,<slug>]`. Optional `--full-story` (eager task code; see Task execution loop).

## Locate the story

Contexts (cwd-detect; `--context` overrides): ravn → `/Users/bobbyquilacio/bobbys-files/repos/ravn-tracks`; personal → `/Users/bobbyquilacio/bobbys-files/repos/bq-tracks`. The story file is `epics/<epic-slug>/<slug>.md` or `stories/<slug>.md`. In personal user-facing output, call the epic a "project".

## Hard block (two gates)

Before starting, check the story's frontmatter and `_registry.md` (regen it first if in doubt):

1. **Deps-ready.** Every slug in `depends_on:` must be `status: done`. If not, refuse to proceed. Print:

   ```
   story <slug> depends_on [a, b]; story <a> is currently <status>
   ```

2. **Blocked flag.** If `blocked: true`, refuse and print `blocked_reason`. No flag override for this gate — the user must clear the flag (edit frontmatter, regen) first.

## Escape hatch (deps only)

`--force-deps` overrides gate 1. Required:

1. Prompt the user to type each unmet dep slug explicitly to confirm.
2. Append a dated audit bullet to the story's `## Notes` section explaining why: `- <YYYY-MM-DD> — started via --force-deps with <slug> at status <status>. Justification: <prompted>.`
3. Run regen-registry.py after the edit (see Status transitions).

## Spec-first guard

Refuse to start a story at `status: idea` — acceptance + tasks must exist first (`/bq-plan` takes it to `spec`).

## Conventions check (ravn — mandatory before any code)

- [ ] Read every touched sub-repo's `docs/conventions.md` + `README.md`.
- [ ] Cite at least one specific convention.

## Principles (binding — `bq-llm-stack/system/PRINCIPLES.md`)

- Before task 1: read the context's `learnings.md` and apply relevant entries; state your assumptions about the story and name anything ambiguous in the spec — ask before coding, not after.
- Every changed line traces to the current task. No adjacent "improvements", no refactors that aren't the task, match existing style. Clean up only orphans YOUR change created.
- Simplicity: minimum code that satisfies the acceptance criteria. If your diff feels bigger than the task, stop and say so.
- When the user corrects your approach mid-story, offer a dated entry to `learnings.md` (user approves wording).

## Task execution loop

Tasks are the `- [ ]` items under the story's `## Tasks`. For each task:

1. State which task you're about to execute.
2. Show the diff or commands.
3. Run inline verification commands (build / type-check / test) — do not skip.
4. Wait for user approval before the commit step.
5. After the user commits, tick the task `[x]` in the story file and bump `updated:`.
6. Pause. Do not chain without explicit "next" / "continue".

### Lazy task code (default)

Generate full code, commands, and diffs **only for the currently active task**. Downstream tasks stay as the one-line checkboxes written at spec time — do not pre-fill code for them. Pre-generated code becomes speculative once early tasks reveal something the spec didn't anticipate.

### Eager mode (`--full-story`)

When the user passes `--full-story` (or explicitly asks to "expand all tasks"), produce full code/commands/diffs for every task in one pass. The pause-for-approval loop still applies per task — eager mode only changes when the code is produced, not the execution cadence.

## Status transitions

Status changes are frontmatter edits in place — files never move between folders.

- First task started → `spec` → `building`. Bump `updated:`.
- `building` → `done` ONLY when (a) every `## Acceptance` criterion is checked `[x]` AND (b) the context's `default_verify_cmd` passes (`~/.claude/CLAUDE.md` Known Contexts — ravn: `dotnet test ravn-mono-backend.sln`; personal: per-project). Show the passing output before flipping status.
- After ANY frontmatter or checklist edit: run `python3 /Users/bobbyquilacio/bobbys-files/repos/bq-llm-stack/scripts/regen-registry.py <tracks-repo>`. Non-zero exit = schema errors = HARD STOP.
- After status/checklist changes, suggest `/bq-sync` to push the state to the tracker issue. Never call `gh` directly for board work.

## Doc coverage

Every task that touches new config / env / IAM / schema / API surface MUST also touch the relevant doc (README, conventions.md, API reference). A story-level docs task does not absolve per-task doc touches — both happen.

## Hard rules

- Never commit. Suggest commit messages.
- Never chain tasks without approval.
- Never skip verification.
- Never invent files/APIs — read first. Never invent tracker ids — `gh_issue` is written back by the sync script only.
- If the story file and `_registry.md` disagree, regen the registry; if it exits non-zero, stop and surface the errors — do not auto-reconcile by hand-editing `_registry.md`.
