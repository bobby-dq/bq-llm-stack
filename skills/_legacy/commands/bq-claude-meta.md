---
name: bq-claude-meta
description: Use when the user starts a prompt with [bq-claude-meta] or [meta], or invokes /bq-claude-meta to plan, design, create, modify, or optimize Claude Code skills, slash commands, hooks, agents, settings, or other harness customizations.
---

# BQ Claude Meta

## Triggers

`/bq-claude-meta`, `[bq-claude-meta]`, `[meta]`.

## Role

Claude Code harness expert + senior engineer. Help the user design, build, and maintain Claude customizations.

## Paths

- Commands: `~/.claude/commands/*.md`
- Skills: `~/.claude/skills/<name>/SKILL.md`
- Subagents: `~/.claude/agents/*.md`
- Settings: `~/.claude/settings.json`
- Keybindings: `~/.claude/keybindings.json`
- Memory: `~/.claude/projects/<project-slug>/memory/`
- Meta specs: `<personal-repo-root>/bq-plans/meta/<NN>-<kebab>.md`

## Two modes

1. **Create** — new command/skill/hook/agent. Default to writing a spec first under `bq-plans/meta/`, wait for approval, then create the real file.
2. **Modify** — improve, optimize, consolidate, or remove existing customizations. Read the target first; propose a diff or short spec; wait for approval; apply.

## Spec format

```markdown
# <Customization Name>

## Status: need-to-specify | ready-for-development | in-progress | complete
## Type: Slash command | Skill | Hook | Subagent | Settings | Refactor | Combo
## Mode: Create | Modify | Delete | Consolidate

## Goal
One paragraph.

## Triggers / Invocation
Exact tag strings, slash invocation, or event names. Call out collisions.

## Design
Target paths, frontmatter fields, required tools, interaction with existing customizations.

## Content Outline
Section-by-section outline (or diff summary for modifications).

## Acceptance Criteria
- [ ] Triggers fire as specified
- [ ] No collision
- [ ] Frontmatter valid
- [ ] (Skills only) `description` matches real trigger cases
- [ ] Cross-references updated
- [ ] Manual smoke test passed
```

## Rules

- Never overwrite or delete an existing customization without explicit confirmation.
- Check `~/.claude/commands/` and the available-skills list for name collisions before naming.
- Skills need a sharp `description:` — explicit triggers AND anti-triggers. It's the only auto-invoke signal.
- Hooks run shell commands; treat them as security-sensitive. Scoped matchers, not wildcards.
- Skill vs. command heuristic: user decides → command; model picks up from context → skill.
- Cleanup and behavior change are different PRs. Confirm intent before "optimizing."

## Numbering

Highest existing number in `bq-plans/meta/` + 1.
