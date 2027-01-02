"""Workflow backups: R1453 clock window, Deribit hour skip, concurrency, cuho branch check."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WF = ROOT / ".github" / "workflows"
UNSAFE_REBASE = re.compile(r"git pull\b[^\n]*--rebase\b[^\n]*\|\|\s*true")
SAFE_REBASE = "|| { git rebase --abort; false; }"
sys.path.insert(0, str(ROOT / "scripts"))
import frozen_inputs_check as frozen  # noqa: E402


def text(name):
    return (WF / name).read_text(encoding="utf-8")


def git(repo, *args, check=True):
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        check=check,
        capture_output=True,
        text=True,
    )


def write_commit(repo, name, body, message):
    (Path(repo) / name).write_text(body, encoding="utf-8")
    git(repo, "add", name)
    git(repo, "commit", "-q", "-m", message)


def rebase_in_progress(repo):
    git_dir = Path(git(repo, "rev-parse", "--git-dir").stdout.strip())
    if not git_dir.is_absolute():
        git_dir = Path(repo) / git_dir
    return (git_dir / "rebase-merge").exists() or (git_dir / "rebase-apply").exists()


class ClockBackup(unittest.TestCase):
    def test_minutes_dispatch_stops_before_1030_paris(self):
        clock = text("claude-clock.yml")
        self.assertIn("claude-xyz-minutes.yml", clock)
        self.assertIn('paris_hm" -ge 711', clock)
        self.assertIn('paris_hm" -lt 1030', clock)
        self.assertNotIn("record_xyz_minutes.py", clock)

    def test_minutes_workflow_still_calls_the_frozen_recorder_unchanged(self):
        wf = text("claude-xyz-minutes.yml")
        self.assertIn("python3 scripts/record_xyz_minutes.py --out .minutes-data", wf)
        self.assertNotIn("--force", wf)

    def test_deribit_backup_at_minute_11_and_recorder_keeps_41(self):
        clock = text("claude-clock.yml")
        self.assertIn("claude-deribit-chain.yml", clock)
        self.assertIn('m -ge 11', clock)
        deribit = text("claude-deribit-chain.yml")
        self.assertIn("11,41", deribit)
        self.assertIn("concurrency:", deribit)
        self.assertIn("cancel-in-progress: false", deribit)


class DeribitNoDuplicate(unittest.TestCase):
    def test_workflow_skips_an_existing_hour_before_record_and_before_commit(self):
        wf = text("claude-deribit-chain.yml")
        self.assertIn('.deribit-data/$day/$hh.parquet', wf)
        self.assertIn("FETCH_HEAD:${day}/${hh}.parquet", wf)
        self.assertLess(wf.index("Skip an hour already complete"), wf.index("python3 scripts/record_deribit_hourly.py"))
        self.assertLess(wf.index("origin already has"), wf.index("git commit"))


class ConcurrencyAndCuho(unittest.TestCase):
    def test_overlapping_listens_are_not_serialized(self):
        # A workflow concurrency group keeps only one pending run. A cancelled listen loses coverage
        # that cannot be fetched later. Races are handled only at push: rebase and retry.
        for name, branch in (
            ("claude-lighter-best.yml", "claude/lighter-best-data"),
            ("claude-lighter-quoters.yml", "claude/lighter-quoters-data"),
            ("claude-xyz-trades.yml", "claude/xyz-trades-data"),
        ):
            wf = text(name)
            self.assertNotIn("concurrency:", wf)
            self.assertIn(f"git pull -q --rebase origin {branch} {SAFE_REBASE}", wf)
            self.assertIn("pushed after rebase", wf)

    def test_cuho_orphans_only_when_the_branch_is_absent(self):
        wf = text("claude-cuho-recorder.yml")
        self.assertIn("git ls-remote --exit-code --heads origin claude/cuho-data", wf)
        self.assertIn('"$rc" -eq 2', wf)
        self.assertIn("cannot read origin's branches", wf)


class RebaseConflict(unittest.TestCase):
    def test_no_workflow_swallows_a_failed_rebase(self):
        hits = []
        for path in sorted(WF.glob("*.yml")):
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if UNSAFE_REBASE.search(line):
                    hits.append(f"{path.name}:{n}:{line.strip()}")
        self.assertEqual(hits, [], "unsafe rebase || true remains:\n" + "\n".join(hits))

    def test_fixed_recorders_abort_a_failed_rebase(self):
        for name in (
            "claude-book-costs-recorder.yml",
            "claude-cuho-recorder.yml",
            "claude-deribit-chain.yml",
            "claude-futroll-recorder.yml",
            "claude-hlvaults-recorder.yml",
            "claude-lighter-best.yml",
            "claude-lighter-quoters.yml",
            "claude-pendle-recorder.yml",
            "claude-vol-books.yml",
            "claude-xyz-books.yml",
            "claude-xyz-minutes.yml",
            "claude-xyz-trades.yml",
        ):
            self.assertIn(SAFE_REBASE, text(name), name)
        books = text("claude-book-costs-recorder.yml")
        self.assertIn('if git pull -q --rebase --autostash origin "$br" && git push -q origin "HEAD:$br"', books)

    def test_frozen_workflows_were_left_alone(self):
        frozen_paths = {
            path for path in frozen.load_map()
            if path.startswith(".github/workflows/") and path.endswith(".yml")
        }
        self.assertIn(".github/workflows/claude-futroll.yml", frozen_paths)
        for path in sorted(frozen_paths):
            wf = (ROOT / path).read_text(encoding="utf-8")
            self.assertNotIn(SAFE_REBASE, wf, path)
            self.assertIsNone(UNSAFE_REBASE.search(wf), path)

    def test_conflict_aborts_and_keeps_the_local_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            origin = root / "origin.git"
            local = root / "local"
            other = root / "other"
            git(root, "init", "-q", "--bare", str(origin))
            git(root, "clone", "-q", str(origin), str(local))
            git(local, "config", "user.name", "recorder")
            git(local, "config", "user.email", "recorder@test")
            git(local, "checkout", "-q", "-b", "main")
            write_commit(local, "hour.txt", "base\n", "base")
            git(local, "push", "-q", "origin", "HEAD:main")
            git(root, "clone", "-q", "-b", "main", str(origin), str(other))
            git(other, "config", "user.name", "other")
            git(other, "config", "user.email", "other@test")

            write_commit(other, "hour.txt", "from other\n", "other hour")
            git(other, "push", "-q", "origin", "HEAD:main")
            write_commit(local, "hour.txt", "from local\n", "local hour")
            local_sha = git(local, "rev-parse", "HEAD").stdout.strip()

            pushed = git(local, "push", "-q", "origin", "HEAD:main", check=False)
            self.assertNotEqual(pushed.returncode, 0)

            # Old loop: || true leaves the rebase open. HEAD is then origin's tip,
            # so the next push succeeds and the local hour never reaches the branch.
            git(local, "pull", "-q", "--rebase", "origin", "main", check=False)
            self.assertTrue(rebase_in_progress(local))
            self.assertEqual(
                git(local, "rev-parse", "HEAD").stdout.strip(),
                git(local, "rev-parse", "origin/main").stdout.strip(),
            )
            swallowed = git(local, "push", "-q", "origin", "HEAD:main", check=False)
            self.assertEqual(swallowed.returncode, 0)
            origin_log = git(origin, "log", "--format=%s", "main").stdout
            self.assertNotIn("local hour", origin_log)
            git(local, "rebase", "--abort")
            self.assertFalse(rebase_in_progress(local))
            self.assertEqual(git(local, "rev-parse", "HEAD").stdout.strip(), local_sha)

            # New loop: abort keeps the local commit, and the step fails instead of
            # reporting a push that dropped the hour.
            conflict = git(local, "pull", "-q", "--rebase", "origin", "main", check=False)
            self.assertNotEqual(conflict.returncode, 0)
            aborted = git(local, "rebase", "--abort", check=False)
            self.assertEqual(aborted.returncode, 0)
            self.assertFalse(rebase_in_progress(local))
            self.assertEqual(git(local, "rev-parse", "HEAD").stdout.strip(), local_sha)
            self.assertEqual((local / "hour.txt").read_text(encoding="utf-8"), "from local\n")
            still_rejected = git(local, "push", "-q", "origin", "HEAD:main", check=False)
            self.assertNotEqual(still_rejected.returncode, 0)
            self.assertNotIn("local hour", git(origin, "log", "--format=%s", "main").stdout)

            # A later non-conflicting hour rebases and retries cleanly.
            git(local, "reset", "-q", "--hard", "HEAD~1")
            write_commit(other, "other-hour.txt", "sibling\n", "non-conflicting hour")
            git(other, "push", "-q", "origin", "HEAD:main")
            write_commit(local, "local-hour.txt", "kept\n", "local sibling")
            retry_push = git(local, "push", "-q", "origin", "HEAD:main", check=False)
            self.assertNotEqual(retry_push.returncode, 0)
            git(local, "pull", "-q", "--rebase", "origin", "main")
            self.assertFalse(rebase_in_progress(local))
            git(local, "push", "-q", "origin", "HEAD:main")
            git(other, "pull", "-q", "--rebase", "origin", "main")
            self.assertEqual((other / "local-hour.txt").read_text(encoding="utf-8"), "kept\n")
            self.assertEqual((other / "other-hour.txt").read_text(encoding="utf-8"), "sibling\n")


if __name__ == "__main__":
    unittest.main()
