#!/usr/bin/env python3
"""Audit the research register and local preregistrations without changing files.

``audit(root: Path) -> dict`` returns a JSON-serializable snapshot with ``summary``
and ``issues``. Summary keys are registry_rows, local_specs, verified_frozen,
planned_drafts, errors and warnings. Each issue has severity (error, warning or
info), a stable code, a message, and optionally a root-relative path and round_id.
Blank legacy dates/trial counts are allowed. Missing imported experiment folders
are warnings; PLANNED drafts may remain unfrozen. No results or market data are
read, and no status is inferred from FINDINGS prose.

``main(argv=None) -> int`` implements --root, --json and --strict. Errors fail the
command; --strict also fails on warnings. Codes describe the failed invariant,
not a proposed repair. The audit never freezes, repairs or appends anything.
"""

import argparse
import csv
from datetime import date
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import sys

# Permit `python scripts/check_research_integrity.py` from any working directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab import prereg, registry


_ID = re.compile(r"R[0-9]+\Z")
_SHA = re.compile(r"[0-9a-f]{8,64}\Z")
_FULL_SHA = re.compile(r"[0-9a-f]{64}\Z")
# Rows written in error that an append-only register cannot lose: the hash of the exact row, and why. Reported as a warning, then left out of the audit.
WITHDRAWN_ROWS = {"11b8ee3dc8a824ff4a03b98893508a661c9b92cd7127efc6035e9a1bacb58f1c": "R1405's closing row, written by hand beside `lab.registry.append` on 2026-12-25; its first row stands, the result is in experiments/two_clocks_v1/FINDINGS.md."}
_SUM_LINE = re.compile(r"([0-9a-f]{64}) [ *](?:experiments/([\w-]+)/)?PREREG\.md(?:\n|\Z)")   # what `sha256sum` writes, the PREREG first


def withdrawn(values):
    """Why this exact row does not stand, or None."""
    return WITHDRAWN_ROWS.get(hashlib.sha256(json.dumps(values).encode()).hexdigest())


def standing_copy(path, directory):
    """The register without its withdrawn rows, in `directory`, for `lab.registry.validate`."""
    copy = Path(directory) / "rounds.csv"
    with open(path, newline="", encoding="utf-8") as source, open(copy, "w", newline="", encoding="utf-8") as target:
        csv.writer(target, lineterminator="\n").writerows(r for r in csv.reader(source) if not withdrawn(r))
    return copy


_META = re.compile(
    r"^[ \t]*(?:[-*+][ \t]+)?(?:\*\*)?Registry[ \t]+id[ \t]*:"
    r"[ \t]*(?:\*\*)?[ \t]*(.*?)[ \t]*$",
    re.IGNORECASE | re.MULTILINE,
)
# One primary id, optional typed claim/context annotations, and typed inline method metadata.
# Keep the full-value match: arbitrary trailing text must not hide another round id.
_META_ID = re.compile(
    r"(?P<quote>`?)(?P<id>R[0-9]+)(?P=quote)"
    r"(?:[ \t]+\([^()\r\n]*\)|, in the Claude block R[0-9]+-R[0-9]+"
    r" claimed on issue #[0-9]+ on [0-9]{4}-[0-9]{2}-[0-9]{2})?"
    r"(?P<draft>, to be registered at the freeze)?"
    r"(?:\.[ \t]+\*\*Family:\*\*[ \t]+(?P<family>[^\r\n]*)"
    r"|\.[ \t]+\*\*Method:\*\*[ \t]+M[0-9]+\.?"
    r"|\.[ \t]+\*\*Methods:\*\*[ \t]+M[0-9]+(?:,[ \t]+M[0-9]+)*\.?"
    r"|\. It opens the Claude block R[0-9]+-R[0-9]+, claimed on issue #[0-9]+ before this freeze\."
    r"|\. R[0-9]+ stays reserved for"
    r"|\.?)\Z"
)
# Frozen PREREGs from 2026-12-15..17 put a typed Family field on the id line ("R563. **Family:** charts (...)").
# Their text stays frozen, so the reader accepts the field, but only when it names no other round.
_ANY_ID = re.compile(r"(?<![A-Za-z0-9])R[0-9]+(?![0-9])")
_PARENTS = re.compile(r"\(parents? [^()\r\n]*\)")  # "(parents M563; rounds R462, R465)": rounds named as parents are not another id
# A frozen PREREG's id can collide with a round claimed elsewhere first. Its text stays frozen; this file beside it
# records the move as {"declared": "R253", "registered": "R255", "reason": "..."}.
REASSIGNMENT = "REGISTRY_REASSIGNMENT.json"


def audit(root: Path) -> dict:
    """Read one local snapshot; report inconsistencies without modifying it."""
    root = Path(root).resolve()
    report = {
        "summary": dict(registry_rows=0, local_specs=0, verified_frozen=0,
                        planned_drafts=0, errors=0, warnings=0),
        "issues": [],
    }
    issues = report["issues"]
    summary = report["summary"]

    def add(severity, code, message, path=None, round_id=None):
        issue = dict(severity=severity, code=code, message=message)
        if path is not None:
            try:
                issue["path"] = str(Path(path).relative_to(root))
            except ValueError:
                # Unsafe user-supplied paths are displayed, never opened.
                issue["path"] = str(path)
        if round_id:
            issue["round_id"] = round_id
        issues.append(issue)

    def safe(path, round_id=None):
        """Check symlinks before any filesystem content is read."""
        try:
            path.relative_to(root)
            resolved = path.resolve()
            resolved.relative_to(root)
        except (ValueError, OSError, RuntimeError) as exc:
            add("error", "UNSAFE_PATH", f"Path cannot be safely read inside root: {exc}",
                path, round_id)
            return None
        return resolved

    def registered_path(raw, round_id):
        portable = raw.replace("\\", "/")
        if (Path(raw).is_absolute() or PureWindowsPath(raw).drive
                or ".." in portable.split("/")):
            add("error", "UNSAFE_PATH", "Registry path must be relative and contain no traversal.",
                raw, round_id)
            return None
        return safe(root / raw, round_id)

    def descriptive_review(row, path):
        """A DONE round with no PREREG digest whose path is a tracked review page (docs/reviews/*.md): a descriptive
        study whose trials still count (R860 is one). Only that exact shape is exempt from the lane-directory checks;
        any other non-directory path keeps its error."""
        portable = row["path"].replace("\\", "/")
        return (portable.startswith("docs/reviews/") and portable.endswith(".md") and not row["prereg_sha"]
                and row["status"] == "DONE" and is_file(path, row["id"]) is True)

    def is_file(path, round_id=None):
        if safe(path, round_id) is None:
            return None
        try:
            return path.is_file()
        except OSError as exc:
            add("error", "FILE_READ_ERROR", str(exc), path, round_id)
            return None

    rows = []
    register_path = root / "registry" / "rounds.csv"
    if safe(register_path) is not None:
        try:
            with register_path.open(newline="", encoding="utf-8") as handle:
                reader = csv.reader(handle, strict=True)
                header = next(reader, [])
                header_ok = tuple(header) == registry.FIELDS
                if not header_ok:
                    add("error", "REGISTRY_HEADER",
                        f"Expected columns {registry.FIELDS!r}; found {tuple(header)!r}.",
                        register_path)
                for values in reader:
                    if not values:
                        continue
                    why = withdrawn(values)
                    if why:
                        add("warning", "REGISTRY_ROW_WITHDRAWN", why, register_path, values[0])
                        continue
                    summary["registry_rows"] += 1
                    if len(values) != len(registry.FIELDS):
                        add("error", "REGISTRY_ROW_COLUMNS",
                            f"CSV line {reader.line_num}: expected {len(registry.FIELDS)} fields, "
                            f"found {len(values)}.", register_path)
                        continue
                    if header_ok:
                        rows.append(dict(zip(registry.FIELDS, values)))
        except FileNotFoundError:
            add("error", "REGISTRY_MISSING", "Research register is missing.", register_path)
        except csv.Error as exc:
            add("error", "REGISTRY_CSV_ERROR", f"Malformed CSV: {exc}", register_path)
        except (OSError, UnicodeError) as exc:
            add("error", "REGISTRY_READ_ERROR", str(exc), register_path)

    seen_ids = set()
    directories = {}  # Safe canonical local directories, never a recursive walk.
    for row in rows:
        round_id = row["id"]
        if not _ID.fullmatch(round_id):
            add("error", "REGISTRY_ID", "Round id must be R followed by digits.",
                register_path, round_id)
        if round_id in seen_ids:
            add("error", "REGISTRY_DUPLICATE_ID", "Round id occurs more than once.",
                register_path, round_id)
        seen_ids.add(round_id)
        if row["date"]:
            try:
                parsed_date = date.fromisoformat(row["date"])
                if parsed_date.isoformat() != row["date"]:
                    raise ValueError("expected YYYY-MM-DD")
            except ValueError:
                add("error", "REGISTRY_DATE", "Date must be YYYY-MM-DD or empty.",
                    register_path, round_id)
        if row["status"] not in registry.STATUS:
            add("error", "REGISTRY_STATUS", f"Unknown status {row['status']!r}.",
                register_path, round_id)
        if row["verdict"] not in registry.VERDICT:
            add("error", "REGISTRY_VERDICT", f"Unknown verdict {row['verdict']!r}.",
                register_path, round_id)
        if row["trials"] and not re.fullmatch(r"[0-9]+", row["trials"]):
            add("error", "REGISTRY_TRIALS", "Trials must be a nonnegative integer or empty.",
                register_path, round_id)
        if row["prereg_sha"] and not _SHA.fullmatch(row["prereg_sha"]):
            add("error", "REGISTRY_SHA", "prereg_sha must be 8-64 lowercase hex characters.",
                register_path, round_id)
        elif not row["prereg_sha"]:
            add("warning", "REGISTRY_SHA_MISSING", "Registry row has no preregistration digest.",
                register_path, round_id)
        if not row["path"]:
            add("warning", "EXPERIMENT_MISSING", "No experiment path is registered.",
                round_id=round_id)
            continue
        if row["path"].endswith(f"/{row['lane']}/PREREG.md"):                  # a row cannot be edited: the lane's own page names its directory (R1401)
            row["path"] = row["path"].removesuffix("/PREREG.md")
        directory = registered_path(row["path"], round_id)
        if directory is None:
            continue
        if descriptive_review(row, directory):
            add("info", "DESCRIPTIVE_ROUND",
                "Descriptive round without a PREREG, recorded against its review document.",
                root / row["path"], round_id)
            continue
        if Path(row["path"]).name != row["lane"]:
            add("error", "LANE_PATH_MISMATCH", "Registry lane differs from its path directory.",
                root / row["path"], round_id)
        try:
            if not directory.exists():
                add("warning", "EXPERIMENT_MISSING",
                    "Registered experiment directory is absent (possibly a legacy import).",
                    root / row["path"], round_id)
                continue
            if not directory.is_dir():
                add("error", "EXPERIMENT_NOT_DIRECTORY", "Experiment path is not a directory.",
                    root / row["path"], round_id)
                continue
        except OSError as exc:
            add("error", "FILE_READ_ERROR", str(exc), directory, round_id)
            continue
        directories.setdefault(directory, []).append(row)

    experiments = root / "experiments"
    if safe(experiments) is not None:
        try:
            if experiments.is_dir():
                for child in sorted(experiments.iterdir()):
                    resolved = safe(child)
                    if resolved is not None and child.is_dir():
                        directories.setdefault(resolved, [])
        except OSError as exc:
            add("error", "FILE_READ_ERROR", str(exc), experiments)

    def reassignment(directory):
        """(declared, registered) from a valid reassignment file; None if absent or invalid."""
        path = directory / REASSIGNMENT
        if not is_file(path):
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            add("error", "REASSIGNMENT_INVALID", f"Unreadable reassignment file: {exc}", path)
            return None
        if (not isinstance(data, dict) or set(data) != {"declared", "registered", "reason"}
                or not all(isinstance(data[k], str) for k in data)
                or not _ID.fullmatch(data["declared"]) or not _ID.fullmatch(data["registered"])
                or data["declared"] == data["registered"] or not data["reason"].strip()):
            add("error", "REASSIGNMENT_INVALID",
                "Reassignment must be {declared, registered, reason}: two different round ids and a reason.", path)
            return None
        return data["declared"], data["registered"]

    for directory, lane_rows in sorted(directories.items()):
        moved_ids = reassignment(directory)
        superseded = (moved_ids is not None and len(lane_rows) == 2
                      and {row["id"] for row in lane_rows} == set(moved_ids))
        if len(lane_rows) > 1 and not superseded:
            add("error", "DUPLICATE_LANE",
                "Multiple registry rows claim this local experiment: "
                + ", ".join(row["id"] for row in lane_rows), directory)
        elif superseded:
            add("info", "REGISTRY_ID_SUPERSEDED",
                f"{moved_ids[0]} stays because the register is append-only; the lane is registered as {moved_ids[1]}.",
                directory / REASSIGNMENT, moved_ids[1])
        spec = directory / "PREREG.md"
        side = prereg.sidecar(spec)
        spec_exists = is_file(spec)
        side_exists = is_file(side)
        if side_exists and spec_exists is False:
            add("error", "ORPHAN_SIDECAR", "Frozen sidecar has no PREREG.md.", side)
        if spec_exists is False:
            for row in lane_rows:
                if row["status"] == "PLANNED":
                    add("info", "PLANNED_DRAFT", "PLANNED lane has no preregistration yet.",
                        spec, row["id"])
                else:
                    add("error", "PREREG_MISSING", "Local registered lane has no PREREG.md.",
                        spec, row["id"])
        if spec_exists:
            summary["local_specs"] += 1
            try:
                text = spec.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                add("error", "FILE_READ_ERROR", str(exc), spec)
                text = None
            declared = None
            if text is not None:
                metadata = _META.findall(text)
                declared = _META_ID.fullmatch(metadata[0].strip()) if len(metadata) == 1 else None
                if declared is not None and declared["family"] is not None and _ANY_ID.search(_PARENTS.sub("", declared["family"])):
                    declared = None   # a typed Family field is context; it must not carry another round id
                if not metadata:
                    add("warning", "REGISTRY_ID_MISSING", "PREREG has no explicit Registry id metadata.",
                        spec)
                elif declared is None:
                    add("error", "REGISTRY_ID_INVALID", "PREREG must declare one valid Registry id.",
                        spec)
                else:
                    moved = moved_ids
                    registered_ids = {row["id"] for row in lane_rows}
                    for row in lane_rows:
                        if declared["id"] == row["id"]:
                            if moved is not None and not (
                                    moved[0] == declared["id"] and moved[1] in registered_ids
                                    and moved[1] != declared["id"]):
                                add("warning", "REASSIGNMENT_UNUSED",
                                    "Reassignment file present, but the PREREG id matches the registry row.",
                                    directory / REASSIGNMENT, row["id"])
                        elif moved == (declared["id"], row["id"]):
                            add("info", "REGISTRY_ID_REASSIGNED",
                                f"PREREG declares {declared['id']}; registered as {row['id']} (documented).",
                                spec, row["id"])
                        else:
                            add("error", "REGISTRY_ID_MISMATCH",
                                f"PREREG declares {declared['id']}, registry row is {row['id']}.",
                                spec, row["id"])
            frozen = None
            if side_exists:
                try:
                    frozen = side.read_text(encoding="utf-8").strip()
                    line = _SUM_LINE.match(frozen)
                    if line and line[2] in (None, spec.parent.name):
                        frozen, actual = line[1], prereg.sha256_file(spec)
                        if actual == frozen:
                            summary["verified_frozen"] += 1
                        else:
                            add("error", "HASH_MISMATCH", f"{spec} changed after freezing: {actual} != {frozen}", spec)
                    elif not _FULL_SHA.fullmatch(frozen):
                        add("error", "SIDECAR_INVALID", "Sidecar must contain a full lowercase SHA256.",
                            side)
                        frozen = None
                    else:
                        try:
                            prereg.verify(spec)
                            summary["verified_frozen"] += 1
                        except prereg.PreregError as exc:
                            add("error", "HASH_MISMATCH", str(exc), spec)
                except (OSError, UnicodeError) as exc:
                    add("error", "FILE_READ_ERROR", str(exc), side)
                if not lane_rows:
                    add("warning", "UNREGISTERED_PREREG", "Frozen local spec has no registry row.", spec)
            elif side_exists is False:
                if lane_rows and all(row["status"] == "PLANNED" for row in lane_rows):
                    summary["planned_drafts"] += 1
                    add("info", "PLANNED_DRAFT", "PLANNED preregistration is not frozen yet.", spec)
                elif not lane_rows and declared is not None and declared["draft"]:
                    summary["planned_drafts"] += 1
                    add("info", "PLANNED_DRAFT",
                        "Declared draft (id to be registered at the freeze) is not frozen or registered yet.", spec)
                else:
                    add("error", "SIDECAR_MISSING", "PREREG.md has no frozen sidecar.", side)
            for row in lane_rows:
                if frozen and _SHA.fullmatch(row["prereg_sha"]):
                    if not frozen.startswith(row["prereg_sha"]):
                        add("error", "REGISTRY_SHA_MISMATCH",
                            "Registered digest prefix does not match the frozen sidecar.",
                            spec, row["id"])
        for row in lane_rows:
            if row["status"] == "DONE" and is_file(directory / "FINDINGS.md", row["id"]) is False:
                add("warning", "FINDINGS_MISSING", "DONE local lane has no FINDINGS.md.",
                    directory / "FINDINGS.md", row["id"])

    summary["errors"] = sum(issue["severity"] == "error" for issue in issues)
    summary["warnings"] = sum(issue["severity"] == "warning" for issue in issues)
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="Repository root (defaults to this script's repository)")
    parser.add_argument("--json", action="store_true", help="Print the structured audit snapshot")
    parser.add_argument("--strict", action="store_true", help="Also fail when warnings are present")
    args = parser.parse_args(argv)
    report = audit(args.root)
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        summary = report["summary"]
        print(f"Research integrity: {summary['registry_rows']} registry rows, "
              f"{summary['local_specs']} local specs, {summary['verified_frozen']} verified frozen, "
              f"{summary['planned_drafts']} planned drafts; "
              f"{summary['errors']} errors, {summary['warnings']} warnings.")
        for issue in report["issues"]:
            location = ": ".join(str(issue[key]) for key in ("round_id", "path") if key in issue)
            print(f"{issue['severity'].upper()} {issue['code']}"
                  f"{(' [' + location + ']') if location else ''}: {issue['message']}")
    return int(bool(report["summary"]["errors"]
                    or (args.strict and report["summary"]["warnings"])))


if __name__ == "__main__":
    raise SystemExit(main())
