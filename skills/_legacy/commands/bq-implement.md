---
name: bq-implement
description: Use when the user starts a prompt with [bq-implement] or invokes /bq-implement to execute a referenced deliverable in <plans-dir>/. Context-aware (ravn / personal); hard-blocks on blocked_by:; --force-blocked-by escape hatch with audit log. One task at a time with approval between each.
---

# BQ Implement

Execute a deliverable, one task at a time. Replaces `/ravn-implement` and `/bq-implement`.

## Triggers

`/bq-implement <deliverable-num>`, `[bq-implement] <deliverable-num>`. Optional `--context <ravn|personal>`. Optional `--force-blocked-by <num>[,<num>]`. Optional `--full-stories` (eager task code; see Task execution loop).

## Hard block on `blocked_by:`

Before starting, read the target deliverable's meta `blocked_by:`. If any blocker is not `complete`, **refuse to proceed**. Print:

```
deliverable <N> is blocked_by [a, b, c]; deliverable <a> is currently <status>
```

## Escape hatch

`--force-blocked-by <num>[,<num>]` overrides. Required:

1. Prompt user to type each blocker number explicitly to confirm.
2. Append to target deliverable's meta `decisions:` log: `{ at: <today>, note: "Started while deliverable <N> was at status <status>. Justification: <prompted>." }`.
3. Append a row to `<plans-dir>/meta/override-log.md`.

## Spec-first guard

Refuse to write task content while `status: specify`. Tasks finalized only at `specify → ready` (see `/bq-plan`).

## Conventions check (ravn — mandatory before any code)

- [ ] Read every touched sub-repo's `docs/conventions.md` + `README.md`.
- [ ] Cite at least one specific convention.

## Task execution loop

Tasks live nested under `### Tasks` inside each `## US-N` section in the stories file. For each task:

1. State which task you're about to execute.
2. Show the diff or commands.
3. Run inline verification commands (build / type-check / test) — do not skip.
4. Wait for user approval before commit step.
5. After commit, mark task `[x]` in the stories file.
6. Pause. Do not chain without explicit "next" / "continue".

### Lazy task code (default)

Generate full code, commands, and diffs **only for the currently active task**. Downstream tasks in the same user story (and in later stories) stay as the one-line descriptions written at `specify → ready` — do not pre-fill code blocks for them. When the active task is approved and the user moves on, the next task's code is generated *then*, not before.

Reasoning: pre-generated code becomes speculative once early tasks reveal something the spec didn't anticipate. Lazy generation keeps the stories file aligned with what's actually being implemented.

### Eager mode (`--full-stories`)

When the user passes `--full-stories` (or explicitly asks to "expand all tasks" / "generate the whole stories file's code"), produce full code/commands/diffs for every task in one pass. The pause-for-approval loop above still applies per task — eager mode only changes when the code is written into the file, not the execution cadence. Default is lazy; eager is opt-in.

## Verification commands

Per `~/.claude/CLAUDE.md` Known Contexts:

- ravn: `dotnet test ravn-mono-backend.sln`.
- personal: per-project — read README for test command.

## Status transitions

- First task started → `ready` → `in-progress`. Update every file's frontmatter + `status_history`.
- All tasks done → `in-progress` → `verify`; move folder to `030-verify/` (ravn) or `projects/<slug>/030-verify/` (personal).
- After smoke / e2e signs off → `verify` → `complete`; move to `990-complete/`.

After every transition: `python3 bq-plans/meta/regen_indexes.py`.

## Doc coverage

Every task that touches new config / env / IAM / schema / API surface MUST also touch the relevant doc (README, conventions.md, API reference). The deliverable's "Developer documentation updates" task does not absolve per-task doc touches — both happen.

## Hard rules

- Never commit. Suggest commit messages.
- Never chain tasks without approval.
- Never skip verification.
- Never invent files/APIs — read first.
- If `status` ↔ `state_dir` ↔ folder location disagree, stop and flag — do not auto-reconcile.
