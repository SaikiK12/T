"""lab/carry_band.py against answers known in advance (arXiv 1203.5957 and hand calculations)."""
import unittest

import numpy as np

from lab import carry_band as cb


class Thresholds(unittest.TestCase):
    def test_cube_root_limit(self):
        # rho -> 1 and small costs: eq. 12 tends to eq. 13; (1.5 * 2 * 1**2) ** (1/3) = 1.44225
        self.assertAlmostEqual(cb.small_cost_half_band(1.0, 2.0), 1.44225, places=5)
        self.assertAlmostEqual(cb.half_band(1.0, 1 - 1e-6, 2.0), 1.44225, places=2)

    def test_large_cost_limit_is_naive(self):
        # eta >> 1: q = GAMMA * eps. The state must be worth GAMMA over its life 1 / eps
        self.assertAlmostEqual(cb.half_band(0.01, 0.9, 100.0) / 10.0, 1.0, places=3)

    def test_white_noise_trades_when_today_pays(self):
        # rho = 0: g(s) = s - h + E[clip(g)], symmetric so the last term is 0 and the thresholds are h +- GAMMA
        _, _, a, b = cb.solve(0.0, 3.0, 0.0, 0.0, 2.0, 2.0)
        self.assertAlmostEqual(b, 2.0, places=2)
        self.assertAlmostEqual(a, -2.0, places=2)

    def test_fixed_point_matches_eq_12_less_the_discrete_overshoot(self):
        # one step a day overshoots a barrier by about 0.5826 innovation sd (Broadie, Glasserman and Kou 1997), so the
        # daily rule's thresholds sit that far inside the continuous ones; measured 0.54 to 0.57 here
        for beta, gam, rho in ((0.4, 60.0, 0.99), (0.2, 60.0, 0.99), (0.1, 60.0, 0.99)):
            _, _, a, b = cb.solve(rho, beta, 0.0, 0.0, gam, gam, n=1601)
            q = cb.half_band(beta, rho, gam)
            self.assertAlmostEqual((q - b) / beta, 0.5826, delta=0.05)
            self.assertAlmostEqual(a, -b, places=6)

    def test_mean_above_hurdle_lowers_both_thresholds(self):
        _, _, a0, b0 = cb.solve(0.95, 1.0, 0.0, 0.0, 14.0, 14.0)
        _, _, a1, b1 = cb.solve(0.95, 1.0, 1.0, 0.0, 14.0, 14.0)
        self.assertLess(a1, a0)
        self.assertLess(b1, b0)

    def test_solved_thresholds_beat_their_neighbours_on_a_long_path(self):
        rng = np.random.default_rng(1)
        rho, beta, gam = 0.93, 1.5, 28.0
        n = 2_000_000
        w = rng.normal(0, beta, n)
        from scipy.signal import lfilter
        s = lfilter([1.0], [1.0, -rho], w)
        _, _, a, b = cb.solve(rho, beta, 0.0, 0.0, gam, gam)

        def net(lo, hi):
            p = cb.hold_path(s, lo, hi)
            return (p * s).mean() - gam * np.abs(np.diff(p, prepend=0)).mean()
        best = net(a, b)
        for da, db in ((1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5), (1.5, -1.5), (-1.5, 1.5)):
            self.assertGreater(best, net(a + da, b + db))


class Filter(unittest.TestCase):
    def test_moments_recover_a_known_process(self):
        from scipy.signal import lfilter
        rng = np.random.default_rng(2)
        x = lfilter([1.0], [1.0, -0.9], rng.normal(0, 1, (4000, 60)), axis=0)
        y = x + rng.normal(0, 3, x.shape) + 5
        rho, vx, ve, _ = cb.moments(y)
        self.assertAlmostEqual(rho, 0.9, delta=0.02)
        self.assertAlmostEqual(vx, 1 / (1 - 0.81), delta=0.4)
        self.assertAlmostEqual(ve, 9.0, delta=0.4)

    def test_steady_gain_by_hand(self):
        # rho = 1 limit is the local level model: P = w (1 + sqrt(1 + 4 r / w)) / 2; w = 1, r = 2 gives P = 2, K = 0.5
        rho = 1 - 1e-9
        k, sd = cb.steady_filter(rho, 1 / (1 - rho ** 2), 2.0)
        self.assertAlmostEqual(k, 0.5, places=3)
        self.assertAlmostEqual(sd, 0.5 * 2.0, places=3)


if __name__ == "__main__":
    unittest.main()
