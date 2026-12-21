"""Shared guard rails for the Track C lane runners (R700 c_maker_lat_v1, R701 c_leadlag_v1, R702 c_zerofee_hedge_v1).

Each runner is a frozen entry point whose constants (grid, gates, fees, days, seeds) are the PREREG's. The analysis
code lives in an implementation module written after the freeze but before any statistic, and it is locked before
the first run:

1. `lock_impl(lane_dir, impl_paths)` writes <lane>/IMPL.sha256 (one "<sha256>  <path>" line per file). It refuses to
   overwrite an existing lock: a changed implementation after the lock is a new lane.
2. `check_impl(lane_dir)` is called by `run`. It raises unless IMPL.sha256 exists, is tracked by git with no
   uncommitted change, and every listed file matches its hash and is itself committed. So the implementation that
   produces a statistic is the one committed before it.
3. `verify_files(prov_json, rel_paths)` checks every data file a run reads against the sha256 its provenance manifest
   recorded at download time (status ok), so the data cannot change under a frozen lane.

No statistic of market data is computed here.
"""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class LaneError(Exception):
    pass


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _git(*args, root=ROOT):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def committed(rel, root=ROOT):
    """True when rel is tracked and has no staged or unstaged change against HEAD."""
    if _git("ls-files", "--error-unmatch", rel, root=root).returncode != 0:
        return False
    return _git("diff", "--quiet", "HEAD", "--", rel, root=root).returncode == 0


def lock_impl(lane_dir, impl_paths, root=ROOT):
    """Write <lane_dir>/IMPL.sha256 for the implementation files (paths relative to root). Never overwrites."""
    lane_dir = Path(root) / lane_dir
    side = lane_dir / "IMPL.sha256"
    if side.exists():
        raise LaneError(f"{side} exists: the implementation is already locked; a change is a new lane")
    lines = []
    for rel in impl_paths:
        p = Path(root) / rel
        if not p.is_file():
            raise LaneError(f"{rel} missing")
        lines.append(f"{sha256(p)}  {rel}")
    side.write_text("\n".join(lines) + "\n")
    return lines


def check_impl(lane_dir, root=ROOT, require_git=True):
    """Raise unless the lock exists, matches every file, and (require_git) the lock and the files are committed."""
    lane_dir = Path(root) / lane_dir
    side = lane_dir / "IMPL.sha256"
    if not side.exists():
        raise LaneError(f"{side} missing: lock and commit the implementation before any run")
    out = []
    for line in side.read_text().splitlines():
        if not line.strip():
            continue
        want, rel = line.split(None, 1)
        p = Path(root) / rel
        if not p.is_file() or sha256(p) != want:
            raise LaneError(f"{rel} does not match its locked hash")
        if require_git and not committed(rel, root):
            raise LaneError(f"{rel} is not committed as locked")
        out.append((rel, want))
    if require_git and not committed(str(side.relative_to(root)), root):
        raise LaneError(f"{side} is not committed")
    return out


def verify_files(prov_json, rel_paths, root=ROOT, check_sha=True):
    """Check each data file against its provenance record (status ok, same bytes, same sha256).
    Returns {rel: sha256}. Raises on the first file that is missing, not ok, or changed."""
    doc = json.loads((Path(root) / prov_json).read_text())
    files = doc["files"]
    out = {}
    for rel in rel_paths:
        rec = files.get(rel)
        if not rec or rec.get("status") != "ok":
            raise LaneError(f"{rel}: no ok record in {prov_json}")
        p = Path(root) / rel
        if not p.is_file() or p.stat().st_size != rec["bytes"]:
            raise LaneError(f"{rel}: missing or size differs from {prov_json}")
        if check_sha and sha256(p) != rec["sha256"]:
            raise LaneError(f"{rel}: sha256 differs from {prov_json}")
        out[rel] = rec["sha256"]
    return out


def ok_files(prov_json, root=ROOT):
    """Relative paths with status ok in a provenance manifest, sorted."""
    doc = json.loads((Path(root) / prov_json).read_text())
    return sorted(k for k, v in doc["files"].items() if v.get("status") == "ok")
