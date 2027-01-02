"""Workflow backups: R1453 clock window, Deribit hour skip, concurrency, cuho branch check."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WF = ROOT / ".github" / "workflows"


def text(name):
    return (WF / name).read_text(encoding="utf-8")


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
            self.assertIn(f"git pull -q --rebase origin {branch}", wf)
            self.assertIn("pushed after rebase", wf)

    def test_cuho_orphans_only_when_the_branch_is_absent(self):
        wf = text("claude-cuho-recorder.yml")
        self.assertIn("git ls-remote --exit-code --heads origin claude/cuho-data", wf)
        self.assertIn('"$rc" -eq 2', wf)
        self.assertIn("cannot read origin's branches", wf)


if __name__ == "__main__":
    unittest.main()
