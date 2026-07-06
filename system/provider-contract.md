# Tracker Provider Contract

Every tracker sync script (`scripts/sync-<provider>.py` — Python 3, stdlib only) implements this contract so the tracking
model stays provider-agnostic. GitHub is implemented now; Jira and others drop in later by
satisfying the same contract. Skills never talk to a provider directly — they invoke a sync script.

## Config (via the context's `.tracker.env`)

```
TRACKER=github                 # which provider script to run
GH_TOKEN=<pat>                 # provider auth (name varies per provider)
GH_REPO=<owner/repo>           # where issues are created
GH_PROJECT_ID=<projects-v2-id> # the context's board
LABEL_PREFIX_EPIC=epic:        # label conventions (defaults shown)
LABEL_PREFIX_THEME=theme:
LABEL_PREFIX_CATEGORY=category:
```

`.tracker.env` is gitignored in every tracks repo. The **canonical `.tracker.env.example`
lives only at the root of `bq-llm-stack`** — copy it into a context repo as `.tracker.env`
and fill it in.

## Operations a provider script MUST support

| op | input | effect | returns |
|---|---|---|---|
| `ensure_epic(epic)` | epic frontmatter + body | create-or-update the epic's tracker entity (idempotent by existing `gh_issue`/`jira_key`, else by `epic:<slug>` label) | tracker id |
| `ensure_story(story, epic_id?)` | story frontmatter + `## Tasks` | create-or-update the story issue; `## Tasks` → issue-body checklist; apply category/theme labels; associate to epic | tracker id |
| `link_dependency(story_id, dep_story_id)` | two tracker ids | record "built on top of" relation using the provider's native mechanism (issue link / reference) | — |
| `write_back(item, id)` | local file + tracker id | write the id into the file's `gh_issue`/`jira_key` frontmatter | — |

## Behavioral requirements

- **Idempotent.** Re-running never duplicates. Match order: existing tracker id in frontmatter →
  `epic:<slug>` / slug-tagged issue → create new.
- **`--retro` mode.** Register *all* items in a context in one pass, including `status: done`
  items, which are created as **closed** issues. Still idempotent.
- **Epic representation.** Providers without a native epic type (GitHub) represent an epic as a
  tracking issue on the board carrying the `epic:<slug>` label + the Projects "Epic" **text**
  field set to the epic slug (text, not single-select — option lists cap out and rot as epics
  are added); member stories reference it. Providers with a native epic type (Jira) use it
  directly.
- **Write-back is the last step per item**, so an interrupted run is safe to re-run.
- **Read-only dry-run** (`--dry-run`) prints intended operations without mutating the tracker or
  local files.
