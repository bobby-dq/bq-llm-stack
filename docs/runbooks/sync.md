# Runbook — sync a context to its tracker

`scripts/sync-github.py` implements `system/provider-contract.md` (the authoritative spec) for
`TRACKER=github`. It uses your local `gh` CLI auth unless `GH_TOKEN` is set in `.tracker.env`.

## What sync does

Reads the context's `.tracker.env`, then for every epic and story in the repo:

- **Epics** without a tracker id → created as tracking issues labeled `epic:<slug>` and put on
  the board; providers with a native epic type (Jira) use it directly.
- **Stories** → one issue each; `## Tasks` becomes the issue-body checklist; `category:`/`theme:`
  labels applied; associated to the epic; `depends_on` recorded via the provider's native link.
- **Write-back:** the new id lands in the file's `gh_issue`/`jira_key` frontmatter — write-back
  is the last step per item, so an interrupted run is safe to re-run.

Idempotent by design: match on existing frontmatter id first, then slug-tagged issue, then
create. Re-running never duplicates.

## Standard invocations

```sh
# preview — read-only, prints intended operations, mutates nothing:
python3 scripts/sync-github.py <tracks-repo> --dry-run

# normal sync (done items are updated if already synced, but never newly created):
python3 scripts/sync-github.py <tracks-repo>

# one-time/backfill — registers EVERYTHING incl. done items (as closed issues):
python3 scripts/sync-github.py <tracks-repo> --retro

# scope to one epic (pulls in its member stories) or specific slugs — smoke tests:
python3 scripts/sync-github.py <tracks-repo> --only <epic-slug> [<slug> ...]
```

Always `--dry-run` first after schema or taxonomy changes. Creates are throttled (~1/s) to stay
clear of GitHub's content-creation rate limits — a full `--retro` backfill takes several
minutes.

## Preconditions

- `regen-registry.py <tracks-repo>` exits 0 — never sync data that fails validation.
- `.tracker.env` filled in (`GH_REPO`, `GH_PROJECT_ID`, label prefixes).
- `gh auth status` shows the `project` scope.

## After a sync

1. Regenerate the registry — the tracker-id column should populate.
2. Commit the write-backs in the tracks repo (the id frontmatter changes are real data).
3. Spot-check the board: one epic tracking issue, member issues with checklists and labels.

## Failure modes

- **Interrupted run:** just re-run — items already written back are matched by id and updated,
  not duplicated.
- **Duplicate suspicion:** check for two issues with the same `epic:<slug>`/slug tag; keep the
  one referenced in frontmatter, close the other manually.
- **Renamed slug after sync:** the frontmatter id still links correctly; the slug-tag label on
  the tracker side goes stale — fix the label by hand.
