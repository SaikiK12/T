#!/usr/bin/env python3
"""Global research test runner: validate, plan, execute shards, aggregate receipts.

The manifest is declarative; the registry, PREREGs, provenance manifests and
native lane results remain authoritative. This runner never appends the
registry, edits journals, fetches market data, places orders or changes a
frozen verdict.

Examples:
    python -m lab research validate --profile synthetic
    python -m lab research plan --profile synthetic --out /tmp/plan.json
    python -m lab research run --profile synthetic --receipts-dir /tmp/receipts
    python -m lab research report --profile synthetic --receipts-dir /tmp/receipts

Real lanes are opt-in twice: the manifest must declare real/mixed data, and the
caller must pass --allow-real-data. A real profile also requires every declared
data path and provenance manifest to match.
"""
import argparse
import json
from pathlib import Path
import signal
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import runtime, test_manifest  # noqa: E402

SIGTERM_EXIT = 143  # 128 + SIGTERM


def _root(args):
    return Path(args.root).resolve() if args.root else ROOT


def _manifest(args):
    return test_manifest.load_manifest(args.manifest, _root(args))


def _write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    runtime.atomic_json(path, test_manifest._clean(value))


def _github_output(path, plan):
    lines = {
        "matrix": json.dumps(plan["matrix"], separators=(",", ":")),
        "count": str(plan["shard_count"]),
        "entry_count": str(plan["entry_count"]),
        "needs_engine": "true" if plan["needs_engine"] else "false",
        "max_parallel": str(plan["max_parallel"]),
    }
    with open(path, "a", encoding="utf-8") as stream:
        for key, value in lines.items():
            stream.write(f"{key}={value}\n")


def validate_command(args):
    manifest = _manifest(args)
    entries = test_manifest.select_entries(manifest, args.profile)
    checks = []
    errors = warnings = 0
    for entry in entries:
        check = test_manifest.verify_entry(entry, _root(args), args.profile,
                                           allow_real_data=args.allow_real_data)
        checks.append(check)
        if check["status"] == "BLOCKED":
            errors += 1
        elif check["status"] == "SKIPPED":
            warnings += 1
    result = {"manifest": manifest.path, "sha256": manifest.sha256, "profile": args.profile,
              "entries": len(entries), "errors": errors, "warnings": warnings, "checks": checks}
    print(json.dumps(test_manifest._clean(result), indent=2, sort_keys=True, allow_nan=False))
    return 2 if errors else 0


def plan_command(args):
    if args.profile == "real" and not args.allow_real_data:
        raise test_manifest.PolicyError("the real profile requires --allow-real-data")
    manifest = _manifest(args)
    plan = test_manifest.plan_manifest(manifest, args.profile, _root(args),
                                       max_shards=args.max_shards, max_parallel=args.max_parallel)
    if args.out:
        _write_json(args.out, plan)
    if args.github_output:
        _github_output(args.github_output, plan)
    print(json.dumps(test_manifest._clean(plan), indent=2, sort_keys=True, allow_nan=False))
    return 0


def _selected_entries(manifest, args):
    """The entries to run, in execution order.

    With no explicit ids this is the whole profile in dependency order. With
    explicit ids the selection must contain every dependency of every selected
    entry and list each dependency before its dependents; otherwise ManifestError.
    """
    selected = test_manifest.select_entries(manifest, args.profile)
    ids = []
    for value in args.entry or []:
        ids.append(value)
    if args.entries:
        ids.extend(part for part in args.entries.split(",") if part)
    if not ids:
        return test_manifest.order_entries(selected)
    by_id = {entry.id: entry for entry in selected}
    unknown = [entry_id for entry_id in ids if entry_id not in by_id]
    if unknown:
        raise test_manifest.ManifestError(
            f"entries are not in profile {args.profile}: {', '.join(unknown)}")
    chosen = tuple(by_id[entry_id] for entry_id in ids)
    test_manifest.require_dependency_order(chosen)
    return chosen


class _SigtermAsExit:
    """Turn SIGTERM into SystemExit(143) so the process-group cleanup in lab runs."""

    def __enter__(self):
        self.previous = None
        try:
            self.previous = signal.signal(signal.SIGTERM, self._raise)
        except ValueError:  # not the main thread (embedded use); nothing to install
            pass
        return self

    @staticmethod
    def _raise(signum, frame):
        raise SystemExit(SIGTERM_EXIT)

    def __exit__(self, *exc):
        if self.previous is not None:
            signal.signal(signal.SIGTERM, self.previous)
        return False


def run_command(args):
    if args.profile == "real" and not args.allow_real_data:
        raise test_manifest.PolicyError("the real profile requires --allow-real-data")
    manifest = _manifest(args)
    entries = _selected_entries(manifest, args)
    run_id = test_manifest.check_run_id(args.run_id or test_manifest.default_run_id())
    with _SigtermAsExit():
        receipts = test_manifest.run_entries(
            entries, _root(args), args.profile, args.receipts_dir, run_id,
            allow_real_data=args.allow_real_data, defaults=manifest.defaults, dry_run=args.dry_run)
    for receipt in receipts:
        print(json.dumps(test_manifest._clean({
            "entry_id": receipt["entry_id"], "status": receipt["status"],
            "reason": receipt.get("reason"), "run_id": receipt["run_id"]}), sort_keys=True))
    bad = [r for r in receipts if r["status"] not in ("SUCCESS", "SKIPPED", "PLANNED")]
    return 1 if bad else 0


def report_command(args):
    manifest = _manifest(args)
    report = test_manifest.build_report(manifest, _root(args), args.receipts_dir, args.profile)
    json_path, md_path = test_manifest.write_report(report, args.out_dir)
    payload = {"report": str(json_path), "markdown": str(md_path), "summary": report["summary"]}
    reasons = test_manifest.strict_failures(report) if args.strict else []
    if args.strict:
        payload["strict"] = {"passed": not reasons, "reasons": reasons}
    print(json.dumps(payload, indent=2, sort_keys=True))
    for reason in reasons:
        print(f"research tests: strict: {reason}", file=sys.stderr)
    return 1 if reasons else 0


def parser():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--root", help="repository root (default: this checkout)")
    p.add_argument("--manifest", help="manifest path (default: research/test_manifest.json)")
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp):
        sp.add_argument("--profile", choices=test_manifest.PROFILES, default="synthetic")
        sp.add_argument("--allow-real-data", action="store_true",
                        help="permit declared real/mixed data entries after manifest and PREREG checks")

    v = sub.add_parser("validate", help="validate manifest, PREREGs, inputs and declared data")
    common(v)
    v.set_defaults(func=validate_command)

    pl = sub.add_parser("plan", help="emit the shard plan and GitHub Actions matrix")
    common(pl)
    pl.add_argument("--max-shards", type=int, default=256)
    pl.add_argument("--max-parallel", type=int, default=4)
    pl.add_argument("--out", help="write the plan JSON here")
    pl.add_argument("--github-output", help="append matrix outputs to this GitHub output file")
    pl.set_defaults(func=plan_command)

    run = sub.add_parser("run", help="verify and execute one shard or the whole profile")
    common(run)
    run.add_argument("--entry", action="append", help="entry id; repeat for several entries")
    run.add_argument("--entries", help="comma-separated entry ids, in execution order")
    run.add_argument("--receipts-dir", default="reports/research-tests/receipts")
    run.add_argument("--run-id", help="unique safe run id (default: UTC timestamp plus process id)")
    run.add_argument("--dry-run", action="store_true", help="verify and print commands without executing")
    run.set_defaults(func=run_command)

    rep = sub.add_parser("report", help="join receipts, registry rows and native results")
    rep.add_argument("--profile", choices=test_manifest.PROFILES)
    rep.add_argument("--receipts-dir", required=True)
    rep.add_argument("--out-dir", default="reports/research-tests")
    rep.add_argument("--strict", action="store_true",
                     help="exit 1 when a selected entry is NOT_RUN or has any issue (RUN_SKIPPED excepted), "
                          "or any receipt is unreadable or dated in the future")
    rep.set_defaults(func=report_command)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError, test_manifest.ManifestError) as exc:
        print(f"research tests: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())