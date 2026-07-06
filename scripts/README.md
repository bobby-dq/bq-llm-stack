# scripts/

Operational tooling for the tracking model. Conventions, then one section per script.

## Conventions

- **All scripts are Python 3, stdlib only** — no pip installs, no virtualenv. If it can't be
  done with the standard library, it doesn't belong here.
- Every script has a module docstring stating purpose + usage; `--help` works where the script
  takes flags.
- Scripts **exit non-zero on failure** and print errors to stderr, so skills and CI can treat
  them as hard gates.
- Nothing here reads or writes tracker credentials except the sync scripts, which load the
  context repo's gitignored `.tracker.env`.
- Paths are relative-friendly: scripts locate `system/SCHEMA.md` etc. relative to their own
  location, so they work from any cwd as long as the repo layout is intact.

---

## `regen-registry.py` — validate a tracks repo + generate `_registry.md`

The workhorse. Walks `epics/<slug>/{_epic.md,<story>.md}` and `stories/<story>.md`, parses the
flat YAML frontmatter defined in `system/SCHEMA.md`, and:

1. **Validates** everything — slug format, status/priority/category enums, `blocked` ⇒
   `blocked_reason`, epic existence, file placement vs membership, duplicate slugs, dangling
   `depends_on`. All violations are reported in bulk to stderr and the script exits `1`
   **without writing anything** (see `docs/runbooks/registry-errors.md` for the fix table).
2. **Derives** epic status (least-advanced non-done member state; empty epic ⇒ `idea`) and
   computes `deps-ready?` (every `depends_on` slug is `done`).
3. **Writes `_registry.md`** — the all-items table, per-epic rollup, per-theme rollup, totals.

```sh
python3 scripts/regen-registry.py <path-to-tracks-repo>
# e.g.
python3 scripts/regen-registry.py ../ravn-tracks
```

Run it after **any** frontmatter change. Exit `0` = data is schema-valid and the registry is
fresh. Idempotent — safe to run any number of times.

---

## `new-tracks.py` — scaffold a new context repo

One-shot generator for a new `*-tracks` data repo (see `docs/runbooks/new-context.md` for the
full add-a-context procedure around it). Creates the entire `system/SCHEMA.md` layout: `epics/`,
`stories/`, `themes.md` stub, `worklog.md`, `.gitignore`, README, and `.schema-version` pinned
from the live version line in `system/SCHEMA.md` — then runs `regen-registry.py` to produce an
empty `_registry.md`. Tracker config is not scaffolded: copy the canonical
`bq-llm-stack/.tracker.env.example` into the new repo as `.tracker.env` and fill it in.

```sh
python3 scripts/new-tracks.py <path-to-new-repo> [--label <word>] [--tracker github]
# work-style context (epics called "epics"):
python3 scripts/new-tracks.py ../foo-tracks
# personal-style context (epics presented as "projects"):
python3 scripts/new-tracks.py ../foo-tracks --label project
```

- `--label` changes only what humans/skills call an epic in this context (baked into the
  generated README). Directory names, frontmatter, and sync mechanics are identical everywhere.
- **Refuses to overwrite**: if the target directory already contains any file it would write,
  it exits `1` listing the clashes and touches nothing.
- Prints the follow-up checklist (define themes, register the context in `~/.claude/CLAUDE.md`,
  configure `.tracker.env`, create the private remote).

---

## `sync-github.py` — sync a context to its GitHub Project

Implements `system/provider-contract.md` (the authoritative spec) for `TRACKER=github`. All
GitHub access goes through the `gh` CLI (your local auth, or `GH_TOKEN` from `.tracker.env` if
set). Validates the repo first (same checks as `regen-registry.py`) and refuses to sync bad
data.

```sh
python3 scripts/sync-github.py <tracks-repo> [--retro] [--dry-run] [--only SLUG ...]
```

- **Epics** → tracking issues titled `[Epic] <title>`, labeled `epic:<slug>`, body = the epic
  doc + a generated "Tracked stories" checklist.
- **Stories** → one issue each; body = the story file (Acceptance/Tasks checklists render
  natively) headed by epic + `Depends on: #N` references; labels `epic:`/`category:`/`theme:`
  (+ `blocked`).
- **Board:** every item lands on the context's Project with Status (idea/spec→Todo,
  building→In Progress, done→Done), Priority, Category, Theme, Epic (slug text), Kind.
- **Idempotent:** matches frontmatter `gh_issue` first, then the `<!-- bq-slug: … -->` body
  marker, then creates. Write-back of the issue number is the last step per item.
- `--retro` also creates `done` items (as closed issues); without it they're only updated if
  already synced. `--dry-run` is read-only. `--only` scopes to given slugs (an epic slug pulls
  in its members). Ends by regenerating `_registry.md`.

Operational detail: `docs/runbooks/sync.md`.

## `sync-jira.py` — Jira provider *(later)*

Same contract, Jira-native mapping (epic → Jira Epic, story → Story, `depends_on` → issue
links). Not scheduled yet; the contract exists so it drops in without touching skills or data.
