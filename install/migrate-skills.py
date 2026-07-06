#!/usr/bin/env python3
"""One-time import of the legacy ~/.claude bq-* tooling into this repo.

Usage: migrate-skills.py [--claude-dir ~/.claude] [--force]

Copies the legacy slash commands (~/.claude/commands/*.md) and skills
(~/.claude/skills/<name>/) byte-identically into skills/_legacy/ and writes a
provenance manifest. It does NOT rewrite anything — the rewritten versions are
authored separately under skills/commands/ and skills/skills/, and _legacy/ is
the diff baseline showing where each rewrite came from. stdlib only.

Refuses to overwrite an existing _legacy/ import unless --force is given.
"""

import argparse
import hashlib
import shutil
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LEGACY = REPO / "skills" / "_legacy"

# the tools this migration covers (plan: "~14 bq-* tools + help-me + bq-day-plan")
COMMAND_GLOBS = ["bq-*.md", "help-me.md"]
SKILL_NAMES = ["bq-day-plan"]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--claude-dir", default=str(Path.home() / ".claude"))
    ap.add_argument("--force", action="store_true", help="re-import over an existing _legacy/")
    args = ap.parse_args()

    claude = Path(args.claude_dir).expanduser()
    if not (claude / "commands").is_dir():
        sys.exit(f"{claude}/commands not found — is --claude-dir right?")
    if LEGACY.exists() and not args.force:
        sys.exit(f"{LEGACY} already exists — this is a one-time import (--force to redo)")
    if LEGACY.exists():
        shutil.rmtree(LEGACY)

    rows = []

    cmd_dst = LEGACY / "commands"
    cmd_dst.mkdir(parents=True)
    sources = sorted({p for g in COMMAND_GLOBS for p in (claude / "commands").glob(g)})
    for src in sources:
        shutil.copy2(src, cmd_dst / src.name)
        rows.append((f"commands/{src.name}", str(src), sha(src)))

    for name in SKILL_NAMES:
        src_dir = claude / "skills" / name
        if not src_dir.is_dir():
            print(f"  warning: skill {name} not found at {src_dir} — skipped", file=sys.stderr)
            continue
        dst_dir = LEGACY / "skills" / name
        shutil.copytree(src_dir, dst_dir)
        for f in sorted(dst_dir.rglob("*")):
            if f.is_file():
                rel = f.relative_to(LEGACY)
                rows.append((str(rel), str(src_dir / f.relative_to(dst_dir)), sha(f)))

    manifest = [
        "# Legacy import manifest",
        "",
        f"Imported {date.today().isoformat()} by install/migrate-skills.py — byte-identical",
        "copies of the pre-overhaul ~/.claude tooling. Diff baseline for the rewrites in",
        "`skills/commands/` and `skills/skills/`. Do not edit.",
        "",
        "| file | source | sha256/12 |",
        "|---|---|---|",
    ] + [f"| {r} | {s} | `{h}` |" for r, s, h in rows] + [""]
    (LEGACY / "MANIFEST.md").write_text("\n".join(manifest), encoding="utf-8")

    print(f"imported {len(rows)} files into {LEGACY}")
    print("manifest: skills/_legacy/MANIFEST.md")


if __name__ == "__main__":
    main()
