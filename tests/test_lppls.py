"""Known-answer tests for lab/lppls.py (Filimonov-Sornette 2013 eqs. 13-17 and the LPPLS confidence indicator)."""
import math
import unittest

import numpy as np
from scipy.optimize import least_squares

from lab import lppls


def synth(n, d, m, omega, A=5.0, B=-0.05, C=0.003, phi=0.7, sd=0.0, seed=0):
    """y_rev[k] = ln p at bar t2 - k for an LPPLS path with tc - t2 = d."""
    k = np.arange(n, dtype=float)
    x = d + k
    y = A + B * x ** m + C * x ** m * np.cos(omega * np.log(x) - phi)
    return y + np.random.default_rng(seed).normal(0.0, sd, n)


class TestLPPLS(unittest.TestCase):
    def test_recover_nonlinear_parameters_with_noise(self):
        # off-grid truth: d 6 bars, m 0.42, omega 8.3; noise sd 0.002 on log price
        for seed in range(3):
            y = synth(240, 6.0, 0.42, 8.3, sd=0.002, seed=seed)
            fit = lppls.window_fits(y, [240])
            self.assertLess(abs(fit["d"][0] - 6.0), 2.5, fit)
            self.assertLess(abs(fit["m"][0] - 0.42), 0.12, fit)
            self.assertLess(abs(fit["omega"][0] - 8.3), 1.0, fit)
            self.assertLess(fit["B"][0], 0.0)

    def test_linear_slaving_matches_brute_force_seven_parameter_fit(self):
        y = synth(200, 9.0, 0.55, 7.1, sd=0.003, seed=4)
        x = 9.0 + np.arange(200.0)
        beta, sse_lin = lppls.linear_params(x, y, 0.55, 7.1)
        # brute force: all 7 parameters free with tc, m, omega held at the same values via tight bounds, many starts
        best = math.inf
        rng = np.random.default_rng(1)
        for _ in range(20):
            p0 = np.r_[beta + rng.normal(0, [0.5, 0.05, 0.01, 0.01])]
            r = least_squares(lambda p: y - lppls.curve(x, 0.55, 7.1, *p), p0, xtol=1e-14, ftol=1e-14, gtol=1e-14)
            best = min(best, float(r.fun @ r.fun))
        self.assertAlmostEqual(sse_lin, best, delta=1e-9 * max(1.0, best))
        self.assertLessEqual(sse_lin, best * (1 + 1e-9))

    def test_grid_fit_not_worse_than_dense_brute_force_grid(self):
        y = synth(150, 4.0, 0.33, 10.4, sd=0.002, seed=7)
        fit = lppls.window_fits(y, [150])
        x0 = np.arange(150.0)
        dense = math.inf
        for d in np.arange(1.0, 30.01, 1.0):
            for m in np.arange(0.05, 0.96, 0.05):
                for w in np.arange(2.0, 16.01, 0.5):
                    dense = min(dense, lppls.linear_params(d + x0, y, m, w)[1])
        self.assertLessEqual(fit["sse"][0], dense * 1.001)
        # the cumulative-sum solution equals the direct eq. 17 solution at the chosen point
        _, sse_direct = lppls.linear_params(fit["d"][0] + x0, y - y[0], fit["m"][0], fit["omega"][0])
        self.assertAlmostEqual(fit["sse"][0], sse_direct, delta=1e-8)

    def test_multi_window_equals_single_window_fits(self):
        y = synth(300, 5.0, 0.5, 9.0, sd=0.004, seed=3)
        both = lppls.window_fits(y, [100, 300])
        one = lppls.window_fits(y[:100], [100])
        for key in ("d", "m", "omega", "B", "sse"):
            self.assertAlmostEqual(both[key][0], one[key][0], places=8)

    def test_filter_hand_case(self):
        # n 200, d 10: oscillations 8/(2 pi) ln(209/10) = 3.8703; damping 0.5*0.05/(8*0.003) = 1.0417
        fit = {"n": np.array([200.0, 200.0, 200.0]), "d": np.array([10.0, 10.0, 25.0]),
               "m": np.array([0.5, 0.5, 0.5]), "omega": np.array([8.0, 8.0, 8.0]),
               "B": np.array([-0.05, 0.05, -0.05]), "C1": np.array([0.003, 0.003, 0.003]),
               "C2": np.array([0.0, 0.0, 0.0]), "sse": np.array([1.0, 1.0, 1.0])}
        self.assertAlmostEqual(8 / (2 * math.pi) * math.log(209 / 10), 3.8703, places=3)
        pos, neg = lppls.qualified(fit)
        self.assertEqual(list(pos), [True, False, False])   # third: d 25 > 0.1 n = 20
        self.assertEqual(list(neg), [False, True, False])
        weak = dict(fit, C1=np.array([0.004, 0.004, 0.004]))  # damping 0.78 < 0.8
        self.assertEqual(list(lppls.qualified(weak)[0]), [False, False, False])

    def test_confidence_flags_clean_bubbles_by_sign(self):
        wins = [120, 160, 200, 240]
        up = synth(240, 5.0, 0.45, 8.0, B=-0.05, C=0.002, sd=0.001, seed=2)
        ci_pos, ci_neg, _ = lppls.confidence(up, wins)
        self.assertGreaterEqual(ci_pos, 0.75)
        self.assertEqual(ci_neg, 0.0)
        down = synth(240, 5.0, 0.45, 8.0, B=0.05, C=0.002, sd=0.001, seed=2)
        ci_pos, ci_neg, _ = lppls.confidence(down, wins)
        self.assertEqual(ci_pos, 0.0)
        self.assertGreaterEqual(ci_neg, 0.75)


if __name__ == "__main__":
    unittest.main()
