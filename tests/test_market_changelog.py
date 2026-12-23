"""Known-answer tests for scripts/market_changelog.py (CHANGELOG unit, 2026-12-23)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import market_changelog as mc  # noqa: E402
from lab import power as pw  # noqa: E402


def _row(**kw):
    r = {c: "" for c in mc.COLS}
    r.update(cid="X1", date="2026-03-13", mechanism="liquidity-for-time; credit and depeg", coverage_status="new",
             candidate="M1243", source_url="https://example.org/a", lab_coverage="M530")
    r.update(kw)
    return r


class CheckTest(unittest.TestCase):
    def test_valid_row_passes(self):
        self.assertEqual(mc.check([_row()], known={"M530"}), [])

    def test_month_date_in_scope(self):
        self.assertEqual(mc.check([_row(date="2025-07")], known={"M530"}), [])

    def test_out_of_scope_date(self):
        errs = mc.check([_row(date="2025-06-30")], known={"M530"})
        self.assertTrue(any("outside" in e for e in errs), errs)

    def test_unknown_mechanism(self):
        errs = mc.check([_row(mechanism="magic")], known={"M530"})
        self.assertTrue(any("taxonomy" in e for e in errs), errs)

    def test_candidate_outside_block_and_not_new(self):
        errs = mc.check([_row(candidate="M1246", coverage_status="covered")], known={"M530"})
        self.assertTrue(any("outside" in e for e in errs), errs)
        self.assertTrue(any("new instance" in e for e in errs), errs)

    def test_unknown_registry_id(self):
        errs = mc.check([_row(lab_coverage="M530, R9999")], known={"M530"})
        self.assertTrue(any("R9999" in e for e in errs), errs)

    def test_duplicate_id(self):
        errs = mc.check([_row(), _row()], known={"M530"})
        self.assertTrue(any("duplicate" in e for e in errs), errs)


class EpisodeTest(unittest.TestCase):
    def test_two_episodes_split_by_a_14_day_gap(self):
        waits = [0, 6, 7] + [0] * 14 + [8, 0]
        rows = [{"date": f"2025-01-{i + 1:02d}", "exit_wait": w} for i, w in enumerate(waits)]
        eps = mc.queue_episodes(rows, min_wait=5.0, gap_days=14)
        self.assertEqual([(e["start"], e["end"], e["days"], e["max_wait"]) for e in eps],
                         [("2025-01-02", "2025-01-03", 2, 7.0), ("2025-01-18", "2025-01-18", 1, 8.0)])

    def test_short_dip_keeps_one_episode(self):
        rows = [{"date": f"2025-02-{i + 1:02d}", "exit_wait": w} for i, w in enumerate([6, 0, 0, 9])]
        eps = mc.queue_episodes(rows)
        self.assertEqual(len(eps), 1)
        self.assertEqual((eps[0]["days"], eps[0]["max_wait"]), (2, 9.0))


class WindDownTest(unittest.TestCase):
    def test_filters_title_and_cut(self):
        props = [{"id": "1", "title": "Wind down AAA-USD and BBB-USD markets", "voting_end_time": "2026-09-04T10:00Z",
                  "status": "PASSED"},
                 {"id": "2", "title": "Wind down CCC-USD", "voting_end_time": "2026-10-29T10:00Z", "status": "PASSED"},
                 {"id": "3", "title": "Community pool spend", "voting_end_time": "2026-05-01T10:00Z", "status": "PASSED"},
                 {"id": "4", "title": "Wind down DDD-USD", "voting_end_time": "2026-05-01T10:00Z",
                  "status": "PROPOSAL_STATUS_REJECTED"}]
        out = mc.wind_down_events(props, cut="2026-10-01")
        self.assertEqual([(e["id"], e["markets_in_title"]) for e in out], [("1", 2)])


class KnownAnswers(unittest.TestCase):
    def test_sha256_abc(self):
        self.assertEqual(mc.sha256(b"abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_mde_numbers_in_the_review(self):
        # (z95 + z80) = 1.6449 + 0.8416 = 2.4865; M1241: sigma 2 bp/day, 4 episodes -> 2.4865 * 2 / 2
        self.assertAlmostEqual(pw.mde(2.0, 4), 2.4865, places=3)
        # M1242: sd 0.72%/week, 34 weeks -> 2.4865 * 0.72 / sqrt(34) = 0.3070 %/week = 4.386 bp/day
        self.assertAlmostEqual(pw.mde(0.72, 34), 0.3070, places=3)
        self.assertAlmostEqual(pw.mde(0.72, 34) * 100 / 7, 4.386, places=2)


if __name__ == "__main__":
    unittest.main()
