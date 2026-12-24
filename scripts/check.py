"""One offline unittest entry point: full release gate or bounded feedback.

Fast runs omit explicit simulation classes, never silently replace the full
gate. --list shows exact membership; unknown/new tests default to fast + full.
Durations include the test body/setUp/tearDown, not module/class fixtures.
Modules that import pytest leave unittest discovery and run in a pytest child
process (fast + full); without pytest they are SKIPPED, loudly, never passed.
"""
import argparse
import ast
from importlib import metadata, util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Measured on 2026-10-23, owner5bb9309. Classification is explicit semantics,
# not a clock threshold that could hide a newly slow integrity regression.
SIMULATIONS = (
    "tests.test_run_fundxs.EndToEndTest.", "tests.test_run_qbasis.EndToEndTest.",
    "tests.test_run_mlrank.EndToEndTest.", "tests.test_run_mlrank2.EndToEndTest.",
    "tests.test_policy.PowerAndSize.", "tests.test_slow_trend.Account.",
    "tests.test_screen.TestScreen.",
    "tests.test_run_capit.EndToEndTest.", "tests.test_run_intrars.EndToEndTest.",
    "tests.test_run_optflow.PlantedTest.", "tests.test_search.CatalogAndSearch.",
)


# Tests a frozen PREREG hashes, written when their lane's journal was empty: they read the live journal and can never
# pass again, and a frozen file is never edited. They leave every suite by name, and each run prints them
# (docs/archive/repo_audit_plan_20261208.md, 2.0). A test that reads a live lane is not written again: tests use a
# temporary lane.
FROZEN_LIVE_LANE = {
    "tests.test_forward_xfund_dhl.DeribitClient.test_read_on_an_empty_journal":
        "frozen by experiments/xfund_dhl_fwd/PREREG.md; reads R520's live journal (no longer empty)",
    "tests.test_forward_xfund_bfx.Bfx.test_read_on_an_empty_journal":
        "frozen by experiments/xfund_bfx_fwd/PREREG.md; reads R524's live journal (no longer empty)",
    "tests.test_run_pendle_pt_fix.FixTests.test_the_command_itself_runs":
        "frozen by experiments/pendle_pt_fix_v1/PREREG.md; expects the pre-freeze refusal, and R551 has run once "
        "(results/.read_started), so the command now refuses as a finished lane",
}


def flatten(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from flatten(test)
        else:
            yield test


def select(tests, mode):
    return [test for test in tests if test.id() not in FROZEN_LIVE_LANE and (mode == "full" or
            (test.id().startswith(SIMULATIONS)) == (mode == "simulation"))]


def share(tests, k, n):
    """The k-th of n shares: whole modules, the largest first, each to the share that holds the fewest tests."""
    modules = {}
    for test in tests:
        modules.setdefault(type(test).__module__, []).append(test)
    shares = [[] for _ in range(n)]
    for name in sorted(modules, key=lambda m: (-len(modules[m]), m)):
        min(shares, key=len).extend(modules[name])
    return shares[k]


def side_by_side(suite, jobs, require_pytest=False, command=(sys.executable, str(Path(__file__).resolve()))):
    """Run the suite in several processes and add up their reports; a process without a report is a failure."""
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        running = []
        for k in range(jobs):
            log = (Path(tmp) / f"{k}.log").open("w+")
            running.append((log, subprocess.Popen([*command, "--suite", suite, "--share", f"{k}/{jobs}", "--report", f"{tmp}/{k}.json", *(["--require-pytest"] if require_pytest else [])],
                                                  cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)))
        codes = [child.wait() for _, child in running]
        reports = []
        for k, (log, _) in enumerate(running):
            path = Path(tmp) / f"{k}.json"
            reports.append(json.loads(path.read_text()) if path.exists() else None)
            if codes[k] or reports[k] is None:
                log.seek(0)
                print(f"--- process {k + 1} of {jobs}, exit {codes[k]} ---\n{log.read()}")
            log.close()
    done = [r for r in reports if r]
    bad = [x for r in done for x in r["failures"] + r["errors"]]
    skipped = sum(r["pytest"]["status"] == "SKIPPED" for r in done)
    print(f"{suite} in {jobs} processes, {time.perf_counter() - started:.0f} s: {sum(r['tests_run'] for r in done)} unittest and {sum(r['pytest']['tests'] for r in done)} pytest tests run, "
          f"{len(bad)} failed" + (f", {jobs - len(done)} process(es) without a report" if len(done) < jobs else "") + ("; the pytest-style modules were NOT RUN" if skipped else ""))
    print("\n".join(f"  {x}" for x in bad), end="\n" if bad else "")
    return 0 if len(done) == jobs and not any(codes) else 1


def imports_pytest(path):
    """True when importing the module imports pytest (statements outside function bodies)."""
    try:
        text = Path(path).read_text(encoding="utf-8")
        if "pytest" not in text:
            return False
        nodes = list(ast.parse(text, filename=str(path)).body)
    except (OSError, SyntaxError, UnicodeDecodeError, ValueError):
        return False  # unittest discovery then reports the broken module itself
    while nodes:
        node = nodes.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        if isinstance(node, ast.Import) and any(a.name.split(".")[0] == "pytest" for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and not node.level and (node.module or "").split(".")[0] == "pytest":
            return True
        nodes.extend(ast.iter_child_nodes(node))
    return False


class Loader(unittest.TestLoader):
    """unittest discovery that leaves out modules importing pytest and lists them in ``pytest_files``."""

    def __init__(self):
        super().__init__()
        self.pytest_files = []

    def _match_path(self, path, full_path, pattern):
        # The hook unittest.TestLoader documents: "override this method to use alternative matching strategy".
        if not super()._match_path(path, full_path, pattern):
            return False
        if imports_pytest(full_path):
            self.pytest_files.append(Path(os.path.relpath(full_path, ROOT)).as_posix())
            return False
        return True


def run_pytest(files, required=False):
    """Run pytest-style modules in a pytest child process and count each test case from its JUnit XML.

    Without an importable pytest the modules are SKIPPED, never passed; ``ok`` is then False only when ``required``."""
    out = {"modules": list(files), "status": "NONE", "version": None, "tests": 0, "passed": 0, "failed": 0,
           "errors": 0, "skipped": 0, "failures": [], "error_ids": [], "returncode": None, "wall_seconds": 0.0,
           "ok": True}
    if not files:
        return out
    if util.find_spec("pytest") is None:
        out.update(status="SKIPPED", ok=not required,
                   reason="pytest is not importable here; install requirements-pytest.lock to run these modules")
        if required:
            out["error_ids"].append("pytest-style modules not run: pytest is not importable (--require-pytest)")
            out["errors"] = 1
        return out
    out["version"] = metadata.version("pytest")
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "pytest.xml"
        done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rfE", "-p", "no:cacheprovider",
                               f"--rootdir={ROOT}", f"--junitxml={xml}", *files], cwd=ROOT)
        out["returncode"] = done.returncode
        cases = list(ElementTree.parse(xml).getroot().iter("testcase")) if xml.exists() else []
    out["wall_seconds"] = time.perf_counter() - started
    for case in cases:
        ident = f"{case.get('classname')}.{case.get('name')}"
        if case.find("failure") is not None:
            out["failures"].append(ident)
        elif case.find("error") is not None:
            out["error_ids"].append(ident)
        elif case.find("skipped") is not None:
            out["skipped"] += 1
        else:
            out["passed"] += 1
    out.update(tests=len(cases), failed=len(out["failures"]), errors=len(out["error_ids"]))
    # pytest exits 1 on failed tests, 2-4 on an interrupted or broken run, 5 when no test was collected at all.
    clean = done.returncode == 0 or (done.returncode == 5 and not cases)
    out["status"] = "RAN" if clean or done.returncode == 1 else "ERROR"
    out["ok"] = clean and not out["failures"] and not out["error_ids"]
    if not out["ok"] and not out["failures"] and not out["error_ids"]:
        out["error_ids"].append(f"pytest exited {done.returncode} on {', '.join(files)}")
        out["errors"] = 1
    return out


def warn_pytest_skipped(info):
    """The loud warning for pytest-style modules that did not run."""
    lines = [f"WARNING: {len(info['modules'])} pytest-style test module(s) were NOT RUN and are SKIPPED, not passed:",
             *(f"  {path}" for path in info["modules"]), f"  {info['reason']}"]
    bar = "!" * 100
    print("\n".join((bar, *lines, bar)), file=sys.stderr, flush=True)


def _class_fixture_id(test):
    """Return the class id carried by unittest's setUpClass skip holder."""
    ident = test.id() if hasattr(test, "id") else ""
    prefix = "setUpClass ("
    if ident.startswith(prefix) and ident.endswith(")"):
        return ident[len(prefix):-1]
    return None


def _test_class_id(test):
    cls = type(test)
    return f"{cls.__module__}.{cls.__qualname__}"


def summarize_counts(selected, result, suite, collected_count):
    """Distinguish started methods from methods blocked by a class fixture.

    unittest records a ``setUpClass`` SkipTest as one skip holder, even when
    several selected methods in that class were never started. Direct method
    skips are TestCase records and are included in ``result.testsRun``.
    """
    direct_skips = []
    direct_skip_methods = set()
    class_skips = []
    selected_by_class = {}
    for test in selected:
        if isinstance(test, unittest.case.TestCase):
            selected_by_class.setdefault(_test_class_id(test), []).append(test)

    for test, reason in result.skipped:
        if isinstance(test, unittest.case.TestCase):
            direct_skips.append({"test": test.id(), "reason": reason})
            direct_skip_methods.add(test.id())
            continue
        fixture_class = _class_fixture_id(test)
        if fixture_class is not None:
            class_skips.append({
                "class": fixture_class,
                "selected_methods": len(selected_by_class.get(fixture_class, ())),
                "reason": reason,
            })

    return {
        "selected": len(selected),
        "started": result.testsRun,
        "direct_skipped_methods": len(direct_skip_methods),
        "direct_skips": direct_skips,
        "class_fixture_skipped_methods": sum(item["selected_methods"] for item in class_skips),
        "class_fixture_skips": class_skips,
        "fast_deferred_methods": collected_count - len(selected) if suite == "fast" else 0,
    }


class Result(unittest.TextTestResult):
    def startTest(self, test):
        self.started = time.perf_counter()
        super().startTest(test)

    def stopTest(self, test):
        self.timings.append({"test": test.id(), "seconds": time.perf_counter() - self.started})
        super().stopTest(test)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.timings = []


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("full", "fast", "simulation"), default="full")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--report", type=Path, help="new JSON report, outside the repository")
    parser.add_argument("--require-pytest", action="store_true",
                        help="fail when pytest-style modules cannot run because pytest is missing (CI)")
    parser.add_argument("--jobs", type=int, default=1, help="run whole test modules in this many processes side by side (3 on a machine of 4 cores)")
    parser.add_argument("--share", help=argparse.SUPPRESS)  # k/n, given by --jobs to each process
    args = parser.parse_args(argv)
    if args.jobs > 1 and (args.list or args.report or args.share):
        parser.error("--jobs goes with --suite and --require-pytest only")
    if args.report and (args.report.resolve().is_relative_to(ROOT) or args.report.exists()):
        parser.error("--report must be a new file outside the repository")
    if args.jobs > 1:
        return side_by_side(args.suite, args.jobs, args.require_pytest)
    discovery_started = time.perf_counter()
    loader = Loader()
    tests = list(flatten(loader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))))
    discovery_seconds = time.perf_counter() - discovery_started
    chosen = select(tests, args.suite)
    # The pytest-style modules hold no simulation class: they run with fast and full, like any new test.
    pytest_files = loader.pytest_files if args.suite != "simulation" else []
    if args.share:
        k, n = map(int, args.share.split("/"))
        chosen, pytest_files = share(chosen, k, n), pytest_files if k == 0 else []
    if args.list:
        print("\n".join([*(test.id() for test in chosen), *(f"pytest:{path}" for path in pytest_files)]))
        return 0
    print(f"{args.suite}: selected {len(chosen)}/{len(tests)} unittest tests and {len(pytest_files)} pytest-style "
          "module(s); full suite remains the commit gate", flush=True)
    for ident, why in FROZEN_LIVE_LANE.items():
        print(f"  left out by name: {ident} ({why})", flush=True)
    if pytest_files and util.find_spec("pytest") is None:
        warn_pytest_skipped(run_pytest(pytest_files))
    started = time.perf_counter()
    result = unittest.TextTestRunner(verbosity=1, resultclass=Result).run(unittest.TestSuite(chosen))
    pytest_info = run_pytest(pytest_files, required=args.require_pytest)
    counts = summarize_counts(chosen, result, args.suite, len(tests))
    report = {"suite": args.suite, "selected": len(chosen), "collected": len(tests),
              "started": counts["started"], "tests_run": result.testsRun,
              "direct_skipped_methods": counts["direct_skipped_methods"],
              "direct_skips": counts["direct_skips"],
              "class_fixture_skipped_methods": counts["class_fixture_skipped_methods"],
              "class_fixture_skips": counts["class_fixture_skips"],
              "fast_deferred_methods": counts["fast_deferred_methods"],
              "wall_seconds": time.perf_counter() - started,
              "successful": result.wasSuccessful() and pytest_info["ok"],
              "skipped": [(t.id(), why) for t, why in result.skipped] +
                         [(path, pytest_info["reason"]) for path in pytest_info["modules"]
                          if pytest_info["status"] == "SKIPPED"],
              "failures": [t.id() for t, _ in result.failures] + pytest_info["failures"],
              "errors": [t.id() for t, _ in result.errors] + pytest_info["error_ids"],
              "pytest": pytest_info,
              "left_out_by_name": FROZEN_LIVE_LANE,
              "timings": sorted(result.timings, key=lambda x: x["seconds"], reverse=True)}
    from lab import runtime
    from scripts.orchestrate_forward import code_version
    report.update(environment=runtime.environment(ROOT), source=code_version(ROOT), discovery_seconds=discovery_seconds)
    if args.report:
        with args.report.open("x") as stream:
            json.dump(report, stream, indent=2)
    print(f"test accounting: selected {counts['selected']}; started {counts['started']}; "
          f"direct method skips {counts['direct_skipped_methods']}; "
          f"class-fixture-skipped methods {counts['class_fixture_skipped_methods']}")
    for item in counts["class_fixture_skips"]:
        print(f"  setUpClass skipped {item['selected_methods']} selected method(s) in "
              f"{item['class']}: {item['reason']}")
    if args.suite == "fast":
        print(f"fast profile deferred {counts['fast_deferred_methods']} simulation-profile methods; "
              "full suite remains the commit gate")
    if pytest_info["status"] == "SKIPPED":
        warn_pytest_skipped(pytest_info)
        if args.require_pytest:
            print("--require-pytest: pytest-style modules could not run; the check fails", file=sys.stderr)
    elif pytest_info["status"] != "NONE":
        print(f"pytest-style modules ({len(pytest_files)}, pytest {pytest_info['version']}, {pytest_info['status']}): "
              f"{pytest_info['tests']} tests, {pytest_info['passed']} passed, {pytest_info['failed']} failed, "
              f"{pytest_info['errors']} errors, {pytest_info['skipped']} skipped")
    for item in report["timings"][:5]:
        print(f"{item['seconds']:.3f}s {item['test']}")
    return 0 if report["successful"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
