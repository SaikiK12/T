"""Broken relative links in the repository's Markdown files (repo structure, 2026-12-09).

A relative link `[text](path)` or `[text](path#anchor)` in a tracked .md file must point to a file or folder that
exists. Links with a scheme (http:, mailto:), pure anchors (#x) and absolute paths are not checked.

Blind zone (L104): it does not check anchors, links inside code spans or fences, reference-style links, plain path
strings in prose or code, or files under experiments/*/journal and */reserved (never read). Frozen files (PREREG.md)
are checked but can never be fixed; their broken links are listed apart. A link from a frozen file to a page moved on
2026-12-14 resolves through the "Moved paths" table of docs/archive/README.md and is counted as redirected, not broken
(blind zone: a moved page that is moved again needs a second row).

usage: python scripts/check_doc_links.py [--max N]   (exit 1 when more than N links are broken; default: list only)
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"```.*?```", re.S)
CODE = re.compile(r"``[^\n]*?``|`[^`\n]*`")
SKIP_PARTS = {"journal", "reserved", "paper_ledger"}


def tracked_md(root=ROOT):
    out = subprocess.run(["git", "ls-files", "-z", "--", "*.md"], cwd=root, check=True,
                         capture_output=True).stdout.decode("utf-8")
    return [p for p in out.split("\0") if p and not (SKIP_PARTS & set(Path(p).parts))]


MOVED_ROW = re.compile(r"^\| `([^`]+)` \| `([^`]+)` \|$")


def moved_paths(root=ROOT):
    """{old path: new path} from the "Moved paths" table of docs/archive/README.md (empty when the file is absent)."""
    index = root / "docs/archive/README.md"
    if not index.exists():
        return {}
    out, inside = {}, False
    for line in index.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside = line.startswith("## Moved paths")
        m = MOVED_ROW.match(line) if inside else None
        if m:
            out[m.group(1)] = m.group(2)
    return out


def broken(root=ROOT, files=None, redirected=None):
    """[(file, target)] for every relative link whose target does not exist. A target found in the moved-paths table
    whose new path exists is appended to `redirected` (when a list is given) instead."""
    moved = moved_paths(root)
    bad = []
    for rel in files if files is not None else tracked_md(root):
        path = root / rel
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        text = CODE.sub("", FENCE.sub("", text))
        for m in LINK.finditer(text):
            target = m.group(1).strip("<>")
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith(("#", "/")):
                continue
            target = unquote(target.split("#", 1)[0])
            if not target:
                continue
            if not (path.parent / target).exists():
                norm = os.path.normpath(os.path.join(os.path.dirname(rel), target))
                if norm in moved and (root / moved[norm]).exists():
                    if redirected is not None:
                        redirected.append((rel, target))
                    continue
                bad.append((rel, target))
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=None)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    redirected = []
    bad = broken(redirected=redirected)
    frozen = [b for b in bad if b[0].endswith("PREREG.md")]
    if not a.quiet:
        for f, t in bad:
            print(f"{f}: {t}")
    print(f"broken relative links: {len(bad)} ({len(frozen)} in frozen PREREG files); "
          f"{len(redirected)} redirected through docs/archive/README.md")
    return 1 if a.max is not None and len(bad) > a.max else 0


if __name__ == "__main__":
    sys.exit(main())
