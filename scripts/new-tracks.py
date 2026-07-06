#!/usr/bin/env python3
"""Scaffold a new *-tracks context repo.

Usage: new-tracks.py <path-to-new-repo> [--label <word>] [--tracker github]

Creates the full skeleton defined in system/SCHEMA.md ("Context repo layout"):
epics/, stories/, themes.md, worklog.md, .tracker.env.example, .gitignore,
.schema-version (pinned from system/SCHEMA.md), README.md — then generates an
empty _registry.md via regen-registry.py. Refuses to touch a directory that
already contains any of those files. stdlib only.

--label relabels the epic unit for humans in this context (e.g. --label project
for personal contexts). Presentation only — mechanics are identical everywhere.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SCHEMA_MD = SCRIPT_DIR.parent / "system" / "SCHEMA.md"

GITIGNORE = """\
# tracker secrets stay local
.tracker.env
*.env
!*.env.example

# os / editor cruft
.DS_Store
*.swp
"""

TRACKER_ENV_EXAMPLE = """\
# Copy to .tracker.env (gitignored) and fill in. See bq-llm-stack/system/provider-contract.md
TRACKER={tracker}
GH_TOKEN=
GH_REPO=owner/repo               # where issues are created for the {context} context
GH_PROJECT_ID=                   # this context's GitHub Project (Projects v2 id)
LABEL_PREFIX_EPIC=epic:
LABEL_PREFIX_THEME=theme:
LABEL_PREFIX_CATEGORY=category:
"""

THEMES_STUB = """\
# Themes — {context} context

Coarse grouping tags for {label}s/standalone stories. A `theme:` value in any file MUST appear
here. Keep it small (3–6 themes); redesign deliberately, not ad hoc.

- <theme-slug> — <one-line description>
"""

WORKLOG_STUB = """\
# Worklog — {context} context

Human-effort log. One dated bullet per session of ≥1h.
"""

README_TMPL = """\
# {name}

{Context} plan **data** — {label}s and stories — for the
[bq-llm-stack](https://github.com/bobby-dq/bq-llm-stack) workflow. Private.
{label_note}
- Model + schema: see `bq-llm-stack/system/SCHEMA.md` (version pinned in `.schema-version`).
- Tracker: configure `.tracker.env` (copy from `.tracker.env.example`).
- `_registry.md` is auto-generated — don't hand-edit.

## Layout

```
epics/<slug>/_epic.md + <story>.md    stories/<slug>.md    themes.md    worklog.md    _registry.md
```
"""

LABEL_NOTE_TMPL = """
**Unit label: in this context an "epic" is called a *{label}*.** Each {label} is one folder
under `epics/` (its `_epic.md` is the {label} doc, its story files are the {label}'s work).
Mechanics are identical to every other context; only the word changes. Skills use "{label}"
when talking about this context.
"""


def schema_version() -> str:
    m = re.search(r"\*\*Schema version:\*\*\s*(\S+)", SCHEMA_MD.read_text(encoding="utf-8"))
    if not m:
        sys.exit(f"could not find '**Schema version:**' in {SCHEMA_MD}")
    return m.group(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path", help="directory for the new tracks repo (e.g. ../foo-tracks)")
    ap.add_argument("--label", default="epic", help="human label for the epic unit (default: epic)")
    ap.add_argument("--tracker", default="github", help="tracker provider (default: github)")
    args = ap.parse_args()

    repo = Path(args.path).resolve()
    name = repo.name
    context = name[: -len("-tracks")] if name.endswith("-tracks") else name

    files = {
        ".gitignore": GITIGNORE,
        ".schema-version": schema_version() + "\n",
        ".tracker.env.example": TRACKER_ENV_EXAMPLE.format(tracker=args.tracker, context=context),
        "themes.md": THEMES_STUB.format(context=context, label=args.label),
        "worklog.md": WORKLOG_STUB.format(context=context),
        "README.md": README_TMPL.format(
            name=name,
            Context=context.capitalize(),
            label=args.label,
            label_note=LABEL_NOTE_TMPL.format(label=args.label) if args.label != "epic" else "",
        ),
        "epics/.gitkeep": "",
        "stories/.gitkeep": "",
    }

    clashes = [rel for rel in files if (repo / rel).exists()]
    if clashes:
        sys.exit(f"{repo}: refusing to overwrite existing files: {', '.join(clashes)}")

    for rel, content in files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "regen-registry.py"), str(repo)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        sys.exit(f"registry generation failed:\n{result.stderr}")

    print(f"{name}: scaffolded at {repo} (schema {schema_version()}, unit label: {args.label})")
    print("next steps:")
    print(f"  1. define the theme taxonomy in {name}/themes.md")
    print(f"  2. add a '{context}' row to ~/.claude/CLAUDE.md Known Contexts")
    print(f"  3. cp .tracker.env.example .tracker.env and fill in tracker config")
    print(f"  4. git init + create a private remote, then commit and push")


if __name__ == "__main__":
    main()
