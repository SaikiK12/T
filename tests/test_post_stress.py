"""Known-answer tests for scripts/post_stress.py (POSTSTRESS, R861)."""
import math
import unittest

import numpy as np
import pandas as pd

from scripts import post_stress as ps


def hourly(days, drops):
    """Flat hourly log returns over `days` days from 2021-01-01, with drops {day index: total fall over 12 h}."""
    t0 = pd.Timestamp("2021-01-01").value // 10**6
    n = days * 24
    r = np.zeros(n)
    for d, fall in drops.items():
        r[d * 24 + 6: d * 24 + 18] = math.log1p(-fall) / 12.0
    return t0 + np.arange(n) * 3_600_000, r


class StressRule(unittest.TestCase):
    def test_toy_series(self):
        t, r = hourly(120, {5: 0.12, 7: 0.11, 50: 0.09, 80: 0.20})
        dd = ps.dd24(t, r)
        self.assertAlmostEqual(dd[pd.Timestamp("2021-01-06")], math.log(0.88), places=12)
        s = ps.stress_days(dd, 0.10)
        # day 5's 12 h fall sits in the 24 h windows of days 5 and 6; day 7's in days 7 and 8; day 50 is 9% only
        self.assertEqual([d.day for d in s[:4]], [6, 7, 8, 9])
        self.assertNotIn(pd.Timestamp("2021-02-20"), s)
        ev = ps.decluster(s, 30)
        self.assertEqual(ev, [pd.Timestamp("2021-01-06"), pd.Timestamp("2021-03-22")])

    def test_threshold_edge(self):
        dd = pd.Series([math.log(0.90), math.log(0.9001)], index=pd.to_datetime(["2022-01-01", "2022-01-02"]))
        self.assertEqual(ps.stress_days(dd, 0.10), [pd.Timestamp("2022-01-01")])


class Alignment(unittest.TestCase):
    def test_event_time(self):
        idx = pd.date_range("2022-01-01", periods=200, freq="D")
        s = pd.Series(np.arange(200.0), index=idx)
        e = [pd.Timestamp("2022-02-01"), pd.Timestamp("2022-06-30")]
        m = ps.align(s, e, -10, 60)
        self.assertEqual(m.loc[e[0], 0], 31.0)
        self.assertEqual(m.loc[e[0], -10], 21.0)
        self.assertEqual(m.loc[e[0], 60], 91.0)
        self.assertEqual(m.loc[e[1], 0], 180.0)
        self.assertTrue(np.isnan(m.loc[e[1], 60]))           # past the series end
        x = ps.excess(m, -10)
        self.assertAlmostEqual(x.loc[e[0], 0], 31.0 - np.mean(np.arange(21.0, 31.0)))

    def test_on_days(self):
        days = pd.date_range("2022-01-01", periods=10, freq="D")
        on = ps.on_days([pd.Timestamp("2022-01-03")], days, 3)
        self.assertEqual(list(on), [False, False, False, True, True, True, False, False, False, False])


class HalfLife(unittest.TestCase):
    def test_known_exponential(self):
        k = np.arange(2, 61)
        y = 5.0 * np.exp(-math.log(2) / 7.0 * (k - 2)) + 1.5
        a, lam, b, h = ps.fit_half_life(k, y)
        self.assertAlmostEqual(h, 7.0, places=4)
        self.assertAlmostEqual(a, 5.0, places=4)
        self.assertAlmostEqual(b, 1.5, places=4)

    def test_no_decay(self):
        k = np.arange(0, 61)
        self.assertTrue(math.isnan(ps.fit_half_life(k, 0.01 * k)[3]))


class Bootstrap(unittest.TestCase):
    def test_reproducible(self):
        vals = [np.array([1.0, 2.0]), np.array([3.0]), np.array([-1.0, 0.0, 5.0])]
        st = lambda v: float(np.mean(np.concatenate(v)))
        a, b = ps.cluster_boot(vals, st, n=500, seed=7), ps.cluster_boot(vals, st, n=500, seed=7)
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, ps.cluster_boot(vals, st, n=500, seed=8)))
        self.assertTrue(set(np.round(a, 9)) <= {round(st([vals[i] for i in c]), 9) for c in
                                                np.ndindex(3, 3, 3)})

    def test_whole_clusters(self):
        vals = [np.array([10.0, 10.0]), np.array([0.0])]
        out = ps.cluster_boot(vals, lambda v: float(np.mean(np.concatenate(v))), n=200, seed=1)
        self.assertTrue(set(np.round(out, 9)) <= {10.0, 0.0, round(20.0 / 3.0, 9)})


class Money(unittest.TestCase):
    def test_book_net_units(self):
        # 20 slots, gross +0.01 (sum over pairs per unit of one leg's notional), 4 leg trades at 7 bp, m = 2, 2x:
        # (0.01 - 2 x 0.0007 x 2 x 4) / 40 = (0.01 - 0.0112) / 40 = -3e-5 = -0.3 bp
        self.assertAlmostEqual(ps.book_net(0.01, 4.0, 2.0, 2) * 1e4, -0.3, places=12)
        self.assertAlmostEqual(ps.book_net(0.01, 0.0, 1.0, 1) * 1e4, 2.5, places=12)

    def test_ar_spread(self):
        # constant 1% bid-ask bounce: close alternates at the ask/bid, high/low = ask/bid every day -> eta = mid
        ask, bid = 1.005, 0.995
        close = np.array([ask, bid] * 20)
        t = ps.ar_term(close, np.full(40, ask), np.full(40, bid))[:-1]
        s = ps.ar_spread(t)
        self.assertAlmostEqual(s, math.log(ask / bid), places=12)      # the full relative spread
        self.assertTrue(math.isnan(ps.ar_spread(np.array([np.nan]))))

    def test_apart_daily(self):
        # one blowout trade held over engine days 2..4 (exit 5) booking +6 units: 2 units a day / (2 x 20) = 0.05
        tr = [{"reason": "blowout", "entry_day": 2, "exit_day": 5, "price_pnl": 7.0, "funding_pnl": -1.0},
              {"reason": "spread", "entry_day": 0, "exit_day": 3, "price_pnl": 1.0, "funding_pnl": 0.0}]
        out = ps.apart_daily(tr, np.arange(7))
        self.assertTrue(np.allclose(out, [0, 0, 0.05, 0.05, 0.05, 0, 0]))

    def test_eff_spread(self):
        # bar 1: buy 1 @ 100.02, sell 1 @ 99.98 -> 4 bp of the 100.00 mid; bar 2 buys only (skipped);
        # bar 3: buys 2 @ 100.01, sell 1 @ 99.99 -> 2 bp; the median of [4, 2] is 3 bp
        e = ps.eff_spread([1, 1, 2], [1, 0, 1], [100.02, 100.0, 200.02], [99.98, 0.0, 99.99])
        self.assertAlmostEqual(e, 3.0, places=9)
        self.assertTrue(math.isnan(ps.eff_spread([1], [0], [1.0], [0.0])))


if __name__ == "__main__":
    unittest.main()
