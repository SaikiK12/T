"""Take the Gemini agent's work into this repo without a conflict and without overwriting Claude's files.

The agent runs in AI Studio's sandbox, which has no git (`docs/archive/GITHUB_SYNC_AND_CONFLICT_REPORT_20261208.md`). Its
GitHub sync pushed the whole workspace, so older copies of files replaced newer ones: 239 lines left the append-only
files on 12-07 and 12-08 (`docs/archive/repo_audit_plan_20261208.md`, P0-1). The fix is to never let that sync touch
this repo. The sync goes to a separate repository (or a zip export), and this script reads that copy and decides,
file by file, what may come in:
- **new**: a file this repo does not have, outside the protected paths. Taken.
- **update**: a file that differs and belongs to the agent (first added by one of the owner-name sync commits, or
  under its own folders). Taken.
- **kept ours**: a file that differs and belongs to Claude or the lab. Not taken; listed for a human look.
- **refused**: a protected path (rules, registry, PREREG and FINDINGS, journals, append-only files, the engine,
  workflows, data). Never taken. Lines the agent added to an append-only file are listed, not applied.
- A file the copy lacks is never deleted here. `paper_ledger/` is left out whole (sealed until 2026-12-22).

usage: python scripts/gemini_intake.py THEIRS_DIR [--apply] [--author NAME]
  THEIRS_DIR  a checkout or an unzipped export of the agent's workspace (outside this repo)
  --apply     copy the "new" and "update" files into this working tree (it must be clean); default: report only
Then review `git diff`, run the checks, and commit on a branch of its own, through a draft PR.
"""
import argparse
import fnmatch
import filecmp
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", "data", "paper_ledger", ".pytest_cache", "dist"}
PROTECTED = [
    "AGENTS.md", "CLAUDE.md", "docs/LESSONS.md", "docs/OWNER_LEDGER.md", "docs/GATES.md", "docs/GATES_ADDENDA.md",
    "docs/archive/GEMINI_BRIEF.md", "docs/guides/ROOM.md", "docs/STATUS.md", "registry/*", "experiments/*/PREREG.md",
    "experiments/*/FINDINGS.md", "experiments/*/journal/*", "engine/*", ".github/*", ".githooks/*", "requirements*",
    ".gitignore", "lab/*",
]
APPEND_ONLY = ["docs/LESSONS.md", "docs/OWNER_LEDGER.md", "registry/rounds.csv", "registry/forecasts.csv",
               "docs/GATES_ADDENDA.md"]
AGENT_GLOBS = ["server.ts", "dashboard/lib/*", "dashboard/*", "docs/gemini/*", "metadata.json", "tsconfig.json", "package.json"]


def protected(rel):
    return any(fnmatch.fnmatch(rel, g) for g in PROTECTED)


def agent_files(author, root=ROOT):
    """Files first added by a commit of AUTHOR (the owner-name sync commits), from git history."""
    out = subprocess.run(["git", "-C", str(root), "log", "--diff-filter=A", f"--author={author}", "--name-only",
                          "--format="], capture_output=True, text=True, check=True).stdout
    return {line.strip() for line in out.splitlines() if line.strip()}


def owned(rel, added):
    return rel in added or any(fnmatch.fnmatch(rel, g) for g in AGENT_GLOBS)


def walk(theirs):
    for p in sorted(theirs.rglob("*")):
        if p.is_file() and not any(part in SKIP_DIRS for part in p.relative_to(theirs).parts):
            yield p.relative_to(theirs).as_posix(), p


def plan(theirs, ours=ROOT, added=frozenset()):
    """{'new': [...], 'update': [...], 'kept ours': [...], 'refused': [...], 'appended lines': {path: n}}."""
    out = {"new": [], "update": [], "kept ours": [], "refused": [], "appended lines": {}}
    for rel, src in walk(theirs):
        dst = ours / rel
        if dst.exists() and filecmp.cmp(src, dst, shallow=False):
            continue
        if rel in APPEND_ONLY and dst.exists():
            mine = set(dst.read_text(errors="replace").splitlines())
            extra = [ln for ln in src.read_text(errors="replace").splitlines() if ln.strip() and ln not in mine]
            if extra:
                out["appended lines"][rel] = len(extra)
            out["refused"].append(rel)
        elif protected(rel):
            out["refused"].append(rel)
        elif not dst.exists():
            out["new"].append(rel)
        elif owned(rel, added):
            out["update"].append(rel)
        else:
            out["kept ours"].append(rel)
    return out


def report(p):
    lines = []
    for k in ("new", "update", "kept ours", "refused"):
        lines.append(f"## {k}: {len(p[k])}")
        lines += [f"- {r}" for r in p[k]]
        lines.append("")
    if p["appended lines"]:
        lines.append("## lines the agent added to append-only files (not applied; a human copies them if right)")
        lines += [f"- {r}: {n} lines" for r, n in sorted(p["appended lines"].items())]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("theirs", type=Path)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--author", default="SaikiK12", help="author name of the sync commits")
    a = ap.parse_args(argv)
    theirs = a.theirs.resolve()
    if theirs == ROOT or ROOT in theirs.parents:
        ap.error("THEIRS_DIR must be outside this repo")
    p = plan(theirs, ROOT, agent_files(a.author))
    print(report(p))
    if a.apply:
        dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout
        if dirty.strip():
            print("refused: the working tree is not clean", file=sys.stderr)
            return 1
        for rel in p["new"] + p["update"]:
            (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(theirs / rel, ROOT / rel)
        print(f"applied {len(p['new'])} new and {len(p['update'])} updated files; review `git diff` before a commit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
