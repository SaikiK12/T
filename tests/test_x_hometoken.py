"""Known-answer tests for lab/hometoken.py (R866 x_hometoken_v1). Hand-computed cases for units and signs."""
import math
import unittest

from lab import hometoken as ht


class HomeTokenKAT(unittest.TestCase):
    def test_daily_bp(self):
        # 0.00125% per hour (Hyperliquid's interest floor) = 0.0000125 x 24 x 1e4 = 3.0 bp/day
        self.assertAlmostEqual(ht.daily_bp(0.0000125), 3.0, places=12)
        self.assertAlmostEqual(ht.daily_bp(-0.0001 / 8), -3.0, places=12)    # -0.01% per 8 h paid hourly

    def test_twoway_cluster_hand_case(self):
        # y 1..4, g1 a,a,b,b; g2 w1,w2,w1,w2; mean 2.5, e -1.5,-0.5,0.5,1.5, N 4
        # V1: sums -2, 2 -> 8/16 x 2 = 1.0; V2: sums -1, 1 -> 2/16 x 2 = 0.25; V12: 5/16 x 4/3 = 0.416667
        r = ht.twoway_cluster_t([1, 2, 3, 4], ["a", "a", "b", "b"], ["w1", "w2", "w1", "w2"])
        self.assertAlmostEqual(r["mean"], 2.5)
        self.assertAlmostEqual(r["se"], math.sqrt(1.0 + 0.25 - 5 / 12), places=10)
        self.assertAlmostEqual(r["t"], 2.5 / math.sqrt(5 / 6), places=10)
        self.assertFalse(r["fallback"])
        self.assertEqual((r["g1"], r["g2"], r["g12"]), (2, 2, 4))

    def test_twoway_fallback(self):
        # one obs per (g1, g2) cell with g1 == g2 labels: V1 = V2 = V12 -> V = V1 > 0, no fallback needed
        r = ht.twoway_cluster_t([1.0, 3.0], ["a", "b"], ["a", "b"])
        self.assertAlmostEqual(r["se"], math.sqrt(2 * (1 + 1) / 4), places=10)
        # NaN rows are dropped
        r2 = ht.twoway_cluster_t([1.0, float("nan"), 3.0], ["a", "c", "b"], ["a", "c", "b"])
        self.assertEqual(r2["n"], 2)
        self.assertAlmostEqual(r2["se"], r["se"])

    def test_mde80(self):
        self.assertAlmostEqual(ht.mde80(1.0), 2.8416212335729143)
        self.assertAlmostEqual(ht.mde80(0.5, crit=1.96), 0.5 * (1.96 + 0.8416212335729143))

    def test_shares_and_wrongway(self):
        self.assertEqual(ht.perp_perp_share(1.0), 0.5)
        self.assertEqual(ht.perp_perp_share(2.0), 1.0)
        # 0.0533 x 0.4875 x 0.94 x 0.5 / 365 x 1e4 = 0.334585...
        self.assertAlmostEqual(ht.wrongway_bp_day(0.0533, 0.4875, 0.94, 0.5), 0.33458527, places=6)

    def test_premium_capture_signs(self):
        # home funding 5, reference 2 (bp/day): the short receives 5, the long pays 2; prices flat -> n x 3
        self.assertAlmostEqual(ht.premium_capture_gross(0.5, 5.0, 2.0, 0.0, 0.0), 1.5)
        # token rallies 100 bp on both venues: legs cancel
        self.assertAlmostEqual(ht.premium_capture_gross(1.0, 0.0, 0.0, 100.0, 100.0), 0.0)
        # reference perp lags the rally by 10 bp: the long earns 10 less than the short loses
        self.assertAlmostEqual(ht.premium_capture_gross(1.0, 0.0, 0.0, 90.0, 100.0), -10.0)


if __name__ == "__main__":
    unittest.main()
