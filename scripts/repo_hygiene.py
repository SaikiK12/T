"""Inventory repository bloat, temp artifacts and deep nesting, and refuse newly added temp or bulk files.

The owner (2026-12) asked for the repo to be cleaned of bloat and temp data that was never sanitized, and of folders
nested too deep, with an audit step and a checker step. This script has both:

- `audit` walks every tracked file and lists temp-named files, files tracked although .gitignore ignores them, large
  and empty files, identical blobs at many paths, deep folders, logs and archives per folder, and root entries that
  scripts/repo_tree.py does not describe. Each finding says why it is protected (frozen hash pin, append-only journal,
  named in a workflow, lane evidence, generated view, hashed protocol) and gets an action: `keep (protected: ...)`,
  `review (owner)`, or `safe-fix` (only an unprotected temp file or ignored-but-tracked file). It deletes nothing.
- `check` judges only files a change ADDS: a temp-named file, a file .gitignore ignores (unless a `!` line keeps it),
  a file over --max-mib (unless it is lane evidence and listed in .github/hygiene-allow.txt, with --allow or in
  HYGIENE_ALLOW="path ..."), or a new root file or root folder that scripts/repo_tree.py does not describe. A new
  path deeper than --depth only warns. Modified files are never judged, so the hourly lane ticks that grow journals
  and results cannot trip it. Without a range it reads the index only (the commit being made: untracked and unstaged
  files are ignored, sizes are the staged blobs). With BASE it diffs from the merge base of BASE and HEAD, so a
  branch that moved after the fork does not lend its own additions or deletions to the change.

Blind zone (L104): the audit sees tracked files only (untracked data/, .venv/ and Git history size are out of view);
"protected" is a conservative text match (a lane file counts as evidence when its lane has a PREREG.md or its name
appears in the lane's FINDINGS.md, PREREG.md, *.sha256 or results/*hashes*.json), so it can keep a file that is in
fact unused, never the reverse; `check` trusts .gitignore and does not look inside archives.

usage:
  python scripts/repo_hygiene.py audit [--json PATH] [--md PATH] [--large-mib 5] [--depth 7]
  python scripts/repo_hygiene.py check                  # the index against HEAD (the pre-commit hook)
  python scripts/repo_hygiene.py check BASE [HEAD]      # merge-base(BASE, HEAD)..HEAD
  check options: --max-mib 10, --depth 7, --allow PATH (repeatable)
audit exits 0 and writes only the paths given; check exits 0 when clean, 1 with the reasons printed.
"""
import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import append_only_check  # noqa: E402
import frozen_inputs_check  # noqa: E402
import repo_tree  # noqa: E402

MIB = 1024 ** 2
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
TEMP_NAMES = {".DS_Store", "Thumbs.db", "nohup.out"}
TEMP_SUFFIXES = (".tmp", ".bak", ".swp", ".pyc", ".orig", ".rej", ".pid")
TEMP_DIRS = {"__pycache__", ".ipynb_checkpoints"}
ARCHIVES = (".tar.gz", ".log", ".zip", ".gz")      # .tar.gz first so it is not counted as .gz
GENERATED = {"README.md", "scripts/README.md", "lab/README.md", "experiments/README.md",
             "docs/guides/CARTE.fr.md", "docs/PANEL.md"}
HASHED_PROTOCOL = "research/mexc_funding_forecasts/"
ALLOW_FILE = ".github/hygiene-allow.txt"
WORKFLOW_TOKEN = re.compile(r"[A-Za-z0-9_.*/-]+")
CATEGORIES = ["temp_artifact", "ignored_but_tracked", "large", "empty", "duplicate_blob", "deep_nesting",
              "logs_and_archives", "root_entries"]
SINGLE = {"temp_artifact", "ignored_but_tracked", "large", "empty", "root_entries"}


def git(*args, root=ROOT, stdin=None, check=True):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, input=stdin,
                          check=check).stdout


def is_temp(path):
    """True for editor, OS and runtime leftovers (by name or by a temp folder in the path)."""
    parts = path.rstrip("/").split("/")
    name = parts[-1]
    return (any(p in TEMP_DIRS for p in parts) or name in TEMP_NAMES or name.endswith("~")
            or name.lower().endswith(TEMP_SUFFIXES))


def depth(path):
    return path.count("/") + 1


def workflow_refs(texts):
    """(literal paths, glob patterns) named in workflow texts; one-folder tokens like `experiments/` and `**` filters
    are dropped."""
    literal, globs = set(), set()
    for text in texts:
        for tok in WORKFLOW_TOKEN.findall(text):
            tok = tok[2:] if tok.startswith("./") else tok
            tok = tok.rstrip("/")
            if "/" not in tok or tok.startswith("/"):
                continue
            if "*" in tok:          # `**` globs are trigger filters (paths:), not references to a file
                if "**" not in tok and len([p for p in tok.split("/") if p and "*" not in p]) >= 2:
                    globs.add(tok)
            else:
                literal.add(tok)
    return literal, sorted(globs)


def _is_lane_doc(rel):
    """True for the lane files whose text can make a path evidence: FINDINGS, PREREG, hash lists, results hashes."""
    name = rel.rsplit("/", 1)[-1]
    return (rel in ("FINDINGS.md", "PREREG.md") or name.endswith(".sha256")
            or (rel.startswith("results/") and rel.count("/") == 1 and "hashes" in name and name.endswith(".json")))


def lane_info(root, lane, ref=None):
    """{"prereg": bool, "text": lane docs and hash lists} for experiments/<lane>.

    Read from the working tree when ``ref`` is None (audit and hook mode), else from commit ``ref``, so a range check
    judges the head it names even when another branch is checked out."""
    if ref is None:
        d = Path(root) / lane
        files = [d / "FINDINGS.md", d / "PREREG.md", *d.rglob("*.sha256"), *(d / "results").glob("*hashes*.json")]
        text = "\n".join(f.read_text(errors="replace") for f in files if f.is_file())
        return {"prereg": (d / "PREREG.md").is_file(), "text": text}
    listed = [p for p in git("ls-tree", "-r", "-z", "--name-only", ref, "--", lane, root=root).split("\0") if p]
    rels = sorted(p[len(lane) + 1:] for p in listed if p.startswith(lane + "/"))
    texts = []
    for rel in rels:
        if _is_lane_doc(rel):
            r = subprocess.run(["git", "show", f"{ref}:{lane}/{rel}"], cwd=root, capture_output=True)
            if r.returncode == 0:
                texts.append(r.stdout.decode("utf-8", errors="replace"))
    return {"prereg": "PREREG.md" in rels, "text": "\n".join(texts)}


def context(frozen=None, append_only=(), workflow_texts=(), lanes=None, generated=GENERATED):
    """The protection context; every piece is injectable so tests need no real repository."""
    literal, globs = workflow_refs(workflow_texts)
    return {"frozen": dict(frozen or {}), "append_only": set(append_only), "workflow": literal,
            "workflow_globs": globs, "lanes": dict(lanes or {}), "generated": set(generated)}


def build_context(root=ROOT, tracked=None):
    tracked = set(tracked if tracked is not None else tracked_files(root))
    root = Path(root)
    preregs = [p for p in tracked if fnmatch.fnmatch(p, "experiments/*/PREREG.md") and p.count("/") == 2]
    fmap = frozen_inputs_check.frozen_map([(root / p).read_text(errors="replace") for p in preregs], tracked)
    frozen = {p: sum(v.values()) for p, v in fmap.items()}
    flows = [(root / p).read_text(errors="replace") for p in tracked
             if p.startswith(".github/workflows/") and p.endswith((".yml", ".yaml"))]
    lanes = {"/".join(p.split("/")[:2]) for p in tracked if p.startswith("experiments/") and p.count("/") >= 2}
    return context(frozen, list(append_only_check.WHOLE) + list(append_only_check.ROWS), flows,
                   {lane: lane_info(root, lane) for lane in lanes})


def lane_reasons(path, lanes):
    parts = path.split("/")
    if parts[0] != "experiments" or len(parts) < 3:
        return []
    lane = "/".join(parts[:2])
    info = lanes.get(lane)
    if not info:
        return []
    out = []
    if info["prereg"]:
        out.append(f"lane evidence: {lane} has PREREG.md")
    if parts[-1] not in ("FINDINGS.md", "PREREG.md") and parts[-1] in info["text"]:
        out.append(f"named in {lane} FINDINGS/PREREG/hash list")
    return out


def protection(path, ctx):
    """Reasons a tracked path must stay where it is; an empty list means unprotected."""
    out = []
    if path in ctx["frozen"]:
        out.append(f"frozen: hashed by {ctx['frozen'][path]} PREREG(s)")
    if path in ctx["append_only"]:
        out.append("append-only journal")
    out += lane_reasons(path, ctx["lanes"])
    parents = ["/".join(path.split("/")[:i]) for i in range(2, path.count("/") + 1)]
    if (path in ctx["workflow"] or any(p in ctx["workflow"] for p in parents)
            or any(fnmatch.fnmatch(path, g) or fnmatch.fnmatch(path, g + "/*") for g in ctx["workflow_globs"])):
        out.append("named in a workflow")
    if path in ctx["generated"]:
        out.append("generated view")
    if path.startswith(HASHED_PROTOCOL):
        out.append("hashed protocol: research/mexc_funding_forecasts/PROTOCOL.sha256")
    return out


def action(category, reasons, all_protected=None):
    """keep when protected (a group: every member), safe-fix for an unprotected temp or ignored file, else review."""
    protected = bool(reasons) if all_protected is None else all_protected
    if protected:
        more = f"; +{len(reasons) - 1} more" if len(reasons) > 1 else ""
        return f"keep (protected: {reasons[0]}{more})"
    if category in ("temp_artifact", "ignored_but_tracked") and all_protected is None:
        return "safe-fix"
    return "review (owner)"


def action_kind(act):
    return act.split(" ")[0]


def tracked_files(root=ROOT):
    return [p for p in git("ls-files", "-z", root=root).split("\0") if p]


def index_blobs(root=ROOT):
    """{path: (blob id, size)} from the Git index (gitlinks skipped)."""
    entries = {}
    for rec in git("ls-files", "-s", "-z", root=root).split("\0"):
        if not rec:
            continue
        meta, path = rec.split("\t", 1)
        mode, blob, _ = meta.split()
        if mode != "160000":
            entries[path] = blob
    blobs = sorted(set(entries.values()))
    sizes = {}
    out = git("cat-file", "--batch-check=%(objectname) %(objectsize)", root=root, stdin="\n".join(blobs) + "\n")
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].isdigit():
            sizes[parts[0]] = int(parts[1])
    return {p: (b, sizes.get(b, 0)) for p, b in entries.items()}


def audit(files, ignored_tracked, ctx, what, large_bytes=5 * MIB, depth_limit=7):
    """Findings over {path: (blob, size)}; pure, so tests can pass a made-up file list."""
    findings = []
    reasons_of = {}

    def reasons(p):
        if p not in reasons_of:
            reasons_of[p] = protection(p, ctx)
        return reasons_of[p]

    def single(cat, p, note=""):
        r = reasons(p)
        findings.append({"category": cat, "paths": [p], "size": files.get(p, (None, 0))[1], "reasons": r,
                         "action": action(cat, r), "note": note})

    def group(cat, paths, note):
        rs = [reasons(p) for p in paths]
        union = sorted({x for r in rs for x in r})
        findings.append({"category": cat, "paths": sorted(paths), "size": sum(files[p][1] for p in paths),
                         "reasons": union, "action": action(cat, union, all(rs)), "note": note})

    for p in sorted(files):
        if is_temp(p):
            single("temp_artifact", p)
    for p in sorted(ignored_tracked):
        single("ignored_but_tracked", p, "tracked although .gitignore ignores it; keep it with a `!` line")
    for p in sorted(files, key=lambda q: -files[q][1]):
        if files[p][1] >= large_bytes:
            single("large", p)
    for p in sorted(files):
        if files[p][1] == 0:
            single("empty", p)
    by_blob = defaultdict(list)
    for p, (blob, size) in files.items():
        if size > 0:
            by_blob[blob].append(p)
    for blob, paths in sorted(by_blob.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(paths) >= 3:
            group("duplicate_blob", paths, f"blob {blob[:12]} at {len(paths)} paths")
    deep = defaultdict(list)          # grouped by the folder whose subtree crosses the limit
    for p in files:
        if depth(p) >= depth_limit:
            deep["/".join(p.split("/")[:depth_limit - 1])].append(p)
    for parent in sorted(deep):
        ds = sorted({depth(p) for p in deep[parent]})
        span = f"{ds[0]}" if len(ds) == 1 else f"{ds[0]}-{ds[-1]}"
        group("deep_nesting", deep[parent], f"depth {span} under {parent}/")
    arch = defaultdict(list)
    for p in files:
        if p.lower().endswith(ARCHIVES) and "/" in p:
            arch["/".join(p.split("/")[:2])].append(p)
    for folder in sorted(arch, key=lambda f: -len(arch[f])):
        kinds = Counter(next(e for e in ARCHIVES if p.lower().endswith(e)) for p in arch[folder])
        group("logs_and_archives", arch[folder], f"{folder}: " + ", ".join(f"{n} {e}" for e, n in sorted(kinds.items())))
    for top in sorted({p.split("/")[0] for p in files}):
        if top not in what:
            single("root_entries", top, "not described in scripts/repo_tree.py WHAT")
    return findings


def summary(findings):
    cats = {c: {"findings": 0, "files": 0, "keep": 0, "review": 0, "safe-fix": 0} for c in CATEGORIES}
    for f in findings:
        c = cats[f["category"]]
        c["findings"] += 1
        c["files"] += len(f["paths"])
        c[action_kind(f["action"])] += 1
    actions = Counter(action_kind(f["action"]) for f in findings)
    return {"categories": cats, "actions": {k: actions.get(k, 0) for k in ("keep", "review", "safe-fix")}}


def mib(n):
    return f"{n / MIB:.1f} MiB" if n >= MIB else f"{n / 1024:.1f} KiB" if n >= 1024 else f"{n} B"


def render_md(report, rows=15):
    s = report["summary"]
    lines = ["# Repository hygiene audit", "", f"Commit {report['head'][:12]}, {report['tracked']} tracked files. "
             f"Thresholds: large >= {report['large_mib']} MiB, deep >= {report['depth']} path components.", "",
             "| category | findings | files | keep | review | safe-fix |", "|---|---:|---:|---:|---:|---:|"]
    for cat, c in s["categories"].items():
        lines.append(f"| {cat} | {c['findings']} | {c['files']} | {c['keep']} | {c['review']} | {c['safe-fix']} |")
    a = s["actions"]
    lines += ["", f"Actions: keep {a['keep']}, review {a['review']}, safe-fix {a['safe-fix']}.", ""]
    for cat in CATEGORIES:
        items = [f for f in report["findings"] if f["category"] == cat]
        lines += [f"## {cat}", ""]
        if not items:
            lines += ["None.", ""]
            continue
        for f in items[:rows]:
            where = f["paths"][0] if cat in SINGLE else f"{len(f['paths'])} files, e.g. {f['paths'][0]}"
            note = f" ({f['note']})" if f["note"] and cat not in SINGLE else ""
            lines.append(f"- `{where}`, {mib(f['size'])}{note}: {f['action']}")
        if len(items) > rows:
            lines.append(f"- ... {len(items) - rows} more in the JSON report")
        lines.append("")
    return "\n".join(lines)


def run_audit(a):
    files = index_blobs()
    ignored = [p for p in git("ls-files", "-ci", "--exclude-standard", "-z").split("\0") if p]
    ctx = build_context(ROOT, files)
    findings = audit(files, ignored, ctx, repo_tree.WHAT, int(a.large_mib * MIB), a.depth)
    report = {"head": git("rev-parse", "HEAD").strip(), "tracked": len(files), "large_mib": a.large_mib,
              "depth": a.depth, "summary": summary(findings), "findings": findings}
    md = render_md(report)
    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=1) + "\n")
    if a.md:
        Path(a.md).write_text(md + "\n")
    else:
        print(md)
    return 0


def fork_point(base, head="HEAD", root=ROOT):
    """The merge base of BASE and HEAD, so files the base branch gained or lost after the fork are not counted as the
    change's own; BASE itself when Git finds no merge base."""
    r = subprocess.run(["git", "merge-base", base, head], cwd=root, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else base


def added(base=None, head=None, root=ROOT):
    """[(path, size)] for files a change adds: the index (what the next commit holds) against HEAD, or the merge base
    of BASE and HEAD against HEAD. Untracked and unstaged files are not part of a commit and are not judged."""
    if base is None:
        if subprocess.run(["git", "rev-parse", "-q", "--verify", "HEAD"], cwd=root, capture_output=True).returncode:
            ref = EMPTY_TREE
        else:
            ref = "HEAD"
        recs = git("diff", "--cached", "--name-status", "--no-renames", "-z", ref, root=root).split("\0")
    else:
        head = head or "HEAD"
        recs = git("diff", "--name-status", "--no-renames", "-z", fork_point(base, head, root), head,
                   root=root).split("\0")
    recs = [r for r in recs if r]
    paths = {recs[i + 1] for i in range(0, len(recs) - 1, 2) if recs[i] == "A"}

    def size(p):
        spec = f":{p}" if base is None else f"{head}:{p}"      # the staged blob in hook mode, never the disk file
        out = subprocess.run(["git", "cat-file", "-s", spec], cwd=root, capture_output=True, text=True)
        return int(out.stdout) if out.returncode == 0 else None
    return [(p, size(p)) for p in sorted(paths)]


def allow_file(base=None, head=None, root=ROOT):
    """Paths listed in ALLOW_FILE as the change has it (the index in hook mode, HEAD of the range otherwise): one path
    per line, `#` starts a comment. A pull request that adds a large lane file lists it here, so the owner sees the
    exception in the diff."""
    spec = f":{ALLOW_FILE}" if base is None else f"{head or 'HEAD'}:{ALLOW_FILE}"
    r = subprocess.run(["git", "show", spec], cwd=root, capture_output=True, text=True)
    if r.returncode:
        return set()
    return {line.split("#", 1)[0].strip() for line in r.stdout.splitlines()} - {""}


def _check_ignore(paths, cwd):
    r = subprocess.run(["git", "check-ignore", "--no-index", "-z", "--stdin"], cwd=cwd, capture_output=True,
                       text=True, input="\0".join(paths) + "\0")
    if r.returncode > 1:
        raise RuntimeError(r.stderr.strip())
    return {p for p in r.stdout.split("\0") if p}


def ignored(paths, root=ROOT, ref=None):
    """Paths .gitignore ignores (a path kept by a `!` line is not listed).

    With ``ref`` the rules are every .gitignore file of commit ``ref``, evaluated in a scratch repository, so neither
    the working tree's ignore files nor local excludes change the answer; without it the working tree decides."""
    if not paths:
        return set()
    if ref is None:
        return _check_ignore(paths, root)
    files = [p for p in git("ls-tree", "-r", "-z", "--name-only", ref, root=root).split("\0")
             if p == ".gitignore" or p.endswith("/.gitignore")]
    with tempfile.TemporaryDirectory(prefix="hygiene-ignore-") as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True, capture_output=True)
        for p in files:
            r = subprocess.run(["git", "show", f"{ref}:{p}"], cwd=root, capture_output=True, check=True)
            dest = Path(tmp) / p
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(r.stdout)
        return _check_ignore(paths, tmp)


def judge(new, ignored_set, what, lane_ok, allow=(), max_bytes=10 * MIB, depth_limit=7):
    """(failures, warnings) for added files; pure."""
    fails, warns = [], []
    new_tops = set()
    for path, size in new:
        if is_temp(path):
            fails.append(f"temp artifact added: {path}")
        if path in ignored_set:
            fails.append(f"ignored by .gitignore but added: {path} (if it is evidence to keep, add a `!{path}` line)")
        if size is not None and size > max_bytes and not (path in allow and lane_ok(path)):
            fails.append(f"large file added: {path} {mib(size)} > {mib(max_bytes)} (lane evidence passes when "
                         f"{ALLOW_FILE} lists it)")
        top = path.split("/")[0]
        if "/" not in path and path not in what:
            fails.append(f"new root file not described in scripts/repo_tree.py WHAT: {path}")
        elif "/" in path and top not in what and top not in new_tops:
            new_tops.add(top)
            fails.append(f"new root folder not described in scripts/repo_tree.py WHAT: {top}/ (first added file: "
                         f"{path})")
        if depth(path) >= depth_limit:
            warns.append(f"deep path added (depth {depth(path)}): {path}")
    return fails, warns


def run_check(base=None, head=None, root=ROOT, what=None, allow=(), max_mib=10.0, depth_limit=7):
    new = added(base, head, root)
    ref = None if base is None else (head or "HEAD")
    lanes = {}

    def lane_ok(p):
        lane = "/".join(p.split("/")[:2])
        if lane not in lanes:
            lanes[lane] = lane_info(root, lane, ref)
        return bool(lane_reasons(p, lanes))
    return judge(new, ignored([p for p, _ in new], root, ref), repo_tree.WHAT if what is None else what, lane_ok,
                 set(allow) | allow_file(base, head, root), int(max_mib * MIB), depth_limit)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    au = sub.add_parser("audit")
    au.add_argument("--json")
    au.add_argument("--md")
    au.add_argument("--large-mib", type=float, default=5.0)
    au.add_argument("--depth", type=int, default=7)
    ch = sub.add_parser("check")
    ch.add_argument("base", nargs="?")
    ch.add_argument("head", nargs="?")
    ch.add_argument("--max-mib", type=float, default=10.0)
    ch.add_argument("--depth", type=int, default=7)
    ch.add_argument("--allow", action="append", default=[])
    a = ap.parse_args(argv)
    if a.cmd == "audit":
        return run_audit(a)
    if a.base == frozen_inputs_check.NULL_SHA:
        return 0
    allow = set(a.allow) | set(os.environ.get("HYGIENE_ALLOW", "").split())
    fails, warns = run_check(a.base, a.head, allow=allow, max_mib=a.max_mib, depth_limit=a.depth)
    for w in warns:
        print(f"warning: {w}")
    if not fails:
        print("repo hygiene check: no new temp, ignored, oversized or undescribed root file or folder")
        return 0
    print("repo hygiene check FAILED:")
    print("\n".join(f"  {f}" for f in fails))
    return 1


if __name__ == "__main__":
    sys.exit(main())
