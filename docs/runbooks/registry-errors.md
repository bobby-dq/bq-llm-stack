# Runbook — fixing registry validation errors

`scripts/regen-registry.py <tracks-repo>` exits non-zero and prints
`SCHEMA ERRORS in <repo> (<n>):` when the data violates `system/SCHEMA.md`. It refuses to write
`_registry.md` until all errors are fixed. Each error names the offending file or slug.

| Error | Cause | Fix |
|---|---|---|
| `<path>: no frontmatter block` | File doesn't start with a `---` … `---` block | Add frontmatter per `system/templates/` |
| `<path>: malformed frontmatter line: …` | A line inside the block has no `key: value` shape | Fix the line; quote values containing `:` (e.g. `title: 'Foo: bar'`) |
| `<path>: nested frontmatter not allowed by schema: …` | Indented/multi-line YAML | Flatten — the schema allows only scalars and `[a, b]` flow lists |
| `epic slug invalid` / `story slug invalid` | Slug fails `^[a-z0-9]+(-[a-z0-9]+)*$` | Rename to kebab-case (see rename caveat in story-lifecycle.md) |
| `epic dir/slug mismatch: <dir>/ vs slug <slug>` | Folder name ≠ `slug:` in `_epic.md` | Rename the folder or fix the slug — they must match |
| `duplicate story slug: <slug>` | Two story files share a slug | Slugs are unique per context — rename one |
| `<slug>: bad status/priority/category` | Value outside the enum | `status`: idea\|spec\|building\|done · `priority`: now\|next\|later · `category`: feature\|refactor\|infra\|maintenance |
| `<slug>: blocked without blocked_reason` | `blocked: true` but no reason | Add `blocked_reason: <short string>` (or unset blocked) |
| `<slug>: epic '<x>' does not exist` | `epic:` points at a slug with no `epics/<x>/_epic.md` | Create the epic doc, fix the reference, or set `epic: null` |
| `<slug>: lives in epics/<dir>/ but epic: <x>` | File placement ≠ membership | Move the file into its epic's folder (or `stories/` if standalone) |
| `<slug>: depends_on '<x>' does not resolve` | Dependency slug has no story file | Fix the slug or write the missing story first |

## Notes

- Errors are reported in bulk — fix them all, then re-run once.
- Theme values are **not** validated by the script today (SCHEMA.md requires them to exist in
  `themes.md`; enforcement is a candidate improvement). Keep `themes.md` honest by hand.
- CI / skills (`bq-sync`, `bq-next`) treat a non-zero exit as a hard stop by design — don't
  work around it.
