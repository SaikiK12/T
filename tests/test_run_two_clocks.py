"""Hand-computed cases for scripts/run_two_clocks.py (R1405)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_two_clocks as r  # noqa: E402

T = pd.Timestamp
GRID = pd.date_range("2026-07-01", "2026-08-08", freq="4h")


def market(moves):
    """Flat prices at 100, last trade and next trade alike; `moves`: (coin, from this moment on, factor)."""
    c = pd.DataFrame(100.0, GRID, list(r.HALF))
    s = c.copy()
    for coin, when, f in moves:
        c.loc[c.index >= T(when), coin] *= f
        s.loc[s.index >= T(when), coin] *= f
    return c, s, pd.DataFrame(0.0, pd.date_range(GRID[0], GRID[-1], freq="h"), list(r.HALF))


class Rule(unittest.TestCase):
    def only(self, *data, **k):
        b = r.trades(*data, **k)
        return b[b.line == "SKHY"].reset_index(drop=True)

    def test_distance_given_back(self):
        """Wednesday 5 August: New York's line gains 2% by 20:00 UTC of the 4th, Seoul's follows by 1% at the opening."""
        b = self.only(*market([("SKHY", "2026-08-04 16:00", 1.02), ("SKHX", "2026-08-05 04:00", 1.01)]))
        self.assertEqual(list(b.day), [T("2026-08-05")])
        x = b.iloc[0]
        self.assertAlmostEqual(x.gap, 1e4 * np.log(1.02) / 2)
        self.assertAlmostEqual(x.after, -50.0)
        self.assertAlmostEqual(x.gross, 50.0)
        self.assertAlmostEqual(x.seoul, 50.0)
        self.assertAlmostEqual(x.cost, .5 * (.6 + .8 + 1.8) + .5 * (.5 + .6 + 1.8))
        self.assertAlmostEqual(x.net, 50.0 - x.cost)
        self.assertAlmostEqual(x.net2, 50.0 - 2 * x.cost)

    def test_distance_that_widens_loses(self):
        b = self.only(*market([("SKHY", "2026-08-04 16:00", .98), ("SKHY", "2026-08-05 04:00", .99)]))
        x = b.iloc[0]                                                         # the next night the 1% is a distance below nothing: anchor moved with it
        self.assertLess(x.gap, 0)
        self.assertAlmostEqual(x.gross, -50.0)

    def test_payments(self):
        """Buying Seoul's line and selling New York's: the purchase pays its rate, the sale receives its own, over the eight hours held."""
        c, s, p = market([("SKHY", "2026-08-04 16:00", 1.02)])
        p["SKHX"], p["SKHY"] = 1.0, .25
        self.assertAlmostEqual(self.only(c, s, p).paid[0], 8 * (.5 * 1.0 - .5 * .25))
        p.loc[T("2026-08-04 20:00"), "SKHX"] = 99.0                           # taken before the trade
        p.loc[T("2026-08-05 05:00"), "SKHX"] = 99.0                           # taken after it
        self.assertAlmostEqual(self.only(c, s, p).paid[0], 8 * (.5 * 1.0 - .5 * .25))
        p.loc[T("2026-08-05 04:00"), "SKHX"] = 3.0                            # the last one held
        self.assertAlmostEqual(self.only(c, s, p).paid[0], 8 * (.5 - .125) + 1.0)

    def test_small_distance_and_late_entry(self):
        self.assertEqual(len(self.only(*market([("SKHY", "2026-08-04 16:00", 1.0029)]))), 0)
        self.assertEqual(len(self.only(*market([("SKHY", "2026-08-04 16:00", 1.0031)]))), 1)
        late = self.only(*market([("SKHY", "2026-08-05 00:00", 1.02)]), enter=24)
        self.assertEqual(list(late.day), [T("2026-08-05")])
        self.assertEqual(late.hours[0], 4)

    def test_next_trade_and_anchor(self):
        c, s, p = market([("SKHY", "2026-08-04 08:00", 1.05), ("SKHY", "2026-08-04 16:00", 1.02)])
        s.loc[T("2026-08-04 20:00"), "SKHY"] *= 1.01                          # the next trade after the decision is 1% higher: the sale starts there
        x = self.only(c, s, p).query("day == '2026-08-05'").iloc[0]
        self.assertAlmostEqual(x.gap, 1e4 * np.log(1.02) / 2)                 # the 5% came before 08:00
        self.assertAlmostEqual(x.gross, 1e4 * .5 * (1 - 1 / 1.01))

    def test_openings(self):
        o = dict(r.openings())
        self.assertEqual(o[T("2026-08-03")], T("2026-07-31"))                 # a Monday starts from Friday
        self.assertEqual(o[T("2026-08-18")], T("2026-08-14"))                 # Seoul shut on the 17th
        self.assertNotIn(T("2026-08-17"), o)
        self.assertNotIn(T("2026-04-06"), o)                                  # New York shut on Good Friday, no session in between
        self.assertIn(T("2026-05-26"), o)                                     # New York shut on the 25th, open on the 22nd
        self.assertLess(max(o), T(r.END))

    def test_shares_of_the_fund(self):
        rng, n = np.random.default_rng(1), len(GRID)
        a, b = rng.normal(0, .01, (2, n))
        c = pd.DataFrame({"SMSN": np.exp(np.cumsum(a)), "SKHX": np.exp(np.cumsum(b)), "EWY": np.exp(np.cumsum(.5 * a + .25 * b)), "SKHY": 1.0}, GRID)
        w = r.legs("EWY", c, T("2026-08-04 08:00"))
        np.testing.assert_allclose(w.to_numpy(), np.array([1, -.5, -.25]) / 1.75, atol=1e-9)
        c.loc[c.index > T("2026-08-04 08:00"), "EWY"] = 7.0                   # nothing after the anchor counts
        np.testing.assert_allclose(r.legs("EWY", c, T("2026-08-04 08:00")).to_numpy(), w.to_numpy())
        self.assertIsNone(r.legs("EWY", c, T("2026-07-08 08:00")))            # too few candles

    def test_shares_window_weekend_and_floor(self):
        grid = pd.date_range("2026-04-01", "2026-08-08", freq="4h")
        rng = np.random.default_rng(2)
        a, b = rng.normal(0, .01, (2, len(grid)))
        recent = grid > T("2026-06-20")                                       # more than 180 weekday candles before the anchor
        e = np.where(recent, .5 * a - .2 * b, 3 * a)
        e = np.where(grid.dayofweek >= 5, 9 * a, e)                           # week-ends say something else, and do not count
        c = pd.DataFrame({"SMSN": np.exp(np.cumsum(a)), "SKHX": np.exp(np.cumsum(b)), "EWY": np.exp(np.cumsum(e)), "SKHY": 1.0}, grid)
        w = r.legs("EWY", c, T("2026-08-04 08:00"))
        np.testing.assert_allclose(w.to_numpy(), np.array([1, -.5, 0]) / 1.5, atol=1e-9)

    def test_error_by_week(self):
        x = pd.Series([1.0, 3.0, 5.0, 7.0], [T("2026-08-04"), T("2026-08-05"), T("2026-08-11"), T("2026-08-18")])
        # mean 4; week sums of the differences -4, 1, 3: 26 x 3/2 = 39
        t, n = r.tweek(x)
        self.assertEqual(n, 3)
        self.assertAlmostEqual(t, 4 / (np.sqrt(39) / 4))

    def test_words(self):
        def book(gross, cost):
            d = pd.date_range("2026-04-01", periods=len(gross), freq="7D")
            g = pd.Series(gross, dtype=float)
            return pd.DataFrame({"day": d, "gross": g, "net": g - cost, "net2": g - 2 * cost})
        up = [10, 12, 8, 11, 9, 10, 12, 8]
        self.assertEqual(r.word(book(up, 3)), "PAYS")
        self.assertEqual(r.word(book(up, 6)), "RETURNS")                      # above zero after costs, not at twice the costs
        self.assertEqual(r.word(book(up, 10)), "RETURNS")
        self.assertEqual(r.word(book(up, 20)), "ABSENT")
        self.assertEqual(r.word(book([10, -12, 8, -11, 9, -10, 12, -8], 1)), "UNDECIDED")


if __name__ == "__main__":
    unittest.main()
