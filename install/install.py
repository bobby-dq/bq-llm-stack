#!/usr/bin/env python3
"""Install (or upgrade) the bq-llm-stack skills into ~/.claude via symlinks.

Usage: install.py [--claude-dir ~/.claude] [--dry-run]

Symlinks every versioned skill from this repo into the live Claude config:

  skills/commands/<name>.md   -> ~/.claude/commands/<name>.md
  skills/skills/<name>/       -> ~/.claude/skills/<name>

Because they are symlinks, editing the repo (or pulling it) IS the upgrade —
re-running this script is only needed when files are added, removed, or
renamed. Idempotent: correct links are left alone.

Pre-existing REAL files at a target path (the pre-overhaul hand-managed
copies) are moved to ~/.claude/_bq-llm-stack-backup/ before linking — never
deleted. Retired tools (bq-kanban, bq-walkthrough — replaced by bq-sync and
bq-teach --deep) are backed up and removed the same way.

This script does NOT touch ~/.claude/CLAUDE.md — context-table changes are
reviewed edits, not script output. stdlib only.
"""

import argparse
import shutil
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RETIRED_COMMANDS = ["bq-kanban.md", "bq-walkthrough.md"]


def plan_actions(claude: Path):
    """Yield (action, target, source) tuples. action: link|relink|backup+link|retire|ok"""
    actions = []

    def want(target: Path, source: Path):
        if target.is_symlink():
            if target.resolve() == source.resolve():
                actions.append(("ok", target, source))
            else:
                actions.append(("relink", target, source))
        elif target.exists():
            actions.append(("backup+link", target, source))
        else:
            actions.append(("link", target, source))

    for src in sorted((REPO / "skills" / "commands").glob("*.md")):
        want(claude / "commands" / src.name, src)
    skills_dir = REPO / "skills" / "skills"
    if skills_dir.is_dir():
        for src in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
            want(claude / "skills" / src.name, src)

    for name in RETIRED_COMMANDS:
        target = claude / "commands" / name
        if target.exists() or target.is_symlink():
            actions.append(("retire", target, None))
    return actions


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--claude-dir", default=str(Path.home() / ".claude"))
    ap.add_argument("--dry-run", action="store_true", help="print actions, change nothing")
    args = ap.parse_args()

    claude = Path(args.claude_dir).expanduser()
    if not claude.is_dir():
        sys.exit(f"{claude}: not found")
    if not (REPO / "skills" / "commands").is_dir():
        sys.exit(f"{REPO}/skills/commands missing — run from a full checkout")

    backup = claude / "_bq-llm-stack-backup" / date.today().isoformat()
    actions = plan_actions(claude)

    changed = 0
    for action, target, source in actions:
        if action == "ok":
            continue
        desc = {"link": f"link    {target} -> {source}",
                "relink": f"relink  {target} -> {source}",
                "backup+link": f"backup  {target} -> {backup / target.name}, then link -> {source}",
                "retire": f"retire  {target} (backup to {backup / target.name})"}[action]
        print(("[dry-run] " if args.dry_run else "") + desc)
        changed += 1
        if args.dry_run:
            continue
        if action in ("backup+link", "retire"):
            backup.mkdir(parents=True, exist_ok=True)
            shutil.move(str(target), str(backup / target.name))
        elif action == "relink":
            target.unlink()
        if action != "retire":
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(source)

    ok = sum(1 for a in actions if a[0] == "ok")
    print(f"{'planned' if args.dry_run else 'done'}: {changed} changes, {ok} already current")
    if changed and not args.dry_run:
        print("restart Claude Code sessions to pick up the new roster")


if __name__ == "__main__":
    main()
