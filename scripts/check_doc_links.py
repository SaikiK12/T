"""Broken relative links in the repository's Markdown files (repo structure, 2026-12-09).

A relative link `[text](path)` or `[text](path#anchor)` in a tracked .md file must point to a file or folder that
exists. Links with a scheme (http:, mailto:), pure anchors (#x) and absolute paths are not checked.

Blind zone (L104): it does not check anchors, links inside code spans or fences, reference-style links, plain path
strings in prose or code, or files under experiments/*/journal and */reserved (never read). Frozen files (PREREG.md)
are checked but can never be fixed; their broken links are listed apart.

usage: python scripts/check_doc_links.py [--max N]   (exit 1 when more than N links are broken; default: list only)
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"```.*?```", re.S)
CODE = re.compile(r"`[^`\n]*`")
SKIP_PARTS = {"journal", "reserved", "paper_ledger"}


def tracked_md(root=ROOT):
    out = subprocess.run(["git", "ls-files", "-z", "--", "*.md"], cwd=root, check=True,
                         capture_output=True).stdout.decode("utf-8")
    return [p for p in out.split("\0") if p and not (SKIP_PARTS & set(Path(p).parts))]


def broken(root=ROOT, files=None):
    """[(file, target)] for every relative link whose target does not exist."""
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
                bad.append((rel, target))
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=None)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    bad = broken()
    frozen = [b for b in bad if b[0].endswith("PREREG.md")]
    if not a.quiet:
        for f, t in bad:
            print(f"{f}: {t}")
    print(f"broken relative links: {len(bad)} ({len(frozen)} in frozen PREREG files)")
    return 1 if a.max is not None and len(bad) > a.max else 0


if __name__ == "__main__":
    sys.exit(main())
