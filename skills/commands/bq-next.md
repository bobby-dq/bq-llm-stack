---
name: bq-next
description: Use when the user starts a prompt with [bq-next] or invokes /bq-next, or asks variants of "what's next" / "what should I do" that are mechanical (not coaching — see bq-day-plan skill for that). Regenerates and reads _registry.md in the active context's tracks repo and surfaces the top 3–5 candidate stories.
---

# BQ Next

Render a prioritized "what to do next" view.

## Triggers

`/bq-next`, `[bq-next]`. Optional `--context <ravn|personal>` (default: cwd-detect via `~/.claude/CLAUDE.md` "Known Contexts"). Tracks repos: ravn → `/Users/bobbyquilacio/bobbys-files/repos/ravn-tracks`; personal → `/Users/bobbyquilacio/bobbys-files/repos/bq-tracks`.

## Step 1 — regen (mandatory first)

```sh
python3 /Users/bobbyquilacio/bobbys-files/repos/bq-llm-stack/scripts/regen-registry.py <tracks-repo>
```

Non-zero exit = schema errors = HARD STOP. Print the errors verbatim and stop — never render a view from stale or invalid data.

## Step 2 — filter candidates

From `_registry.md`, a story is a candidate iff:

- `deps-ready?` is ✅ (every `depends_on` slug is `done`),
- not `blocked`,
- not `done`.

Epics are context, not candidates — always recommend stories.

## Step 3 — sort

1. `priority`: now > next > later.
2. Within a priority tier, `status`: building > spec > idea — finish in-flight work before starting new.

## Output shape

Top **3–5** candidates, one line each: slug, title, owning epic (ravn) / project (personal) or "standalone", and a short why. Use the context's unit label — say "project" on personal, "epic" on ravn.

```text
## Next up (ravn)

1. sqs-uplink-consumer — SQS uplink consumer — epic: iot-uplink — [now, building] in flight; finish it
2. cognito-claims-fix — Fix auth claims mapping — standalone — [now, spec] ready to start, nothing depends-blocked
3. …
```

If a high-priority story was excluded (blocked or deps not ready), add one footnote line naming it and its blocker/unmet dep. If there are no candidates: `_no ready stories in <context>_`.

## Principles & feedback

Bound by `bq-llm-stack/system/PRINCIPLES.md`. This view is mechanical — never editorialize the ranking rules; if the user corrects the ranking or filtering, offer a dated entry to the context's `learnings.md` (user approves wording).
