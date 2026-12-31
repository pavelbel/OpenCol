#!/usr/bin/env python3
"""tools/release_check.py VERSION [--tagged] [--repo OWNER/NAME] -- is this commit ready to release VERSION?

The release's paperwork, checked the same way on any machine (Python 3 only, no packages):

- VERSION is X.Y.Z or X.Y.Z-prerelease (for example 0.17.0-alpha.1), no leading "v"
  (the tag is vVERSION);
- CHANGELOG.md has no change left marked (next), and has VERSION's line under "By release";
- docs/releases/vVERSION.md, the GitHub release's notes, exists, names VERSION, pins its
  pictures and links to the tag vVERSION, ends with the CHANGELOG link, and has no template
  placeholder (X.Y.Z, <change>) left.

The repository in the notes' URLs is --repo OWNER/NAME, else $GITHUB_REPOSITORY (set by
GitHub Actions), else OpenCol/OpenCol.

With --tagged also: nothing uncommitted, and HEAD carries the tag vVERSION. tools/release.sh
and the release workflow (.github/workflows/release.yml) run it with --tagged; run it without
while preparing the release commit. The steps: .claude/skills/release/SKILL.md.
"""

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_REPO = "OpenCol/OpenCol"
VERSION_PATTERN = r"\d+\.\d+\.\d+(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
REPO_PATTERN = r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


def check(version, tagged, repo):
    errors = []
    if not re.fullmatch(VERSION_PATTERN, version):
        return [f"VERSION {version!r} is not X.Y.Z or X.Y.Z-prerelease "
                f"(no leading v: the tag is vVERSION)"]
    tag = f"v{version}"
    repo_pattern = re.escape(repo)

    with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
        changelog = f.read()
    short_version = version.split("-", 1)[0].rsplit(".", 1)[0]
    for n, line in enumerate(changelog.splitlines(), 1):
        # the CHANGELOG's own explanation of the mark, in bold, is not a change
        if "(next" in line and "**(next)**" not in line:
            errors.append(f"CHANGELOG.md:{n}: still (next); make it ({short_version}"
                          f" or {version})")
    by_release = changelog.split("## By release", 1)
    if len(by_release) < 2:
        errors.append("CHANGELOG.md has no '## By release' section")
    elif not re.search(rf"^- \*\*{re.escape(version)}\*\* \(\d{{4}}-\d\d-\d\d\): ", by_release[1], re.M):
        errors.append(f"CHANGELOG.md: no '- **{version}** (YYYY-MM-DD): ...' line under By release")

    notes_path = os.path.join("docs", "releases", f"{tag}.md")
    try:
        with open(os.path.join(ROOT, notes_path), encoding="utf-8") as f:
            notes = f.read()
    except FileNotFoundError:
        errors.append(f"{notes_path} is missing: the release's notes (AGENTS.md, Releases)")
        notes = None
    if notes is not None:
        if f"OpenCol {version}" not in notes:
            errors.append(f"{notes_path}: does not name 'OpenCol {version}'")
        for placeholder in ("X.Y.Z", "X.Y-1", "<change>", "vX.Y"):
            if placeholder in notes:
                errors.append(f"{notes_path}: the template's {placeholder} is still in it")
        for url in re.findall(
                rf"https://(?:raw\.githubusercontent\.com|github\.com)/{repo_pattern}/[^)\s]*", notes):
            ref = re.match(rf"https://raw\.githubusercontent\.com/{repo_pattern}/([^/]+)/", url) or \
                re.match(rf"https://github\.com/{repo_pattern}/blob/([^/]+)/", url)
            if ref and ref.group(1) != tag:
                errors.append(f"{notes_path}: {url} is pinned to {ref.group(1)}, not {tag}")
        changelog_link = f"https://github.com/{repo}/blob/{tag}/CHANGELOG.md"
        last = notes.strip().splitlines()[-1] if notes.strip() else ""
        if changelog_link not in last:
            errors.append(f"{notes_path}: does not end with the CHANGELOG link ({changelog_link})")
        for pic in re.findall(
                rf"https://raw\.githubusercontent\.com/{repo_pattern}/{re.escape(tag)}/([^)\s]+)", notes):
            if not os.path.exists(os.path.join(ROOT, pic)):
                errors.append(f"{notes_path}: the picture {pic} is not in the repository")

    if tagged:
        if git("status", "--porcelain", "--untracked-files=no").strip():
            errors.append("there are uncommitted changes: a release is built from its tag alone")
        if tag not in git("tag", "--points-at", "HEAD").split():
            errors.append(f"HEAD is not tagged {tag} (git tag {tag} && git push origin {tag})")
    return errors


def main():
    argv = sys.argv[1:]
    tagged = False
    repo = os.environ.get("GITHUB_REPOSITORY") or DEFAULT_REPO
    args = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--tagged":
            tagged = True
        elif arg == "--repo":
            i += 1
            if i >= len(argv):
                print("release_check: --repo needs OWNER/NAME", file=sys.stderr)
                return 2
            repo = argv[i]
        elif arg.startswith("--repo="):
            repo = arg.split("=", 1)[1]
        elif arg.startswith("--"):
            print(f"release_check: unknown option {arg}", file=sys.stderr)
            return 2
        else:
            args.append(arg)
        i += 1
    if len(args) != 1:
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        return 2
    if not re.fullmatch(REPO_PATTERN, repo):
        print(f"release_check: repository {repo!r} is not OWNER/NAME", file=sys.stderr)
        return 2
    errors = check(args[0], tagged, repo)
    for e in errors:
        print(f"release_check: {e}", file=sys.stderr)
    if not errors:
        print(f"release_check: {args[0]} is ready" + (" and tagged" if tagged else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
