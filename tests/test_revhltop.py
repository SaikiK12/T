"""Known-answer tests for lab/revhltop.py (R931 x_revhl_v1: T1, labels and T4 on Hyperliquid leaderboard captures).
Every expected value is computed by hand in the comments."""
import math
import unittest

import numpy as np
import pandas as pd

from lab import revhltop as rt


class TestUnevenSharpe(unittest.TestCase):
    def test_drift_sd_sharpe_and_t(self):
        # p = (2, 4, 0) over d = (1, 2, 1) days: D 4, mu = 6/4 = 1.5 USD/day; residuals (2-1.5)/1 = 0.5,
        # (4-3)/sqrt 2 = 0.7071, (0-1.5)/1 = -1.5; squares 0.25 + 0.5 + 2.25 = 3.0, / (K-1 = 2) = 1.5, sigma 1.22474
        X = np.array([[2.0, 4.0, 0.0], [0.0, 0.0, 0.0]])
        d = np.array([1.0, 2.0, 1.0])
        mu, sd = rt.drift_sd(X, d)
        self.assertAlmostEqual(mu[0], 1.5)
        self.assertAlmostEqual(sd[0], math.sqrt(1.5))
        sr = rt.sharpe(X, d)
        self.assertAlmostEqual(sr[0], 1.5 / math.sqrt(1.5) * math.sqrt(365.0))     # 23.4041
        self.assertEqual(sr[1], 0.0)                                               # no variation: 0
        self.assertAlmostEqual(rt.drift_t(X, d)[0], 1.5 / math.sqrt(1.5) * 2.0)    # sqrt(D) = 2: 2.4495
        ann, t = rt.series_t(X[0], d)
        self.assertAlmostEqual(ann, 1.5 * 365.0)
        self.assertAlmostEqual(t, 2.0 * math.sqrt(1.5))

    def test_node_days(self):
        np.testing.assert_allclose(rt.node_days(["20250101000000", "20250102000000", "20250104120000"]),
                                   [1.0, 2.5])


class TestNodes(unittest.TestCase):
    TS = ["20250101000000", "20250102000000", "20250104000000"]       # days 0, 1, 3

    def test_interior_gap_interpolated_trailing_gap_carried(self):
        P = np.array([[0.0, np.nan, 30.0],      # gap at day 1: 0 + 30 x 1/3 = 10 -> pnl (10, 20)
                      [5.0, 7.0, np.nan],       # absent at the end: carried, pnl (2, 0)
                      [1.0, 2.0, 3.0]])
        out, n_interp, absent_end = rt.fill_nodes(P, self.TS)
        np.testing.assert_allclose(out[0], [0.0, 10.0, 30.0])
        np.testing.assert_allclose(rt.subperiod_pnl(out)[0], [10.0, 20.0])
        np.testing.assert_allclose(out[1], [5.0, 7.0, 7.0])
        self.assertEqual(n_interp.tolist(), [1, 0, 0])
        self.assertEqual(absent_end.tolist(), [False, True, False])

    def test_worst_case_books_the_last_account_value(self):
        # absent from the last node with 100 USD of account value at its last node: pnl (2, -100)
        P = np.array([[5.0, 7.0, np.nan], [1.0, 2.0, 3.0]])
        out, _, _ = rt.fill_nodes(P, self.TS, worst_loss=np.array([100.0, 50.0]))
        np.testing.assert_allclose(rt.subperiod_pnl(out), [[2.0, -100.0], [1.0, 1.0]])

    def test_absent_at_first_node_refused(self):
        with self.assertRaises(ValueError):
            rt.fill_nodes(np.array([[np.nan, 1.0, 2.0]]), self.TS)

    def test_node_matrix(self):
        long = pd.DataFrame({"address": ["a", "a", "b"], "ts": ["t1", "t2", "t2"], "pnl_cum": [1.0, 3.0, 5.0]})
        m = rt.node_matrix(long, ["t1", "t2"], "pnl_cum")
        self.assertEqual(list(m.index), ["a", "b"])
        self.assertTrue(np.isnan(m.loc["b", "t1"]))
        self.assertEqual(m.loc["a", "t2"], 3.0)


class TestFormation(unittest.TestCase):
    def feat(self):
        # two sub-periods of 1 day each. a: pnl (10, 20), volume (5e6, 6e6), values (100, 300, 200)
        # b: pnl (0, 0), volume (-2, 3e6 + 2) -> negative volume counts as 0, one active sub-period
        P = np.array([[0.0, 10.0, 30.0], [0.0, 0.0, 0.0]])
        V = np.array([[0.0, 5e6, 11e6], [9e6, 9e6 - 2, 12e6]])
        A = np.array([[100.0, 300.0, 200.0], [0.0, 50.0, 40.0]])
        return rt.formation_features(P, V, A, np.array([1.0, 1.0]), ["a", "b"])

    def test_features(self):
        f = self.feat()
        self.assertEqual(f.loc["a", "active_sub"], 2)
        self.assertEqual(f.loc["b", "active_sub"], 1)
        self.assertAlmostEqual(f.loc["a", "volume"], 11e6)
        self.assertAlmostEqual(f.loc["b", "volume"], 3e6 + 2.0)
        self.assertAlmostEqual(f.loc["a", "cap_scale"], 200.0)             # median of 100, 300, 200
        self.assertAlmostEqual(f.loc["a", "pnl"], 30.0)
        self.assertAlmostEqual(f.loc["a", "turnover"], 11e6 / 200.0 / 2.0)   # volume / cap scale / days
        # a: mu 15, residuals -5, 5, sd sqrt(50); Sharpe 15 / 7.0711 * sqrt(365) = 40.53
        self.assertAlmostEqual(f.loc["a", "sr"], 15.0 / math.sqrt(50.0) * math.sqrt(365.0))
        self.assertTrue(np.isnan(f.loc["b", "sr"]))                         # no variation: no score
        self.assertAlmostEqual(f.loc["b", "vlm_end"], 12e6)

    def test_eligible_and_ranked(self):
        f = pd.DataFrame({"vlm_end": [2e7, 2e7, 5e6, 2e7, 2e7], "active_sub": [4, 8, 8, 3, 6],
                          "sr": [1.0, 2.0, 3.0, 4.0, 1.0]}, index=pd.Index(["c", "a", "x", "y", "b"], name="address"))
        el = rt.eligible(f)
        self.assertEqual(sorted(el.index), ["a", "b", "c"])                  # x: volume < 10M; y: 3 active
        self.assertEqual(rt.ranked(el), ["a", "b", "c"])                     # b and c tie at 1.0: by address

    def test_match_controls_nearest_first(self):
        f = pd.DataFrame({"volume": [1e6, 1e7, 1e8, 1e7, 1e9], "cap_scale": [1e3, 1e4, 1e5, 2e4, 1e6],
                          "active_sub": [8, 8, 6, 8, 4]}, index=["p1", "p2", "p3", "t", "p4"])
        ctrl = rt.match_controls(f, ["t"], ["p4", "p3", "p2", "p1"], k=2)
        self.assertEqual(ctrl["t"][0], "p2")                                 # same volume and activity
        self.assertEqual(len(ctrl["t"]), 2)


class TestT1(unittest.TestCase):
    def test_rank_corr(self):
        # ranks (1, 2, 3) against (1, 3, 2): sum of squared rank gaps 2, rho = 1 - 6 x 2 / (3 x 8) = 0.5
        self.assertAlmostEqual(rt.rank_corr(np.array([1.0, 2.0, 3.0]), np.array([10.0, 30.0, 20.0])), 0.5)
        X = np.array([[1.0, 2.0, 0.5], [0.0, 1.0, 0.0], [3.0, -1.0, 2.0]])
        r = rt.boot_rank_corr(X, np.array([1.0, 1.0, 2.0]), np.array([3.0, 2.0, 1.0]), reps=50)
        self.assertAlmostEqual(r["rho"], rt.rank_corr(np.array([3.0, 2.0, 1.0]), rt.sharpe(X, [1.0, 1.0, 2.0])))
        self.assertGreater(r["se"], 0.0)

    def test_t_group(self):
        vals = np.array([1.0, 3.0, 0.0, 2.0, 4.0])
        names = ["t1", "t2", "c1", "c2", "c3"]
        ctrl = {"t1": ["c1", "c2"], "t2": ["c2", "c3"]}
        top, c, diff = rt.t_group(vals, names, ["t1", "t2"], ctrl)
        self.assertAlmostEqual(top, 2.0)          # (1 + 3) / 2
        self.assertAlmostEqual(c, 2.0)            # ((0 + 2)/2 + (2 + 4)/2) / 2 = (1 + 3) / 2
        self.assertAlmostEqual(diff, 0.0)

    def test_boot_t1_point_and_reproducible(self):
        rng = np.random.default_rng(0)
        X = rng.normal(size=(4, 11))
        d = np.arange(1.0, 12.0)
        names = ["t", "c1", "c2", "c3"]
        ctrl = {"t": ["c1", "c2", "c3"]}
        r1 = rt.boot_t1(X, d, names, ["t"], ctrl, reps=200)
        r2 = rt.boot_t1(X, d, names, ["t"], ctrl, reps=200)
        sr = rt.sharpe(X, d)
        self.assertAlmostEqual(r1["top"], sr[0])
        self.assertAlmostEqual(r1["diff"], sr[0] - sr[1:].mean())
        self.assertEqual(r1["se_top"], r2["se_top"])
        self.assertAlmostEqual(r1["z_top"], r1["top"] / r1["se_top"])
        # the scale factor: sd of the draws times sqrt(11 / 10)
        draws = [rt.sharpe(X[:1, b], d[b])[0] for b in rt.boot_draws(11, 200)]
        self.assertAlmostEqual(r1["se_top"], np.std(draws, ddof=1) * math.sqrt(11 / 10))

    def test_verdicts(self):
        self.assertEqual(rt.t1_verdict(0.5, 2.1, 0.3, 2.0), "PASS")
        self.assertEqual(rt.t1_verdict(0.5, 1.9, 0.3, 3.0), "NULL")       # TOP fails its part
        self.assertEqual(rt.t1_verdict(-0.2, -1.0, -0.4, -2.0), "REVERSAL")
        ok = {"top": 0.5, "z_top": 2.5, "diff": 0.4, "z_diff": 2.5}
        bad = {"top": 0.1, "z_top": 1.0, "diff": 0.4, "z_diff": 2.5}
        self.assertEqual(rt.t1_decide(ok, bad, 5, 0.05), ("PASS", False))  # 5 absent and 5%: no gap
        self.assertEqual(rt.t1_decide(ok, bad, 6, 0.0), ("NULL", True))    # gap and the worst case fails
        self.assertEqual(rt.t1_decide(ok, ok, 0, 0.06), ("PASS", True))    # gap, worst case passes too
        self.assertAlmostEqual(rt.mde80(0.5), (2.0 + 0.841621) * 0.5)


class TestLabels(unittest.TestCase):
    def test_returns_on_value(self):
        # 50 / 100 = +50%; -300 / 200 = -150% clipped to -100%; value <= 0: 0
        r = rt.returns_on_value(np.array([[50.0, -300.0, 10.0]]), np.array([[100.0, 200.0, 0.0]]))
        np.testing.assert_allclose(r, [[0.5, -1.0, 0.0]])

    def test_group_series(self):
        R = np.array([[1.0, 2.0], [3.0, 4.0], [0.0, 0.0], [2.0, 2.0]])
        top, ctrl, diff = rt.group_series(R, ["a", "b", "c", "e"], ["a", "b"], {"a": ["c"], "b": ["c", "e"]})
        np.testing.assert_allclose(top, [2.0, 3.0])
        np.testing.assert_allclose(ctrl, [0.5, 0.5])                        # (0 + (0 + 2)/2) / 2
        np.testing.assert_allclose(diff, [1.5, 2.5])

    def test_with_costs(self):
        # 2x: 100 - 1 x 0.00045 x 1e6 = -350; 3x: 100 - 900 = -800; negative volume adds no cost
        np.testing.assert_allclose(rt.with_costs(np.array([100.0, 100.0]), np.array([1e6, -5.0]), 2), [-350.0, 100.0])
        np.testing.assert_allclose(rt.with_costs(np.array([100.0]), np.array([1e6]), 3), [-800.0])

    def test_beta_uneven(self):
        # y = 0.01 d + 0.5 x + e, with e = (+1, -1, +1, -1) x 1e-6 x sqrt(d): the GLS estimates are near 0.01 and 0.5
        d = np.array([1.0, 4.0, 9.0, 16.0])
        x = np.array([0.1, -0.2, 0.05, 0.3])
        y = 0.01 * d + 0.5 * x + np.array([1, -1, 1, -1]) * 1e-6 * np.sqrt(d)
        b = rt.beta_uneven(y, x, d)
        self.assertAlmostEqual(b["alpha_ann"], 0.01 * 365.0, places=3)
        self.assertAlmostEqual(b["beta"], 0.5, places=4)


class TestT4(unittest.TestCase):
    def test_wilson(self):
        lo, hi = rt.wilson(0, 100)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 1.959964 ** 2 / (100 + 1.959964 ** 2), places=6)    # 0.036994
        lo, hi = rt.wilson(5, 100)
        self.assertAlmostEqual(lo, 0.02154, places=4)
        self.assertAlmostEqual(hi, 0.11175, places=4)

    def test_outcomes_and_summary(self):
        # a, b, c small (<= 1,000 USD), d large. d absent at the end. Gains: a +5,000, b -10, c +100.
        # 3 present at both: ceil(0.01 x 3) = 1 TOP slot -> a. LARGE: av >= 100,000 at the end -> c only.
        start = pd.DataFrame({"address": ["a", "b", "c", "d"], "account_value": [500.0, 1000.0, 10.0, 5e6],
                              "pnl_cum": [0.0, 10.0, -50.0, 1e6]})
        end = pd.DataFrame({"address": ["a", "b", "c", "z"], "account_value": [9e4, 10.0, 2e5, 1e7],
                            "pnl_cum": [5000.0, 0.0, 50.0, 1e8]})
        o, n_top = rt.t4_outcomes(start, end)
        self.assertEqual(n_top, 1)
        self.assertEqual(o.top.tolist(), [True, False, False, False])
        self.assertEqual(o.large.tolist(), [False, False, True, False])
        self.assertAlmostEqual(o.loc["c", "gain"], 100.0)
        self.assertTrue(np.isnan(o.loc["d", "gain"]))
        s = rt.t4_summary(o, (o.av_start <= rt.SMALL_AV).values)
        self.assertEqual((s["n_small"], s["top"], s["large"], s["n_small_present_end"]), (3, 1, 1, 3))
        self.assertAlmostEqual(s["p_top"], 1 / 3)
        self.assertAlmostEqual(s["p_small_given_top"], 1.0)

    def test_bands_and_strata(self):
        self.assertEqual(rt.start_band([1000.0, 1000.01, 1e4, 5e5, 2e6]).tolist(), [0, 1, 1, 3, 4])
        # positive values 1, 2, 3, 10: median 2.5 -> 1 and 2 in stratum 1, 3 and 10 in stratum 2
        st, m = rt.activity_strata([0.0, 1.0, 2.0, 3.0, 10.0, 0.0])
        self.assertEqual(st.tolist(), [0, 1, 1, 2, 2, 0])
        self.assertAlmostEqual(m, 2.5)


if __name__ == "__main__":
    unittest.main()
