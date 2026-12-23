"""Known-answer tests for lab/revtop_clone.py (R930 x_revtop_v1 T2 and T3), hand-computed on synthetic data."""
import math
import unittest

import numpy as np
import pandas as pd

from lab import revtop_clone as rc


class TestSignals(unittest.TestCase):
    def test_tsmom_sign_and_missing_bar(self):
        c = np.array([100.0] * 30 + [110.0] + [np.nan] + [90.0])
        s = rc.price_signals(c)
        self.assertEqual(s["TSMOM_1d"][30], 1.0)            # 110 / 100 - 1 > 0 over 24 bars
        self.assertEqual(s["TSMOM_1d"][31], 0.0)            # missing bar: 0
        self.assertEqual(s["TSMOM_1d"][32], -1.0)           # 90 vs 100
        self.assertEqual(s["TSMOM_1d"][10], 0.0)            # no 24-bar history yet

    def test_mr_and_cascade_thresholds(self):
        rng = np.random.default_rng(1)
        r = rng.normal(0, 0.001, 800)
        r[760] = 0.02                                       # 20 sd up: MR_1h -1, CASCADE_FADE -1 for 24 h
        c = 100 * np.cumprod(1 + r)
        s = rc.price_signals(c)
        self.assertEqual(s["MR_1h"][760], -1.0)
        self.assertTrue(np.all(s["CASCADE_FADE"][760:784] == -1.0))
        self.assertEqual(s["CASCADE_FADE"][784], 0.0)
        self.assertEqual(s["CASCADE_FADE"][759], 0.0)

    def test_breakout_held_until_opposite(self):
        c = np.concatenate([np.full(480, 100.0), [101.0, 100.5, 100.0], np.full(480, 100.0), [99.0, 99.5]])
        s = rc.price_signals(c)["BREAKOUT_20d"]
        self.assertEqual(s[479], 0.0)                       # no break before the window fills
        self.assertEqual(s[480], 1.0)                       # close 101 above the prior 480 h high 100
        self.assertEqual(s[482], 1.0)                       # held
        self.assertEqual(s[963], -1.0)                      # 99 below the prior low 100
        self.assertEqual(s[964], -1.0)

    def test_carry_settled_only(self):
        n = 30
        rate = np.full(n, 1e-5)
        settle = np.arange(n) * 3600.0 + 3600.0             # each hour settles at its end
        settle[25:] = 1e12                                  # not yet settled
        ge = np.arange(n) * 3600.0 + 3600.0
        fast = rc.carry_signal_fast(rate, settle, ge)
        slow = rc.carry_signal(rate, settle, ge)
        np.testing.assert_array_equal(fast, slow)
        self.assertEqual(fast[20], -1.0)                    # longs pay: carry says short
        rate2 = rate.copy()
        rate2[:] = -1e-5
        self.assertEqual(rc.carry_signal_fast(rate2, settle, ge)[5], 1.0)
        # hour 29: window 6..29, only 6..24 settled, still -1; a window with no settled row gives 0
        settle3 = np.full(n, 1e12)
        self.assertEqual(rc.carry_signal_fast(rate, settle3, ge)[29], 0.0)

    def test_listing(self):
        g = np.array([0.0, 10.0, 10 + 30 * 86400 - 1, 10 + 30 * 86400])
        np.testing.assert_array_equal(rc.listing_signal(g, 10.0), [0.0, -1.0, -1.0, 0.0])


class TestExposureAndTypes(unittest.TestCase):
    def test_position_state_and_exposure(self):
        pos = pd.DataFrame({"ts": [100, 5000, 9000, 200], "market": ["m", "m", "m", "m"],
                            "collateral_token": ["u", "u", "u", "w"], "is_long": [True, True, True, False],
                            "size_after_usd": [1000.0, 500.0, 0.0, 300.0]})
        ge = np.array([3600, 7200, 10800])
        E, gl, gs = rc.exposure(pos, ["m"], ge)
        np.testing.assert_allclose(E[0], [1000 - 300, 500 - 300, 0 - 300])
        np.testing.assert_allclose(gl, [1000, 500, 0])
        np.testing.assert_allclose(gs, [300, 300, 300])

    def test_fill_direction(self):
        d = rc.fill_direction([2, 2, 4, 4, 7, 0], [True, False, True, False, True, True])
        np.testing.assert_array_equal(d, [1, -1, -1, 1, 0, 0])

    def test_patterns(self):
        # two-sided: hour 0 has a buy and a sell in m, hour 1 only a buy -> 1/2
        self.assertAlmostEqual(rc.two_sided_share([0, 0, 1], ["m", "m", "m"], [1, -1, 1]), 0.5)
        # hedged: hours (L, S) = (100, 90) ok; (100, 10) not; (0, 0) not an exposure hour
        self.assertAlmostEqual(rc.hedged_share([100, 100, 0], [90, 10, 0]), 0.5)
        self.assertEqual(rc.beta_score([[1, 1, 1, -1, 0]]), (0.5, 1))
        a, c = rc.agreement_coverage([1, 1, -1, 0], [1, -1, -1, 1])
        self.assertAlmostEqual(a, (1 - 1 + 1) / 3)
        self.assertAlmostEqual(c, 1.0)
        a, c = rc.agreement_coverage([1, 1, 1, 1], [1, 0, 0, 0])
        self.assertAlmostEqual((a, c), (1.0, 0.25))

    def test_classify_order(self):
        ac = {r: (0.0, 1.0) for r in rc.RULES}
        ac["TSMOM_7d"] = (0.5, 0.4)
        ac["MR_1h"] = (0.9, 0.1)                             # high A but coverage under 0.30: ignored
        self.assertEqual(rc.classify(0.25, 0.3, 0.0, ac, 0.9, 1), ("TWO_SIDED", None))
        self.assertEqual(rc.classify(0.25, 0.7, 0.6, ac, 0.9, 1), ("HEDGED", None))
        self.assertEqual(rc.classify(0.0, 0.9, 0.0, ac, 0.9, 1), ("TSMOM", "TSMOM_7d"))
        ac["TSMOM_7d"] = (0.29, 0.4)
        self.assertEqual(rc.classify(0.0, 0.9, 0.0, ac, 0.85, -1), ("BETA_SHORT", None))
        self.assertEqual(rc.classify(0.0, 0.9, 0.0, ac, 0.5, -1), ("UNKNOWN", None))

    def test_ols_r2(self):
        x = np.array([[1.0], [2.0], [3.0], [4.0]])
        y = 2 * x[:, 0] + 1
        b, r2 = rc.ols_fit(y, x)
        np.testing.assert_allclose(b, [1, 2], atol=1e-12)
        self.assertAlmostEqual(r2, 1.0)
        self.assertAlmostEqual(rc.oos_r2(np.array([0.0, 0.0]), np.array([1.0, 3.0]), np.array([[0.0], [0.0]])),
                               1 - (1 + 9) / 2)


class TestMoney(unittest.TestCase):
    def test_markout_and_oracle(self):
        close = np.array([100.0, 101.0, 102.0, 99.0])            # 1-minute bars from g0 = 0
        # a buy at t = 125: last completed bar is bar 1 (60..120) -> 101; t + 60 = 185 -> bar 2 -> 102
        mk = rc.markout_bp([1], [125.0], close, 0, 60, 60, 10 ** 9)
        self.assertAlmostEqual(mk[0], (102 / 101 - 1) * 1e4)
        mk = rc.markout_bp([-1], [125.0], close, 0, 60, 60, 10 ** 9)
        self.assertAlmostEqual(mk[0], -(102 / 101 - 1) * 1e4)
        self.assertTrue(np.isnan(rc.markout_bp([1], [125.0], close, 0, 60, 60, 150)[0]))  # horizon at the cut
        # oracle: 1,000 USD for 10 tokens of 6 decimals -> 100 USD per token vs Binance 101 -> buy edge +99.0 bp
        oe = rc.oracle_edge_bp([1], [125.0], [1000.0], ["10000000"], 6, close, 0, 60)
        self.assertAlmostEqual(oe[0], (101 - 100) / 101 * 1e4)
        oe = rc.oracle_edge_bp([1], [125.0], [1000.0], ["10000000"], 6, close * 1000, 0, 60, scale=1000.0)
        self.assertAlmostEqual(oe[0], (101 - 100) / 101 * 1e4)

    def test_clone_leg_latency_cost_funding(self):
        sig = np.array([1.0, 1.0, 1.0, -1.0, -1.0, -1.0])
        ret = np.array([0.0, 0.01, 0.02, 0.03, -0.01, 0.01])
        fund = np.array([0.0, 0.0, 0.0, 1e-4, 1e-4, 1e-4])
        net, g, c, f = rc.clone_leg(sig, ret, fund, 4.5, delay=1)
        # pos[k] = sig[k-2]: [0, 0, 1, 1, 1, -1]
        np.testing.assert_allclose(g, [0, 0, 0.02, 0.03, -0.01, -0.01])
        np.testing.assert_allclose(c, [0, 0, 4.5e-4, 0, 0, 2 * 4.5e-4])
        np.testing.assert_allclose(f, [0, 0, 0, -1e-4, -1e-4, 1e-4])
        np.testing.assert_allclose(net, g - c + f)
        net0, *_ = rc.clone_leg(sig, ret, fund, 4.5, delay=0)
        self.assertAlmostEqual(net0[1], 0.01 - 4.5e-4)            # pos[1] = sig[0]

    def test_weekly_nw_holm_tax_verdict_wilson(self):
        hs = np.array([0, 3600, rc.WEEK, rc.WEEK + 1, 2 * rc.WEEK])
        np.testing.assert_allclose(rc.weekly_sums([1, 2, 3, 4, 5], hs, 0, 2), [3, 7])
        m, lr, t = rc.nw_t([1.0, 1.0, 1.0, 1.0], lag=1)
        self.assertEqual(m, 1.0)
        self.assertTrue(math.isnan(t))
        np.testing.assert_allclose(rc.holm_adjust([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
        self.assertAlmostEqual(rc.after_tax(0.10), 0.0686)
        self.assertEqual(rc.after_tax(-0.05), -0.05)
        self.assertEqual(rc.t3_verdict(0.03, 0.01, True), "REPRODUCIBLE")    # 3% x 0.686 = 2.06% > 1.70%
        self.assertEqual(rc.t3_verdict(0.024, 0.01, True), "BELOW_HURDLE")   # 1.65% after tax
        self.assertEqual(rc.t3_verdict(0.10, 0.05, False), "BELOW_HURDLE")
        self.assertEqual(rc.t3_verdict(0.0, 0.05, True), "LOSS")
        p, lo, hi = rc.wilson(0, 100)
        self.assertEqual(p, 0.0)
        self.assertAlmostEqual(hi, 3.8415 / (100 + 3.8415), places=4)
        a, ta, b, tb = rc.ols_nw(np.array([1.0, 2.0, 3.0, 4.0, 5.0]) + np.array([0.1, -0.1, 0.1, -0.1, 0.1]),
                                 np.array([1.0, 2.0, 3.0, 4.0, 5.0]), lag=1)
        self.assertAlmostEqual(b, 1.0, places=6)

    def test_group_markout_cluster(self):
        df = pd.DataFrame({"trader": ["a", "a", "b"], "day": [1, 2, 1], "weight": [1.0, 3.0, 2.0],
                           "x": [10.0, 20.0, -4.0]})
        g = rc.group_markout(df, "x")
        # trader a vw mean 17.5, b -4: equal-weight mean 6.75
        self.assertAlmostEqual(g["mean"], 6.75)
        # weights a: 0.5 x 1/4, 0.5 x 3/4; b: 0.5. Day sums of w (x - trader mean): day 1 0.125 x -7.5 + 0 = -0.9375,
        # day 2 0.375 x 2.5 = 0.9375 -> se = sqrt(2) x 0.9375
        self.assertAlmostEqual(g["se"], math.sqrt(2) * 0.9375)

    def test_macro_shares(self):
        rel = [10 * 3600.0]
        self.assertAlmostEqual(rc.near_share([9 * 3600.0, 13 * 3600.0], rel), 0.5)
        self.assertAlmostEqual(rc.span_near_share(0.0, 20 * 3600.0, rel), 4 / 20)


if __name__ == "__main__":
    unittest.main()
