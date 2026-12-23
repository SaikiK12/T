"""Known-answer tests for the FEESTAKE (R867) functions in lab/feeyield.py (first added to lab/yieldtri.py).
Hand-computed cases for units and signs."""
import math
import unittest

import numpy as np

from lab import yieldtri as yt
from lab import feeyield as fy


class FeeStakeKAT(unittest.TestCase):
    def test_fee_yield(self):
        # 1,000 USD a day paid to 1,000,000 USD staked = 0.1%/day = 10 bp/day
        self.assertAlmostEqual(fy.fee_yield_bp_day(1000.0, 1e6), 10.0)
        self.assertTrue(math.isnan(fy.fee_yield_bp_day(5.0, 0.0)))

    def test_emission_yield(self):
        # 385 AAVE a day to 2.78M stkAAVE: 385 / 2.78e6 x 1e4 = 1.38489 bp/day (5.05%/yr)
        eps = 385.0 / 86400.0
        self.assertAlmostEqual(fy.emission_yield_bp_day(eps, 2.78e6), 385.0 / 2.78e6 * 1e4, places=9)
        self.assertAlmostEqual(fy.emission_yield_bp_day(eps, 2.78e6) * 365 / 100, 5.0549, places=3)

    def test_gas_bp(self):
        # a 1.17 USD transaction on an 11,700 USD position = 1 bp
        self.assertAlmostEqual(fy.gas_bp(1.17, 11_700.0), 1.0)

    def test_ols_cluster_exact_line(self):
        x = np.array([0.0, 1.0, 2.0, 3.0])
        X = np.column_stack([np.ones(4), x])
        beta, V, n, G = fy.ols_cluster(X, 1.0 + 2.0 * x, ["a", "a", "b", "b"])
        self.assertTrue(np.allclose(beta, [1.0, 2.0]))
        self.assertTrue(np.allclose(V, 0.0, atol=1e-20))
        self.assertEqual((n, G), (4, 2))

    def test_ols_cluster_cr1_matches_hand_case(self):
        # y = 1, 3, 5, 7 on a constant, clusters {a, a, b, b}: beta 4, residuals -3 -1 1 3, group scores -4 and 4,
        # meat 32, bread 1/4, CR1 factor G/(G-1) = 2 -> V = 1/4 x 32 x 1/4 x 2 = 4, SE 2 (= cluster_stats)
        beta, V, n, G = fy.ols_cluster(np.ones((4, 1)), [1.0, 3.0, 5.0, 7.0], ["a", "a", "b", "b"])
        self.assertAlmostEqual(beta[0], 4.0)
        self.assertAlmostEqual(V[0, 0], 4.0)
        self.assertAlmostEqual(yt.cluster_stats([1.0, 3.0, 5.0, 7.0], ["a", "a", "b", "b"])["se"], 2.0)

    def test_slope_gap_sign_and_se(self):
        # b_fee - b_iss = 1 - (-0.5) = 1.5; var 0.04 + 0.01 - 2 x 0 -> SE 0.2236, t 6.708
        beta = np.array([0.0, 1.0, -0.5])
        V = np.diag([0.0, 0.04, 0.01])
        d, se, t = fy.slope_gap(beta, V, 1, 2)
        self.assertAlmostEqual(d, 1.5)
        self.assertAlmostEqual(se, math.sqrt(0.05))
        self.assertAlmostEqual(t, 1.5 / math.sqrt(0.05))
        V[1, 2] = V[2, 1] = 0.02          # positive covariance shrinks the SE of the difference: 0.05 - 0.04
        self.assertAlmostEqual(fy.slope_gap(beta, V, 1, 2)[1], math.sqrt(0.01))

    def test_unbond_charge_at_hurdle(self):
        # GMX's 180-day wait at H 0.679 on n = 0.5 (L 1): 180 x 0.679 x 0.5 = 61.11 bp of capital once
        self.assertAlmostEqual(yt.unbond_charge_cap(180.0, 0.679, yt.notional_share(1.0)), 61.11)


if __name__ == "__main__":
    unittest.main()
