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

    def test_moments_about_zero_keep_the_lasting_mean(self):
        from scipy.signal import lfilter
        rng = np.random.default_rng(4)
        x = lfilter([1.0], [1.0, -0.5], rng.normal(0, 1, (4000, 60)), axis=0) + rng.normal(0, 3, 60)
        c, z = cb.moments(x), cb.moments(x, center=False)
        self.assertAlmostEqual(c[0], 0.5, delta=0.03)
        self.assertGreater(z[0], 0.9)


class Rule(unittest.TestCase):
    def test_filtered_by_hand(self):
        m = cb.filtered(np.array([[1.0], [3.0], [np.nan], [5.0]]), 0.5, min_obs=2)[:, 0]
        # weights 1/3, 2/3 after two values; the gap changes nothing; then 1/7, 2/7, 4/7
        self.assertTrue(np.isnan(m[0]))
        self.assertAlmostEqual(m[1], (1 + 2 * 3) / 3)
        self.assertAlmostEqual(m[2], (1 + 2 * 3) / 3)
        self.assertAlmostEqual(m[3], (1 + 2 * 3 + 4 * 5) / 7)

    def test_ar1_by_hand_and_its_cap(self):
        rng = np.random.default_rng(6)
        x = np.zeros((5000, 4))
        for i in range(1, 5000):
            x[i] = 0.8 * x[i - 1] + rng.normal(0, 2, 4)
        y = x.copy()
        y[100] = 1e4                                        # one absurd day is left out, not averaged in
        r, b = cb.ar1(y, 60)
        self.assertAlmostEqual(r, 0.8, delta=0.02)
        self.assertAlmostEqual(b, 2.0, delta=0.05)
        self.assertTrue(np.isnan(cb.ar1(np.full((50, 3), 100.0), 60)[0]))

    def panel(self, coins, seed=7, days=180, scale=1.0):
        from scipy.signal import lfilter
        rng = np.random.default_rng(seed)
        x = lfilter([1.0], [1.0, -0.9], rng.normal(0, 3 * scale, (days + 200, coins)), axis=0)[200:]
        return x + rng.normal(0, 5 * scale, x.shape)

    def test_fit_prices_the_slots(self):
        few, many = cb.fit(self.panel(15), 28.0, 20), cb.fit(self.panel(150), 28.0, 20)
        self.assertEqual(few["h"], 0.0)                    # slots left empty have no price
        self.assertGreater(many["h"], 0.0)
        self.assertGreaterEqual(many["held"], 20)
        self.assertAlmostEqual(few["a"], -few["b"], places=2)
        self.assertGreater(many["b"], few["b"])
        self.assertGreater(few["lam"], 2 / 31)

    def test_solve_with_a_slot_price_beats_its_neighbours(self):
        from scipy.signal import lfilter
        rng = np.random.default_rng(8)
        rho, beta, gam, h = 0.85, 4.0, 28.0, 6.0
        s = lfilter([1.0], [1.0, -rho], rng.normal(0, beta, 2_000_000))
        _, _, a, b = cb.solve(rho, beta, 0.0, h, gam, gam)

        def net(lo, hi):
            p = cb.hold_path(s, lo, hi)
            return (p * (s - h)).mean() - gam * np.abs(np.diff(p, prepend=0)).mean()
        for da, db in ((2, 0), (-2, 0), (0, 2), (0, -2), (2, 2), (-2, -2)):
            self.assertGreater(net(a, b), net(a + da, b + db))

    def test_fit_refuses_what_it_cannot_fit(self):
        self.assertIsNone(cb.fit(np.full((180, 30), 100.0), 28.0, 20))
        self.assertIsNone(cb.fit(np.full((180, 30), np.nan), 28.0, 20))


if __name__ == "__main__":
    unittest.main()
