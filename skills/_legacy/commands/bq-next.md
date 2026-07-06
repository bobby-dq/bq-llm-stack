---
name: bq-next
description: Use when the user starts a prompt with [bq-next] or invokes /bq-next, or asks variants of "what's next" / "what should I do" that are mechanical (not coaching — see bq-day-plan skill for that). Renders a prioritized "what to do next" view by reading frontmatter across all deliverables in the active context. Caps output at 6 items.
---

# BQ Next

Render a prioritized "what to do next" view.

## Triggers

`/bq-next`, `[bq-next]`. Optional `--include-later`, `--context <name>`.

## Sort

1. `priority: now` deliverables, oldest `updated:` first.
2. Deliverables whose `blocked_by:` chain just resolved (any blocker flipped to `complete` since the deliverable's `updated:` field).
3. Deliverables in `in-progress` (resume before starting new).
4. `priority: next` deliverables — epic members first (ravn) / project members first (personal), then `updated:` ascending.
5. `priority: later` deliverables — only with `--include-later`.

## Output cap

At most **6 items by default** (3 `now` + top 3 `next`).

## Output shape

```text
## Now (cap 3)

[now] 35 integration-capability-interfaces — ready — backend-quality — updated 2026-04-25
[now] …

## Next (top 3)

[next] 36 backend-e2e-testing 🚫 — specify — backend-quality — updated 2026-04-25 (blocked_by: 35)
[next] …

## In-progress

[in-progress] …

(--include-later to see deferred deliverables)
```

If a deliverable is blocked (`blocked: true`), prepend `🚫`. If empty: `_no deliverables in <context>_`.

## Source

Reads `~/.claude/CLAUDE.md` Known Contexts to find the plans dir for the active context. Walks every deliverable folder under:

- ravn: `<plans-dir>/{state-dir}/<deliverable>/<deliverable>-meta-*.md`
- personal: `<plans-dir>/projects/<slug>/{state-dir}/<deliverable>/<deliverable>-meta-*.md`
