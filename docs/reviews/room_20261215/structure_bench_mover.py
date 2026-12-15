"""Move files with git mv and fix every reference: relative Markdown links (resolved from each file's original place)
and full-path strings in other text files. Never edits a pinned, append-only or PREREG file. usage: mover.py S [--do]"""
import os, re, subprocess, sys
from pathlib import Path
from urllib.parse import quote, unquote
ROOT = Path(os.environ["MOVER_ROOT"]); S = Path(sys.argv[1]); DO = "--do" in sys.argv; STALE_OK = "--stale-ok" in sys.argv
sys.path.insert(0, str(S)); 
import json as _j
M = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
tracked = [f for f in subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout.decode().split("\0") if f]
for new in M.values():
    assert not (ROOT / new).exists(), new
sys.path.insert(0, str(ROOT / "scripts")); import frozen_inputs_check as fic
pins = set(fic.frozen_map([(ROOT / p).read_text(errors="ignore") for p in tracked if p.endswith("PREREG.md")], set(tracked)))
APPEND = {"docs/LESSONS.md", "docs/OWNER_LEDGER.md", "docs/GATES_ADDENDA.md", "registry/rounds.csv", "registry/forecasts.csv",
          "docs/reviews/room_20261125/label_caveats.md"}
GENERATED = {"scripts/README.md", "experiments/README.md", "lab/README.md", "docs/guides/CARTE.fr.md"}
def protected(f):
    return f in pins or f in APPEND or f.endswith("PREREG.md") or f.endswith(".sha256")
orig = set(tracked)
origdirs = {str(Path(f).parent) for f in tracked} | {str(p) for f in tracked for p in Path(f).parents}
TEXT = {".md", ".py", ".csv", ".json", ".yml", ".yaml", ".ts", ".txt", ".html", ".js", ".toml", ".jsonc"}
cands = [f for f in tracked if Path(f).suffix in TEXT and not (set(Path(f).parts) & {"journal", "reserved", "paper_ledger"})
         and (not f.startswith("experiments/") or Path(f).name in {"FINDINGS.md", "README.md", "DRAFT.md", "PREREG.md"})
         and f not in GENERATED]
LINK = re.compile(r"(\]\()(<[^>]+>|[^)\s]+)(\))")
def fix_links(text, f0, f1):
    d0, d1 = os.path.dirname(f0), os.path.dirname(f1)
    def sub(m):
        raw = m.group(2); angle = raw.startswith("<")
        t = raw[1:-1] if angle else raw
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", t) or t.startswith(("#", "/")):
            return m.group(0)
        path, _, anchor = t.partition("#")
        if not path:
            return m.group(0)
        tgt = os.path.normpath(os.path.join(d0, unquote(path)))
        if tgt not in orig and tgt not in origdirs:
            return m.group(0)                      # was broken before: leave it
        new_tgt = M.get(tgt, tgt)
        if new_tgt == tgt and d0 == d1:
            return m.group(0)
        rel = os.path.relpath(new_tgt, d1 or ".")
        if path.endswith("/") and not rel.endswith("/"):
            rel += "/"
        if not angle and ("%20" in path or " " in rel):
            rel = quote(rel)
        new = rel + ("#" + anchor if anchor else "")
        return m.group(1) + (f"<{new}>" if angle else new) + m.group(3)
    return LINK.sub(sub, text)
full = sorted(((o, n) for o, n in M.items()), key=lambda x: -len(x[0]))
edits, blocked, stale = {}, [], []
for f in cands:
    try:
        text = (ROOT / f).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        continue
    f1 = M.get(f, f)
    new = fix_links(text, f, f1) if f.endswith(".md") else text
    for o, n in full:
        if o in new:
            new = new.replace(o, n)
    if new != text or f1 != f:
        if new != text and protected(f):
            if STALE_OK and f.endswith(".md") and f1 == f:
                stale.extend((f, o) for o, n in full if o in text or any(os.path.normpath(os.path.join(os.path.dirname(f), unquote(m.group(2).strip("<>").partition("#")[0]))) == o for m in LINK.finditer(text)))
                continue
            blocked.append(f)
        edits[f] = (f1, new, new != text)
open(S / "stale.txt", "w").write("".join(f"{a}\t{b}\n" for a, b in sorted(set(stale))))
print(len(M), "moves;", len(set(stale)), "stale refs kept in protected .md;", sum(1 for v in edits.values() if v[2]), "files edited;", "blocked:", blocked)
if blocked:
    sys.exit(1)
if DO:
    for o, n in M.items():
        (ROOT / n).parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "mv", o, n], cwd=ROOT, check=True)
    for f, (f1, new, changed) in edits.items():
        if changed:
            (ROOT / f1).write_text(new, encoding="utf-8")
    print("done")
