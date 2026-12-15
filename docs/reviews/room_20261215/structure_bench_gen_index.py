"""Write a one-line-per-page catalog of the prose pages of a repo tree (arm A1 of the structure benchmark).

usage: python3 gen_index.py <root> [--out INDEX.md]
For every .md under docs/ and research/ (and AGENTS.md, CLAUDE.md, README.md), the line is
`path`: its first '# ' heading, then its first plain sentence (cut at 160 characters), grouped by folder.
Lane FINDINGS are left to experiments/README.md, scripts to scripts/README.md.
"""
import re
import sys
from pathlib import Path


def first_lines(p):
    title, sent = "", ""
    try:
        text = p.read_text(errors="replace")
    except OSError:
        return "", ""
    for line in text.splitlines():
        s = line.strip()
        if not title and s.startswith("# "):
            title = s[2:].strip()
            continue
        if title and s and not s.startswith(("#", "|", "```", "<", "---", "!", ">")):
            sent = re.sub(r"\s+", " ", re.sub(r"[*`_]", "", s)).lstrip("- ")
            break
    return title, sent[:160]


def main():
    root = Path(sys.argv[1]).resolve()
    out = root / (sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "INDEX.md")
    pages = [root / n for n in ("AGENTS.md", "CLAUDE.md", "README.md") if (root / n).exists()]
    for top in ("docs", "research"):
        pages += sorted((root / top).rglob("*.md"))
    groups = {}
    for p in pages:
        rel = p.relative_to(root).as_posix()
        groups.setdefault(str(Path(rel).parent), []).append(rel)
    lines = ["# Index of every prose page (generated: one line per page, title then first sentence)", "",
             "Lane results: `experiments/README.md`, then each lane's PREREG and FINDINGS. Scripts: "
             "`scripts/README.md`. Library: `lab/README.md`.", ""]
    for folder in sorted(groups):
        lines.append(f"## {folder}/ ({len(groups[folder])})")
        for rel in groups[folder]:
            t, s = first_lines(root / rel)
            lines.append(f"- `{rel}`: {t}" + (f". {s}" if s else ""))
        lines.append("")
    out.write_text("\n".join(lines))
    print(out, len(pages), "pages")


if __name__ == "__main__":
    main()
