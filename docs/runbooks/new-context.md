# Runbook — add a new context

A context = one `*-tracks` data repo + one row in `~/.claude/CLAUDE.md` "Known Contexts" + its
own tracker board.

## Steps

1. **Scaffold the repo:**

   ```sh
   python3 bq-llm-stack/scripts/new-tracks.py ../<name>-tracks
   # personal-style context where epics read as "projects":
   python3 bq-llm-stack/scripts/new-tracks.py ../<name>-tracks --label project
   ```

   This creates the full `system/SCHEMA.md` layout, pins the current schema version in
   `.schema-version`, and generates an empty `_registry.md`. It refuses to touch a directory
   that already has any of those files.

2. **Design the theme taxonomy** in `themes.md` — 3–6 themes, each `- <slug> — <one-liner>`.
   Do this deliberately up front; every `theme:` value in the repo must appear there.

3. **Register the context** in `~/.claude/CLAUDE.md` "Known Contexts": add a row with the repo
   root, plans dir, conventions docs, and default verify command.

4. **Create the remote and push** (private): `git init`, commit, `gh repo create <owner>/<name>-tracks --private --source . --push`.

5. **Configure the tracker:** create the context's board (GitHub Project), then
   `cp bq-llm-stack/.tracker.env.example <name>-tracks/.tracker.env` and fill in `GH_REPO`,
   `GH_PROJECT_ID`, etc. (the canonical example lives only in `bq-llm-stack`).

6. **Verify:** `python3 bq-llm-stack/scripts/regen-registry.py ../<name>-tracks` exits 0.

## Unit label

`--label <word>` only changes what humans (and skills) call an epic in this context — directory
names, frontmatter fields (`epic:`), and sync mechanics are identical everywhere. The label is
declared in the generated README.
