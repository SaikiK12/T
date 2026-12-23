"""Known-answer tests for lab.krakenhist (R920 x_krakenhist_v1): units, signs, timing and the formula regimes."""
import math
import unittest

import numpy as np
import pandas as pd

from lab import krakenhist as kh

T0 = int(pd.Timestamp("2025-01-01", tz="UTC").timestamp() * 1000)
T_NEW = int(pd.Timestamp("2026-07-01", tz="UTC").timestamp() * 1000)


class TestKrakenHist(unittest.TestCase):
    def test_regime_dates(self):
        n, cap = kh.regime([T0, kh.CHANGE_MS - 1, kh.CHANGE_MS, T_NEW])
        self.assertEqual(list(n), [24.0, 24.0, 8.0, 8.0])
        self.assertEqual(list(cap), [0.0025, 0.0025, 0.005, 0.005])

    def test_spec_examples(self):
        # Kraken's own examples: 0.36% average premium -> 0.015%/h (n = 24, captures to 2025-05-23), 0.045%/h (live)
        p = pd.DataFrame({"t": [T0 - kh.H, T_NEW - kh.H], "p": [0.0036, 0.0036]})
        r = kh.rate(p)
        self.assertEqual(list(r.t), [T0, T_NEW])            # the hour's premium sets the next hour's rate
        self.assertAlmostEqual(r.rate[0], 0.00015, places=12)
        self.assertAlmostEqual(r.rate[1], 0.00045, places=12)

    def test_cap_and_sign(self):
        p = pd.DataFrame({"t": [T0, T0 + kh.H, T_NEW], "p": [0.5, -0.5, -0.5]})
        r = kh.rate(p)
        self.assertEqual(list(r.rate), [0.0025, -0.0025, -0.005])  # positive = paid by longs, capped per regime

    def test_premium_ohlc4_and_close(self):
        m = pd.DataFrame({"t": [T0], "o": [101.0], "h": [103.0], "l": [99.0], "c": [101.0]})
        s = pd.DataFrame({"t": [T0], "o": [100.0], "h": [100.0], "l": [100.0], "c": [100.0]})
        self.assertAlmostEqual(kh.premium(m, s, "ohlc4").p[0], math.log(101.0 / 100.0), places=12)
        self.assertAlmostEqual(kh.premium(m, s, "close").p[0], math.log(1.01), places=12)

    def test_bp_day_and_daily_mean(self):
        self.assertAlmostEqual(float(kh.bp_day(1e-5)), 2.4, places=12)   # 0.001%/h x 24 = 2.4 bp/day
        t = T0 + np.arange(24) * kh.H
        d = kh.daily_mean_bp(t, np.full(24, 1e-5))
        self.assertEqual(list(d.index), [T0])
        self.assertAlmostEqual(d.iloc[0], 2.4, places=9)
        self.assertTrue(kh.daily_mean_bp(t[:10], np.full(10, 1e-5)).empty)   # < 20 rows: no day

    def test_metrics_and_sign(self):
        m = kh.metrics([1.0, 2.0, 3.0, 4.0], [1.5, 2.5, 3.5, 4.5])
        self.assertAlmostEqual(m["corr"], 1.0)
        self.assertAlmostEqual(m["me"], -0.5)
        self.assertAlmostEqual(m["mae"], 0.5)
        self.assertAlmostEqual(kh.sign_agree([1, -1, 2, -3], [2, 1, 1, -1]), 0.75)

    def test_half_life(self):
        y = 8.0 * 0.5 ** (np.arange(12) / 6.0)        # half-life 6 months exactly
        hl, b, se = kh.half_life_months(y)
        self.assertAlmostEqual(hl, 6.0, places=9)
        self.assertAlmostEqual(b, -math.log(2) / 6.0, places=12)
        self.assertLess(se, 1e-9)


if __name__ == "__main__":
    unittest.main()
