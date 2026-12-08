"""Refuse a change that removes lines from the lab's append-only files (L094, L095; repo audit plan P0-1).

Twice in two days (8d539fca8 on 2026-12-07, f61fafd80 on 2026-12-08) a merge by another agent kept its stale copy of
docs/LESSONS.md, docs/OWNER_LEDGER.md and the GATES reads table: 239 lines removed, none added. Nothing refused it.

Protected (no line may be removed or changed): docs/LESSONS.md, docs/OWNER_LEDGER.md, registry/rounds.csv,
registry/forecasts.csv, docs/reviews/room_20261125/label_caveats.md and docs/GATES_ADDENDA.md, which holds the
reserved-sample reads table since docs/GATES.md is a frozen input (scripts/frozen_inputs_check.py guards that one).
ROWS can protect only some lines of a file (a regex per path); it is empty today.

A correction is a new line that names the old one, never an edit. A deliberate, owner-approved removal passes with
--allow PATH or APPEND_ONLY_ALLOW="path ...", and the commit message should say why.

usage:
  python scripts/append_only_check.py                 # the working tree and the index against HEAD
  python scripts/append_only_check.py BASE [HEAD]     # a commit range, as CI runs it (HEAD defaults to HEAD)
  options: --allow PATH (repeatable)
exit 0 when no protected line was removed, 1 with the removed lines listed.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WHOLE = ["docs/LESSONS.md", "docs/OWNER_LEDGER.md", "registry/rounds.csv", "registry/forecasts.csv",
         "docs/reviews/room_20261125/label_caveats.md", "docs/GATES_ADDENDA.md"]
ROWS = {}
NULL_SHA = "0" * 40


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def removed_lines(diff_text):
    """{path: [removed line, ...]} from a `git diff --unified=0` text."""
    out, path = {}, None
    for line in diff_text.splitlines():
        if line.startswith("--- "):
            continue
        if line.startswith("+++ "):
            name = line[4:]
            path = name[2:] if name.startswith("b/") else None
            continue
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/(\S+) b/(\S+)", line)
            path = m.group(2) if m else None
            continue
        if path and line.startswith("-"):
            out.setdefault(path, []).append(line[1:])
    return out


def violations(removed, allow=()):
    """[(path, line)] for removed lines the rules protect."""
    bad = []
    for path, lines in removed.items():
        if path in allow:
            continue
        if path in WHOLE:
            bad += [(path, ln) for ln in lines]
        elif path in ROWS:
            bad += [(path, ln) for ln in lines if ROWS[path].match(ln)]
    return bad


def diff_text(base=None, head=None):
    files = WHOLE + list(ROWS)
    if base is None:
        return git("diff", "--unified=0", "--no-color", "--no-renames", "HEAD", "--", *files)
    if base == NULL_SHA:                       # a new branch: nothing to compare against
        return ""
    return git("diff", "--unified=0", "--no-color", "--no-renames", base, head or "HEAD", "--", *files)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("base", nargs="?")
    ap.add_argument("head", nargs="?")
    ap.add_argument("--allow", action="append", default=[])
    a = ap.parse_args(argv)
    allow = set(a.allow) | set(os.environ.get("APPEND_ONLY_ALLOW", "").split())
    bad = violations(removed_lines(diff_text(a.base, a.head)), allow)
    if not bad:
        print("append-only check: no protected line removed")
        return 0
    by_file = {}
    for path, ln in bad:
        by_file.setdefault(path, []).append(ln)
    print("append-only check FAILED: protected lines removed (a correction is a new line, never an edit)")
    for path, lines in by_file.items():
        print(f"  {path}: {len(lines)} line(s) removed")
        for ln in lines[:5]:
            print(f"    - {ln[:120]}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
