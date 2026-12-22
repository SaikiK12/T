"""Known-answer tests for lab/e_tsmom.py (lane e_tsmom_long, R800): delay, drift-aware turnover, cost, funding sign."""
import unittest

import numpy as np
import pandas as pd

from lab.e_tsmom import book, coin_inputs, eligible, max_drawdown, nw_ols_alpha, raw_weights

IDX = pd.date_range("2021-01-01", periods=4, freq="D")


class TestBook(unittest.TestCase):
    def setUp(self):
        self.r = pd.DataFrame({"A": [np.nan, 0.0, 0.10, -0.10], "B": [np.nan, 0.0, 0.0, 0.20]}, index=IDX)
        self.w = pd.DataFrame({"A": [0.5] * 4, "B": [1.0] * 4}, index=IDX)
        self.el = pd.DataFrame({"A": [False, False, True, True], "B": [False, False, True, True]}, index=IDX)

    def test_hand_case_cost_and_drift(self):
        b = book(self.r, self.w, self.el, cost=0.001)
        # day 2: W = (0.25, 0.5) from the day-0 weights over 2 coins; gross 0.25*0.10 = 0.025
        self.assertAlmostEqual(b["gross"].iloc[2], 0.025)
        self.assertAlmostEqual(b["turnover"].iloc[2], 0.75)            # entry from cash
        self.assertAlmostEqual(b["net"].iloc[2], 0.025 - 0.00075)
        # drift after day 2: A 0.25*1.1/1.025, B 0.5/1.025; back to (0.25, 0.5) on day 3
        to3 = abs(0.25 - 0.25 * 1.1 / 1.025) + abs(0.5 - 0.5 / 1.025)
        self.assertAlmostEqual(b["turnover"].iloc[3], to3)
        self.assertAlmostEqual(b["gross"].iloc[3], 0.25 * -0.10 + 0.5 * 0.20)
        self.assertAlmostEqual(b["net"].iloc[3], 0.075 - 0.001 * to3)
        self.assertEqual(list(b["n"]), [0, 0, 2, 2])

    def test_funding_sign_long_pays_short_receives(self):
        f = pd.DataFrame({"A": [0.0, 0.0, 0.0, 0.001], "B": [0.0, 0.0, 0.0, -0.002]}, index=IDX)
        b = book(self.r, self.w, self.el, cost=0.0, funding=f)
        self.assertAlmostEqual(b["funding"].iloc[3], 0.25 * 0.001 + 0.5 * -0.002)   # -7.5 bp: the book receives
        self.assertAlmostEqual(b["net"].iloc[3], 0.075 + 0.00075)
        w_short = self.w.copy()
        w_short["A"] = -0.5
        b2 = book(self.r, w_short, self.el, cost=0.0, funding=f)
        self.assertAlmostEqual(b2["funding"].iloc[3], -0.25 * 0.001 + 0.5 * -0.002)  # short A receives 2.5 bp

    def test_weights_and_delay(self):
        close = pd.Series(100.0 * 1.01 ** np.arange(200))
        close.iloc[150:] = close.iloc[149] * 0.99 ** np.arange(1, 51)           # falls from day 150
        close = close.to_frame("A")
        close.index = pd.date_range("2021-01-01", periods=200, freq="D")
        r, sig, v = coin_inputs(close)
        self.assertAlmostEqual(v["A"].iloc[120], 1.0)                            # constant returns: zero vol, cap 1
        self.assertEqual(sig[20]["A"].iloc[160], -1.0)
        self.assertEqual(sig[120]["A"].iloc[160], 1.0)
        lf = raw_weights(sig, v, "BLEND_LF")["A"].iloc[160]
        ls = raw_weights(sig, v, "BLEND_LS")["A"].iloc[160]
        s60 = sig[60]["A"].iloc[160]
        self.assertAlmostEqual(lf, (0 + max(s60, 0) + 1) / 3 * v["A"].iloc[160])
        self.assertAlmostEqual(ls, (-1 + s60 + 1) / 3 * v["A"].iloc[160])
        el = eligible(r, sig, v)
        self.assertFalse(el["A"].iloc[121])                                      # signal at 120 is held on 122
        self.assertTrue(el["A"].iloc[122])

    def test_ols_and_drawdown(self):
        rng = np.random.default_rng(0)
        x = rng.normal(size=500)
        y = 0.5 + 2.0 * x + 0.1 * rng.normal(size=500)
        a, t, b = nw_ols_alpha(y, x, lag=5)
        b_ref, a_ref = np.polyfit(x, y, 1)
        self.assertAlmostEqual(a, a_ref)
        self.assertAlmostEqual(b, b_ref)
        self.assertGreater(t, 50)
        self.assertAlmostEqual(max_drawdown([0.1, -0.5, 0.2]), 0.5)


if __name__ == "__main__":
    unittest.main()
