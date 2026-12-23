"""Known-answer tests for lab/revtop.py (R930 x_revtop_v1), hand-computed."""
import math
import unittest

import numpy as np
import pandas as pd

from lab import revtop as rt

ZERO = {"realizedPnl": 0.0, "realizedFees": 0.0, "realizedSwapFees": 0.0, "realizedPriceImpact": 0.0,
        "realizedSwapImpact": 0.0, "positiveFundingFeesUsd": 0.0, "startUnrealizedPnl": 0.0,
        "startUnrealizedFees": 0.0, "maxCapital": 0.0, "volume": 0.0, "closedCount": 0}


def row(account, frm, **kw):
    r = dict(ZERO, account=account, **{"from": frm})
    r.update(kw)
    return r


class TestMoney(unittest.TestCase):
    def test_realized_unrealized_cost(self):
        f = pd.DataFrame([row("a", 0, realizedPnl=100.0, realizedFees=7.0, realizedSwapFees=1.0,
                              realizedPriceImpact=-3.0, realizedSwapImpact=-0.5, positiveFundingFeesUsd=2.0,
                              startUnrealizedPnl=50.0, startUnrealizedFees=4.0)])
        # 100 - 7 - 1 + (-3) + (-0.5) + 2 = 90.5
        self.assertAlmostEqual(rt.realized_q(f).iloc[0], 90.5)
        self.assertAlmostEqual(rt.unrealized_start(f).iloc[0], 46.0)
        # cost = fees 7 + swap fees 1 + negative impact 3.5 = 11.5
        self.assertAlmostEqual(rt.cost_paid(f).iloc[0], 11.5)
        g = f.assign(realizedPriceImpact=2.0, realizedSwapImpact=0.0)    # a positive impact is no cost
        self.assertAlmostEqual(rt.cost_paid(g).iloc[0], 8.0)

    def test_panel_mtm(self):
        # account a: week 0 realized 10, U(start 1) = 5; week 1 realized 0, U(start 2) = -2; end U = 3
        # mtm: w0 = 10 + 5 - 0 = 15; w1 = 0 + (-2) - 5 = -7; w2 = 4 + 3 - (-2) = 9
        # account b: only week 1, realized -6, no open position: w1 = -6, others 0
        f = pd.DataFrame([row("a", 0, realizedPnl=10.0, maxCapital=100.0, volume=1000.0, closedCount=1),
                          row("a", 7, startUnrealizedPnl=5.0, maxCapital=100.0),
                          row("a", 14, realizedPnl=4.0, startUnrealizedPnl=-2.0, maxCapital=80.0),
                          row("b", 7, realizedPnl=-6.0, maxCapital=20.0, volume=500.0, closedCount=1)])
        p = rt.panel(f, 3, u_end={"a": 3.0})
        self.assertEqual(list(p["accounts"]), ["a", "b"])
        np.testing.assert_allclose(p["mtm"], [[15.0, -7.0, 9.0], [0.0, -6.0, 0.0]])
        # scored = 2: weeks 0..1, week 1 marked at the start of window 2
        s = rt.panel(f, 3, scored=2)
        np.testing.assert_allclose(s["mtm"], [[15.0, -7.0], [0.0, -6.0]])
        r = rt.weekly_returns(p["mtm"], p["cap"])
        np.testing.assert_allclose(r, [[0.15, -0.07, 9.0 / 80.0], [0.0, -0.3, 0.0]])

    def test_return_cap_and_zero_capital(self):
        r = rt.weekly_returns(np.array([[300.0, -50.0, 5.0]]), np.array([[100.0, 10.0, 0.0]]))
        np.testing.assert_allclose(r, [[1.0, -1.0, 0.0]])

    def test_features_and_score(self):
        f = pd.DataFrame([row("a", 0, realizedPnl=1.0, maxCapital=10.0, volume=5.0),
                          row("a", 7, realizedPnl=3.0, maxCapital=30.0, volume=5.0)])
        p = rt.panel(f, 2)
        feat = rt.formation_features(p)
        # mtm [1, 3]: mean 2, sd sqrt(2), t = 2 / sqrt(2) * sqrt(2) = 2
        self.assertAlmostEqual(feat.loc["a", "t_w"], 2.0)
        self.assertAlmostEqual(feat.loc["a", "cap_scale"], 20.0)
        self.assertEqual(feat.loc["a", "active_weeks"], 2)


class TestStats(unittest.TestCase):
    def test_nw_t(self):
        # x = 1..4: mean 2.5, gamma0 1.25, gamma1 0.3125, lag 1 Bartlett: lr = 1.25 + 2*0.5*0.3125 = 1.5625
        m, lrsd, t = rt.nw_t([1.0, 2.0, 3.0, 4.0], lag=1)
        self.assertAlmostEqual(m, 2.5)
        self.assertAlmostEqual(lrsd, 1.25)
        self.assertAlmostEqual(t, 4.0)

    def test_mde80(self):
        self.assertAlmostEqual(rt.mde80(1.0, 4), (1.959964 + 0.841621) / 2.0)

    def test_account_t(self):
        tv = rt.account_t(np.array([[1.0, 1.0, 1.0], [1.0, 3.0, 2.0], [0.0, 0.0, 0.0]]))
        # row 2: mean 2, sd 1, t = 2 * sqrt(3)
        np.testing.assert_allclose(tv, [0.0, 2.0 * math.sqrt(3.0), 0.0])

    def test_group_and_verdict(self):
        r = np.array([[0.1, 0.3], [0.0, 0.1], [0.2, -0.1]])
        top_w, ctrl_w, d_w = rt.group_series(r, ["a", "b", "c"], ["a"], {"a": ["b", "c", "z"]})
        np.testing.assert_allclose(top_w, [0.1, 0.3])
        np.testing.assert_allclose(ctrl_w, [0.2 / 3.0, 0.0])     # z has no row: earns 0
        np.testing.assert_allclose(d_w, [0.1 - 0.2 / 3.0, 0.3])
        self.assertEqual(rt.t1_verdict(2.1, 0.5, 2.0, 0.3), "PASS")
        self.assertEqual(rt.t1_verdict(2.1, 0.5, 1.9, 0.3), "NULL")
        self.assertEqual(rt.t1_verdict(1.0, 0.1, -2.0, -0.3), "REVERSAL")
        self.assertEqual(rt.t1_verdict(-2.5, -0.5, 2.5, 0.3), "NULL")

    def test_matching(self):
        feat = pd.DataFrame({"volume": [100.0, 110.0, 1e6, 105.0], "cap_scale": [10.0, 11.0, 1e4, 10.0],
                             "active_weeks": [10, 10, 40, 11]}, index=["t", "p1", "p2", "p3"])
        c = rt.match_controls(feat, ["t"], ["p1", "p2", "p3"], k=2)
        self.assertEqual(sorted(c["t"]), ["p1", "p3"])

    def test_bh_and_bsw(self):
        self.assertEqual(rt.bh_count([0.01, 0.04, 0.03, 0.5], q=0.10), 3)
        # 10 accounts: 4 with p > 0.5 -> pi0 = 4 / (10 * 0.5) = 0.8; 3 with p < 0.2 and t > 0 -> 0.3 - 0.8*0.1 = 0.22
        t = [3, 3, 3, -3, 0.1, 0.2, 0.1, 0.1, 0.5, 0.6]
        p = [0.01, 0.02, 0.1, 0.05, 0.9, 0.8, 0.7, 0.6, 0.3, 0.4]
        s = rt.bsw_shares(t, p)
        self.assertAlmostEqual(s["pi0"], 0.8)
        self.assertAlmostEqual(s["skilled"], 0.22)
        self.assertAlmostEqual(s["unskilled"], 0.02)

    def test_early_features_calendar_months(self):
        jan, feb, apr = 1704067200, 1706745600, 1711929600      # 2024-01-01, 2024-02-01, 2024-04-01
        m = pd.DataFrame([dict(row("a", jan, realizedPnl=50.0, maxCapital=500.0, volume=1e4, closedCount=2),
                               wins=1, losses=1, sumMaxSize=5000.0),
                          dict(row("a", feb, realizedPnl=-10.0, maxCapital=800.0, volume=2e4, closedCount=1),
                               wins=0, losses=1, sumMaxSize=4000.0),
                          dict(row("a", apr, realizedPnl=1e6, maxCapital=1e6, volume=1e9, closedCount=9),
                               wins=9, losses=0, sumMaxSize=1e7)])
        e = rt.early_features(m).loc["a"]
        # April is the 4th calendar month: left out
        self.assertAlmostEqual(e.early_cap, 800.0)
        self.assertAlmostEqual(e.early_volume, 3e4)
        self.assertAlmostEqual(e.win_share, 1.0 / 3.0)
        self.assertAlmostEqual(e.leverage, 5000.0 / 800.0)
        self.assertAlmostEqual(e.early_ret, 40.0 / 800.0)


if __name__ == "__main__":
    unittest.main()
