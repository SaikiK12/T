"""scripts/measure_crash_basis.py on hand-made hourly series."""
import unittest

import numpy as np

from scripts import measure_crash_basis as m

N = 400


def flat(level=100.0, usd=2e6):
    return np.full(N, level), np.full(N, 10.0), np.full(N, usd)


class CrashBasis(unittest.TestCase):
    def setUp(self):
        self.a, self.b = flat(), flat(100.1)          # a lasting 10 bp premium that is no signal
        self.b = (self.b[0], self.b[1], None)
        rng = np.random.default_rng(0)
        self.a[0][:] = 100 + rng.normal(0, 0.005, N)

    def test_trade_by_hand(self):
        a, b = self.a[0], self.b[0]
        a[300], a[301], a[302], a[303] = 97.0, 98.0, 99.0, 100.0      # A falls 3%, is back within 20 bp at hour 303
        a[304] = 100.5
        t = m.book({"X": (self.a, self.b)}, 0.01)
        self.assertEqual(len(t), 1)
        r = t.iloc[0]
        self.assertEqual((r.t - m.START) // m.H, 301)                # entered at the close after the signal
        self.assertEqual(r.hours, 3)                                 # back at 303, so out at the close of 304
        self.assertAlmostEqual(r.gross, 100.5 / 98.0 - 1 - 0.0, places=9)   # long A from 98, short B flat
        self.assertLess(r.x_bp, -290)

    def test_side_when_a_is_dearer(self):
        self.a[0][300:303] = 103.0
        r = m.book({"X": (self.a, self.b)}, 0.01).iloc[0]
        self.assertGreater(r.x_bp, 0)
        self.assertGreater(r.gross, 0.028)                            # short A from 103

    def test_time_stop_and_loss(self):
        self.a[0][300:] = 97.0
        self.a[0][310:] = 95.0
        r = m.book({"X": (self.a, self.b)}, 0.01).iloc[0]
        self.assertEqual(r.hours, 24)
        self.assertAlmostEqual(r.gross, 95 / 97 - 1, places=9)

    def test_filters(self):
        for change in ("usd", "volume", "no_trade", "noisy"):
            self.setUp()
            self.a[0][300:303] = 97.0
            if change == "usd":
                self.a[2][300:303] = 9e5
            if change == "volume":
                self.b[1][300:303] = 9.0
            if change == "no_trade":
                self.b[0][300:303] = np.nan
            if change == "noisy":
                self.a[0][100:300:2] *= 1.01
                self.a[0][101:300:2] *= 0.99
            self.assertEqual(len(m.book({"X": (self.a, self.b)}, 0.01)), 0, change)

    def test_slots_take_the_widest(self):
        series = {}
        for i in range(m.SLOTS + 2):
            self.setUp()
            self.a[0][300:330] = 98.0 - i * 0.1
            series[f"C{i}"] = (self.a, self.b)
        t = m.book(series, 0.01)
        first = t[t.t == t.t.min()]
        self.assertEqual(len(first), m.SLOTS)
        self.assertNotIn("C0", set(first.coin))
        self.assertNotIn("C1", set(first.coin))

    def test_report_costs_and_best_day(self):
        import pandas as pd
        d = 86_400_000
        t = pd.DataFrame({"coin": list("ABCD"), "t": [m.START, m.START + 1, m.START + d, m.START + 2 * d], "x_bp": 100.0,
                          "x_entry_bp": 80.0, "hours": 2, "gross": [0.0156, 0.0156, 0.0056, 0.0066]})
        r = m.report(t, 0.01)
        self.assertAlmostEqual(r["net_2x_bp"], (100 + 100 + 0 + 10) / 4)
        self.assertAlmostEqual(r["best_day_share"], 200 / 210)
        self.assertAlmostEqual(r["net_2x_without_best_day_bp"], 5.0)


if __name__ == "__main__":
    unittest.main()
