#!/usr/bin/env python3
"""Regenerate _registry.md for a *-tracks repo.

Usage: regen-registry.py <path-to-tracks-repo>

Walks epics/<slug>/{_epic.md,<story>.md} and stories/<story>.md, parses the flat
YAML frontmatter defined in bq-llm-stack/system/SCHEMA.md (stdlib only — no pyyaml),
derives epic status from member stories, computes deps-ready?, and writes _registry.md.
Exits non-zero on schema violations so callers (bq-sync / bq-next / CI) fail loudly.
"""

import re
import sys
from datetime import date
from pathlib import Path

STATUSES = ["idea", "spec", "building", "done"]
PRIORITIES = ["now", "next", "later"]
CATEGORIES = ["feature", "refactor", "infra", "maintenance"]
SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def parse_frontmatter(path: Path) -> dict:
    """Parse the flat key: value frontmatter block. Supports scalars and [a, b] flow lists."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not m:
        raise ValueError(f"{path}: no frontmatter block")
    fields: dict = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")):
            raise ValueError(f"{path}: nested frontmatter not allowed by schema: {line!r}")
        key, _, raw = line.partition(":")
        if not _:
            raise ValueError(f"{path}: malformed frontmatter line: {line!r}")
        raw = raw.split(" #", 1)[0].strip()  # strip inline comments
        if raw.startswith("[") and raw.endswith("]"):
            inner = raw[1:-1].strip()
            fields[key.strip()] = (
                [v.strip().strip("'\"") for v in inner.split(",") if v.strip()] if inner else []
            )
        elif raw in ("null", "~", ""):
            fields[key.strip()] = None
        elif raw in ("true", "false"):
            fields[key.strip()] = raw == "true"
        else:
            fields[key.strip()] = raw.strip("'\"")
    return fields


def collect(repo: Path):
    epics, stories, errors = {}, {}, []

    for epic_file in sorted(repo.glob("epics/*/_epic.md")):
        try:
            fm = parse_frontmatter(epic_file)
            fm["_path"] = epic_file
            fm["_dir"] = epic_file.parent.name
            epics[fm["slug"]] = fm
        except (ValueError, KeyError) as e:
            errors.append(str(e))

    story_files = [p for p in sorted(repo.glob("epics/*/*.md")) if p.name != "_epic.md"]
    story_files += sorted(repo.glob("stories/*.md"))
    for sf in story_files:
        try:
            fm = parse_frontmatter(sf)
            fm["_path"] = sf
            if fm["slug"] in stories:
                errors.append(f"duplicate story slug: {fm['slug']} ({sf})")
            stories[fm["slug"]] = fm
        except (ValueError, KeyError) as e:
            errors.append(str(e))

    return epics, stories, errors


def validate(epics, stories, errors):
    for slug, e in epics.items():
        if not SLUG_RE.match(slug or ""):
            errors.append(f"epic slug invalid: {slug!r}")
        if slug != e["_dir"]:
            errors.append(f"epic dir/slug mismatch: {e['_dir']}/ vs slug {slug}")
    for slug, s in stories.items():
        if not SLUG_RE.match(slug or ""):
            errors.append(f"story slug invalid: {slug!r} ({s['_path']})")
        if s.get("status") not in STATUSES:
            errors.append(f"{slug}: bad status {s.get('status')!r}")
        if s.get("priority") not in PRIORITIES:
            errors.append(f"{slug}: bad priority {s.get('priority')!r}")
        if s.get("category") not in CATEGORIES:
            errors.append(f"{slug}: bad category {s.get('category')!r}")
        if s.get("blocked") and not s.get("blocked_reason"):
            errors.append(f"{slug}: blocked without blocked_reason")
        epic = s.get("epic")
        if epic is not None and epic not in epics:
            errors.append(f"{slug}: epic {epic!r} does not exist")
        # story file placement must match membership
        in_epic_dir = s["_path"].parent.name != "stories"
        if in_epic_dir and s["_path"].parent.name != epic:
            errors.append(f"{slug}: lives in epics/{s['_path'].parent.name}/ but epic: {epic!r}")
        for dep in s.get("depends_on") or []:
            if dep not in stories:
                errors.append(f"{slug}: depends_on {dep!r} does not resolve")
        if dict.__contains__(s, "slug") and stories[slug] is not s:
            pass  # duplicate already recorded in collect()
    return errors


def derive_epic_status(epic_slug, stories):
    members = [s for s in stories.values() if s.get("epic") == epic_slug]
    if not members:
        return "idea"
    statuses = {s["status"] for s in members}
    if statuses == {"done"}:
        return "done"
    # least-advanced non-done state among members
    for st in STATUSES:  # idea < spec < building
        if st in statuses and st != "done":
            return st
    return "done"


def deps_ready(story, stories):
    return all(stories[d]["status"] == "done" for d in (story.get("depends_on") or []))


def story_theme(story, epics):
    if story.get("epic"):
        return (epics.get(story["epic"]) or {}).get("theme")
    return story.get("theme")


def render(repo, epics, stories):
    prio_rank = {p: i for i, p in enumerate(PRIORITIES)}
    stat_rank = {s: i for i, s in enumerate(STATUSES)}

    lines = [
        "# Registry",
        "",
        f"<!-- AUTO-GENERATED by bq-llm-stack/scripts/regen-registry.py on {date.today().isoformat()} — do not hand-edit -->",
        "",
        "## All items",
        "",
        "| slug | kind | status | priority | epic | theme | category | blocked | deps-ready? | tracker-id |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]

    def epic_row(e):
        slug = e["slug"]
        status = derive_epic_status(slug, stories)
        tid = e.get("gh_issue") or e.get("jira_key") or "—"
        return (
            f"| {slug} | epic | {status} | {e.get('priority') or 'next'} | — | "
            f"{e.get('theme') or '—'} | — | — | — | {tid} |"
        )

    def story_row(s):
        tid = s.get("gh_issue") or s.get("jira_key") or "—"
        ready = "✅" if deps_ready(s, stories) else "⏳"
        blocked = "🚫" if s.get("blocked") else "—"
        return (
            f"| {s['slug']} | story | {s['status']} | {s.get('priority') or 'next'} | "
            f"{s.get('epic') or '—'} | {story_theme(s, epics) or '—'} | {s.get('category')} | "
            f"{blocked} | {ready} | {tid} |"
        )

    def sort_key(item, status):
        return (stat_rank[status], prio_rank.get(item.get("priority") or "next", 1), item["slug"])

    for e in sorted(epics.values(), key=lambda e: sort_key(e, derive_epic_status(e["slug"], stories))):
        lines.append(epic_row(e))
    for s in sorted(stories.values(), key=lambda s: sort_key(s, s["status"])):
        lines.append(story_row(s))

    lines += ["", "## Epic rollup", "", "| epic | theme | status | idea | spec | building | done | total |", "|---|---|---|---|---|---|---|---|"]
    for slug in sorted(epics):
        members = [s for s in stories.values() if s.get("epic") == slug]
        counts = {st: sum(1 for s in members if s["status"] == st) for st in STATUSES}
        lines.append(
            f"| {slug} | {epics[slug].get('theme') or '—'} | {derive_epic_status(slug, stories)} | "
            f"{counts['idea']} | {counts['spec']} | {counts['building']} | {counts['done']} | {len(members)} |"
        )

    lines += ["", "## Theme rollup", "", "| theme | epics | stories | done stories |", "|---|---|---|---|"]
    themes = sorted({e.get("theme") for e in epics.values() if e.get("theme")} |
                    {s.get("theme") for s in stories.values() if not s.get("epic") and s.get("theme")})
    for t in themes:
        t_epics = [e for e in epics.values() if e.get("theme") == t]
        t_stories = [s for s in stories.values() if story_theme(s, epics) == t]
        done = sum(1 for s in t_stories if s["status"] == "done")
        lines.append(f"| {t} | {len(t_epics)} | {len(t_stories)} | {done} |")

    lines += [
        "",
        f"Totals: **{len(epics)} epics**, **{len(stories)} stories** "
        f"({sum(1 for s in stories.values() if s['status'] == 'done')} done, "
        f"{sum(1 for s in stories.values() if s.get('blocked'))} blocked).",
        "",
    ]
    (repo / "_registry.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: regen-registry.py <path-to-tracks-repo>")
    repo = Path(sys.argv[1]).resolve()
    if not (repo / "epics").is_dir():
        sys.exit(f"{repo}: not a tracks repo (no epics/ dir)")
    epics, stories, errors = collect(repo)
    errors = validate(epics, stories, errors)
    if errors:
        print(f"SCHEMA ERRORS in {repo.name} ({len(errors)}):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)
    render(repo, epics, stories)
    print(f"{repo.name}: _registry.md written — {len(epics)} epics, {len(stories)} stories")


if __name__ == "__main__":
    main()
