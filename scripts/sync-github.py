#!/usr/bin/env python3
"""Sync a *-tracks context repo to GitHub (issues + Projects v2 board).

Implements system/provider-contract.md for TRACKER=github. stdlib only; all
GitHub access goes through the `gh` CLI (local auth, or GH_TOKEN from
.tracker.env if set).

Usage: sync-github.py <tracks-repo> [--retro] [--dry-run] [--only SLUG ...]

  --retro    also CREATE issues for done items (as closed issues) — backfill.
             Without it, done items are only updated if they already have an id.
  --dry-run  read-only: print every intended operation, mutate nothing
             (no issues, no labels, no board changes, no write-backs).
  --only     limit to the given epic/story slugs (an epic slug pulls in its
             member stories) — used for smoke tests.

Behavior (see the contract for the full spec):
  - Idempotent. Match order: `gh_issue` frontmatter id -> `<!-- bq-slug: ... -->`
    body marker -> create new. Re-runs update, never duplicate.
  - Epics become tracking issues titled "[Epic] <title>" labeled epic:<slug>;
    stories carry their epic's label, category:/theme: labels, and a
    "Depends on #N" reference per depends_on entry.
  - Both land on the context's Project with fields: Status (idea/spec->Todo,
    building->In Progress, done->Done), Priority, Category, Theme, Epic (slug
    text), Kind (epic|story).
  - done items are closed (reason: completed); non-done items are (re)opened.
  - Write-back of the issue number into frontmatter is the last step per item,
    so an interrupted run is safe to re-run.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent

# reuse the canonical frontmatter parser + validators from regen-registry.py
_spec = importlib.util.spec_from_file_location("regen_registry", SCRIPT_DIR / "regen-registry.py")
rr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rr)

MARKER_TMPL = "<!-- bq-slug: {slug} -->"
MARKER_RE = re.compile(r"<!-- bq-slug: ([a-z0-9-]+) -->")
STATUS_TO_BOARD = {"idea": "Todo", "spec": "Todo", "building": "In Progress", "done": "Done"}


# ---------------------------------------------------------------- gh plumbing

class Gh:
    """Thin wrapper over the gh CLI with retry on secondary rate limits."""

    def __init__(self, token: str | None):
        self.env = None
        if token:
            import os
            self.env = {**os.environ, "GH_TOKEN": token}

    def run(self, *args: str, input: str | None = None) -> str:
        for attempt in (1, 2, 3):
            p = subprocess.run(["gh", *args], capture_output=True, text=True,
                               input=input, env=self.env)
            if p.returncode == 0:
                return p.stdout
            if "rate limit" in p.stderr.lower() and attempt < 3:
                wait = 30 * attempt
                print(f"    rate-limited, retrying in {wait}s…", file=sys.stderr)
                time.sleep(wait)
                continue
            raise RuntimeError(f"gh {' '.join(args[:3])}… failed:\n{p.stderr.strip()}")
        raise AssertionError("unreachable")

    def api(self, path: str, method: str = "GET", body: dict | None = None):
        args = ["api", path, "-X", method] if method != "GET" else ["api", path]
        stdin = None
        if body is not None:
            args += ["--input", "-"]
            stdin = json.dumps(body)
        out = self.run(*args, input=stdin)
        return json.loads(out) if out.strip() else {}

    def graphql(self, query: str) -> dict:
        out = self.run("api", "graphql", "-f", f"query={query}")
        data = json.loads(out)
        if data.get("errors"):
            raise RuntimeError(f"graphql errors: {data['errors']}")
        return data["data"]


def load_env(repo: Path) -> dict:
    env_file = repo / ".tracker.env"
    if not env_file.exists():
        sys.exit(f"{env_file} not found — cp bq-llm-stack/.tracker.env.example there and fill in")
    cfg = {}
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, raw = line.partition("=")
        cfg[key.strip()] = raw.split(" #", 1)[0].strip()
    for req in ("GH_REPO", "GH_PROJECT_ID", "GH_PROJECT_OWNER"):
        if not cfg.get(req):
            sys.exit(f".tracker.env: {req} is required")
    if cfg.get("TRACKER", "github") != "github":
        sys.exit(f".tracker.env: TRACKER={cfg.get('TRACKER')} — this script only handles github")
    return cfg


# ------------------------------------------------------------------ rendering

def file_body(path: Path) -> str:
    """Markdown after the frontmatter block."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n.*?\n---\n", text, re.DOTALL)
    return text[m.end():].strip() if m else text.strip()


def story_issue(story, epics, issue_no_by_slug) -> tuple[str, str, list[str]]:
    """Returns (title, body, labels) for a story issue."""
    slug, cfg_labels = story["slug"], []
    head = [MARKER_TMPL.format(slug=slug)]
    if story.get("epic"):
        epic_no = issue_no_by_slug.get(story["epic"])
        head.append(f"**Epic:** {f'#{epic_no}' if epic_no else story['epic']} (`{story['epic']}`)")
    deps = story.get("depends_on") or []
    if deps:
        refs = ", ".join(f"#{issue_no_by_slug[d]}" if issue_no_by_slug.get(d) else f"`{d}`"
                         for d in deps)
        head.append(f"**Depends on:** {refs}")
    if story.get("blocked"):
        head.append(f"**BLOCKED:** {story.get('blocked_reason')}")
    body = "\n".join(head) + "\n\n" + file_body(story["_path"])
    return story["title"], body, cfg_labels


def epic_issue(epic, member_stories, issue_no_by_slug) -> tuple[str, str]:
    """Returns (title, body) for an epic tracking issue."""
    head = [MARKER_TMPL.format(slug=epic["slug"])]
    body = "\n".join(head) + "\n\n" + file_body(epic["_path"])
    if member_stories:
        lines = ["", "## Tracked stories", ""]
        for s in sorted(member_stories, key=lambda s: s["slug"]):
            no = issue_no_by_slug.get(s["slug"])
            box = "x" if s["status"] == "done" else " "
            ref = f"#{no}" if no else f"`{s['slug']}`"
            lines.append(f"- [{box}] {s['title']} ({ref})")
        body += "\n".join(lines)
    return f"[Epic] {epic['title']}", body


def item_labels(item, kind: str, epics, cfg) -> list[str]:
    labels = []
    if kind == "epic":
        labels.append(cfg["LABEL_PREFIX_EPIC"] + item["slug"])
        theme = item.get("theme")
    else:
        if item.get("epic"):
            labels.append(cfg["LABEL_PREFIX_EPIC"] + item["epic"])
        labels.append(cfg["LABEL_PREFIX_CATEGORY"] + item["category"])
        theme = rr.story_theme(item, epics)
        if item.get("blocked"):
            labels.append("blocked")
    if theme:
        labels.append(cfg["LABEL_PREFIX_THEME"] + theme)
    return labels


# ----------------------------------------------------------------- write-back

def write_back(path: Path, issue_no: int, dry: bool):
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(r"^gh_issue:.*$", f"gh_issue: {issue_no}", text, count=1, flags=re.MULTILINE)
    if n == 0:
        sys.exit(f"{path}: no gh_issue: line to write back into")
    if not dry:
        path.write_text(new, encoding="utf-8")


# -------------------------------------------------------------------- project

def fetch_project_fields(gh: Gh, project_id: str) -> dict:
    """name -> {id, dataType, options: {name: option_id}}"""
    q = """query { node(id: %s) { ... on ProjectV2 { fields(first: 30) { nodes {
             ... on ProjectV2FieldCommon { id name dataType }
             ... on ProjectV2SingleSelectField { id name dataType options { id name } }
           } } } } }""" % json.dumps(project_id)
    nodes = gh.graphql(q)["node"]["fields"]["nodes"]
    return {f["name"]: {"id": f["id"], "dataType": f["dataType"],
                        "options": {o["name"]: o["id"] for o in f.get("options", [])}}
            for f in nodes if f}


def board_upsert(gh: Gh, cfg, fields, issue_node_id: str, values: dict, dry: bool):
    """Add the issue to the project (idempotent) and set its fields in one mutation."""
    if dry:
        return
    add = gh.graphql(
        "mutation { addProjectV2ItemById(input: {projectId: %s, contentId: %s}) { item { id } } }"
        % (json.dumps(cfg["GH_PROJECT_ID"]), json.dumps(issue_node_id)))
    item_id = add["addProjectV2ItemById"]["item"]["id"]

    parts = []
    for i, (fname, val) in enumerate(values.items()):
        f = fields.get(fname)
        if not f or val is None:
            continue
        if f["dataType"] == "SINGLE_SELECT":
            opt = f["options"].get(val)
            if not opt:
                continue  # option missing on board — skip rather than fail the run
            value = "{singleSelectOptionId: %s}" % json.dumps(opt)
        else:
            value = "{text: %s}" % json.dumps(val)
        parts.append(
            "f%d: updateProjectV2ItemFieldValue(input: {projectId: %s, itemId: %s, "
            "fieldId: %s, value: %s}) { clientMutationId }"
            % (i, json.dumps(cfg["GH_PROJECT_ID"]), json.dumps(item_id),
               json.dumps(f["id"]), value))
    if parts:
        gh.graphql("mutation { %s }" % " ".join(parts))


# ------------------------------------------------------------------ discovery

def fetch_existing_issues(gh: Gh, repo_slug: str) -> dict:
    """slug -> issue dict (number, node_id, state, labels), via the body marker."""
    by_slug, page = {}, 1
    while True:
        batch = gh.api(f"repos/{repo_slug}/issues?state=all&per_page=100&page={page}")
        if not batch:
            break
        for issue in batch:
            if "pull_request" in issue:
                continue
            m = MARKER_RE.search(issue.get("body") or "")
            if m:
                by_slug[m.group(1)] = issue
        page += 1
    return by_slug


def ensure_labels(gh: Gh, repo_slug: str, names: set, dry: bool):
    existing = set()
    page = 1
    while True:
        batch = gh.api(f"repos/{repo_slug}/labels?per_page=100&page={page}")
        if not batch:
            break
        existing |= {l["name"] for l in batch}
        page += 1
    missing = sorted(names - existing)
    for name in missing:
        print(f"  label: {name}" + (" (dry-run)" if dry else ""))
        if not dry:
            gh.api(f"repos/{repo_slug}/labels", "POST", {"name": name})
    return missing


# ----------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo", help="path to the tracks repo")
    ap.add_argument("--retro", action="store_true", help="create done items too (as closed issues)")
    ap.add_argument("--dry-run", action="store_true", help="print operations, mutate nothing")
    ap.add_argument("--only", nargs="*", default=None, help="limit to these epic/story slugs")
    args = ap.parse_args()
    dry = args.dry_run

    repo = Path(args.repo).resolve()
    epics, stories, errors = rr.collect(repo)
    errors = rr.validate(epics, stories, errors)
    if errors:
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(f"{repo.name}: schema errors — fix and re-run (see regen-registry.py)")

    cfg = load_env(repo)
    gh = Gh(cfg.get("GH_TOKEN") or None)
    repo_slug = cfg["GH_REPO"]

    # -- select targets
    sel_epics, sel_stories = dict(epics), dict(stories)
    if args.only:
        only = set(args.only)
        sel_epics = {k: v for k, v in epics.items() if k in only}
        sel_stories = {k: v for k, v in stories.items()
                       if k in only or v.get("epic") in only}
        unknown = only - set(sel_epics) - set(sel_stories)
        if unknown:
            sys.exit(f"--only: unknown slugs: {', '.join(sorted(unknown))}")

    print(f"{repo.name} -> {repo_slug} (board {cfg['GH_PROJECT_OWNER']}"
          f"#{cfg.get('GH_PROJECT_NUMBER', '?')}){' [DRY-RUN]' if dry else ''}"
          f"{' [RETRO]' if args.retro else ''}")

    existing = fetch_existing_issues(gh, repo_slug)
    fields = fetch_project_fields(gh, cfg["GH_PROJECT_ID"])
    issue_no_by_slug = {s: i["number"] for s, i in existing.items()}
    for coll in (epics, stories):  # frontmatter ids count as known too
        for slug, item in coll.items():
            if item.get("gh_issue"):
                issue_no_by_slug.setdefault(slug, int(item["gh_issue"]))

    # -- labels
    needed = set()
    for e in sel_epics.values():
        needed |= set(item_labels(e, "epic", epics, cfg))
    for s in sel_stories.values():
        needed |= set(item_labels(s, "story", epics, cfg))
    ensure_labels(gh, repo_slug, needed, dry)

    def unit_status(item, kind):
        return rr.derive_epic_status(item["slug"], stories) if kind == "epic" else item["status"]

    def should_create(item, kind):
        return args.retro or unit_status(item, kind) != "done"

    # -- pass 1: ensure every target exists, write ids back
    created = updated = skipped = 0
    ordered = [("epic", e) for e in sel_epics.values()] + [("story", s) for s in sel_stories.values()]
    for kind, item in ordered:
        slug = item["slug"]
        if slug in issue_no_by_slug:
            continue
        if not should_create(item, kind):
            print(f"  skip (done, no --retro): {kind} {slug}")
            skipped += 1
            continue
        title = f"[Epic] {item['title']}" if kind == "epic" else item["title"]
        print(f"  create: {kind} {slug} — {title!r}" + (" (dry-run)" if dry else ""))
        if dry:
            created += 1
            continue
        issue = gh.api(f"repos/{repo_slug}/issues", "POST",
                       {"title": title, "body": MARKER_TMPL.format(slug=slug),
                        "labels": item_labels(item, kind, epics, cfg)})
        existing[slug] = issue
        issue_no_by_slug[slug] = issue["number"]
        write_back(item["_path"], issue["number"], dry)
        created += 1
        time.sleep(1)  # stay clear of content-creation secondary rate limits

    # -- pass 2: full update (bodies with cross-refs, labels, state, board fields)
    for kind, item in ordered:
        slug = item["slug"]
        no = issue_no_by_slug.get(slug)
        if no is None:
            continue  # skipped done item
        status = unit_status(item, kind)
        if kind == "epic":
            members = [s for s in stories.values() if s.get("epic") == slug]
            title, body = epic_issue(item, members, issue_no_by_slug)
            theme, category, prio = item.get("theme"), None, item.get("priority") or "next"
            epic_field = slug
        else:
            title, body, _ = story_issue(item, epics, issue_no_by_slug)
            theme = rr.story_theme(item, epics)
            category, prio = item["category"], item.get("priority") or "next"
            epic_field = item.get("epic") or ""
        state = {"state": "closed", "state_reason": "completed"} if status == "done" \
            else {"state": "open"}
        print(f"  update: {kind} {slug} -> #{no} [{status}]" + (" (dry-run)" if dry else ""))
        if not dry:
            issue = gh.api(f"repos/{repo_slug}/issues/{no}", "PATCH",
                           {"title": title, "body": body,
                            "labels": item_labels(item, kind, epics, cfg), **state})
            board_upsert(gh, cfg, fields, issue["node_id"],
                         {"Status": STATUS_TO_BOARD[status], "Priority": prio,
                          "Category": category, "Theme": theme,
                          "Epic": epic_field, "Kind": kind}, dry)
            time.sleep(0.25)
        updated += 1

    print(f"done: {created} created, {updated} updated, {skipped} skipped"
          + (" — nothing mutated (dry-run)" if dry else ""))
    if not dry and (created or updated):
        subprocess.run([sys.executable, str(SCRIPT_DIR / "regen-registry.py"), str(repo)],
                       check=True)


if __name__ == "__main__":
    main()
