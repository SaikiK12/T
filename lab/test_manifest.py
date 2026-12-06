"""Global research test manifest: validate, plan, execute and aggregate.

This is a separate orchestration layer over the existing frozen lanes. It does
not register rounds, edit journals, place orders, fetch market data or change a
frozen verdict. The manifest is declarative; the registry, PREREGs, provenance
manifests and native lane results remain authoritative.

Safety model:
- synthetic/none entries are the only entries allowed in the synthetic and fast
  profiles, so pull-request CI cannot read market data;
- real/mixed entries require an explicit allow_real_data flag, a frozen PREREG,
  a registry row, and every declared data path;
- real entries with provenance manifests are verified against every file in the
  referenced data folder before execution;
- receipts are written outside the lane by default, with exclusive creation, and
  the registry is never appended or edited by this module;
- DONE lanes are frozen evidence and are never re-run (SKIPPED);
- child processes get an allowlisted environment and their own process group,
  which is terminated (SIGTERM, then SIGKILL) on every exit path;
- inputs are verified before the run and again after a successful exit.

Reserved-read rule: a reserved token only counts when it stands alone on a
PREREG metadata line, either bare (`RESERVED-2020-READ`) or after the prefix
`- **Reserved token:** `. A token mentioned inside prose does not count.

The public entry points are load_manifest, validate_manifest, plan_manifest,
verify_entry, run_entries, build_report and write_report.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

from lab import prereg, registry, runtime

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ("synthetic", "fast", "full", "real")
DATA_MODES = ("none", "synthetic", "real", "mixed")
DATA_CLASSES = ("REFETCH", "DERIVED", "RECORDED", "LICENSED", "SCRATCH")
RESOURCE_CLASSES = ("synthetic", "cpu_light", "cpu_heavy", "gpu", "network", "forward_writer")
RUNNER_KINDS = ("unittest", "qx_legacy", "qx_verified", "python")
ADAPTERS = ("none", "qx_report", "decision_json", "verdict_json", "receipt")
RESERVED_TOKENS = ("RESERVED-2020-READ", "RESERVED-GATE-READ", "RESERVED-VENUE-READ")
ENV_ALLOW = {"OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "CARGO_BUILD_JOBS", "PYTHONHASHSEED"}
# The only variables a child inherits from the parent process (M-11). Everything
# else (PYTHON*, LD_*, GIT_*, tokens, ACTIONS_*) is dropped.
CHILD_ENV_INHERIT = ("PATH", "HOME", "LANG", "LC_ALL", "VIRTUAL_ENV", "TMPDIR", "SYSTEMROOT")
HOLDOUT_START = date(2025, 7, 1)  # lab.config / lab.research: holdout is day >= this date
MAX_SHARD_MINUTES = 350
FUTURE_SKEW_SECONDS = 300
# Process-group grace periods in seconds (module-level so tests can shorten them).
GRACE_LEFTOVER = 5.0
GRACE_TIMEOUT = 5.0
GRACE_INTERRUPT = 10.0
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z")
_RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z")
_RID = re.compile(r"R[0-9]+\Z")
_SHA = re.compile(r"[0-9a-f]{64}\Z")
_TARGET = re.compile(r"tests(?:\.[A-Za-z_][A-Za-z0-9_]*)+\Z")
_RESOURCE_RANK = {name: i for i, name in enumerate(RESOURCE_CLASSES)}


class ManifestError(ValueError):
    """The manifest or one of its declared inputs is invalid."""


class PolicyError(ManifestError):
    """The requested profile is not allowed to execute this entry."""


@dataclass(frozen=True)
class Entry:
    id: str
    profiles: tuple[str, ...]
    runner: dict
    data: dict
    resource_class: str
    timeout_seconds: float
    depends_on: tuple[str, ...] = ()
    path: str | None = None
    registry_id: str | None = None
    inputs: dict = field(default_factory=dict)
    result: dict = field(default_factory=dict)
    expected_trials: int | None = None
    notes: str = ""

    def public(self):
        return {
            "id": self.id,
            "path": self.path,
            "registry_id": self.registry_id,
            "profiles": list(self.profiles),
            "runner": self.runner,
            "data": self.data,
            "resource_class": self.resource_class,
            "timeout_seconds": self.timeout_seconds,
            "depends_on": list(self.depends_on),
            "result": self.result,
            "expected_trials": self.expected_trials,
            "notes": self.notes,
        }


@dataclass(frozen=True)
class Manifest:
    path: str
    sha256: str
    defaults: dict
    entries: tuple[Entry, ...]


def _require(condition, message):
    if not condition:
        raise ManifestError(message)


def _safe_rel(root, value, label, *, must_exist=False, directory=False):
    """Return a root-relative path, rejecting traversal, absolute paths and symlinks."""
    if not isinstance(value, str) or not value or "\x00" in value or "\\" in value:
        raise ManifestError(f"{label} must be a nonempty repository-relative path")
    rel = Path(value)
    if not rel.parts:
        raise ManifestError(f"{label} must name a path below the repository root: {value!r}")
    if rel.is_absolute() or ".." in rel.parts or value.startswith("~"):
        raise ManifestError(f"{label} leaves the repository: {value}")
    root = Path(root).resolve()
    path = root / rel
    cursor = path
    while True:
        if cursor.is_symlink():
            raise ManifestError(f"{label} contains a symlink: {value}")
        if cursor == root or cursor == cursor.parent:
            break
        cursor = cursor.parent
    try:
        path.resolve().relative_to(root)
    except (OSError, ValueError) as exc:
        raise ManifestError(f"{label} leaves the repository: {value}") from exc
    if must_exist and not path.exists():
        raise ManifestError(f"{label} is missing: {value}")
    if directory and path.exists() and not path.is_dir():
        raise ManifestError(f"{label} is not a directory: {value}")
    return path


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _validate_defaults(raw):
    if raw is None:
        raw = {}
    _require(isinstance(raw, dict), "defaults must be an object")
    unknown = set(raw) - {"timeout_seconds", "resource_class", "env"}
    _require(not unknown, f"defaults has unknown fields {sorted(unknown)}")
    timeout = raw.get("timeout_seconds", 900)
    _require(isinstance(timeout, (int, float)) and not isinstance(timeout, bool)
             and math.isfinite(timeout) and 0 < timeout <= 86400, "defaults.timeout_seconds must be in (0, 86400]")
    resource = raw.get("resource_class", "cpu_light")
    _require(resource in RESOURCE_CLASSES, f"defaults.resource_class must be one of {RESOURCE_CLASSES}")
    env = raw.get("env", {})
    _require(isinstance(env, dict), "defaults.env must be an object")
    for key, value in env.items():
        _require(key in ENV_ALLOW, f"defaults.env key is not allowed: {key}")
        _require(isinstance(value, str), f"defaults.env.{key} must be a string")
    return {"timeout_seconds": float(timeout), "resource_class": resource, "env": dict(env)}


def _validate_data(raw, entry_id, root):
    _require(isinstance(raw, dict), f"{entry_id}: data must be an object")
    unknown = set(raw) - {"mode", "needs", "read_window", "holdout", "reserved_tokens"}
    _require(not unknown, f"{entry_id}: data has unknown fields {sorted(unknown)}")
    mode = raw.get("mode")
    _require(mode in DATA_MODES, f"{entry_id}: data.mode must be one of {DATA_MODES}")
    needs = raw.get("needs", [])
    _require(isinstance(needs, list), f"{entry_id}: data.needs must be a list")
    if mode in ("real", "mixed"):
        _require(bool(needs), f"{entry_id}: real/mixed data needs at least one data path")
    clean_needs = []
    for i, need in enumerate(needs):
        _require(isinstance(need, dict), f"{entry_id}: data.needs[{i}] must be an object")
        _require(set(need) <= {"path", "class", "provenance", "provenance_sha256"},
                 f"{entry_id}: data.needs[{i}] has unknown fields")
        path = need.get("path")
        _safe_rel(root, path, f"{entry_id}: data.needs[{i}].path")
        klass = need.get("class")
        _require(klass in DATA_CLASSES, f"{entry_id}: data.needs[{i}].class must be one of {DATA_CLASSES}")
        item = {"path": Path(path).as_posix(), "class": klass}
        provenance = need.get("provenance")
        if provenance is not None:
            _require(isinstance(provenance, str) and provenance.endswith(".json"),
                     f"{entry_id}: provenance must be a JSON path")
            _safe_rel(root, provenance, f"{entry_id}: data.needs[{i}].provenance", must_exist=True)
            item["provenance"] = Path(provenance).as_posix()
            psha = need.get("provenance_sha256")
            if psha is not None:
                _require(isinstance(psha, str) and _SHA.fullmatch(psha) is not None,
                         f"{entry_id}: provenance_sha256 must be 64 lowercase hex characters")
                item["provenance_sha256"] = psha
        clean_needs.append(item)
    window = raw.get("read_window")
    clean_window = None
    if window is not None:
        _require(isinstance(window, dict) and set(window) <= {"start", "end"},
                 f"{entry_id}: read_window must have start/end")
        try:
            start = date.fromisoformat(window["start"])
            end = date.fromisoformat(window["end"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ManifestError(f"{entry_id}: read_window needs ISO start and end dates") from exc
        _require(start <= end, f"{entry_id}: read_window start is after end")
        clean_window = {"start": start.isoformat(), "end": end.isoformat()}
    holdout = raw.get("holdout", {})
    _require(isinstance(holdout, dict) and set(holdout) <= {"read", "one_shot", "spent_marker"},
             f"{entry_id}: holdout has unknown fields")
    _require(isinstance(holdout.get("read", False), bool) and isinstance(holdout.get("one_shot", False), bool),
             f"{entry_id}: holdout.read and holdout.one_shot must be booleans")
    clean_holdout = {"read": holdout.get("read", False), "one_shot": holdout.get("one_shot", False)}
    if holdout.get("spent_marker") is not None:
        marker = holdout["spent_marker"]
        _safe_rel(root, marker, f"{entry_id}: holdout.spent_marker")
        clean_holdout["spent_marker"] = Path(marker).as_posix()
    tokens = raw.get("reserved_tokens", [])
    _require(isinstance(tokens, list) and all(t in RESERVED_TOKENS for t in tokens),
             f"{entry_id}: reserved_tokens must be a subset of {RESERVED_TOKENS}")
    if mode in ("real", "mixed"):
        _require(clean_window is not None, f"{entry_id}: real/mixed data needs a read_window")
    return {"mode": mode, "needs": clean_needs, "read_window": clean_window,
            "holdout": clean_holdout, "reserved_tokens": list(tokens)}


def _validate_inputs(raw, entry_id, root, runner_kind, path):
    if raw is None:
        raw = {}
    _require(isinstance(raw, dict), f"{entry_id}: inputs must be an object")
    unknown = set(raw) - {"prereg", "prereg_sha256", "manifest", "manifest_sha256", "files", "require_committed"}
    _require(not unknown, f"{entry_id}: inputs has unknown fields {sorted(unknown)}")
    clean = {"require_committed": raw.get("require_committed", False)}
    _require(isinstance(clean["require_committed"], bool), f"{entry_id}: inputs.require_committed must be a boolean")
    prereg_rel = raw.get("prereg")
    if prereg_rel is not None:
        _safe_rel(root, prereg_rel, f"{entry_id}: inputs.prereg", must_exist=True)
        clean["prereg"] = Path(prereg_rel).as_posix()
        psha = raw.get("prereg_sha256")
        if psha is not None:
            _require(isinstance(psha, str) and _SHA.fullmatch(psha) is not None,
                     f"{entry_id}: inputs.prereg_sha256 must be 64 lowercase hex characters")
            clean["prereg_sha256"] = psha
    manifest_rel = raw.get("manifest")
    if manifest_rel is not None:
        _safe_rel(root, manifest_rel, f"{entry_id}: inputs.manifest", must_exist=True)
        clean["manifest"] = Path(manifest_rel).as_posix()
        msha = raw.get("manifest_sha256")
        if msha is not None:
            _require(isinstance(msha, str) and _SHA.fullmatch(msha) is not None,
                     f"{entry_id}: inputs.manifest_sha256 must be 64 lowercase hex characters")
            clean["manifest_sha256"] = msha
    files = raw.get("files", [])
    _require(isinstance(files, list), f"{entry_id}: inputs.files must be a list")
    clean_files = []
    for i, item in enumerate(files):
        _require(isinstance(item, dict) and set(item) <= {"path", "sha256"},
                 f"{entry_id}: inputs.files[{i}] must have path and sha256")
        rel = item.get("path")
        _safe_rel(root, rel, f"{entry_id}: inputs.files[{i}].path", must_exist=True)
        digest = item.get("sha256")
        _require(isinstance(digest, str) and _SHA.fullmatch(digest) is not None,
                 f"{entry_id}: inputs.files[{i}].sha256 must be 64 lowercase hex characters")
        clean_files.append({"path": Path(rel).as_posix(), "sha256": digest})
    clean["files"] = clean_files
    if runner_kind in ("qx_legacy", "qx_verified"):
        _require(clean.get("prereg") == f"{path}/PREREG.md",
                 f"{entry_id}: qx inputs.prereg must be {path}/PREREG.md")
    if runner_kind == "unittest":
        _require(not clean.get("prereg") and not clean.get("manifest") and not clean_files,
                 f"{entry_id}: unittest entries cannot declare research inputs")
    return clean


def _validate_runner(raw, entry_id, root):
    _require(isinstance(raw, dict), f"{entry_id}: runner must be an object")
    kind = raw.get("kind")
    _require(kind in RUNNER_KINDS, f"{entry_id}: runner.kind must be one of {RUNNER_KINDS}")
    _require(raw.get("register", False) is False, f"{entry_id}: the global runner never registers rounds")
    allowed = {"kind", "register", "target", "argv"}
    _require(set(raw) <= allowed, f"{entry_id}: runner has unknown fields {sorted(set(raw) - allowed)}")
    clean = {"kind": kind, "register": False}
    if kind == "unittest":
        target = raw.get("target")
        _require(isinstance(target, str) and _TARGET.fullmatch(target) is not None,
                 f"{entry_id}: unittest runner needs a tests.* target")
        clean["target"] = target
    elif kind == "python":
        argv = raw.get("argv")
        _require(isinstance(argv, list) and argv and all(isinstance(x, str) and x and "\x00" not in x for x in argv),
                 f"{entry_id}: python runner needs a nonempty argv list")
        clean["argv"] = list(argv)
    return clean


def _validate_result(raw, entry_id, root, runner_kind, path):
    if raw is None:
        raw = {}
    _require(isinstance(raw, dict), f"{entry_id}: result must be an object")
    _require(set(raw) <= {"adapter", "path"}, f"{entry_id}: result has unknown fields")
    adapter = raw.get("adapter")
    if adapter is None:
        adapter = "qx_report" if runner_kind in ("qx_legacy", "qx_verified") else "none"
    _require(adapter in ADAPTERS, f"{entry_id}: result.adapter must be one of {ADAPTERS}")
    clean = {"adapter": adapter}
    result_path = raw.get("path")
    if result_path is None and adapter == "qx_report":
        result_path = f"{path}/results/report.json"
    if result_path is not None:
        _safe_rel(root, result_path, f"{entry_id}: result.path")
        clean["path"] = Path(result_path).as_posix()
    if adapter != "none":
        _require(result_path is not None, f"{entry_id}: result.path is required for adapter {adapter}")
    return clean


def _validate_entry(raw, root, defaults):
    _require(isinstance(raw, dict), "each manifest entry must be an object")
    allowed = {"id", "title", "path", "registry_id", "profiles", "runner", "inputs", "data",
               "resource_class", "timeout_seconds", "depends_on", "result", "expected_trials", "notes"}
    _require(set(raw) <= allowed, f"entry has unknown fields {sorted(set(raw) - allowed)}")
    entry_id = raw.get("id")
    _require(isinstance(entry_id, str) and _ID.fullmatch(entry_id) is not None,
             "entry id must be 1-80 letters, digits, underscores or hyphens")
    profiles = raw.get("profiles")
    _require(isinstance(profiles, list) and profiles and all(p in PROFILES for p in profiles),
             f"{entry_id}: profiles must be a nonempty subset of {PROFILES}")
    runner = _validate_runner(raw.get("runner"), entry_id, root)
    path = raw.get("path")
    if path is not None:
        _safe_rel(root, path, f"{entry_id}: path", directory=True)
        path = Path(path).as_posix()
    if runner["kind"] == "unittest":
        _require(path is None, f"{entry_id}: unittest entries must not declare a lane path")
    else:
        _require(path is not None, f"{entry_id}: runner {runner['kind']} needs a lane path")
    registry_id = raw.get("registry_id")
    if registry_id is not None:
        _require(isinstance(registry_id, str) and _RID.fullmatch(registry_id) is not None,
                 f"{entry_id}: registry_id must be R followed by digits")
        _require(path is not None, f"{entry_id}: registry_id requires a lane path")
    data = _validate_data(raw.get("data"), entry_id, root)
    if data["mode"] in ("none", "synthetic"):
        _require("real" not in profiles, f"{entry_id}: synthetic/none data cannot be in the real profile")
    else:
        _require("real" in profiles or "full" in profiles,
                 f"{entry_id}: real/mixed data needs the real or full profile")
        _require(registry_id is not None, f"{entry_id}: real/mixed data needs a registry_id")
    if "synthetic" in profiles or "fast" in profiles:
        _require(data["mode"] in ("none", "synthetic"),
                 f"{entry_id}: synthetic/fast profiles cannot declare real data")
        _require(runner["kind"] == "unittest",
                 f"{entry_id}: synthetic/fast profiles allow only the unittest runner, not {runner['kind']}")
    resource = raw.get("resource_class", defaults["resource_class"])
    _require(resource in RESOURCE_CLASSES, f"{entry_id}: invalid resource_class {resource!r}")
    if "fast" in profiles:
        _require(resource in ("synthetic", "cpu_light"), f"{entry_id}: fast profile needs a light resource class")
    timeout = raw.get("timeout_seconds", defaults["timeout_seconds"])
    _require(isinstance(timeout, (int, float)) and not isinstance(timeout, bool)
             and math.isfinite(timeout) and 0 < timeout <= 86400,
             f"{entry_id}: timeout_seconds must be in (0, 86400]")
    depends_on = raw.get("depends_on", [])
    _require(isinstance(depends_on, list) and all(isinstance(x, str) and _ID.fullmatch(x) for x in depends_on),
             f"{entry_id}: depends_on must be a list of entry ids")
    _require(entry_id not in depends_on, f"{entry_id}: an entry cannot depend on itself")
    expected_trials = raw.get("expected_trials")
    if expected_trials is not None:
        _require(isinstance(expected_trials, int) and not isinstance(expected_trials, bool) and expected_trials >= 0,
                 f"{entry_id}: expected_trials must be a nonnegative integer")
    notes = raw.get("notes", "")
    _require(isinstance(notes, str), f"{entry_id}: notes must be a string")
    inputs = _validate_inputs(raw.get("inputs"), entry_id, root, runner["kind"], path)
    if data["mode"] in ("real", "mixed"):
        _require(inputs.get("prereg"), f"{entry_id}: real/mixed data needs a frozen PREREG")
    result = _validate_result(raw.get("result"), entry_id, root, runner["kind"], path)
    return Entry(id=entry_id, profiles=tuple(profiles), runner=runner, data=data,
                 resource_class=resource, timeout_seconds=float(timeout),
                 depends_on=tuple(depends_on), path=path, registry_id=registry_id,
                 inputs=inputs, result=result, expected_trials=expected_trials, notes=notes)


def validate_manifest(data, root=ROOT, *, check_files=True):
    """Validate a manifest object and return its entries. Never opens market data."""
    root = Path(root).resolve()
    _require(isinstance(data, dict), "manifest must be an object")
    _require(set(data) <= {"schema_version", "description", "defaults", "entries"},
             "manifest has unknown top-level fields")
    _require(data.get("schema_version") == 1, "manifest schema_version must be 1")
    _require(isinstance(data.get("entries"), list) and data["entries"],
             "manifest entries must be a nonempty list")
    _require(len(data["entries"]) <= 512, "manifest cannot exceed 512 entries")
    defaults = _validate_defaults(data.get("defaults"))
    entries = tuple(_validate_entry(raw, root, defaults) for raw in data["entries"])
    by_id = {entry.id: entry for entry in entries}
    _require(len(by_id) == len(entries), "manifest entry ids must be unique")
    for entry in entries:
        for dep in entry.depends_on:
            _require(dep in by_id, f"{entry.id}: unknown dependency {dep}")
    # Cycle check over the whole manifest, not only one profile.
    visiting, done = set(), set()

    def visit(entry):
        if entry.id in done:
            return
        _require(entry.id not in visiting, f"dependency cycle at {entry.id}")
        visiting.add(entry.id)
        for dep in entry.depends_on:
            visit(by_id[dep])
        visiting.remove(entry.id)
        done.add(entry.id)

    for entry in entries:
        visit(entry)
    return entries


def load_manifest(path=None, root=ROOT):
    """Load and validate a manifest. `path` may be absolute inside root or root-relative."""
    root = Path(root).resolve()
    if path is None:
        path = root / "research" / "test_manifest.json"
    else:
        path = Path(path)
        if not path.is_absolute():
            path = root / path
    try:
        path.resolve().relative_to(root)
    except (OSError, ValueError) as exc:
        raise ManifestError("manifest must be inside the repository") from exc
    if path.is_symlink() or not path.is_file():
        raise ManifestError(f"manifest is missing or unsafe: {path}")
    raw = path.read_bytes()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ManifestError(f"manifest is not valid JSON: {exc}") from exc
    entries = validate_manifest(data, root)
    return Manifest(path=str(path.relative_to(root)), sha256=hashlib.sha256(raw).hexdigest(),
                    defaults=data.get("defaults", {}), entries=entries)


def select_entries(manifest, profile):
    if profile not in PROFILES:
        raise ManifestError(f"profile must be one of {PROFILES}")
    selected = tuple(entry for entry in manifest.entries if profile in entry.profiles)
    ids = {entry.id for entry in selected}
    for entry in selected:
        for dep in entry.depends_on:
            if dep not in ids:
                raise ManifestError(f"{entry.id}: dependency {dep} is not in profile {profile}")
    return selected


def _topo_sort(entries):
    by_id = {entry.id: entry for entry in entries}
    done, order = set(), []

    def visit(entry):
        if entry.id in done:
            return
        done.add(entry.id)
        for dep in entry.depends_on:
            if dep in by_id:
                visit(by_id[dep])
        order.append(entry)

    for entry in sorted(entries, key=lambda e: e.id):
        visit(entry)
    return order


def order_entries(entries):
    """Stable topological order: keep the given order except that dependencies come first."""
    entries = tuple(entries)
    by_id = {entry.id: entry for entry in entries}
    done, order = set(), []

    def visit(entry):
        if entry.id in done:
            return
        done.add(entry.id)
        for dep in entry.depends_on:
            if dep in by_id:
                visit(by_id[dep])
        order.append(entry)

    for entry in entries:
        visit(entry)
    return tuple(order)


def require_dependency_order(entries):
    """Raise ManifestError unless every dependency is selected and listed before its dependent."""
    entries = tuple(entries)
    ids = [entry.id for entry in entries]
    if len(set(ids)) != len(ids):
        raise ManifestError("selection lists an entry more than once")
    selected, seen = set(ids), set()
    for entry in entries:
        for dep in entry.depends_on:
            if dep not in selected:
                raise ManifestError(f"{entry.id}: dependency {dep} is not in the selection")
            if dep not in seen:
                raise ManifestError(f"{entry.id}: dependency {dep} must be listed before it")
        seen.add(entry.id)


def shard_entries(entries, max_shards=256):
    """Group dependency-closed components into at most max_shards deterministic shards."""
    entries = tuple(entries)
    if not entries:
        return []
    _require(isinstance(max_shards, int) and 1 <= max_shards <= 256, "max_shards must be in [1, 256]")
    parent = {entry.id: entry.id for entry in entries}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for entry in entries:
        for dep in entry.depends_on:
            union(entry.id, dep)
    components = {}
    for entry in entries:
        components.setdefault(find(entry.id), []).append(entry)
    ordered_components = [_topo_sort(components[key]) for key in sorted(components, key=lambda k: min(e.id for e in components[k]))]
    if len(ordered_components) <= max_shards:
        buckets = [list(component) for component in ordered_components]
    else:
        buckets = [[] for _ in range(max_shards)]
        for i, component in enumerate(ordered_components):
            buckets[i % max_shards].extend(component)
    shards = []
    for i, bucket in enumerate(buckets, 1):
        ordered = _topo_sort(bucket)
        resource = max((entry.resource_class for entry in ordered), key=lambda name: _RESOURCE_RANK[name])
        timeout = sum(entry.timeout_seconds for entry in ordered)
        shards.append({
            "shard": f"shard-{i:03d}",
            "entries": [entry.id for entry in ordered],
            "entry_count": len(ordered),
            "resource_class": resource,
            "timeout_seconds": timeout,
            "needs_engine": any(entry.runner["kind"] in ("qx_legacy", "qx_verified") for entry in ordered),
        })
    return shards


def matrix_for(shards):
    include = []
    for shard in shards:
        minutes = max(1, int(math.ceil(shard["timeout_seconds"] / 60)) + 2)
        if minutes > MAX_SHARD_MINUTES:
            raise ManifestError(
                f"{shard['shard']}: summed entry timeouts need {minutes} minutes, above the "
                f"{MAX_SHARD_MINUTES}-minute job limit; lower the timeouts or split the dependency chain")
        include.append({
            "shard": shard["shard"],
            "entries": shard["entries"],
            "resource_class": shard["resource_class"],
            "timeout_seconds": shard["timeout_seconds"],
            "timeout_minutes": minutes,
            "needs_engine": shard["needs_engine"],
        })
    return {"include": include}


def missing_data(entry, root=ROOT):
    root = Path(root).resolve()
    missing = []
    for need in entry.data.get("needs", []):
        if not (root / need["path"]).exists():
            missing.append(need["path"])
    return missing


def plan_manifest(manifest, profile, root=ROOT, *, max_shards=256, max_parallel=4):
    _require(isinstance(max_parallel, int) and 1 <= max_parallel <= 256, "max_parallel must be in [1, 256]")
    entries = select_entries(manifest, profile)
    shards = shard_entries(entries, max_shards)
    public_entries = []
    for entry in entries:
        item = entry.public()
        item["missing_data"] = missing_data(entry, root)
        item["data_ready"] = not item["missing_data"]
        public_entries.append(item)
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "profile": profile,
        "manifest": {"path": manifest.path, "sha256": manifest.sha256},
        "entry_count": len(entries),
        "shard_count": len(shards),
        "max_parallel": max_parallel,
        "needs_engine": any(shard["needs_engine"] for shard in shards),
        "entries": public_entries,
        "shards": shards,
        "matrix": matrix_for(shards),
    }


def verify_data_manifest(root, relative, expected_sha256=None, folder=None):
    """Verify a docs/provenance manifest against every file in its data folder.

    When `folder` is given the manifest must describe exactly that folder, so a
    valid manifest for another folder cannot vouch for it.
    """
    from scripts import qx_run_verified
    root = Path(root).resolve()
    path = _safe_rel(root, relative, "data provenance", must_exist=True)
    if expected_sha256 is not None and runtime.digest(path) != expected_sha256:
        raise ManifestError(f"data provenance digest differs: {relative}")
    try:
        manifest = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"data provenance is unreadable: {relative}") from exc
    if folder is not None:
        declared = manifest.get("folder") if isinstance(manifest, dict) else None
        if not isinstance(declared, str) or declared != Path(folder).as_posix():
            raise ManifestError(
                f"data provenance {relative} describes {declared!r}, not {Path(folder).as_posix()}")
    return qx_run_verified._manifest_snapshot(root, path, manifest)


def _verify_input_manifest(root, relative, expected_sha256=None):
    root = Path(root).resolve()
    path = _safe_rel(root, relative, "input manifest", must_exist=True)
    digest = runtime.digest(path)
    if expected_sha256 is not None and digest != expected_sha256:
        raise ManifestError(f"input manifest digest differs: {relative}")
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"input manifest is unreadable: {relative}") from exc
    records = []
    if isinstance(data, dict) and isinstance(data.get("sha256"), dict):
        records = list(data["sha256"].items())
    elif isinstance(data, dict) and isinstance(data.get("files"), dict):
        records = list(data["files"].items())
    elif isinstance(data, dict) and isinstance(data.get("file_hashes"), list):
        for item in data["file_hashes"]:
            if isinstance(item, dict) and "path" in item and "sha256" in item:
                records.append((item["path"], item["sha256"]))
    elif isinstance(data, dict) and isinstance(data.get("files"), list):
        for item in data["files"]:
            if isinstance(item, dict) and "path" in item and "sha256" in item:
                records.append((item["path"], item["sha256"]))
    if not records:
        raise ManifestError(f"input manifest has no file hash map: {relative}")
    for rel, expected in records:
        file_path = _safe_rel(root, rel, "input manifest file", must_exist=True)
        if runtime.digest(file_path) != expected:
            raise ManifestError(f"input file differs from {relative}: {rel}")
    return {"manifest": relative, "manifest_sha256": digest, "files": len(records)}


def _git_committed(root, relative):
    """True when the working-tree bytes equal HEAD's bytes for a root-relative path."""
    root = Path(root).resolve()
    path = _safe_rel(root, relative, "committed input", must_exist=True)
    result = subprocess.run(["git", "-C", str(root), "show", f"HEAD:{Path(relative).as_posix()}"],
                            capture_output=True)
    return result.returncode == 0 and result.stdout == path.read_bytes()


def _has_reserved_token(text, token):
    """True when `token` stands alone on a metadata line, optionally after '- **Reserved token:**'."""
    pattern = (r"^[ \t]*(?:[-*][ \t]+)?(?:\*\*Reserved token:\*\*[ \t]*)?"
               + re.escape(token) + r"[ \t]*\r?$")
    return re.search(pattern, text, re.MULTILINE) is not None


def verify_entry(entry, root=ROOT, profile="synthetic", *, allow_real_data=False, post_run=False):
    """Fail-closed preflight for one entry. Returns READY, SKIPPED or BLOCKED.

    `post_run=True` repeats the integrity checks after a successful process exit.
    It skips the checks that a legitimate run may change (DONE status and the
    one-shot spent marker); everything about frozen inputs is checked again.
    """
    root = Path(root).resolve()
    result = {"id": entry.id, "status": "READY", "reason": None,
              "prereg_sha256": None, "input_manifest_sha256": None, "data": []}
    mode = entry.data["mode"]
    prereg_text = None
    prereg_rel = entry.inputs.get("prereg")
    if prereg_rel:
        try:
            prereg_path = _safe_rel(root, prereg_rel, "PREREG", must_exist=True)
            digest = prereg.verify(prereg_path)
            if entry.inputs.get("prereg_sha256") and digest != entry.inputs["prereg_sha256"]:
                raise ManifestError("PREREG digest differs from the manifest pin")
            result["prereg_sha256"] = digest
            prereg_text = prereg_path.read_text()
        except (OSError, ValueError, prereg.PreregError) as exc:
            # PreregError is not a ValueError; a missing/mismatched sidecar must
            # block the entry, not escape as an uncaught exception.
            result.update(status="BLOCKED", reason=f"PREREG verification failed: {exc}")
            return result
    if entry.registry_id:
        try:
            rows = registry.rows(root / "registry" / "rounds.csv")
        except (OSError, csv.Error) as exc:
            result.update(status="BLOCKED", reason=f"registry unreadable: {exc}")
            return result
        row = next((r for r in rows if r["id"] == entry.registry_id), None)
        if row is None:
            result.update(status="BLOCKED", reason=f"registry row {entry.registry_id} is absent")
            return result
        if entry.path and (row["path"] != entry.path or row["lane"] != Path(entry.path).name):
            result.update(status="BLOCKED", reason="registry path/lane differs from the manifest")
            return result
        if mode in ("real", "mixed") and not row["prereg_sha"]:
            result.update(status="BLOCKED", reason="registry row has no prereg_sha for a real-data entry")
            return result
        if row["prereg_sha"] and (not result["prereg_sha256"]
                                   or not result["prereg_sha256"].startswith(row["prereg_sha"])):
            result.update(status="BLOCKED", reason="registry prereg_sha differs from the frozen PREREG")
            return result
        if row["status"] == "DONE" and not post_run:
            result.update(status="SKIPPED", reason="lane is DONE: frozen results are never re-run")
            return result
    for item in entry.inputs.get("files", []):
        try:
            path = _safe_rel(root, item["path"], "frozen input", must_exist=True)
            if runtime.digest(path) != item["sha256"]:
                raise ManifestError(f"frozen input differs: {item['path']}")
        except (OSError, ValueError) as exc:
            result.update(status="BLOCKED", reason=str(exc))
            return result
    if entry.inputs.get("manifest"):
        try:
            result["input_manifest_sha256"] = _verify_input_manifest(
                root, entry.inputs["manifest"], entry.inputs.get("manifest_sha256"))
        except (OSError, ValueError) as exc:
            result.update(status="BLOCKED", reason=str(exc))
            return result
    if entry.inputs.get("require_committed"):
        paths = [entry.inputs.get("prereg"), entry.inputs.get("manifest")]
        paths += [item["path"] for item in entry.inputs.get("files", [])]
        for rel in filter(None, paths):
            try:
                committed = _git_committed(root, rel)
            except (OSError, ValueError) as exc:
                result.update(status="BLOCKED", reason=f"committed-input verification failed: {exc}")
                return result
            if not committed:
                result.update(status="BLOCKED", reason=f"frozen input is not committed at HEAD: {rel}")
                return result
    for need in entry.data.get("needs", []):
        try:
            _safe_rel(root, need["path"], "data need")
        except ValueError as exc:
            result.update(status="BLOCKED", reason=f"data path is unsafe: {exc}")
            return result
    if mode in ("real", "mixed"):
        if not allow_real_data:
            result.update(status="SKIPPED" if profile != "real" else "BLOCKED",
                          reason="real data requires --allow-real-data")
            return result
        absent = missing_data(entry, root)
        if absent:
            result.update(status="BLOCKED" if profile == "real" else "SKIPPED",
                          reason="missing data: " + ", ".join(absent))
            return result
    for need in entry.data.get("needs", []):
        if not need.get("provenance"):
            continue
        try:
            result["data"].append(verify_data_manifest(root, need["provenance"], need.get("provenance_sha256"),
                                                    folder=need["path"]))
        except (OSError, ValueError) as exc:
            result.update(status="BLOCKED", reason=f"data manifest verification failed: {exc}")
            return result
    window = entry.data.get("read_window")
    holdout = entry.data.get("holdout", {})
    if window:
        end = date.fromisoformat(window["end"])
        if end >= HOLDOUT_START and not holdout.get("read", False):
            result.update(status="BLOCKED", reason="read_window enters the 2025-07 holdout without holdout.read")
            return result
        if holdout.get("one_shot") and holdout.get("spent_marker") and not post_run:
            try:
                marker = _safe_rel(root, holdout["spent_marker"], "holdout.spent_marker")
            except (OSError, ValueError) as exc:
                result.update(status="BLOCKED", reason=f"holdout marker is unsafe: {exc}")
                return result
            if marker.exists():
                result.update(status="BLOCKED", reason=f"one-shot holdout marker exists: {holdout['spent_marker']}")
                return result
    reserved_needed = (window and date.fromisoformat(window["start"]) < date(2021, 1, 1)) or any(
        "reserved" in need["path"] for need in entry.data.get("needs", []))
    if reserved_needed:
        tokens = set(entry.data.get("reserved_tokens", []))
        if not tokens or prereg_text is None or any(not _has_reserved_token(prereg_text, token) for token in tokens):
            result.update(status="BLOCKED", reason="reserved read lacks a declared token in the frozen PREREG")
            return result
    if entry.runner["kind"] == "qx_verified":
        try:
            from scripts import qx_run_verified
            qx_run_verified.verify_build(root)
        except (OSError, ValueError) as exc:
            result.update(status="BLOCKED", reason=f"qx build verification failed: {exc}")
            return result
    elif entry.runner["kind"] == "qx_legacy":
        binary = root / "engine" / "target" / "release" / "qx"
        if not binary.is_file() or binary.is_symlink():
            result.update(status="BLOCKED", reason="qx binary is missing; build it once before parallel runs")
            return result
    return result


def entry_command(entry, root=ROOT):
    """The exact argv for an entry; never a shell string."""
    kind = entry.runner["kind"]
    if kind == "unittest":
        return [sys.executable, "-m", "unittest", entry.runner["target"]]
    if kind == "qx_legacy":
        return [sys.executable, "scripts/qx_run.py", entry.path]
    if kind == "qx_verified":
        return [sys.executable, "scripts/qx_run_verified.py", entry.path]
    if kind == "python":
        values = {"{python}": sys.executable, "{path}": entry.path, "{root}": str(Path(root).resolve())}
        command = []
        for arg in entry.runner["argv"]:
            for key, value in values.items():
                arg = arg.replace(key, value)
            command.append(arg)
        return command
    raise ManifestError(f"unknown runner kind {kind}")


def _clean(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    return value


def _costs_from_mapping(data):
    if not isinstance(data, dict):
        return None
    primary = data.get("primary") if isinstance(data.get("primary"), dict) else data
    for key, metric in (("ann_1x_pct", "ann_pct"), ("mean_1x_bp", "mean_bp"),
                        ("net_1x_bp_day", "net_bp_day"), ("ann_1x", "ann_pct"),
                        ("mean_1x", "mean_bp"), ("net_1x", "net_bp_day"), ("1x", "value")):
        if key in primary:
            if "t" in primary:
                t_value = primary["t"]
            elif "t_nw" in primary:
                t_value = primary["t_nw"]
            else:
                t_value = None
            return {"metric": metric, "top": {
                "label": primary.get("label"), "1x": primary.get(key),
                "2x": primary.get(key.replace("1x", "2x")),
                "3x": primary.get(key.replace("1x", "3x")),
                "t": t_value}}
    return None


def extract_result(entry, root=ROOT):
    """Normalize a lane's native result into a compact, JSON-safe receipt fragment.

    Raises ManifestError for an unreadable or wrongly shaped result file.
    """
    adapter = entry.result.get("adapter", "none")
    if adapter == "none":
        return {"native_verdict": None, "trials": entry.expected_trials, "costs": None,
                "result_path": None, "result_sha256": None}
    relative = entry.result.get("path")
    if not relative:
        raise ManifestError(f"{entry.id}: result path is missing")
    path = _safe_rel(root, relative, "result", must_exist=True)
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as exc:
        raise ManifestError(f"{entry.id}: result is unreadable: {relative}") from exc
    if not isinstance(data, dict):
        raise ManifestError(f"{entry.id}: result must be a JSON object: {relative}")
    digest = runtime.digest(path)
    native, trials, costs = None, entry.expected_trials, None
    if adapter == "qx_report":
        native = data.get("verdict")
        trials = data.get("trials", trials)
        if isinstance(data.get("strategies"), list):
            rows = []
            for strategy in data["strategies"]:
                if not isinstance(strategy, dict):
                    raise ManifestError(f"{entry.id}: result strategies must be objects: {relative}")
                stats = strategy.get("stats") or []
                if not isinstance(stats, list) or not all(isinstance(item, dict) for item in stats):
                    raise ManifestError(f"{entry.id}: result strategy stats must be a list of objects: {relative}")
                if len(stats) < 3:
                    continue
                metric = "ann_pct" if "ann_pct" in stats[0] else "mean_pct" if "mean_pct" in stats[0] else None
                if metric is None:
                    continue
                rows.append({"label": strategy.get("label"), "metric": metric,
                             "1x": stats[0].get(metric), "2x": stats[1].get(metric),
                             "3x": stats[2].get(metric),
                             "t": stats[0].get("t_nw", stats[0].get("t"))})
            if rows:
                costs = {"metric": rows[0]["metric"], "top": rows[0],
                         "survivors": data.get("survivors", [])}
        elif isinstance(data.get("results"), list):
            from scripts import qx_run
            try:
                verdict, fp = qx_run.factor_decision(data)
                native = verdict
                rows = [{"label": name, "metric": "net_bp_day", "1x": value["net_1x_bp_day"],
                         "2x": value["net_2x_bp_day"], "3x": value["net_3x_bp_day"],
                         "pass": value["pass"]} for name, value in sorted(fp.items())]
                if rows:
                    costs = {"metric": "net_bp_day", "top": rows[0],
                             "survivors": [name for name, value in sorted(fp.items()) if value["pass"]]}
            except (KeyError, TypeError, ValueError, AttributeError):
                pass
    elif adapter == "decision_json":
        native = data.get("verdict") or data.get("status")
        trials = data.get("trials", trials)
        costs = _costs_from_mapping(data)
    elif adapter == "verdict_json":
        native = data.get("verdict") or data.get("status")
        if native is None and "confirmed" in data:
            native = "CONFIRMED" if data["confirmed"] else "NULL"
        trials = data.get("trials", trials)
        costs = _costs_from_mapping(data)
    elif adapter == "receipt":
        native = data.get("native_verdict") or data.get("verdict")
        trials = data.get("trials", trials)
        costs = data.get("costs")
    return _clean({"native_verdict": native, "trials": trials, "costs": costs,
                   "result_path": relative, "result_sha256": digest})


def _base_receipt(entry, run_id, profile, status, *, reason=None, started_at=None, finished_at=None):
    return {
        "schema_version": 1,
        "run_id": run_id,
        "entry_id": entry.id,
        "registry_id": entry.registry_id,
        "lane": Path(entry.path).name if entry.path else None,
        "profile": profile,
        "runner": entry.runner,
        "resource_class": entry.resource_class,
        "timeout_seconds": entry.timeout_seconds,
        "status": status,
        "reason": reason,
        "started_at": started_at,
        "finished_at": finished_at,
        "data": entry.data,
        "native_verdict": None,
        "trials": entry.expected_trials,
        "costs": None,
        "result_path": entry.result.get("path"),
        "result_sha256": None,
    }


def _group_alive(pgid):
    """True while any non-zombie process is still in the process group."""
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    proc = Path("/proc")
    if not proc.is_dir():
        return True
    for stat in proc.glob("[0-9]*/stat"):
        try:
            text = stat.read_text()
            fields = text[text.rindex(")") + 2:].split()
        except (OSError, ValueError):
            continue
        if len(fields) > 2 and fields[0] != "Z" and fields[2] == str(pgid):
            return True
    return False


def _stop_group(pgid, grace):
    """SIGTERM a process group, wait up to `grace` seconds for it to empty, then SIGKILL it."""
    if not _group_alive(pgid):
        return
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return
    deadline = time.monotonic() + grace
    while time.monotonic() < deadline:
        if not _group_alive(pgid):
            return
        time.sleep(0.05)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _run_command(command, root, env, timeout, log_path):
    """Run one isolated process group; never use a shell.

    The group is always cleaned up: leftovers after a normal exit, SIGTERM then
    SIGKILL after a timeout, and SIGTERM, a wait, then SIGKILL on any
    BaseException (KeyboardInterrupt, SystemExit) before it propagates. A
    descendant that calls setsid leaves the group and is out of reach.
    """
    with log_path.open("xb") as log:
        try:
            proc = subprocess.Popen(command, cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, start_new_session=True)
        except OSError as exc:
            # A missing interpreter/binary is a failed entry, not a crashed runner.
            return {"status": "FAILED", "returncode": None, "reason": f"spawn failed: {exc}"}
        try:
            try:
                returncode = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                _stop_group(proc.pid, GRACE_TIMEOUT)
                proc.wait()
                return {"status": "TIMED_OUT", "returncode": None}
            _stop_group(proc.pid, GRACE_LEFTOVER)
            return {"status": "SUCCESS" if returncode == 0 else "FAILED", "returncode": returncode}
        except BaseException:
            _stop_group(proc.pid, GRACE_INTERRUPT)
            try:
                proc.wait(timeout=1)
            except BaseException:
                pass
            raise


def child_env(entry, profile, run_id, defaults=None):
    """Environment for a child: allowlisted parent variables, thread defaults, RESEARCH_TEST_*, manifest env."""
    env = {key: os.environ[key] for key in CHILD_ENV_INHERIT if key in os.environ}
    env.update({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "NUMBA_NUM_THREADS": "1"})
    if defaults:
        for key, value in (defaults.get("env") or {}).items():
            if key in ENV_ALLOW and isinstance(value, str):
                env[key] = value
    env.update({"RESEARCH_TEST_ENTRY": entry.id, "RESEARCH_TEST_PROFILE": profile,
                "RESEARCH_TEST_RUN_ID": run_id})
    return env


def default_run_id():
    """UTC timestamp plus the process id, so two runners in the same second do not collide."""
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + f"_p{os.getpid()}"


def check_run_id(run_id):
    if not isinstance(run_id, str) or _RUN_ID.fullmatch(run_id) is None:
        raise ManifestError("run id must be 1-80 letters, digits, underscores or hyphens")
    return run_id


def write_receipt(receipts_dir, run_id, entry_id, receipt):
    """Create a receipt exclusively; an existing receipt is never replaced (FileExistsError)."""
    check_run_id(run_id)
    if not isinstance(entry_id, str) or _ID.fullmatch(entry_id) is None:
        raise ManifestError("entry id must be 1-80 letters, digits, underscores or hyphens")
    directory = Path(receipts_dir) / run_id
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{entry_id}.json"
    if path.is_symlink():
        raise FileExistsError(path)
    payload = json.dumps(_clean(receipt), sort_keys=True, indent=2, allow_nan=False) + "\n"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                         prefix=f".{entry_id}.", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)  # atomic and fails if `path` exists
        except FileExistsError:
            raise
        except OSError:
            # Filesystems without hard links: fall back to exclusive creation.
            with path.open("x", encoding="utf-8") as stream:
                stream.write(payload)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return path


def _result_mtime_ns(entry, root):
    if entry.result.get("adapter", "none") == "none" or not entry.result.get("path"):
        return None
    try:
        return _safe_rel(root, entry.result["path"], "result").stat().st_mtime_ns
    except (OSError, ValueError):
        return None


def run_entry(entry, root=ROOT, profile="synthetic", receipts_dir="reports/research-tests/receipts",
              run_id=None, *, allow_real_data=False, defaults=None, dry_run=False):
    """Verify and execute one entry, returning its receipt. Never appends the registry."""
    run_id = check_run_id(run_id if run_id is not None else default_run_id())
    root = Path(root).resolve()
    receipts_dir = Path(receipts_dir)
    if not receipts_dir.is_absolute():
        receipts_dir = root / receipts_dir
    started = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    verification = verify_entry(entry, root, profile, allow_real_data=allow_real_data)
    if verification["status"] in ("SKIPPED", "BLOCKED"):
        receipt = _base_receipt(entry, run_id, profile, verification["status"],
                                reason=verification["reason"], started_at=started,
                                finished_at=datetime.now(timezone.utc).isoformat(timespec="milliseconds"))
        receipt["verification"] = verification
        if not dry_run:
            write_receipt(receipts_dir, run_id, entry.id, receipt)
        return receipt
    command = entry_command(entry, root)
    if dry_run:
        receipt = _base_receipt(entry, run_id, profile, "PLANNED", started_at=started,
                                finished_at=datetime.now(timezone.utc).isoformat(timespec="milliseconds"))
        receipt["command"] = command
        receipt["verification"] = verification
        return receipt
    directory = receipts_dir / run_id
    directory.mkdir(parents=True, exist_ok=True)
    log_path = directory / f"{entry.id}.log"
    env = child_env(entry, profile, run_id, defaults)
    prior_mtime_ns = _result_mtime_ns(entry, root)
    start_ns = time.time_ns()
    start = datetime.now(timezone.utc)
    outcome = _run_command(command, root, env, entry.timeout_seconds, log_path)
    finished = datetime.now(timezone.utc)
    status = outcome["status"]
    error = outcome.get("reason")
    result = {"native_verdict": None, "trials": entry.expected_trials, "costs": None,
              "result_path": entry.result.get("path"), "result_sha256": None}
    post = None
    if status == "SUCCESS":
        post = verify_entry(entry, root, profile, allow_real_data=allow_real_data, post_run=True)
        if post["status"] != "READY":
            status = "FAILED"
            error = f"frozen input changed during run: {post['reason']}"
    if status == "SUCCESS":
        after_ns = _result_mtime_ns(entry, root)
        # Fresh means written after the start, or at least not the pre-run mtime
        # (the filesystem clock can lag time_ns() by a few milliseconds).
        if after_ns is not None and after_ns < start_ns and after_ns == prior_mtime_ns:
            status = "FAILED"
            error = f"result not refreshed: {entry.result.get('path')}"
    if status == "SUCCESS":
        try:
            result = extract_result(entry, root)
        except Exception as exc:  # any malformed result is a FAILED entry with a receipt
            status = "FAILED"
            error = f"result extraction failed: {type(exc).__name__}: {exc}"
    receipt = _base_receipt(entry, run_id, profile, status, reason=error,
                            started_at=started, finished_at=finished.isoformat(timespec="milliseconds"))
    receipt.update(result)
    receipt.update({
        "returncode": outcome.get("returncode"),
        "duration_seconds": (finished - start).total_seconds(),
        "command": command,
        "verification": verification,
        "log": str(log_path),
    })
    if post is not None:
        receipt["post_verification"] = post
    write_receipt(receipts_dir, run_id, entry.id, receipt)
    return receipt


def run_entries(entries, root=ROOT, profile="synthetic", receipts_dir="reports/research-tests/receipts",
                run_id=None, *, allow_real_data=False, defaults=None, dry_run=False):
    """Run entries in order. Dependents of any entry that did not succeed do not run.

    A dependent of an unsatisfied entry is BLOCKED, or SKIPPED when every
    unsatisfied dependency was only SKIPPED (so a skipped lane keeps CI green).
    """
    run_id = check_run_id(run_id if run_id is not None else default_run_id())
    entries = tuple(entries)
    require_dependency_order(entries)
    root = Path(root).resolve()
    receipts_dir = Path(receipts_dir)
    if not receipts_dir.is_absolute():
        receipts_dir = root / receipts_dir
    receipts, unsatisfied = [], {}
    for entry in entries:
        bad = {dep: unsatisfied[dep] for dep in entry.depends_on if dep in unsatisfied}
        if bad:
            status = "SKIPPED" if all(value == "SKIPPED" for value in bad.values()) else "BLOCKED"
            now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
            receipt = _base_receipt(
                entry, run_id, profile, status,
                reason="dependency not satisfied: " + ", ".join(f"{dep} ({value})" for dep, value in bad.items()),
                started_at=now, finished_at=now)
            if not dry_run:
                write_receipt(receipts_dir, run_id, entry.id, receipt)
            receipts.append(receipt)
            unsatisfied[entry.id] = status
            continue
        receipt = run_entry(entry, root, profile, receipts_dir, run_id,
                            allow_real_data=allow_real_data, defaults=defaults, dry_run=dry_run)
        receipts.append(receipt)
        if receipt["status"] not in ("SUCCESS", "PLANNED"):
            unsatisfied[entry.id] = receipt["status"]
    return receipts


def _parse_time(value):
    """Parse an ISO timestamp to an aware datetime (naive means UTC). Raises ValueError."""
    if not isinstance(value, str):
        raise ValueError(f"timestamp is not a string: {value!r}")
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def load_receipts(receipts_dir, now=None):
    """Return (receipts, errors). Unreadable receipts and receipts dated in the future are errors."""
    receipts, errors = [], []
    directory = Path(receipts_dir)
    if not directory.exists():
        return receipts, errors
    limit = (now or datetime.now(timezone.utc)).timestamp() + FUTURE_SKEW_SECONDS
    for path in sorted(directory.rglob("*.json")):
        try:
            data = json.loads(path.read_text())
        except (OSError, ValueError) as exc:
            errors.append({"path": str(path), "error": str(exc)})
            continue
        if not (isinstance(data, dict) and "entry_id" in data and "run_id" in data and "status" in data):
            continue
        bad = None
        for key in ("started_at", "finished_at"):
            if data.get(key) is None:
                continue
            try:
                when = _parse_time(data[key])
            except ValueError as exc:
                bad = {"path": str(path), "issue": "BAD_TIMESTAMP", "error": f"{key}: {exc}"}
                break
            if when.timestamp() > limit:
                bad = {"path": str(path), "issue": "FUTURE_RECEIPT",
                       "error": f"{key} {data[key]} is in the future"}
                break
        if bad:
            errors.append(bad)
            continue
        receipts.append(data)
    return receipts, errors


def _registry_verdict(native):
    if native in registry.VERDICT:
        return native
    if isinstance(native, str) and native.startswith("PASS"):
        return "PARTIAL"
    if native == "FAIL":
        return "NULL"
    return None


def _to_int(value):
    """Strict integer coercion for trial counts. Raises ValueError or TypeError."""
    if isinstance(value, bool):
        raise ValueError("boolean is not a trial count")
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        return int(value.strip())
    raise TypeError(f"not a trial count: {value!r}")


def _stamp(receipt):
    for key in ("finished_at", "started_at"):
        if receipt.get(key):
            return _parse_time(receipt[key])
    return datetime.min.replace(tzinfo=timezone.utc)


def build_report(manifest, root=ROOT, receipts_dir="reports/research-tests/receipts", profile=None, now=None):
    """Join manifest entries, registry rows and the latest receipts; never edits them."""
    root = Path(root).resolve()
    receipts_dir = Path(receipts_dir)
    if not receipts_dir.is_absolute():
        receipts_dir = root / receipts_dir
    entries = select_entries(manifest, profile) if profile else list(manifest.entries)
    receipts, receipt_errors = load_receipts(receipts_dir, now)
    latest = {}
    for receipt in receipts:
        key = receipt.get("entry_id")
        rank = (_stamp(receipt), str(receipt.get("run_id", "")))
        if key not in latest or rank > latest[key][0]:
            latest[key] = (rank, receipt)
    latest = {key: value[1] for key, value in latest.items()}
    registry_path = root / "registry" / "rounds.csv"
    rows = registry.rows(registry_path) if registry_path.exists() else []
    by_rid = {row["id"]: row for row in rows}
    report_entries = []
    status_counts, issue_counts, mode_counts = {}, {}, {}
    for entry in entries:
        receipt = latest.get(entry.id)
        row = by_rid.get(entry.registry_id) if entry.registry_id else None
        run_status = str(receipt["status"]) if receipt else "NOT_RUN"
        native = receipt.get("native_verdict") if receipt else None
        trials = receipt.get("trials") if receipt else None
        costs = receipt.get("costs") if receipt else None
        issues = []
        if receipt is None:
            issues.append("NOT_RUN")
        elif run_status != "SUCCESS":
            issues.append("RUN_" + run_status)
        if entry.registry_id and row is None:
            issues.append("REGISTRY_ROW_MISSING")
        # A SKIPPED receipt carries no result, so result comparisons do not apply to it.
        has_result = receipt is not None and run_status != "SKIPPED"
        if has_result and native is not None and _registry_verdict(native) is None:
            issues.append("UNMAPPED_VERDICT")
        if row is not None and has_result:
            mapped = _registry_verdict(native)
            if row["verdict"] != "PENDING" and mapped is not None:
                if native not in registry.VERDICT and isinstance(native, str) and native.startswith("PASS"):
                    issues.append("MAPPED_FROM_PASS")
                if row["verdict"] != mapped:
                    issues.append("VERDICT_MISMATCH")
            if row["trials"] and trials is not None:
                try:
                    if _to_int(row["trials"]) != _to_int(trials):
                        issues.append("TRIALS_MISMATCH")
                except (TypeError, ValueError):
                    issues.append("TRIALS_UNPARSEABLE")
        if has_result and entry.data["mode"] in ("real", "mixed") and costs is None:
            issues.append("COSTS_NOT_STRUCTURED")
        for issue in issues:
            issue_counts[issue] = issue_counts.get(issue, 0) + 1
        status_counts[run_status] = status_counts.get(run_status, 0) + 1
        mode_counts[entry.data["mode"]] = mode_counts.get(entry.data["mode"], 0) + 1
        report_entries.append({
            "id": entry.id,
            "lane": Path(entry.path).name if entry.path else None,
            "registry_id": entry.registry_id,
            "profiles": list(entry.profiles),
            "data_mode": entry.data["mode"],
            "resource_class": entry.resource_class,
            "run_status": run_status,
            "native_verdict": native,
            "trials": trials,
            "costs": costs,
            "registry": {k: row[k] for k in registry.FIELDS} if row is not None else None,
            "issues": issues,
        })
    report = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "profile": profile,
        "manifest": {"path": manifest.path, "sha256": manifest.sha256},
        "program_trials": registry.program_trials(registry_path) if registry_path.exists() else 0,
        "summary": {"entries": len(report_entries), "run_status": status_counts,
                    "data_modes": mode_counts, "issues": issue_counts,
                    "receipt_errors": receipt_errors},
        "entries": report_entries,
    }
    return _clean(report)


# Issues that do not fail --strict: a SKIPPED entry (DONE lane, real data not
# allowed on this runner) is a deliberate no-op, not missing evidence.
STRICT_IGNORED_ISSUES = ("RUN_SKIPPED",)


def strict_failures(report):
    """Reasons a --strict report must fail; empty when the report is clean."""
    reasons = []
    for entry in report["entries"]:
        bad = [issue for issue in entry["issues"] if issue not in STRICT_IGNORED_ISSUES]
        if bad:
            reasons.append(f"{entry['id']}: {', '.join(bad)}")
    for error in report["summary"]["receipt_errors"]:
        reasons.append(f"receipt error: {error.get('issue', 'UNREADABLE')} {error.get('path')}")
    return reasons


def _fmt(value):
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.4g}"
    return str(value)


def _cell(value):
    """Escape one markdown table cell: backslash, pipe and backtick are escaped, line breaks become spaces."""
    text = str(value)
    text = text.replace("\\", "\\\\").replace("|", "\\|").replace("`", "\\`")
    return re.sub(r"[\r\n\u2028\u2029]+", " ", text)


def render_markdown(report):
    lines = ["# Global research test report", "",
             f"- **Generated:** {_cell(report['generated_at'])}",
             f"- **Profile:** {_cell(report.get('profile') or 'all')}",
             f"- **Program trials:** {_cell(report['program_trials'])}",
             f"- **Manifest:** `{_cell(report['manifest']['path'])}` "
             f"(sha256 `{_cell(report['manifest']['sha256'][:12])}`)", "",
             "## Summary", "", "| Run status | Count |", "|---|---:|"]
    for status, count in sorted(report["summary"]["run_status"].items()):
        lines.append(f"| {_cell(status)} | {_cell(count)} |")
    lines += ["", "## Entries", "",
              "| Entry | Lane | Run | Registry | Native | Trials | Cost (top) | Issues |",
              "|---|---|---|---|---|---:|---|---|"]
    for entry in report["entries"]:
        costs = entry.get("costs") or {}
        top = costs.get("top") if isinstance(costs, dict) else None
        cost_text = "n/a"
        if top:
            cost_text = (f"{costs.get('metric', 'value')}: 1x {_fmt(top.get('1x'))}, "
                         f"2x {_fmt(top.get('2x'))}, 3x {_fmt(top.get('3x'))}")
        reg = entry.get("registry") or {}
        issues = ", ".join(entry["issues"]) or "none"
        cells = [entry["id"], entry.get("lane") or "-", entry["run_status"], reg.get("verdict", "-"),
                 entry.get("native_verdict") or "-",
                 entry.get("trials") if entry.get("trials") is not None else "-",
                 cost_text, issues]
        lines.append("| " + " | ".join(_cell(cell) for cell in cells) + " |")
    if not report["entries"]:
        lines.append("| - | - | - | - | - | - | - | no entries selected |")
    errors = report["summary"]["receipt_errors"]
    if errors:
        lines += ["", "## Receipt errors", "", "| Path | Issue |", "|---|---|"]
        for error in errors:
            lines.append(f"| {_cell(error.get('path'))} | {_cell(error.get('issue', 'UNREADABLE'))} |")
    lines += ["", "## Scope", "",
              "Process status is not statistical eligibility. Registry rows are append-only and are never edited by "
              "this report. Costs are shown only when a lane's native result exposes them structurally.", ""]
    return "\n".join(lines)


def write_report(report, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "report.json"
    md_path = out_dir / "report.md"
    runtime.atomic_json(json_path, _clean(report))
    text = render_markdown(report)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=out_dir,
                                         prefix=".report.md.", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(text)
        os.replace(temporary, md_path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return json_path, md_path