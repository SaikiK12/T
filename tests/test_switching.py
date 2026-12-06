"""lab/switching.py: AR(1)/Kalman estimation, the proportional-cost no-trade band and Garleanu-Pedersen partial
adjustment. Synthetic inputs only; no data/ access."""
import math
import unittest

import numpy as np

from lab import switching as sw

PHI, SD = 0.8, 1.0           # alpha AR(1): coefficient and innovation sd (arbitrary units; cost in the same units)


def _ar1(n, phi, sd, seed, mu=0.0):
    rng = np.random.default_rng(seed)
    x = np.empty(n)
    x[0] = mu
    for t in range(1, n):
        x[t] = mu + phi * (x[t - 1] - mu) + sd * rng.standard_normal()
    return x


class EstimationTests(unittest.TestCase):
    def test_half_life(self):
        self.assertAlmostEqual(sw.half_life(0.5), 1.0)
        self.assertTrue(math.isinf(sw.half_life(1.0)))
        self.assertTrue(math.isnan(sw.half_life(-0.2)))
        self.assertGreater(sw.half_life(0.9), sw.half_life(0.8))

    def test_fit_ar1_recovers_parameters_and_skips_gaps(self):
        x = _ar1(20000, 0.85, 2.0, 1, mu=3.0)
        f = sw.fit_ar1(x)
        self.assertAlmostEqual(f["phi"], 0.85, delta=0.02)
        self.assertAlmostEqual(f["mu"], 3.0, delta=0.3)
        self.assertAlmostEqual(f["sigma"], 2.0, delta=0.06)
        y = x.copy()
        y[1::7] = np.nan                                  # gaps remove the pairs that touch them, nothing else
        g = sw.fit_ar1(y)
        self.assertAlmostEqual(g["phi"], 0.85, delta=0.03)
        self.assertLess(g["n_pairs"], f["n_pairs"])

    def test_fit_ar1_rejects_degenerate_input(self):
        with self.assertRaises(ValueError):
            sw.fit_ar1(np.ones(50))
        with self.assertRaises(ValueError):
            sw.fit_ar1(np.array([1.0, 2.0, 3.0]))

    def test_kalman_without_noise_is_the_ar1_forecast(self):
        x = _ar1(200, 0.7, 1.0, 2, mu=1.0)
        kf = sw.kalman_filter(x, 1.0, 0.7, 1.0, 0.0)
        np.testing.assert_allclose(kf["alpha"], 1.0 + 0.7 * (x - 1.0), atol=1e-9)

    def test_kalman_gap_decays_forecast_by_rho(self):
        x = _ar1(60, 0.7, 1.0, 3)
        z = x.copy()
        z[30] = np.nan
        kf = sw.kalman_filter(z, 0.0, 0.7, 1.0, 0.0)
        self.assertAlmostEqual(kf["alpha"][30], 0.7 * kf["alpha"][29], places=9)
        self.assertGreater(kf["p_filt"][30], kf["p_filt"][29])        # uncertainty grows when nothing is seen

    def test_kalman_noise_smooths_the_forecast(self):
        x = _ar1(400, 0.95, 0.3, 4) + np.random.default_rng(5).standard_normal(400)
        raw = sw.kalman_filter(x, 0.0, 0.95, 0.3, 1e-9)["alpha"]
        smooth = sw.kalman_filter(x, 0.0, 0.95, 0.3, 1.0)["alpha"]
        self.assertLess(np.std(np.diff(smooth)), np.std(np.diff(raw)))

    def test_fit_ar1_noise_finds_noise_when_it_is_there(self):
        clean = _ar1(3000, 0.9, 0.5, 6)
        noisy = clean + 1.0 * np.random.default_rng(7).standard_normal(3000)
        f_clean, f_noisy = sw.fit_ar1_noise(clean), sw.fit_ar1_noise(noisy)
        self.assertLess(f_clean["noise_share"], 0.05)
        self.assertGreater(f_noisy["noise_share"], 0.3)
        self.assertAlmostEqual(f_noisy["rho"], 0.9, delta=0.05)
        self.assertGreaterEqual(f_noisy["loglik"], sw.kalman_filter(noisy, noisy.mean(), 0.5, 1.0, 1e-6)["loglik"])

    def test_fit_ar1_noise_rejects_short_or_constant(self):
        with self.assertRaises(ValueError):
            sw.fit_ar1_noise(np.arange(10.0))
        with self.assertRaises(ValueError):
            sw.fit_ar1_noise(np.ones(50))

    def test_alpha_innov_sd(self):
        self.assertAlmostEqual(sw.alpha_innov_sd(0.8, 2.0, 0.0), 0.8 * 2.0, places=9)
        # noise adds uncertainty about the persistent part, so the filtered alpha moves less than the raw AR(1) one
        self.assertLess(sw.alpha_innov_sd(0.8, 2.0, 2.0), 0.8 * 2.0)


class BandTests(unittest.TestCase):
    BETA = 1.0 - 0.01

    def band(self, cost, mu=0.0, phi=PHI, sd=SD, **kw):
        return sw.solve_band(mu, phi, sd, cost, beta=kw.pop("beta", self.BETA), n_grid=161, **kw)

    def test_zero_cost_trades_always_on_the_sign_of_alpha(self):
        s = self.band(0.0)
        step = s["grid"][1] - s["grid"][0]
        for k, v in s["thresholds"].items():
            self.assertAlmostEqual(v, 0.0, delta=step, msg=k)
        for xp in sw.POSITIONS:                              # same action whatever the previous position
            for a in (-3.0, -0.5, 0.5, 3.0):
                self.assertEqual(sw.band_act(s, xp, a), math.copysign(1.0, a))

    def test_zero_cost_with_mean_still_follows_the_sign_of_alpha(self):
        s = self.band(0.0, mu=1.0)
        for a in (-2.0, -0.3, 0.3, 2.0):
            self.assertEqual(sw.band_act(s, 0.0, a), math.copysign(1.0, a))

    def test_large_cost_never_trades(self):
        s = self.band(1e4)
        self.assertEqual(s["thresholds"]["enter_long"], math.inf)
        self.assertEqual(s["thresholds"]["enter_short"], -math.inf)
        for a in s["grid"][::10]:
            self.assertEqual(sw.band_act(s, 0.0, a), 0.0)

    def test_entry_threshold_rises_with_cost(self):
        th = [self.band(c)["thresholds"]["enter_long"] for c in (0.0, 0.1, 0.5, 1.0, 2.0)]
        self.assertTrue(all(b > a for a, b in zip(th, th[1:])), th)

    def test_band_width_is_monotone_in_cost_and_hysteresis_holds(self):
        prev = 0.0
        for c in (0.05, 0.2, 0.6, 1.5):
            t = self.band(c)["thresholds"]
            width = t["enter_long"] - t["exit_long"]
            self.assertGreater(width, prev)
            self.assertGreaterEqual(t["enter_long"], t["exit_long"])
            prev = width

    def test_symmetric_for_zero_mean(self):
        t = self.band(0.4)["thresholds"]
        self.assertAlmostEqual(t["enter_long"], -t["enter_short"], delta=1e-6)
        self.assertAlmostEqual(t["exit_long"], -t["exit_short"], delta=1e-6)

    def test_threshold_is_at_least_the_noise_free_value_and_approaches_it(self):
        beta, c = self.BETA, 0.3
        det = sw.entry_threshold_deterministic(PHI, c, beta)
        loud = self.band(c, sd=1.0)["thresholds"]["enter_long"]
        quiet = self.band(c, sd=0.01, n_sd=12.0)["thresholds"]["enter_long"]
        self.assertGreater(loud, quiet)
        self.assertGreaterEqual(quiet, det * 0.95)
        self.assertAlmostEqual(quiet, det, delta=0.25 * det)

    def test_threshold_rises_with_noise(self):
        th = [self.band(0.5, sd=s)["thresholds"]["enter_long"] for s in (0.3, 0.6, 1.2, 2.4)]
        self.assertTrue(all(b > a for a, b in zip(th, th[1:])), th)

    def test_no_trading_inside_the_band_along_a_path(self):
        s = self.band(0.5)
        t = s["thresholds"]
        a = _ar1(3000, PHI, SD, 11)
        x = 0.0
        for v in a:
            nx = sw.band_act(s, x, v)
            if nx != x:                                    # every trade happens outside the inactive zone
                self.assertTrue(abs(v) >= min(abs(t["exit_long"]), t["enter_long"]) - 0.1, (x, nx, v))
            x = nx

    def test_policy_beats_trading_always_and_never_with_a_positive_cost(self):
        s = self.band(0.5)
        a = _ar1(6000, PHI, SD, 12)

        def pnl(policy):
            x, tot = 0.0, 0.0
            for v in a:
                nx = policy(x, v)
                tot += nx * v - 0.5 * abs(nx - x)
                x = nx
            return tot
        opt = pnl(lambda x, v: sw.band_act(s, x, v))
        always = pnl(lambda x, v: math.copysign(1.0, v))
        never = pnl(lambda x, v: 0.0)
        self.assertGreater(opt, always)
        self.assertGreater(opt, never)

    def test_mean_shifts_the_band(self):
        s0, s1 = self.band(0.4, mu=0.0), self.band(0.4, mu=1.5)
        self.assertLess(s1["thresholds"]["enter_long"], s0["thresholds"]["enter_long"] + 1e-9)
        self.assertLess(s1["thresholds"]["exit_long"], s0["thresholds"]["exit_long"])

    def test_invalid_inputs(self):
        for kw in ({"rho": 1.0}, {"sd_innov": 0.0}, {"cost": -1.0}, {"beta": 1.5}):
            args = dict(mu=0.0, rho=0.8, sd_innov=1.0, cost=0.1, beta=0.99)
            args.update(kw)
            with self.assertRaises(ValueError):
                sw.solve_band(**args)

    def test_deterministic_threshold_formula(self):
        self.assertAlmostEqual(sw.entry_threshold_deterministic(0.8, 2.0, 1.0), 2.0 * 0.2)
        self.assertAlmostEqual(sw.entry_threshold_deterministic(0.8, 2.0, 0.9, round_trip=True), 2 * 2.0 * (1 - 0.72))
        self.assertEqual(sw.entry_threshold_deterministic(0.8, 0.0), 0.0)


class GarleanuPedersenTests(unittest.TestCase):
    def riccati(self, gamma, lam, rho, iters=20000):
        a = 1.0
        for _ in range(iters):
            d = lam + (1 - rho) * (gamma + a)
            a = lam * (1 - rho) * (gamma + a) / d
        return a

    def test_closed_form_is_the_fixed_point_of_the_bellman_recursion(self):
        for gamma, lam, rho in ((1.0, 10.0, 0.05), (0.3, 2.0, 0.01), (5.0, 0.5, 0.2), (1.0, 1.0, 0.0)):
            self.assertAlmostEqual(sw.gp_a(gamma, lam, rho), self.riccati(gamma, lam, rho), places=8)

    def test_trading_rate_properties(self):
        r = lambda g, l: sw.gp_trading_rate(g, l, 0.01)  # noqa: E731
        self.assertTrue(0.0 < r(1.0, 5.0) < 1.0)
        self.assertGreater(r(1.0, 1.0), r(1.0, 10.0))      # decreasing in the cost
        self.assertGreater(r(4.0, 5.0), r(1.0, 5.0))       # increasing in risk aversion
        self.assertGreater(r(1.0, 1e-6), 0.99)             # no cost: trade all the way
        self.assertLess(r(1.0, 1e6), 0.01)                 # huge cost: almost no trade

    def test_lambda_for_rate_round_trip(self):
        for gamma, rate, rho in ((1.0, 0.3, 0.01), (2.0, 0.05, 0.0), (0.5, 0.9, 0.1)):
            lam = sw.gp_lambda_for_rate(gamma, rate, rho)
            self.assertAlmostEqual(sw.gp_trading_rate(gamma, lam, rho), rate, places=9)

    def test_aim_scale_matches_the_geometric_series(self):
        z, phi = 0.35, 0.8
        series = sum(z * (1 - z) ** t * phi ** t for t in range(2000))
        self.assertAlmostEqual(sw.gp_aim_scale(z, phi), series, places=10)
        self.assertAlmostEqual(sw.gp_aim_scale(1.0, phi), 1.0)
        self.assertTrue(0.0 < sw.gp_aim_scale(0.2, 0.95) < 1.0)
        self.assertGreater(sw.gp_aim_scale(0.5, 0.95), sw.gp_aim_scale(0.5, 0.5))   # slower decay, bigger aim

    def test_aim_and_rate_match_a_direct_solution_of_the_linear_quadratic_problem(self):
        gamma, lam, rho, phi = 1.0, 6.0, 0.02, 0.8
        a = 1.0
        for _ in range(5000):
            d = lam + (1 - rho) * (gamma + a)
            a = lam * (1 - rho) * (gamma + a) / d
        d = lam + (1 - rho) * (gamma + a)
        q = 0.0                                              # V(x, f) = -a x^2 / 2 + q x f + ..., alpha = f
        for _ in range(5000):
            q = lam * (1 - rho) * (1.0 + q * phi) / d
        self.assertAlmostEqual(1 - lam / d, sw.gp_trading_rate(gamma, lam, rho), places=8)
        direct_scale = (q / a) / (1.0 / gamma)               # aim = q f / a, Markowitz = f / gamma
        z = sw.gp_aim_weight(gamma, lam, rho)
        self.assertAlmostEqual(sw.gp_aim_scale(z, phi), direct_scale, places=7)

    def test_step_trades_the_stated_fraction_toward_the_aim_and_clips(self):
        gamma, lam, var = 2.0, 8.0, 1.0
        rate = sw.gp_trading_rate(gamma, lam)
        scale = sw.gp_aim_scale(sw.gp_aim_weight(gamma, lam), 0.9)
        x = sw.gp_step(0.0, 0.5, 0.0, 0.9, gamma, lam, var, cap=10.0)
        self.assertAlmostEqual(x, rate * scale * 0.5 / (gamma * var), places=12)
        self.assertEqual(sw.gp_step(0.9, 1e6, 0.0, 0.9, gamma, lam, var), 1.0)
        self.assertEqual(sw.gp_step(-0.9, -1e6, 0.0, 0.9, gamma, lam, var), -1.0)
        self.assertAlmostEqual(sw.gp_step(0.3, 0.0, 0.0, 0.9, gamma, lam, var), 0.3 * (1 - rate), places=12)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            sw.gp_a(0.0, 1.0, 0.0)
        with self.assertRaises(ValueError):
            sw.gp_lambda_for_rate(1.0, 1.0, 0.0)


if __name__ == "__main__":
    unittest.main()
