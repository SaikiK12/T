"""Known-answer tests for lab/yieldtri.py (YIELDTRI, R884). Every number is computed by hand in the comment."""
import math
import unittest

import numpy as np

from lab import yieldtri as yt


class TestYieldTri(unittest.TestCase):
    def test_daily_funding(self):
        # 0.01% per 8 h = 0.0000125 per hour; 24 h -> 0.0003 = 3.0 bp/day received by the short
        self.assertAlmostEqual(yt.daily_funding_bp([0.0000125] * 24), 3.0, places=9)
        self.assertTrue(math.isnan(yt.daily_funding_bp([0.0000125] * 19)))
        # negative funding: the short pays 0.5 bp/day
        self.assertAlmostEqual(yt.daily_funding_bp([-0.5e-4 / 24] * 24), -0.5, places=9)

    def test_s1_legs(self):
        # LST/spot 1.0000 -> 1.0001 (spot 2000 -> 2200, LST 2000 -> 2200.22): stake = ln(1.0001) e4 = 0.99995 bp
        stake, basis, f = yt.s1_notional_pnl_bp(2000.0, 2200.22, 2000.0, 2200.0, 2001.0, 2201.1, 3.0)
        self.assertAlmostEqual(stake, math.log(1.0001) * 1e4, places=6)
        # perp moved ln(2201.1/2001) = ln(1.1) exactly, spot ln(1.1): basis 0
        self.assertAlmostEqual(basis, 0.0, places=6)
        self.assertEqual(f, 3.0)
        # the short gains when the perp rises less than spot: spot +10%, perp +9% -> basis = (ln 1.10 - ln 1.09) e4
        _, b2, _ = yt.s1_notional_pnl_bp(1, 1, 100.0, 110.0, 100.0, 109.0, 0.0)
        self.assertAlmostEqual(b2, (math.log(1.10) - math.log(1.09)) * 1e4, places=6)
        self.assertGreater(b2, 0)

    def test_shares_and_liquidation(self):
        self.assertAlmostEqual(yt.notional_share(2.0), 2.0 / 3.0)
        self.assertAlmostEqual(yt.notional_share(1.0), 0.5)
        # margin N/2, mm 2%: 0.5 - x = 0.02 (1 + x) -> x = 0.48 / 1.02 = 0.470588
        self.assertAlmostEqual(yt.short_liq_move(2.0, 0.02), 0.48 / 1.02, places=9)
        # LTV 70%, mm 3%: 0.7 (1 + x) - x = 0.03 (1 + x) -> x = 0.67 / 0.33 = 2.030303
        self.assertAlmostEqual(yt.collateral_liq_move(0.70, 0.03), 0.67 / 0.33, places=9)

    def test_hazard(self):
        # 5.33%/yr x 49% loss x 1/3 of capital / 365 x 1e4 = 0.23729 bp/day
        self.assertAlmostEqual(yt.hazard_bp_day(0.0533, 0.4875, 1 / 3), 0.0533 * 0.4875 / 3 / 365 * 1e4, places=9)
        self.assertAlmostEqual(yt.hazard_bp_day(0.0533, 0.4875, 1 / 3), 0.237295, places=5)
        self.assertAlmostEqual(yt.jeffreys_rate(0, 51.5), 0.5 / 51.5)

    def test_choose_venue(self):
        f14 = {"hyperliquid": 3.0, "kraken": 4.0, "lighter": float("nan")}
        # gain 14 x (4 - 3) = 14 bp: stay when the move costs 20, move when it costs 10
        self.assertEqual(yt.choose_venue(f14, "hyperliquid", {"kraken": 20.0, "hyperliquid": 0.0}),
                         ("hyperliquid", False))
        self.assertEqual(yt.choose_venue(f14, "hyperliquid", {"kraken": 10.0, "hyperliquid": 0.0}), ("kraken", True))
        # the current venue unavailable: move to the best available
        self.assertEqual(yt.choose_venue({"kraken": 1.0}, "hyperliquid", {"kraken": 99.0}), ("kraken", True))

    def test_cluster_stats(self):
        # mean 4; group sums of deviations -4 and +4; var = 2/1 x 32 / 16 = 4 -> se 2, t 2
        s = yt.cluster_stats([1, 3, 5, 7], ["a", "a", "b", "b"])
        self.assertAlmostEqual(s["mean"], 4.0)
        self.assertAlmostEqual(s["se"], 2.0)
        self.assertAlmostEqual(s["t"], 2.0)
        self.assertEqual(s["clusters"], 2)

    def test_hurdle_and_mde(self):
        # Livret A 1.70% tax-free = 0.46575 bp/day; a taxed gross needs 0.46575 / 0.686 = 0.67894
        liv = 0.017 / 365 * 1e4
        self.assertAlmostEqual(yt.pretax_hurdle_bp(liv, 0.314), liv / 0.686, places=9)
        self.assertAlmostEqual(yt.pretax_hurdle_bp(liv, 0.314), 0.678944, places=5)
        self.assertAlmostEqual(yt.mde80(1.0), 2.8016, places=4)

    def test_band_replay(self):
        # x_liq 0.47, band 0.4 -> reset at |x| >= 0.188. Day 1 +10% (x 0.10), day 2 +10% -> x 0.21: rebalance 0.21.
        # Day 3: high +50% from the reset -> liquidation. Day 4: -5% close, x -0.05.
        xs, moved, liq = yt.band_replay([0.10, 0.10, 0.0, -0.05], [0.10, 0.10, 0.50, 0.0], 0.47, 0.4)
        np.testing.assert_allclose(xs, [0.0, 0.10, 0.0, 0.0])
        np.testing.assert_allclose(moved, [0.0, 0.21, 0.0, 0.0], atol=1e-12)
        self.assertEqual(list(liq), [False, False, True, False])


if __name__ == "__main__":
    unittest.main()
