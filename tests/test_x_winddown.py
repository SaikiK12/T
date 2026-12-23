"""Known-answer tests for lab/winddown.py (x_winddown_v1, R876): units and signs computed by hand."""
import math
import unittest

from lab import winddown as wd


class TestWinddown(unittest.TestCase):
    def test_gap_sign_and_units(self):
        self.assertAlmostEqual(wd.gap_bp(99.0, 100.0), -100.0)
        self.assertAlmostEqual(wd.gap_bp(100.5, 100.0), 50.0)

    def test_trade_long_dydx_short_hedge(self):
        # mid 99 below oracle; settle 100: +101.0101 bp; hedge short 100 -> 101: -100 bp;
        # funding: long dYdX pays 1 bp, short hedge receives 2 bp: +1 bp; cost 19 -> -16.9899 bp
        r = wd.trade_bp(+1, 99.0, 100.0, 100.0, 101.0, 0.0001, 0.0002, 19.0)
        self.assertAlmostEqual(r["leg_bp"], 1e4 / 99, places=6)
        self.assertAlmostEqual(r["hedge_bp"], -100.0, places=9)
        self.assertAlmostEqual(r["funding_bp"], 1.0, places=9)
        self.assertAlmostEqual(r["net_bp"], 1e4 / 99 - 100.0 + 1.0 - 19.0, places=6)
        self.assertAlmostEqual(r["net_bp"], -16.98990, places=4)

    def test_trade_short_dydx_long_hedge(self):
        # mid 101 above oracle 100: short gains 99.0099 bp; hedge long 50 -> 49: -200 bp;
        # funding: short dYdX receives 3 bp, long hedge pays 1 bp: +2 bp; cost 38 -> -136.9901 bp
        r = wd.trade_bp(-1, 101.0, 100.0, 50.0, 49.0, 0.0003, 0.0001, 38.0)
        self.assertAlmostEqual(r["leg_bp"], 1e4 / 101, places=6)
        self.assertAlmostEqual(r["hedge_bp"], -200.0, places=9)
        self.assertAlmostEqual(r["funding_bp"], 2.0, places=9)
        self.assertAlmostEqual(r["net_bp"], -136.99010, places=4)

    def test_cluster_mean_cr1(self):
        # mean 4; cluster deviation sums -4 and +4; var = 32/16 * 2/1 = 4 -> se 2, t 2
        r = wd.cluster_mean([1.0, 3.0, 5.0, 7.0], ["a", "a", "b", "b"])
        self.assertEqual((r["n"], r["clusters"]), (4, 2))
        self.assertAlmostEqual(r["mean"], 4.0)
        self.assertAlmostEqual(r["se"], 2.0)
        self.assertAlmostEqual(r["t"], 2.0)
        self.assertTrue(math.isnan(wd.cluster_mean([1.0, 2.0], ["a", "a"])["se"]))

    def test_ar1_uses_only_adjacent_hours(self):
        h = wd.HOUR_MS
        s = [(0, 1.0), (h, -1.0), (2 * h, 1.0), (3 * h, -1.0)]
        r = wd.ar1([s])
        self.assertEqual(r["pairs"], 3)
        self.assertAlmostEqual(r["phi"], -1.0)
        r2 = wd.ar1([[(0, 1.0), (5 * h, 2.0), (9 * h, 3.0)]])
        self.assertEqual(r2["pairs"], 0)

    def test_binance_candidates(self):
        c = wd.binance_candidates("floki")
        self.assertEqual(c[0], ("FLOKIUSDT", 1.0))
        self.assertIn(("1000FLOKIUSDT", 1000.0), c)


if __name__ == "__main__":
    unittest.main()
