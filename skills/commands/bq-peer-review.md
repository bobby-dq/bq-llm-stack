---
name: bq-peer-review
description: Use when the user starts a prompt with [bq-peer-review] or invokes /bq-peer-review. Two-pass review of the current branch — convention-compliance against the context's conventions docs, then senior-engineer review delegated to superpowers:requesting-code-review. Context-aware.
---

# BQ Peer Review

Two-pass review of the current branch.

## Triggers

`/bq-peer-review`, `[bq-peer-review]`.

## Workflow

1. Detect context via cwd + Known Contexts (`~/.claude/CLAUDE.md`); `--context <name>` overrides. Read the conventions docs listed for the context (conventions docs and `default_verify_cmd` still live in the CLAUDE.md context table).
2. Run `git diff <merge-base>...HEAD` (or `git diff main...HEAD` if no upstream) and capture file/line ranges touched.
3. **Pass 1 — convention compliance:** for each hunk, flag every violation of a documented convention. Cite convention by section heading. Mechanical; no judgment calls.
4. **Pass 2 — senior review:** invoke the `superpowers:requesting-code-review` skill with the same diff. The skill handles broader feedback (leaky abstractions, naming, missing tests, swallowed exceptions, etc.).
5. **Pass 3 — principles check:** review the diff against `bq-llm-stack/system/PRINCIPLES.md` §2–3: flag speculative abstractions/config nobody asked for, and changed lines that don't trace to the story/request (drive-by "improvements", unrelated formatting). Also check the context's `learnings.md` — flag any hunk that repeats a logged lesson.

## Output

Single markdown document, two sections:

```
## Convention compliance

- `<file>:<line>` — violates `<sub-repo>/docs/conventions.md` § <section>: <quote>. Suggested fix: <…>.

## Senior review

<output of superpowers:requesting-code-review>

## Principles check

- `<file>:<line>` — <simplicity|surgical|learnings> — <finding>. (or "clean")
```

If the active context has no conventions docs (personal context default), Pass 1 is `_(no conventions docs configured for this context)_` and only Pass 2 runs.

## Anti-pattern

Don't reimplement review logic in this command body. Pass 2 lives entirely in the delegated skill.
