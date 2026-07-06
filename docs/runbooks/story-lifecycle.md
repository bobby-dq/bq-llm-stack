# Runbook — story & epic lifecycle

All state lives in frontmatter. Files never move between folders. After **any** frontmatter
change, regenerate the registry:

```sh
python3 bq-llm-stack/scripts/regen-registry.py <tracks-repo>
```

## Create a story

1. Copy `system/templates/story.md` to `stories/<slug>.md` (standalone) or
   `epics/<epic-slug>/<slug>.md` (epic member — the file's directory must match its `epic:`
   field).
2. Fill the frontmatter: `slug` (kebab, matches filename), `title`, `epic` (or `null`),
   `status: idea`, `priority`, `category`, `updated`. Standalone stories may set `theme:`;
   epic'd stories inherit the epic's theme — leave theirs `null`.
3. Leave `gh_issue`/`jira_key` as `null` — the sync script owns them.
4. Regenerate the registry.

## Create an epic

1. `mkdir epics/<slug>` and copy `system/templates/epic.md` to `epics/<slug>/_epic.md`.
2. Fill frontmatter; write the design thinking in `## Goal` / `## Context` / `## Architecture`.
3. Don't hand-set a meaningful `status` — it is **derived** from member stories (empty epic ⇒
   `idea`). Add member story files as they exist.

## Move a story through states

Edit `status:` in place — `idea → spec → building → done` — and bump `updated:`. That's the
whole operation. `building` covers everything from ready-to-start through verification.

- `done` means shipped **and** verified.
- Record noteworthy calls as dated bullets in the epic's `## Decisions`.

## Block / unblock

Set `blocked: true` **and** `blocked_reason: <short string>` (the registry rejects one without
the other). Unblock by setting `blocked: false` and nulling the reason. Blocked is orthogonal to
status — a `building` story can be blocked.

## Dependencies

Add `depends_on: [<slug>, …]` listing the same-context stories this one is built on top of. The
registry shows ✅ (deps-ready — every dep is `done`) or ⏳. `bq-implement` hard-blocks starting a
story that isn't deps-ready.

## Adopt a standalone story into an epic

1. `git mv stories/<slug>.md epics/<epic-slug>/<slug>.md`
2. Set `epic: <epic-slug>` and null out the story's own `theme:` (it now inherits the epic's).
3. Regenerate — the registry validates placement matches membership.

## Renames

Slugs are the local key. Renaming a slug after it has synced (non-null `gh_issue`/`jira_key`)
breaks the tracker link — avoid; if unavoidable, keep the tracker id in the renamed file.
