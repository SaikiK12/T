"""Refuse a commit that would carry accidental damage (L068).

On 2026-11-30 an audit subagent's shell redirect wrote 568 two-byte files at the repo root and overwrote README.md
with "2". A routine `git add -u` would have committed the truncated README. This guard runs before every commit:

- a tracked file that shrinks by more than 90% against HEAD (staged or in the working tree) fails, unless it is listed
  with --allow, or a merge brings it exactly as the other branch has it (a robot's status file that got shorter is not
  damage made here);
- an untracked file at the repo root fails (the root holds only the ten tracked files; new work goes in folders);
- a round whose lane has no family in registry/lane_families.csv fails (2026-12-24: five rounds waited for the slow suite
  to say so).

usage: python scripts/precommit_guard.py [--allow PATH ...]
exit 0 when clean, 1 with the reasons printed.
"""
import argparse
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHRINK = 0.10   # a file now below 10% of its HEAD size fails


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def head_sizes(paths):
    """{path: size in HEAD} for paths that exist in HEAD."""
    out = {}
    for p in paths:
        try:
            out[p] = int(git("cat-file", "-s", f"HEAD:{p}").strip())
        except subprocess.CalledProcessError:
            pass
    return out


def changed_tracked():
    names = set(git("diff", "--name-only").split()) | set(git("diff", "--name-only", "--cached").split())
    return sorted(n for n in names if n)


def brought_by_merge(changed, differs_from_other, unstaged):
    """During a merge, the changed files that are byte for byte those of the branch being merged."""
    return set(changed) - set(differs_from_other) - set(unstaged)


def merged():
    try:
        git("rev-parse", "-q", "--verify", "MERGE_HEAD")
    except subprocess.CalledProcessError:
        return set()
    return brought_by_merge(changed_tracked(), git("diff", "--name-only", "--cached", "MERGE_HEAD").split(), git("diff", "--name-only").split())


def shrunk(paths, head, now_size):
    """Paths whose current size is below SHRINK of their HEAD size (HEAD at least 100 bytes)."""
    bad = []
    for p in paths:
        h = head.get(p)
        s = now_size(p)
        if h is None or s is None or h < 100:
            continue
        if s < SHRINK * h:
            bad.append((p, h, s))
    return bad


def root_untracked(status_lines):
    """Untracked entries ('?? name') that sit at the repo root (no '/')."""
    out = []
    for line in status_lines:
        if line.startswith("?? "):
            name = line[3:].strip().strip('"')
            if "/" not in name.rstrip("/"):
                out.append(name)
    return out


def without_family(rounds, families):
    """Lanes of registry/rounds.csv that registry/lane_families.csv does not know."""
    known = {r["lane"] for r in csv.DictReader(families)}
    return sorted({r["lane"] for r in csv.DictReader(rounds)} - known)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow", nargs="*", default=[])
    a = ap.parse_args()
    skip = set(a.allow) | merged()
    paths = [p for p in changed_tracked() if p not in skip]

    def now_size(p):
        f = ROOT / p
        return f.stat().st_size if f.exists() else None

    problems = []
    for p, h, s in shrunk(paths, head_sizes(paths), now_size):
        problems.append(f"shrunk: {p} {h} -> {s} bytes (more than 90%); restore it or pass --allow {p}")
    for n in root_untracked(git("status", "--short", "--untracked-files=normal").splitlines()):
        problems.append(f"untracked at the repo root: {n}")
    with (ROOT / "registry/rounds.csv").open() as rounds, (ROOT / "registry/lane_families.csv").open() as families:
        problems += [f"no family in registry/lane_families.csv: {x}" for x in without_family(rounds, families)]
    if problems:
        print("\n".join(problems[:40]) + (f"\n... {len(problems) - 40} more" if len(problems) > 40 else ""))
        sys.exit(1)
    print("precommit guard: clean")


if __name__ == "__main__":
    main()
