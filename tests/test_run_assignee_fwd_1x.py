"""R1457: leverage-1 hold, skip, and equality with the frozen cut at 4,000."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_assignee as a  # noqa: E402
import run_assignee_fwd_1x as x  # noqa: E402


def lots(*rows):
    return pd.DataFrame(rows, columns=["t0", "end", "part", "ask", "after", "day"])


class Companion(unittest.TestCase):
    def test_skip_refuses_a_lot_that_would_exceed_2000(self):
        q = lots((0, 5000, 1500.0, 23.0, 0.0, "2026-10-01"),
                 (1000, 5000, 1500.0, 23.0, 0.0, "2026-10-01"),
                 (6000, 7000, 1500.0, 23.0, 0.0, "2026-10-01"))
        got = x.skip_hold(q, 2000.0)
        self.assertEqual(got.t0.tolist(), [0, 6000])
        self.assertEqual(got.part.tolist(), [1500.0, 1500.0])

    def test_skip_keeps_a_lot_that_fits_exactly(self):
        q = lots((0, 5000, 800.0, 23.0, 0.0, "2026-10-01"),
                 (1000, 5000, 1200.0, 23.0, 0.0, "2026-10-01"))
        got = x.skip_hold(q, 2000.0)
        self.assertEqual(got.part.tolist(), [800.0, 1200.0])

    def test_hold_4000_cut_equals_frozen_cap_open(self):
        q = lots((0, 9000, 1500.0, 23.0, 0.0, "2026-10-01"),
                 (1000, 9001, 1500.0, 23.0, 0.0, "2026-10-01"),
                 (2000, 9001, 1500.0, 23.0, 0.0, "2026-10-01"),
                 (3000, 9001, 1500.0, 23.0, 0.0, "2026-10-01"),
                 (9001, 9999, 1500.0, 23.0, 0.0, "2026-10-01"))
        got, want = x.hold(q, 4000.0, "cut"), a.cap_open(q, 4000.0)
        self.assertEqual(got.t0.tolist(), want.t0.tolist())
        self.assertEqual(got.part.tolist(), want.part.tolist())
        self.assertEqual(x.same(), "same: hold 4,000 with the frozen cut equals cap_open")

    def test_frozen_cut_still_trims_a_lot_the_skip_would_drop(self):
        q = lots((0, 9000, 1500.0, 23.0, 0.0, "2026-10-01"),
                 (1000, 9000, 1500.0, 23.0, 0.0, "2026-10-01"))
        cut = a.cap_open(q, 2000.0)
        skip = x.skip_hold(q, 2000.0)
        self.assertEqual(cut.part.tolist(), [1500.0, 500.0])
        self.assertEqual(skip.part.tolist(), [1500.0])

    def test_money_uses_the_named_fee(self):
        q = lots((0, 1, 2000.0, 23.0, 5.0, "2026-10-01"))
        self.assertAlmostEqual(float(x.money_at(q, 10.0).iloc[0]), 2000.0 * (23.0 - 10.0 - 5.0) / 1e4)
        self.assertAlmostEqual(float(x.money_at(q, 46.0).iloc[0]), 2000.0 * (23.0 - 46.0 - 5.0) / 1e4)

    def test_no_look_before_the_date(self):
        with mock.patch.object(x.dt, "datetime") as d:
            d.now.return_value.timestamp.return_value = x.f.END + 3600
            with self.assertRaises(SystemExit) as e:
                x.look()
        self.assertIn("not before", str(e.exception))

    def test_verify_is_required_before_count(self):
        with mock.patch.object(x, "frozen_page", side_effect=SystemExit("changed since the freeze: PREREG.md")):
            with self.assertRaises(SystemExit):
                x.count()


if __name__ == "__main__":
    unittest.main()
