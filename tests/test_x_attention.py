"""Known-answer tests for lab/attention.py and the x_attention_v1 book convention (R863)."""
import math
import unittest

import numpy as np
import pandas as pd

from lab import attention as at
from lab.convex import ols_cluster
from lab.e_tsmom import book


class TestAttention(unittest.TestCase):
    def test_weekly_views_drops_partial_weeks(self):
        days = pd.date_range("2024-01-03", "2024-01-21", freq="D")  # Wed .. Sun: first week partial
        s = pd.Series(1.0, index=days).drop(pd.Timestamp("2024-01-10"))  # a gap counts as 0 views
        w = at.weekly_views(s)
        self.assertEqual(list(w.index), [pd.Timestamp("2024-01-14"), pd.Timestamp("2024-01-21")])
        self.assertEqual(list(w.values), [6.0, 7.0])

    def test_abnormal_hand_case(self):
        idx = pd.date_range("2024-01-07", periods=10, freq="W-SUN")
        v = pd.Series([100.0] * 8 + [200.0, 50.0], index=idx)
        a = at.abnormal(v)
        self.assertTrue(np.isnan(a.iloc[7]))  # only 7 trailing weeks
        self.assertAlmostEqual(a.iloc[8], math.log(2.0), places=12)
        self.assertTrue(np.isnan(a.iloc[9]))  # week of 50 views < 100 minimum
        v2 = pd.Series([100.0, 300.0] * 4 + [200.0], index=idx[:9])
        self.assertAlmostEqual(at.abnormal(v2).iloc[8], math.log(200.0 / 200.0), places=12)

    def test_realtime_z_no_lookahead(self):
        a = pd.Series([1.0, 2.0, 3.0, np.nan, 10.0], index=pd.date_range("2024-01-07", periods=5, freq="W-SUN"))
        z = at.realtime_z(a, min_hist=3, clip=4.0)
        self.assertTrue(np.isnan(z.iloc[1]))
        self.assertAlmostEqual(z.iloc[2], 1.0, places=12)  # (3 - 2) / 1
        self.assertTrue(np.isnan(z.iloc[3]))
        m, s = np.mean([1, 2, 3, 10]), np.std([1, 2, 3, 10], ddof=1)
        self.assertAlmostEqual(z.iloc[4], (10 - m) / s, places=12)
        z_short = at.realtime_z(a.iloc[:3], min_hist=3)
        self.assertAlmostEqual(z_short.iloc[2], z.iloc[2], places=12)  # appending future values changes nothing

    def test_targets_alignment(self):
        days = pd.date_range("2024-01-01", "2024-04-30", freq="D")
        c = pd.Series(np.exp(np.arange(len(days)) * 0.01), index=days)  # ln C[d] = 0.01 * (d - Jan 1)
        s = pd.Timestamp("2024-01-07")  # a Sunday
        t = at.targets(c, pd.DatetimeIndex([s]))
        self.assertAlmostEqual(t["r1"].iloc[0], 0.07, places=12)  # close Mon Jan 8 -> close Mon Jan 15
        self.assertAlmostEqual(t["rrev"].iloc[0], 0.35, places=12)  # weeks 4..8: day s+22 -> s+57
        c2 = c.copy()
        c2.loc["2024-01-15"] = np.nan  # a missing (reserved or unloaded) close gives NaN, never a filled value
        self.assertTrue(np.isnan(at.targets(c2, pd.DatetimeIndex([s]))["r1"].iloc[0]))

    def test_daily_target_weight_days(self):
        days = pd.date_range("2024-01-01", "2024-01-31", freq="D")
        sig = pd.Series([0.5, -0.2], index=pd.DatetimeIndex(["2024-01-07", "2024-01-14"]))
        w = at.daily_target_weight(sig, days)
        self.assertTrue(w.loc[:"2024-01-08"].isna().all())  # Monday after s still has no position
        self.assertTrue((w.loc["2024-01-09":"2024-01-15"] == 1.0).all())  # Tue .. Mon
        self.assertTrue((w.loc["2024-01-16":"2024-01-22"] == 0.0).all())
        self.assertTrue(w.loc["2024-01-23":].isna().all())

    def test_book_money_known_answer(self):
        """Long 1x on day 3 only: net = r - one-way cost - funding paid by longs; exit costs one turnover next day."""
        days = pd.date_range("2024-01-01", periods=5, freq="D")
        r = pd.DataFrame({"BTC": [0.0, 0.0, 0.10, -0.05, 0.0]}, index=days)
        tw = pd.Series([0.0, 0.0, 1.0, 0.0, 0.0], index=days)
        f = pd.DataFrame({"BTC": [0.0, 0.0, 0.0003, 0.0003, 0.0]}, index=days)
        b = book(r, tw.shift(-2).to_frame("BTC"), (tw.notna() & r["BTC"].notna()).to_frame("BTC"), 0.0012, f)
        self.assertAlmostEqual(b["net"].iloc[2], 0.10 - 0.0012 - 0.0003, places=12)
        self.assertAlmostEqual(b["net"].iloc[3], -0.0012, places=12)  # flat on the -5% day, pays the exit
        self.assertAlmostEqual(b["net"].sum(), 0.10 - 0.0024 - 0.0003, places=12)

    def test_dk_lag0_is_week_cluster_sandwich(self):
        rng = np.random.default_rng(7)
        wk = np.repeat(np.arange(40), 5)
        x = rng.normal(size=200) + np.repeat(rng.normal(size=40), 5)
        y = 0.3 * x + rng.normal(size=200) + np.repeat(rng.normal(size=40), 5)
        dk = at.ols_dk(y, x, wk, 0)
        cl = ols_cluster(y, x, wk)
        self.assertAlmostEqual(dk["b"], cl["b"], places=12)
        G, n = 40, 200
        self.assertAlmostEqual(cl["se_b"], dk["se_b"] * math.sqrt(G / (G - 1) * (n - 1) / (n - 2)), places=12)
        self.assertGreater(at.ols_dk(y, x, wk, 4)["se_b"], 0)

    def test_ols_nw_slope_and_lag0(self):
        x = np.array([0.0, 1.0, 2.0, 3.0, 4.0])
        y = np.array([1.0, 3.1, 4.9, 7.2, 8.8])
        r = at.ols_nw(y, x, 0)
        b = np.polyfit(x, y, 1)[0]
        self.assertAlmostEqual(r["b"], b, places=12)
        u = y - np.polyval(np.polyfit(x, y, 1), x)
        X = np.column_stack([np.ones(5), x])
        xtx = np.linalg.inv(X.T @ X)
        hc0 = xtx @ (X.T * u ** 2) @ X @ xtx
        self.assertAlmostEqual(r["se_b"], math.sqrt(hc0[1, 1]), places=12)

    def test_gain_profile_hand_case(self):
        m = pd.Series([0.10, -0.02, 0.03, 0.05, -0.01, 0.0, 0.02, 0.01, -0.03, 0.04])
        g = at.gain_profile(m)
        self.assertEqual(g["months"], 10)
        self.assertAlmostEqual(g["best_share_of_gains"], 0.10 / 0.25, places=12)
        self.assertAlmostEqual(g["total"], 0.19, places=12)
        self.assertAlmostEqual(g["total_without_best"], 0.09, places=12)
        self.assertAlmostEqual(g["share_up"], 0.6, places=12)


if __name__ == "__main__":
    unittest.main()
