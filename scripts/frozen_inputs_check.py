"""Refuse a change that moves a file off a version that a frozen PREREG hashes (repo audit plan, critic CR-01, CR-24..29).

A frozen experiments/*/PREREG.md lists the sha256 of its inputs: scripts, lab modules, engine sources, docs/GATES.md;
the lanes frozen by scripts/freeze_lane.py list them in experiments/*/inputs.json beside it.
Editing one of those files breaks the re-run check of every lane that froze it. On 2026-12-07 two edits did that
unseen: the Gemini agent's engine commit (8d539fca8, six sources hashed by 11 lanes) and my own GATES.md addendum
(2b1b1a340, a file hashed by 69 lanes). This check reads every tracked PREREG, builds {path: frozen hashes}, and
fails when a changed file's old content is one of its frozen versions and its new content is not.

A fix to a frozen file ships as a new file or version beside it; old lanes keep the old one. A deliberate move (for
example restoring an older frozen version) passes with --allow PATH or FROZEN_ALLOW="path ...".

usage:
  python scripts/frozen_inputs_check.py                 # working tree and index against HEAD
  python scripts/frozen_inputs_check.py BASE [HEAD]     # a commit range
  python scripts/frozen_inputs_check.py --list PATH     # the frozen hashes of one file and how many lanes hold each
exit 0 when no frozen version was left, 1 with the files and lane counts.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEX = re.compile(r"\b[0-9a-f]{64}\b")
TOKEN = re.compile(r"[A-Za-z0-9_./-]+")
NULL_SHA = "0" * 40


def git(*args, text=True):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=text, check=True).stdout


def frozen_map(prereg_texts, tracked):
    """{path: {sha256: n_prereg}} from PREREG texts; a line counts when it names exactly one tracked path and a hash."""
    out = defaultdict(lambda: defaultdict(int))
    for text in prereg_texts:
        seen = set()
        for line in text.splitlines():
            hashes = HEX.findall(line)
            if not hashes:
                continue
            paths = {t.strip("./") if t.startswith("./") else t for t in TOKEN.findall(line)} & tracked
            if len(paths) != 1 or len(set(hashes)) != 1:
                continue
            key = (paths.pop(), hashes[0])
            if key not in seen:
                seen.add(key)
                out[key[0]][key[1]] += 1
    return out


def pins(inputs):
    """The lines of one lane's inputs.json, {path: sha256}: scripts/freeze_lane.py writes the pins there, not in the page. Unread until 2026-12-28, when a repair moved R597's recorder unseen."""
    return "\n".join(f"{p} {h}" for p, h in inputs.items() if isinstance(h, str)) if isinstance(inputs, dict) else ""


def load_map():
    tracked = set(git("ls-files").split("\n"))
    texts = [(ROOT / p).read_text(errors="replace") for p in git("ls-files", "experiments/*/PREREG.md").split()]
    pin_files = git("ls-files", "experiments/*/inputs.json", "experiments/*/inputs_fixed.json").split()
    return frozen_map(texts + [pins(json.loads((ROOT / p).read_text())) for p in pin_files if p], tracked)


def sha_of_rev(rev, path):
    try:
        return hashlib.sha256(git("show", f"{rev}:{path}", text=False)).hexdigest()
    except subprocess.CalledProcessError:
        return None


def sha_of_worktree(path):
    p = ROOT / path
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def changes(base=None, head=None):
    """[(path, old_sha, new_sha)] for changed files."""
    if base is None:
        # NUL-separated and without rename pairing: a path with spaces stays one name, and a moved file's old path is
        # checked too (2026-12-14: a split on spaces made the pre-commit hook crash on a renamed report).
        names = {n for n in git("diff", "--name-only", "--no-renames", "-z", "HEAD").split("\0") if n}
        return [(n, sha_of_rev("HEAD", n), sha_of_worktree(n)) for n in sorted(names)]
    if base == NULL_SHA:
        return []
    head = head or "HEAD"
    names = [n for n in git("diff", "--name-only", "--no-renames", "-z", base, head).split("\0") if n]
    return [(n, sha_of_rev(base, n), sha_of_rev(head, n)) for n in names]


def violations(changed, fmap, allow=()):
    """[(path, lanes holding the old version)] for files moved off a frozen version."""
    bad = []
    for path, old, new in changed:
        if path in allow or path not in fmap or old is None or old == new:
            continue
        if old in fmap[path] and new not in fmap[path]:
            bad.append((path, fmap[path][old]))
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("base", nargs="?")
    ap.add_argument("head", nargs="?")
    ap.add_argument("--allow", action="append", default=[])
    ap.add_argument("--list")
    a = ap.parse_args(argv)
    fmap = load_map()
    if a.list:
        for h, n in sorted(fmap.get(a.list, {}).items(), key=lambda kv: -kv[1]):
            print(f"{h[:12]}  {n} PREREG(s)")
        print(f"current: {(sha_of_worktree(a.list) or 'absent')[:12]}")
        return 0
    allow = set(a.allow) | set(os.environ.get("FROZEN_ALLOW", "").split())
    bad = violations(changes(a.base, a.head), fmap, allow)
    if not bad:
        print("frozen-inputs check: no frozen version left")
        return 0
    print("frozen-inputs check FAILED: these files leave a version that frozen PREREGs hash")
    print("  (ship the change as a new file or version beside it; old lanes keep the old one)")
    for path, n in bad:
        print(f"  {path}: its old version is frozen by {n} PREREG(s)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
