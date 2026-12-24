"""R594: the slope, the side, the gains, the costs and the words of scripts/run_vol_slope.py, against figures worked out by hand."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_vol_slope as S  # noqa: E402


class Slope(unittest.TestCase):
    def test_curve(self):
        self.assertAlmostEqual(S.curve([60, 7, 30, 1], [50, 50, 50, 50]), 0)
        # variance 0.25 a day-unit to 30 days and 0.49 after: the 30 days from day 7 hold 23 of the first and 7 of the second
        w = lambda t: .25 * min(t, 30) + .49 * max(t - 30, 0)
        d = [2, 7, 30, 37, 90]
        self.assertAlmostEqual(S.curve(d, [100 * (w(t) / t) ** .5 for t in d]), np.log((23 * .25 + 7 * .49) / (30 * .25)) / 14)
        self.assertGreater(S.curve([1, 8, 30, 60], [40, 45, 50, 55]), 0)
        self.assertLess(S.curve([1, 8, 30, 60], [90, 80, 60, 55]), 0)
        for bad in ([1, 7, 30], [10, 20, 30, 60], [1, 7, 30, 36], [7, 30, 60]):
            self.assertTrue(np.isnan(S.curve(bad, [50] * len(bad))))
        self.assertTrue(np.isnan(S.curve([1, 7, 30, 60], [50, 200, 60, 10])))      # the later volatility would have a negative square

    def test_slopes_from_trades(self):
        day = pd.Timestamp("2025-03-03")
        r = [("BTC", day, d, k, "C", v, 100., 1., 0) for d, v in ((2., 40.), (9., 44.), (30., 50.), (60., 54.)) for k in (100., 101.)]
        r += [("BTC", day, 30., 150., "C", 90., 100., 1., 0)] * 3 + [("ETH", day, 30., 100., "C", 90., 100., 1., 0)] * 3 + [("BTC", day, 40., 100., "C", 90., 100., 1., 0)]     # a far strike, the other coin, an end with one trade
        t = pd.DataFrame(r, columns=["coin", "day", "days", "K", "cp", "iv", "index_price", "amount", "timestamp"])
        with mock.patch.object(pd, "read_parquet", lambda *a, **k: t):
            s = S.slopes("BTC")
        self.assertEqual(list(s.dropna().index), [day])
        self.assertAlmostEqual(s[day], S.curve([2, 9, 30, 60], [40, 44, 50, 54]))

    def test_book(self):
        i = pd.date_range("2025-01-01", periods=8)
        pay = pd.Series([.01] * 5 + [-.03, -.03, .01], index=i)                # means of five: .01, .002, -.006, -.006
        self.assertEqual(list(S.book(pay, pay * 0)[0]), [0, 0, 0, 0, -1, -1, 1, 1])
        i = pd.date_range("2025-01-01", periods=7)
        s, g, n = S.book(pd.Series([.01] * 5 + [-.09, 0.], index=i), pd.Series([.02, .02, .02, .02, .03, -.04, .10], index=i), .01)
        self.assertEqual(list(s), [0, 0, 0, 0, -1, 1, 1])
        np.testing.assert_allclose(g[4:], [-(.03 - .01), -.04 + .09, .10])
        np.testing.assert_allclose((g - n)[4:], [.01 * (1 + .02), .01 * (2 + .03), .01 * .04])

    def test_words(self):
        i = pd.date_range("2024-01-01", "2025-06-01")
        x = pd.Series(1e-3, index=i)
        for t, net, gross, w in ((2., x, x, "PAYS"), (1.9, x, x, "UNDECIDED"), (2.5, x.where(i < S.REAL, -1e-3), x, "UNDECIDED"), (-1., -x, -x, "ABSENT"), (-1., -x, x, "UNDECIDED")):
            with mock.patch.object(S.M, "nw", lambda g, lag: t if lag == 5 else 0):
                self.assertEqual(S.word(net, gross), w)

    def test_series_pairs_today_payment_with_the_next_move(self):
        i = pd.date_range("2025-01-01", periods=4)
        with mock.patch.object(S, "payment", lambda c: (pd.Series([.1, .2, .3], index=i[:3]), pd.Series([50., 55., 44., 44.], index=i))):
            pay, move = S.series("BTC")
        np.testing.assert_allclose(move, [.1, -.2, 0.])
        self.assertEqual(list(pay), [.1, .2, .3])


if __name__ == "__main__":
    unittest.main()
