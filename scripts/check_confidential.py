"""Refuse confidential data in a public repository.

Scans the tracked files, then optionally the commits of a range and the PR text. The logs of a
public repository are public too: a finding names the place and the rule, never the value.

The patterns are generic. Names, addresses or customers to refuse go in CONFIDENTIAL_TERMS
(one per line), outside the repository: listing them here would publish them.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

RULES = {
    "private-ip": re.compile(
        r"(?<![\d.])(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))(?:\.\d{1,3}){2}(?![\d.])"
    ),
    "internal-host": re.compile(r"\b[\w-]+\.(?:lan|local|internal|home\.arpa)\b(?![.\w-])"),
    "home-path": re.compile(r"(?:/Users/|/home/|[A-Z]:\\Users\\)[A-Za-z][\w.-]*|iCloud\~"),
    "email": re.compile(
        r"(?!noreply@)\b[\w.+-]+@(?!users\.noreply\.|example\.)[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b"
    ),
    "phone": re.compile(r"(?<![\w.+-])(?:\+33[ .]?|0)[1-9](?:[ .-]?\d{2}){4}(?![\w.-])"),
    "address": re.compile(
        r"\b\d{1,4}(?: ?(?:bis|ter))?,? (?:rue|avenue|boulevard|impasse|all[ée]e|chemin) \w",
        re.IGNORECASE,
    ),
    "secret": re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{30,}"
        r"|\bAKIA[0-9A-Z]{16}\b"
    ),
}


def rules_hit(line: str, terms: list[str]) -> list[str]:
    hits = [name for name, rule in RULES.items() if rule.search(line)]
    if any(term in line.casefold() for term in terms):
        hits.append("private-term")
    return hits


def scan_text(where: str, text: str, terms: list[str]) -> list[str]:
    return [
        f"{where}:{number}: {rule}"
        for number, line in enumerate(text.splitlines(), 1)
        for rule in rules_hit(line, terms)
    ]


def git(root: Path, *args: str) -> str:
    run = subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    return run.stdout.decode(errors="replace")


def tracked(root: Path) -> list[str]:
    return [name for name in git(root, "ls-files", "-z").split("\0") if name]


def scan_files(root: Path, names: list[str], terms: list[str]) -> list[str]:
    found = []
    for name in names:
        found += [f"file name {rule}" for rule in rules_hit(name, terms)]
        path = root / name
        if not path.is_file():
            continue
        data = path.read_bytes()
        # Images are binary: check_photos.py refuses their metadata.
        if b"\0" not in data:
            found += scan_text(name, data.decode(errors="replace"), terms)
    return found


def scan_commits(root: Path, revisions: str, terms: list[str]) -> list[str]:
    """Every commit of a pull request stays readable after a squash, removed lines included."""
    found = []
    for commit in git(root, "rev-list", revisions, "--").split():
        shown = git(root, "show", "--no-color", "--format=%B", "--unified=0", commit)
        added = "\n".join(line for line in shown.splitlines() if not line.startswith("-"))
        found += scan_text(f"commit {commit[:7]}", added, terms)
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commits", metavar="BASE..HEAD")
    args = parser.parse_args()

    raw = os.environ.get("CONFIDENTIAL_TERMS", "")
    terms = [term.strip().casefold() for term in raw.splitlines() if term.strip()]
    if not terms:
        print("CONFIDENTIAL_TERMS empty: generic patterns only")

    found = scan_files(ROOT, tracked(ROOT), terms)
    if args.commits:
        found += scan_commits(ROOT, args.commits, terms)
    found += scan_text("PR text", os.environ.get("PR_TEXT", ""), terms)

    print("\n".join(found) or "confidential OK")
    return int(bool(found))


if __name__ == "__main__":
    sys.exit(main())
