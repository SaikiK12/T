"""Known-answer tests for scripts/run_x_segment.py (x_segment_v1, R883). Synthetic data only."""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

_P = Path(__file__).resolve().parents[1] / "scripts" / "run_x_segment.py"
_spec = importlib.util.spec_from_file_location("run_x_segment", _P)
seg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seg)


class Units(unittest.TestCase):
    def test_bp_day(self):
        # 0.00125% an hour (Hyperliquid's interest term per hour) = 0.0000125 * 24 * 1e4 = 3.0 bp/day
        self.assertAlmostEqual(float(seg.bp_day(0.0000125)), 3.0, places=12)
        # sign kept: a negative rate (shorts pay longs) stays negative
        self.assertAlmostEqual(float(seg.bp_day(-0.0001)), -24.0, places=12)

    def test_cut_is_2026_10_01(self):
        self.assertEqual(pd.Timestamp(seg.CUT_MS, unit="ms", tz="UTC"), pd.Timestamp("2026-10-01", tz="UTC"))

    def test_eu_hours(self):
        self.assertEqual(sorted(seg.EU_HOURS), list(range(7, 16)))


class Stats(unittest.TestCase):
    def test_nw_lag0_equals_iid(self):
        x = np.array([1.0, 2.0, 3.0, 4.0])
        m, se, t, n = seg.nw_t(x, lag=0)
        # mean 2.5, population variance 1.25, se sqrt(1.25/4)
        self.assertAlmostEqual(m, 2.5)
        self.assertAlmostEqual(se, math.sqrt(1.25 / 4))
        self.assertEqual(n, 4)

    def test_nw_lag1_hand(self):
        x = np.array([1.0, 3.0, 2.0, 4.0])
        e = x - 2.5                                     # -1.5, 0.5, -0.5, 1.5
        g0 = (e @ e) / 4                                # 1.25
        g1 = (e[1:] @ e[:-1]) / 4                       # (-0.75 - 0.25 - 0.75) / 4 = -0.4375
        lrv = g0 + 2 * 0.5 * g1                         # Bartlett weight 1 - 1/2
        m, se, t, n = seg.nw_t(x, lag=1)
        self.assertAlmostEqual(se, math.sqrt(lrv / 4))

    def test_holm(self):
        adj = seg.holm([0.01, 0.04])
        self.assertAlmostEqual(adj[0], 0.02)
        self.assertAlmostEqual(adj[1], 0.04)
        adj = seg.holm([0.03, 0.02])
        self.assertAlmostEqual(adj[1], 0.04)
        self.assertAlmostEqual(adj[0], 0.04)            # monotone: max(0.04, 1 * 0.03)


class Contrast(unittest.TestCase):
    def frame(self, eu_value, off_value, coins=("A", "B"), days=(0, 1)):
        rows = []
        for c in coins:
            for d in days:
                for h in range(24):
                    rows.append({"coin": c, "day": d, "hod": h, "y": eu_value if 7 <= h <= 15 else off_value})
        return pd.DataFrame(rows)

    def test_eu_minus_off(self):
        cd = seg.eu_contrast(self.frame(5.0, 2.0))
        self.assertEqual(len(cd), 4)
        self.assertTrue(np.allclose(cd.d, 3.0))

    def test_hour_16_is_not_eu(self):
        f = self.frame(0.0, 0.0)
        f.loc[f.hod == 16, "y"] = 15.0                   # one off-hour of 15 raises the off mean by 1
        cd = seg.eu_contrast(f)
        self.assertTrue(np.allclose(cd.d, -1.0))

    def test_incomplete_coin_day_dropped(self):
        f = self.frame(1.0, 0.0)
        f = f[~((f.coin == "A") & (f.day == 0) & (f.hod.between(7, 11)))]   # 4 EU hours left < 6
        cd = seg.eu_contrast(f)
        self.assertEqual(len(cd), 3)

    def test_cross_section_min_coins(self):
        cd = pd.DataFrame({"day": [0, 0, 1], "d": [1.0, 3.0, 5.0]})
        s = seg.daily_cross_section(cd, "d", min_coins=2)
        self.assertEqual(list(s.index), [0])
        self.assertAlmostEqual(s.iloc[0], 2.0)

    def test_block_placebo_rank(self):
        f = self.frame(5.0, 2.0, coins=tuple("ABCDEFGHIJKLMNOPQRSTUV"), days=(0,))
        f = f.rename(columns={"y": "g"})
        out = seg.block_placebo(f)
        self.assertEqual(out["eu_rank_from_top"], 1)
        self.assertAlmostEqual(out["by_start_hour"]["7"], 3.0)


class Windows(unittest.TestCase):
    def test_window_change(self):
        s = pd.Series([0.0] * 14 + [2.0] * 14, index=range(100, 128))
        self.assertAlmostEqual(seg.window_change(s, 114, w=14), 2.0)
        self.assertTrue(math.isnan(seg.window_change(s, 101, w=14)))     # pre side has 1 day < 7

    def test_placebo_excludes_events(self):
        s = pd.Series(np.arange(60, dtype=float), index=range(60))
        pl = seg.placebo(s, [30], w=5)
        # candidate days 5..55, minus |p - 30| <= 5 (11 days) -> 40 placebo days, each change = 5 (linear trend)
        self.assertEqual(len(pl), 40)
        self.assertTrue(np.allclose(pl, 5.0))

    def test_placebo_read(self):
        pct, p2 = seg.placebo_read(2.5, np.array([-3.0, -1.0, 1.0, 2.0, 3.0]))
        self.assertAlmostEqual(pct, 80.0)
        self.assertAlmostEqual(p2, 0.4)

    def test_event_days(self):
        self.assertEqual(seg.day_of("1970-01-02"), 1)
        ids = [e[0] for e in seg.EVENTS]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
