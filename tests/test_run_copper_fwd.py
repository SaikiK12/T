import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_copper_fwd as r  # noqa: E402

ms = lambda s: int(pd.Timestamp(s, tz="America/New_York").timestamp() * 1000)  # noqa: E731


def feed(rows):
    t = pd.DataFrame([("xyz:COPPER", ms(a), m - .001, m + .001, b, s) for a, m, b, s in rows], columns=r.COLS)
    return lambda day: t[(t.ts >= pd.Timestamp(day, tz="UTC").timestamp() * 1000) & (t.ts < (pd.Timestamp(day, tz="UTC").timestamp() + 86400) * 1000)]


WEEK = [("2026-11-13 15:07", 9, 9, 9), ("2026-11-13 16:07", 5.00, 1, 1), ("2026-11-13 17:07", 9, 9, 9), ("2026-11-15 16:07", 5.05, 2, 3), ("2026-11-15 17:07", 9, 9, 9), ("2026-11-15 20:07", 5.02, 4, 5)]


class Forward(unittest.TestCase):
    def test_a_rise_is_sold_then_bought_back(self):
        f, move, back, cost = r.weekend(pd.Timestamp("2026-11-13"), feed(WEEK), lambda d: 1.8)
        self.assertAlmostEqual(move, 1e4 * np.log(5.05 / 5), 6)
        self.assertAlmostEqual(back, 1e4 * np.log(5.05 / 5.02), 6)
        self.assertAlmostEqual(cost, 3 + 4 + 1.8)          # sold into the book at 3, bought back at 4

    def test_a_fall_is_bought_then_sold(self):
        w = [(a, {5.05: 4.95, 5.02: 4.98}.get(m, m), b, s) for a, m, b, s in WEEK]
        f, move, back, cost = r.weekend(pd.Timestamp("2026-11-13"), feed(w), lambda d: 1.8)
        self.assertAlmostEqual(back, 1e4 * np.log(4.98 / 4.95), 6)
        self.assertAlmostEqual(cost, 2 + 5 + 1.8)

    def test_a_missing_record_is_named(self):
        t, missing, n = r.trades("2026-11-13", feed(WEEK[:-1]), lambda d: 1.8)
        self.assertEqual((len(t), missing, n), (0, ["2026-11-13"], 0))

    def test_small_moves_and_shut_fridays_are_left(self):
        w = [(a, 5.005 if m == 5.05 else m, b, s) for a, m, b, s in WEEK]
        self.assertEqual(len(r.trades("2026-11-13", feed(w), lambda d: 1.8)[0]), 0)
        self.assertEqual(len(r.trades("2026-11-13", feed(WEEK), lambda d: 1.8)[0]), 1)
        self.assertNotIn("2026-12-25", r.trades("2026-12-25", feed(WEEK), lambda d: 1.8)[1])

    def test_a_change_cuts_the_weeks_after_it(self):
        old = r.LANE
        try:
            with tempfile.TemporaryDirectory() as d:
                r.LANE = Path(d)
                self.assertIsNone(r.changed())
                (r.LANE / "change.csv").write_text("friday,url,quote\n2027-02-05,u,q\n2027-01-08,u,q\n")
                self.assertEqual(r.changed(), "2027-01-08")
        finally:
            r.LANE = old

    def test_words(self):
        good = [50, 40, 60, 45, 55, 48, 52, 49, 51, 47, 53, -5]
        self.assertEqual(r.decide(good, 1)[0], "PASS")
        self.assertEqual(r.decide(good[:11], 1), (None, None))
        self.assertEqual(r.decide([-x for x in good], 1)[0], "STOP")
        self.assertEqual(r.decide([300] + [1, -1] * 5 + [2], 1)[0], "CONTINUE")
        self.assertEqual(r.decide([300] + [1, -1] * 11 + [2], 2)[0], "UNDECIDED")
        self.assertEqual(r.decide(good + [-500] * 12, 1)[0], "PASS")      # the first twelve only


if __name__ == "__main__":
    unittest.main()
