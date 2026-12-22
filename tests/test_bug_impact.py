"""scripts/bug_impact.py: hand-computed cases for every recomputation type, and parity with the committed results."""
import json
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts import bug_impact as bi


class OverlapRatio(unittest.TestCase):
    def test_r_for_h_1_3_7_and_the_limit(self):
        # r(h) = [h + 2 sum_{l<h} (1 - l/(h+1)) (h - l)] / h^2
        self.assertEqual(bi.r_overlap(1), 1.0)
        self.assertAlmostEqual(bi.r_overlap(3), 7 / 9, places=12)      # 3 + 2 (3/4 * 2 + 2/4 * 1) = 7
        self.assertAlmostEqual(bi.r_overlap(7), 35 / 49, places=12)    # 7 + 2 * 112 / 8 = 35
        self.assertAlmostEqual(bi.r_overlap(1000), 2 / 3, delta=1e-3)
        self.assertAlmostEqual(1 / math.sqrt(bi.r_overlap(7)), 1.1832, places=4)
        with self.assertRaises(ValueError):
            bi.r_overlap(0)

    def test_r_with_a_longer_bartlett_lag(self):
        # h = 3, lag 6: 3 + 2 ((1 - 1/7) 2 + (1 - 2/7) 1) = 3 + 34/7 = 55/7, over 9
        self.assertAlmostEqual(bi.r_overlap(3, lag=6), 55 / 63, places=12)

    def test_daily_mean_design(self):
        # period 2, h 2: weights (1/2, 1, 1/2), gamma0 = 3/2, gamma1 = 1/4, long-run variance 2 (= h^2 / period);
        # Bartlett lag 1 keeps 3/2 + 2 (1/2) (1/4) = 7/4, so r = 7/8
        self.assertAlmostEqual(bi.r_daily_mean(2, 1, period=2), 0.875, places=12)
        self.assertEqual(bi.r_daily_mean(1, 3), 1.0)                    # 1 h returns inside a day: no overlap
        self.assertAlmostEqual(bi.r_daily_mean(7, 7, period=1), bi.r_overlap(7), places=12)
        self.assertEqual([bi.atlas_lag(h) for h in (1, 24, 25, 72)], [3, 3, 4, 5])

    def test_bound(self):
        self.assertAlmostEqual(bi.bound_t(2.0, 7 / 9), 1.763834, places=6)


class Recompute(unittest.TestCase):
    def test_nw_pair_by_hand(self):
        # x = 1..4, mean 2.5, z = (-1.5, -0.5, 0.5, 1.5): sum z^2 = 5, lag-1 sum 1.25, lag-2 sum -1.5.
        # frozen, Bartlett lag 2: 5 + 2 (2/3) 1.25 + 2 (1/3) (-1.5) = 17/3 -> t = 2.5 / (sqrt(17/3) / 4) = 4.2008
        # fix, Hansen-Hodrick to lag 1: 5 + 2 * 1.25 = 7.5 -> t = 2.5 / (sqrt(7.5) / 4) = 3.6515
        old, new = bi.nw_pair([1.0, 2.0, 3.0, 4.0], 2)
        self.assertAlmostEqual(old, 10 / math.sqrt(17 / 3), places=10)
        self.assertAlmostEqual(new, 10 / math.sqrt(7.5), places=10)

    def test_tbill_shift_matches_the_treasury_pair(self):
        # 365 x 0.0434 / (360 - 0.0434 x 91) = 4.4491%; the Treasury printed 4.34 discount / 4.45 coupon equivalent
        self.assertAlmostEqual(bi.tbill_shift(4.34), 0.1091, places=4)
        self.assertAlmostEqual(bi.tbill_shift(4.02), 0.0977, places=4)

    def test_factor_verdict_rule(self):
        rep = {"spec": {"step_h": 24}, "results": [
            {"factor": "f1", "horizon_h": 24, "rank_ic": 0.02, "ls_bp": 10.0, "ls_net_bp": 6.0},   # nets 6, 2
            {"factor": "f2", "horizon_h": 24, "rank_ic": -0.01, "ls_bp": -3.0, "ls_net_bp": -5.0}]}  # nets 1, -1
        self.assertEqual(bi.factor_verdict(rep, {("f1", 72): True, ("f2", 24): True}), ("PARTIAL", ["f1"]))
        self.assertEqual(bi.factor_verdict(rep, {("f1", 72): False, ("f2", 24): True}), ("NULL", []))

    def test_signal_rule_and_classes(self):
        self.assertTrue(bi.signal_rule(20, 0.25, 0.125))
        self.assertFalse(bi.signal_rule(19, 0.5, 0.1))
        self.assertFalse(bi.signal_rule(100, 0.30, 0.16))
        self.assertEqual(bi.classify(True, False, 2.1, 1.8), "FLIPS")
        self.assertEqual(bi.classify(True, False, 2.1, 1.8, bound=True), "FLIPS_BOUND")
        self.assertEqual(bi.classify(True, True, 5.0, 4.0), "WEAKER")
        self.assertEqual(bi.classify(False, False, 1.3, 1.0), "HOLDS")

    def test_levcarry_thresholds_by_hand(self):
        # L = 1 (margin 1): frozen m - mm; documented short (m - mm) / (1 + mm), long (m - mm) / (1 - mm)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "experiments" / "levcarry_v1" / "results"
            p.mkdir(parents=True)
            (p / "audit_l1.csv").write_text("lane,books,leg,move\nR1,A,short,0.96\nR1,A,short,1.40\nR1,A,long,0.97\n")
            out = bi.levcarry_iso(Path(d), mms=(0.05,))
        r = out.iloc[0]
        self.assertAlmostEqual(r.threshold_old, 0.95, places=12)
        self.assertAlmostEqual(r.threshold_short_new, 0.95 / 1.05, places=12)   # 0.904762
        self.assertAlmostEqual(r.threshold_long_new, 1.0, places=12)
        self.assertEqual((r.legs, r.short_legs, r.long_legs, r.kept_new), (3, 2, 1, 2))


class CommittedParity(unittest.TestCase):
    """The frozen statistic recomputed from the committed files equals the lane's reported value."""

    def test_r411_frozen_t_matches_findings(self):
        d = bi.dvolvrp().set_index("series")
        for k, v in {"BTC gap": 5.50, "ETH gap": 2.59, "BTC varswap": 4.40, "ETH varswap": 1.27}.items():
            self.assertAlmostEqual(d.loc[k, "t_old"], v, delta=0.005)
            self.assertLess(abs(d.loc[k, "t_new"]), abs(d.loc[k, "t_old"]))

    def test_factor_lanes_parity(self):
        for lane, rid in (("xvfac_v1", "R276"), ("pitfac_v1", "R282")):
            df, vo, _ = bi.factor_lane(lane, rid)
            self.assertLess(float((df.t_old - df.t_report).abs().max()), 1e-3)
            self.assertTrue(bool((df.rc_pass_old == df.rc_pass_report).all()))
            self.assertEqual(vo[0], "PARTIAL")
            h24 = df[df.h == 24]
            np.testing.assert_allclose(h24.t_new.abs(), h24.t_report.abs(), rtol=0.1)  # no overlap at h = step

    def test_r185_replication_parity(self):
        at = bi.atlas_replication().set_index(["tensor", "level", "kind"])
        self.assertAlmostEqual(at.loc[("main+clock", "CGE(all)", "real"), "rate_old"], 0.476, delta=0.0005)
        self.assertAlmostEqual(at.loc[("main+clock", "CGE(all)", "placebo"), "rate_old"], 0.091, delta=0.0005)
        self.assertAlmostEqual(at.loc[("flow", "CGE(all)", "real"), "rate_old"], 0.356, delta=0.0005)

    def test_r195_report_reads_signal(self):
        rep = json.loads((bi.EXP / "atlas_mtf" / "results" / "report.json").read_text())["mtf"]
        self.assertTrue(bi.signal_rule(rep["rep"], rep["rate"], rep["baseline"]))


if __name__ == "__main__":
    unittest.main()
