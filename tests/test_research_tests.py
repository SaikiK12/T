"""scripts/research_tests.py: validate, plan, dry-run, execute and report CLI."""
import contextlib
import io
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest

from lab import test_manifest as tm
from scripts import research_tests


ROOT = Path(__file__).resolve().parents[1]


def run_cli(*argv):
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = research_tests.main(list(argv))
    return code, stdout.getvalue(), stderr.getvalue()


class ValidateAndPlanTests(unittest.TestCase):
    def test_validate_synthetic_profile_is_ready(self):
        code, stdout, stderr = run_cli("--root", str(ROOT), "validate", "--profile", "synthetic")
        self.assertEqual(code, 0, stderr)
        payload = json.loads(stdout)
        self.assertEqual(payload["manifest"], "research/test_manifest.json")
        self.assertEqual(payload["profile"], "synthetic")
        self.assertGreater(payload["entries"], 0)
        self.assertEqual(payload["errors"], 0)
        self.assertEqual(payload["warnings"], 0)
        self.assertTrue(all(check["status"] == "READY" for check in payload["checks"]))

    def test_plan_writes_json_and_github_output(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "plan.json"
            github = Path(directory) / "github.txt"
            code, stdout, stderr = run_cli(
                "--root", str(ROOT), "plan", "--profile", "synthetic", "--max-parallel", "3",
                "--out", str(out), "--github-output", str(github))
            self.assertEqual(code, 0, stderr)
            plan = json.loads(out.read_text())
            self.assertEqual(plan["profile"], "synthetic")
            self.assertEqual(plan["max_parallel"], 3)
            self.assertEqual(json.loads(stdout)["shard_count"], plan["shard_count"])
            outputs = dict(line.split("=", 1) for line in github.read_text().splitlines())
            self.assertEqual(outputs["count"], str(plan["shard_count"]))
            self.assertEqual(outputs["entry_count"], str(plan["entry_count"]))
            self.assertEqual(outputs["needs_engine"], "false")
            self.assertEqual(outputs["max_parallel"], "3")
            self.assertEqual(json.loads(outputs["matrix"]), plan["matrix"])

    def test_real_profile_requires_explicit_allow_flag(self):
        for command in ("plan", "run"):
            with self.subTest(command=command):
                code, _, stderr = run_cli("--root", str(ROOT), command, "--profile", "real")
                self.assertEqual(code, 2)
                self.assertIn("allow-real-data", stderr)

    def test_unknown_entry_is_rejected(self):
        code, _, stderr = run_cli("--root", str(ROOT), "run", "--profile", "synthetic",
                                  "--entry", "does-not-exist", "--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("not in profile", stderr)


class RunAndReportTests(unittest.TestCase):
    def test_dry_run_plans_one_entry_without_receipts(self):
        with tempfile.TemporaryDirectory() as directory:
            receipts = Path(directory) / "receipts"
            code, stdout, stderr = run_cli(
                "--root", str(ROOT), "run", "--profile", "synthetic",
                "--entry", "synthetic-forecast", "--dry-run",
                "--receipts-dir", str(receipts), "--run-id", "dry_run")
            self.assertEqual(code, 0, stderr)
            rows = [json.loads(line) for line in stdout.splitlines()]
            self.assertEqual(rows, [{"entry_id": "synthetic-forecast", "status": "PLANNED",
                                     "reason": None, "run_id": "dry_run"}])
            self.assertFalse(receipts.exists())

    def test_temp_manifest_executes_python_entry_end_to_end(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "research").mkdir()
            manifest = {
                "schema_version": 1,
                "defaults": {"timeout_seconds": 30, "env": {"PYTHONHASHSEED": "0"}},
                "entries": [{
                    "id": "python-fixture",
                    "path": "lane",
                    # The synthetic/fast profiles allow only unittest runners (M-16),
                    # so the python runner fixture lives in the full profile.
                    "profiles": ["full"],
                    "runner": {"kind": "python", "argv": [
                        "{python}", "-c",
                        "import os, pathlib; "
                        "pathlib.Path('runner-output.txt').write_text("
                        "os.environ['RESEARCH_TEST_ENTRY'] + ':' + os.environ['RESEARCH_TEST_PROFILE'])",
                    ]},
                    "data": {"mode": "synthetic"},
                    "timeout_seconds": 30,
                }],
            }
            (root / "research" / "test_manifest.json").write_text(json.dumps(manifest))
            receipts = root / "receipts"
            code, stdout, stderr = run_cli(
                "--root", str(root), "run", "--profile", "full", "--run-id", "run1",
                "--receipts-dir", str(receipts))
            self.assertEqual(code, 0, stderr)
            self.assertEqual(json.loads(stdout)["status"], "SUCCESS")
            self.assertEqual((root / "runner-output.txt").read_text(), "python-fixture:full")
            receipt = json.loads((receipts / "run1" / "python-fixture.json").read_text())
            self.assertEqual(receipt["status"], "SUCCESS")
            self.assertEqual(receipt["profile"], "full")
            self.assertEqual(receipt["run_id"], "run1")
            self.assertTrue((receipts / "run1" / "python-fixture.log").is_file())

    def test_report_command_writes_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipts = root / "receipts" / "run1"
            receipts.mkdir(parents=True)
            (receipts / "synthetic-forecast.json").write_text(json.dumps({
                "schema_version": 1, "run_id": "run1", "entry_id": "synthetic-forecast",
                "status": "SUCCESS", "started_at": "2026-12-03T00:00:00+00:00",
                "finished_at": "2026-12-03T00:00:01+00:00", "native_verdict": None,
                "trials": None, "costs": None,
            }))
            out_dir = root / "report"
            code, stdout, stderr = run_cli(
                "--root", str(ROOT), "report", "--profile", "synthetic",
                "--receipts-dir", str(root / "receipts"), "--out-dir", str(out_dir))
            self.assertEqual(code, 0, stderr)
            payload = json.loads(stdout)
            expected = len(tm.select_entries(tm.load_manifest(root=ROOT), "synthetic"))
            self.assertEqual(payload["summary"]["entries"], expected)
            report = json.loads((out_dir / "report.json").read_text())
            entry = next(item for item in report["entries"] if item["id"] == "synthetic-forecast")
            self.assertEqual(entry["run_status"], "SUCCESS")
            self.assertEqual(entry["issues"], [])
            markdown = (out_dir / "report.md").read_text()
            self.assertIn("# Global research test report", markdown)
            self.assertIn("synthetic-forecast", markdown)

    def test_bad_manifest_path_is_reported_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "research").mkdir()
            (root / "research" / "test_manifest.json").write_text("{bad")
            code, _, stderr = run_cli("--root", str(root), "validate")
            self.assertEqual(code, 2)
            self.assertIn("research tests:", stderr)
            self.assertIn("ManifestError", stderr)


def write_manifest(root, entries, **extra):
    (root / "research").mkdir(parents=True, exist_ok=True)
    manifest = {"schema_version": 1, "defaults": {"timeout_seconds": 30}, "entries": entries, **extra}
    (root / "research" / "test_manifest.json").write_text(json.dumps(manifest))


def python_entry(entry_id, code, **extra):
    return {"id": entry_id, "path": "lane", "profiles": ["full"], "data": {"mode": "synthetic"},
            "runner": {"kind": "python", "argv": ["{python}", "-c", code]}, **extra}


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        write_manifest(self.root, [
            python_entry("b", "open('b.ran', 'w').write('x')", depends_on=["a"]),
            python_entry("a", "open('a.ran', 'w').write('x')"),
            python_entry("c", "pass")])

    def run_cli(self, *argv):
        return run_cli("--root", str(self.root), "run", "--profile", "full",
                       "--receipts-dir", str(self.root / "receipts"), *argv)

    def test_selecting_a_dependent_without_its_dependency_is_rejected(self):
        code, _, stderr = self.run_cli("--entry", "b", "--run-id", "r1")
        self.assertEqual(code, 2)
        self.assertIn("dependency a is not in the selection", stderr)
        self.assertFalse((self.root / "b.ran").exists())
        self.assertFalse((self.root / "receipts").exists())

    def test_selection_out_of_dependency_order_is_rejected(self):
        code, _, stderr = self.run_cli("--entry", "b", "--entry", "a", "--run-id", "r1")
        self.assertEqual(code, 2)
        self.assertIn("must be listed before", stderr)
        self.assertFalse((self.root / "b.ran").exists())

    def test_duplicate_entries_are_rejected(self):
        code, _, stderr = self.run_cli("--entry", "a", "--entry", "a", "--run-id", "r1")
        self.assertEqual(code, 2)
        self.assertIn("more than once", stderr)

    def test_dependency_closed_selection_runs_in_order(self):
        code, stdout, stderr = self.run_cli("--entries", "a,b", "--run-id", "r1")
        self.assertEqual(code, 0, stderr)
        self.assertEqual([json.loads(line)["entry_id"] for line in stdout.splitlines()], ["a", "b"])
        self.assertTrue((self.root / "b.ran").exists())

    def test_whole_profile_runs_dependencies_first_even_if_listed_later(self):
        code, stdout, stderr = self.run_cli("--run-id", "r1")
        self.assertEqual(code, 0, stderr)
        order = [json.loads(line)["entry_id"] for line in stdout.splitlines()]
        self.assertLess(order.index("a"), order.index("b"))
        self.assertEqual(sorted(order), ["a", "b", "c"])

    def test_run_id_traversal_is_rejected_before_anything_runs(self):
        code, _, stderr = self.run_cli("--entry", "a", "--run-id", "../../esc")
        self.assertEqual(code, 2)
        self.assertIn("run id", stderr)
        self.assertFalse((self.root / "a.ran").exists())
        self.assertFalse((self.root / "receipts").exists())

    def test_default_run_id_includes_the_process_id(self):
        code, stdout, stderr = self.run_cli("--entry", "a", "--dry-run")
        self.assertEqual(code, 0, stderr)
        self.assertTrue(json.loads(stdout.splitlines()[0])["run_id"].endswith(f"_p{os.getpid()}"))


class SigtermTests(unittest.TestCase):
    def test_sigterm_to_the_runner_stops_the_child_group(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code = ("import subprocess, sys, time, pathlib\n"
                    "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                    "pathlib.Path('child.pid').write_text(str(p.pid))\n"
                    "time.sleep(60)\n")
            write_manifest(root, [python_entry("slow", code, timeout_seconds=120)])
            runner = subprocess.Popen(
                [sys.executable, str(ROOT / "scripts" / "research_tests.py"), "--root", str(root), "run",
                 "--profile", "full", "--run-id", "sig1", "--receipts-dir", str(root / "receipts")],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            pidfile = root / "child.pid"
            try:
                deadline = time.monotonic() + 20
                while not pidfile.exists() and time.monotonic() < deadline:
                    time.sleep(0.05)
                self.assertTrue(pidfile.exists(), "child never started")
                time.sleep(0.2)
                child = int(pidfile.read_text())
                runner.send_signal(signal.SIGTERM)
                self.assertEqual(runner.wait(timeout=30), 143)
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    try:
                        os.kill(child, 0)
                        state = Path(f"/proc/{child}/stat").read_text().rsplit(")", 1)[1].split()[0]
                    except ProcessLookupError:
                        break
                    except OSError:
                        state = "?"
                    if state == "Z":
                        break
                    time.sleep(0.05)
                else:
                    os.kill(child, signal.SIGKILL)
                    self.fail("child outlived the runner")
            finally:
                if runner.poll() is None:
                    runner.kill()
                runner.communicate()


class StrictReportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        write_manifest(self.root, [
            {"id": "u1", "profiles": ["synthetic"], "data": {"mode": "synthetic"},
             "runner": {"kind": "unittest", "target": "tests.test_lab"}}])

    def report(self, *extra):
        return run_cli("--root", str(self.root), "report", "--profile", "synthetic",
                       "--receipts-dir", str(self.root / "receipts"),
                       "--out-dir", str(self.root / "out"), *extra)

    def write_receipt(self, status="SUCCESS", finished="2026-12-03T00:00:01+00:00"):
        directory = self.root / "receipts" / "run1"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "u1.json").write_text(json.dumps({
            "schema_version": 1, "run_id": "run1", "entry_id": "u1", "status": status,
            "started_at": "2026-12-03T00:00:00+00:00", "finished_at": finished,
            "native_verdict": None, "trials": None, "costs": None}))

    def test_empty_receipts_directory_fails_only_with_strict(self):
        code, _, stderr = self.report()
        self.assertEqual(code, 0, stderr)
        code, stdout, stderr = self.report("--strict")
        self.assertEqual(code, 1)
        self.assertIn("u1: NOT_RUN", stderr)
        self.assertFalse(json.loads(stdout)["strict"]["passed"])
        self.assertTrue((self.root / "out" / "report.json").is_file())  # the report is still written

    def test_clean_receipts_pass_strict(self):
        self.write_receipt()
        code, stdout, stderr = self.report("--strict")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(json.loads(stdout)["strict"], {"passed": True, "reasons": []})

    def test_failed_future_and_unreadable_receipts_fail_strict(self):
        self.write_receipt("FAILED")
        self.assertEqual(self.report("--strict")[0], 1)
        self.assertEqual(self.report()[0], 0)
        self.write_receipt("SUCCESS", finished="2999-01-01T00:00:00+00:00")
        code, _, stderr = self.report("--strict")
        self.assertEqual(code, 1)
        self.assertIn("FUTURE_RECEIPT", stderr)
        (self.root / "receipts" / "run1" / "u1.json").unlink()
        self.write_receipt()
        (self.root / "receipts" / "bad.json").write_text("{bad")
        self.assertEqual(self.report("--strict")[0], 1)


class WorkflowTests(unittest.TestCase):
    """The workflow cannot run here, so pin the properties the audit asked for as text checks."""

    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / ".github" / "workflows" / "research-tests.yml").read_text()

    def test_every_checkout_drops_persisted_credentials(self):
        checkouts = re.findall(r"uses: actions/checkout@[0-9a-f]{40}[^\n]*\n((?:        [^\n]*\n)*)", self.text)
        self.assertEqual(len(checkouts), 3)
        for block in checkouts:
            self.assertIn("persist-credentials: false", block)

    def test_actions_stay_pinned_to_full_shas(self):
        for use in re.findall(r"uses: (\S+)", self.text):
            self.assertRegex(use, r"@[0-9a-f]{40}$")

    def test_runner_is_a_choice_and_real_data_is_gated_to_main(self):
        self.assertRegex(self.text, r"runner:\n(?:        .*\n)*?        type: choice\n        options: \[ubuntu-24\.04\]")
        gate = "github.ref == 'refs/heads/main'"
        self.assertGreaterEqual(self.text.count(gate), 2)  # plan and shard jobs

    def test_untrusted_matrix_values_go_through_env(self):
        for line in self.text.splitlines():
            if "${{ matrix." in line:
                self.assertTrue(line.strip().startswith(("SHARD:", "SHARD_ENTRIES:", "name:", "if:", "timeout-minutes:", "max-parallel:")),
                                line)
        run_blocks = re.findall(r"run: \|\n((?:          .*\n)+)", self.text)
        self.assertTrue(all("${{" not in block for block in run_blocks))

    def test_cancel_in_progress_only_for_pull_requests_and_clean_step_exists(self):
        self.assertIn("cancel-in-progress: ${{ github.event_name == 'pull_request' }}", self.text)
        self.assertIn("git clean -ffdx -e /data/", self.text)

    def test_reduce_uses_strict_and_does_not_swallow_download_errors(self):
        self.assertIn("research_tests.py report --strict", self.text)
        self.assertIsNone(re.search(r"^\s*continue-on-error:", self.text, re.MULTILINE))

    def test_path_filter_covers_inputs_of_the_lanes(self):
        for path in ('".python-version"', '"engine/**"', '"experiments/**/PREREG.md"'):
            self.assertIn(path, self.text)


if __name__ == "__main__":
    unittest.main()
