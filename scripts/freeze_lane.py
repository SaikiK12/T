"""Freeze a lane's page: run its tests, check its page's registry line, then write inputs.json and PREREG.sha256. Nothing is written if one test fails (R1403 was frozen on a failing test and had to be withdrawn, unread; L156).

usage: python scripts/freeze_lane.py experiments/<lane> <input file>... (a file under tests/ is run first; the page's results/ files are added by themselves)"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_research_integrity import _ANY_ID, _META, _META_ID, _PARENTS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def registry_id(text):
    """The page's one valid registry id, or None: the checker's own reading of the head line."""
    found = _META.findall(text)
    m = _META_ID.fullmatch(found[0].strip()) if len(found) == 1 else None
    return None if m is None or (m["family"] and _ANY_ID.search(_PARENTS.sub("", m["family"]))) else m["id"]


def freeze(lane, files, root=ROOT, run=subprocess.run):
    lane = root / lane
    if (lane / "PREREG.sha256").exists():
        sys.exit("already frozen: a change is a new lane")
    rid = registry_id((lane / "PREREG.md").read_text())
    if rid is None:
        sys.exit("the page's registry line is not valid: '- **Registry id:** R…. **Family:** …. **Method:** M… (parents …).'")
    tests = [f for f in files if f.startswith("tests/")]
    if not tests:
        sys.exit("name the runner's test file")
    for f in tests:
        if run([sys.executable, "-m", "unittest", f.removesuffix(".py").replace("/", ".")], cwd=root).returncode:
            sys.exit(f"{f} fails: nothing is frozen")
    names = [*files, *sorted(str(p.relative_to(root)) for p in (lane / "results").glob("*") if p.is_file())]
    (lane / "inputs.json").write_text(json.dumps({n: sha(root / n) for n in names}, indent=1) + "\n")
    digest = sha(lane / "PREREG.md")
    (lane / "PREREG.sha256").write_text(f"{digest}  PREREG.md\n")
    return rid, digest, names


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    print(*freeze(sys.argv[1].rstrip("/"), sys.argv[2:]))
