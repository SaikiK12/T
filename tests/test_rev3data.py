"""Known-answer tests for lab/rev3data.py (REV3-DATA): grid, weekly mark-to-market pnl, climbers, matched controls."""
import unittest

import numpy as np
import pandas as pd

from lab import rev3data as r3

D = 86400
FIELDS = ("realizedPnl", "realizedFees", "realizedSwapFees", "realizedPriceImpact", "realizedSwapImpact",
          "positiveFundingFeesUsd", "startUnrealizedPnl", "startUnrealizedFees", "volume", "closedCount", "wins",
          "losses", "maxCapital", "netCapital", "sumMaxSize")


def row(account, frm, **kw):
    r = {"account": account, "from": frm}
    r.update({k: 0.0 for k in FIELDS})
    r.update(kw)
    return r


class GridTest(unittest.TestCase):
    def test_week_grid(self):
        g = r3.week_grid()
        self.assertEqual(len(g), 165)
        self.assertEqual((g.segment == "pre").sum(), 61)
        self.assertEqual(int(g["from"].iloc[0]), 1690848000)            # 2023-08-01T00:00Z
        self.assertEqual(int(g["from"].iloc[61]), 1727740800)           # 2024-10-01
        self.assertEqual(int(g.days.iloc[112]), 8)                      # formation's last week absorbs 2025-09-30
        self.assertEqual(int(g["to"].iloc[112]), 1759276800)            # 2025-10-01
        self.assertEqual(int(g["to"].iloc[-1]), 1790726400)             # 2026-09-30T00:00Z, before the cut
        self.assertTrue((g.days.drop(index=112) == 7).all())
        self.assertEqual(len(r3.pre_windows()), 61)


class PanelTest(unittest.TestCase):
    def test_mtm_by_hand(self):
        grid = pd.DataFrame({"week": [0, 1, 2], "segment": ["pre"] * 3, "from": [0, 7 * D, 14 * D],
                             "to": [7 * D, 14 * D, 22 * D], "days": [7, 7, 8]})
        f = pd.DataFrame([
            row("a", 0, realizedPnl=100, realizedFees=10, realizedPriceImpact=-5, positiveFundingFeesUsd=2,
                volume=1000, closedCount=1, maxCapital=500),
            row("a", 7 * D, startUnrealizedPnl=50, startUnrealizedFees=5),                  # idle holder: U = 45
            row("a", 14 * D, realizedPnl=-20, realizedFees=1, startUnrealizedPnl=30, startUnrealizedFees=2),
            row("a", 21 * D, realizedPnl=10, realizedFees=1, startUnrealizedPnl=8),          # same grid week 2
            row("b", 7 * D, realizedPnl=5, startUnrealizedPnl=10, volume=50, maxCapital=20)])
        p = r3.weekly_panel(f, grid, {"a": 3.0}).set_index(["account", "week"])
        # q0 = 100 - 10 - 5 + 2 = 87; mtm0 = 87 + 45 - 0 = 132
        self.assertAlmostEqual(p.loc[("a", 0), "q_realized"], 87.0)
        self.assertAlmostEqual(p.loc[("a", 0), "cost"], 15.0)                           # fees 10 + |impact| 5
        self.assertAlmostEqual(p.loc[("a", 0), "mtm_pnl"], 132.0)
        self.assertAlmostEqual(p.loc[("a", 1), "mtm_pnl"], 28.0 - 45.0)                 # U(start of week 2) = 28
        # week 2 = two frame windows: q = -21 + 9 = -12, start state from the first window, end from u_after
        self.assertAlmostEqual(p.loc[("a", 2), "q_realized"], -12.0)
        self.assertAlmostEqual(p.loc[("a", 2), "mtm_pnl"], -12.0 + 3.0 - 28.0)
        self.assertAlmostEqual(p.xs("a").mtm_pnl.sum(), 75.0 + 3.0)                     # realized + U_end - U_0
        self.assertAlmostEqual(p.loc[("b", 1), "mtm_pnl"], 5.0 - 10.0)                   # no next row: U_end = 0
        self.assertAlmostEqual(p.loc[("b", 1), "ret_on_max_capital"], -5.0 / 20.0)
        self.assertFalse(bool(p.loc[("a", 1), "active"]))
        self.assertTrue(bool(p.loc[("a", 0), "active"]))

    def test_trailing_sum(self):
        m = np.arange(6, dtype=float).reshape(1, 6)
        t = r3.trailing_sum(m, 3)
        self.assertTrue(np.isnan(t[0, :2]).all())
        self.assertEqual(list(t[0, 2:]), [3.0, 6.0, 9.0, 12.0])


class ClimberTest(unittest.TestCase):
    def test_entry_needs_13_weeks_outside(self):
        top = np.zeros((1, 60), dtype=bool)
        top[0, 20] = True           # e < 25: never an entry
        top[0, 30] = True           # top at 20 lies in 17..29: not an entry
        top[0, 50] = True           # 37..49 empty: entry
        top[0, 51] = True           # still top: not a new entry
        self.assertEqual(r3.climb_events(top), [(0, 50)])

    def test_top_sets_and_entry(self):
        n = 30
        mtm = np.zeros((3, n))
        mtm[0] = 100.0                  # always ahead: 1,300 over 13 weeks
        mtm[1, 27:] = 1000.0            # overtakes at week 28 (2,000 > 1,300)
        mtm[2] = -10.0
        vol = np.full((3, n), 10_000.0)
        p13, v13 = r3.trailing_sum(mtm, 13), r3.trailing_sum(vol, 13)
        top, usize = r3.top_sets(p13, v13, np.array(["0xa", "0xb", "0xc"]), range(12, n))
        self.assertEqual(int(usize[20]), 3)
        self.assertEqual(list(np.where(top[:, 20])[0]), [0])          # ceil(1% x 3) = 1 slot
        self.assertEqual(list(np.where(top[:, 28])[0]), [1])
        self.assertEqual(r3.climb_events(top), [(1, 28)])
        small = np.where(np.arange(n) < 10, 10_000.0, 100.0)          # trailing volume drops below the floor
        _, us = r3.top_sets(p13, r3.trailing_sum(np.vstack([small] * 3), 13), np.array(["0xa", "0xb", "0xc"]),
                            range(12, n))
        self.assertEqual(int(us[21]), 3)                              # weeks 9..21: 10,000 + 12 x 100
        self.assertEqual(int(us[22]), 0)                              # weeks 10..22: 1,300 < 10,000


class MatchTest(unittest.TestCase):
    def test_nearest_controls(self):
        n, e = 30, 28
        A = 8
        mtm, vol, cap = np.zeros((A, n)), np.zeros((A, n)), np.zeros((A, n))
        pre = slice(3, 16)                                   # [e-25, e-13] = weeks 3..15
        for a, v, c in ((0, 1000, 500), (1, 1100, 520), (2, 100_000, 90_000), (3, 1000, 500), (4, 1000, 500)):
            vol[a, pre], cap[a, pre] = v, c
        vol[5, 20], cap[5, 20] = 400, 300                    # new climber: first active week 20
        vol[6, 20], cap[6, 20] = 420, 310                    # same first week
        vol[7, 21], cap[7, 21] = 400, 300                    # first week 21: not comparable
        act = vol > 0
        v13 = np.zeros((A, n))
        v13[:, e] = 20_000.0
        v13[4, e] = 0.0                                      # outside the ranking universe at e
        top = np.zeros((A, n), dtype=bool)
        top[0, e] = top[5, e] = True
        top[3, 20] = True                                    # was top inside [e-13, e]: not a non-climber
        out = r3.matched_controls([(0, e), (5, e)], top, v13, mtm, vol, cap, act, k=2)
        seasoned = [o for o in out if o[0] == 0]
        self.assertEqual([(o[3], o[4], o[6]) for o in seasoned], [(1, 1, 2), (2, 2, 2)])
        self.assertEqual(seasoned[0][2], "seasoned")
        new = [o for o in out if o[0] == 5]
        self.assertEqual([(o[2], o[3], o[4], o[6]) for o in new], [("new", 6, 1, 1)])


if __name__ == "__main__":
    unittest.main()
