"""Known-answer tests for lab/tail_evt.py (M1203 conditional EVT; docs/reviews/tail_evt_20261222.md)."""
import math
import unittest

import numpy as np
from scipy import stats

from lab import allocator as al
from lab import tail_evt as te


class GPDTests(unittest.TestCase):
    def test_ml_recovers_known_xi_beta(self):
        rng = np.random.default_rng(1)
        y = stats.genpareto.rvs(0.25, scale=0.6, size=20000, random_state=rng)
        xi, beta = te.fit_gpd(y)
        self.assertAlmostEqual(xi, 0.25, delta=0.03)
        self.assertAlmostEqual(beta, 0.6, delta=0.03)

    def test_ml_matches_scipy_fit(self):
        rng = np.random.default_rng(2)
        y = stats.genpareto.rvs(0.1, scale=1.3, size=3000, random_state=rng)
        xi, beta = te.fit_gpd(y)
        c, _, sc = stats.genpareto.fit(y, floc=0)
        self.assertAlmostEqual(xi, c, delta=2e-3)
        self.assertAlmostEqual(beta, sc, delta=5e-3)

    def test_pot_closed_forms_atlas_equation(self):
        # hand case: u = 2, beta = 0.5, xi = 0.2, n = 1000, k = 100, q = 0.99
        # z = 2 + 0.5/0.2 ((0.01*1000/100)^-0.2 - 1) = 2 + 2.5 (0.1^-0.2 - 1) = 2 + 2.5 x 0.584893 = 3.462233
        # ES = z/0.8 + (0.5 - 0.2 x 2)/0.8 = 4.327791 + 0.125 = 4.452791
        z, es = te.pot_var_es(2.0, 0.2, 0.5, 1000, 100, 0.99)
        self.assertAlmostEqual(z, 2 + 2.5 * (10 ** 0.2 - 1), places=10)
        self.assertAlmostEqual(z, 3.462233, places=6)
        self.assertAlmostEqual(es, 4.452791, places=6)

    def test_es_is_tail_average_of_quantiles(self):
        u, xi, beta, n, k, q = 1.5, 0.3, 0.7, 2000, 200, 0.99
        _, es = te.pot_var_es(u, xi, beta, n, k, q)
        p = q + (1 - q) * (np.arange(200000) + 0.5) / 200000
        zq = u + beta / xi * (((1 - p) * n / k) ** (-xi) - 1)
        self.assertAlmostEqual(es, float(zq.mean()), delta=2e-3 * es)

    def test_tail_model_sf_inverts_var(self):
        rng = np.random.default_rng(3)
        w = np.abs(rng.standard_t(4, 5000))
        tm = te.TailModel(w, 0.10)
        z, _ = tm.var_es(0.99)
        self.assertAlmostEqual(float(tm.sf(np.array([z]))[0]), 0.01, places=10)


class GarchTests(unittest.TestCase):
    def test_qml_recovers_parameters(self):
        rng = np.random.default_rng(20261222)
        true = dict(mu=0.0005, phi=0.05, omega=2e-5, a=0.10, b=0.85)
        r = te.simulate_garch(6000, true["mu"], true["phi"], true["omega"], true["a"], true["b"], rng)
        fit = te.fit_garch(r)
        self.assertAlmostEqual(fit["a"], 0.10, delta=0.03)
        self.assertAlmostEqual(fit["b"], 0.85, delta=0.04)
        self.assertAlmostEqual(fit["phi"], 0.05, delta=0.04)
        self.assertAlmostEqual(fit["omega"] / (1 - fit["a"] - fit["b"]), 2e-5 / 0.05, delta=1e-4)

    def test_filter_recursion_by_hand(self):
        r = np.array([0.01, -0.02, 0.03, 0.0])
        mu0, phi, om, a, b = 0.001, 0.1, 1e-5, 0.1, 0.8
        mu, s2, eps, mu_n, s2_n = te.garch_filter(r, (mu0, phi, om, a, b), sigma2_0=4e-4)
        e1 = -0.02 - (0.001 + 0.1 * 0.01)
        e2 = 0.03 - (0.001 + 0.1 * -0.02)
        self.assertAlmostEqual(eps[0], e1, places=12)
        self.assertAlmostEqual(s2[1], om + a * e1 ** 2 + b * 4e-4, places=14)
        self.assertAlmostEqual(s2[2], om + a * e2 ** 2 + b * s2[1], places=14)
        self.assertAlmostEqual(mu_n, 0.001, places=12)
        self.assertAlmostEqual(s2_n, om + a * eps[2] ** 2 + b * s2[2], places=14)

    def test_fhs_one_day_matches_location_scale(self):
        # k = 1 with no AR term and a single innovation triple: excursion = mu + sigma w exactly
        trip = np.array([[0.0, 2.0, 3.0]])
        rng = np.random.default_rng(0)
        up = te.fhs_excursion((0.001, 0.0, 1e-5, 0.1, 0.8), 0.0, 0.0004, trip, 1, +1, 5, rng)
        dn = te.fhs_excursion((0.001, 0.0, 1e-5, 0.1, 0.8), 0.0, 0.0004, trip, 1, -1, 5, rng)
        np.testing.assert_allclose(up, 0.001 + 0.02 * 2.0, rtol=1e-12)
        np.testing.assert_allclose(dn, -0.001 + 0.02 * 3.0, rtol=1e-12)


class BacktestTests(unittest.TestCase):
    def test_kupiec_hand_case(self):
        # n = 250, x = 8, p = 0.01: LR = -2[242 ln 0.99 + 8 ln 0.01 - 242 ln(242/250) - 8 ln(8/250)]
        # = -2[(-2.432181 - 36.841361) - (-7.870712 - 27.536155)] = 7.733350
        lr, pv = te.kupiec(8, 250, 0.01)
        hand = -2 * (242 * math.log(0.99) + 8 * math.log(0.01) - 242 * math.log(242 / 250) - 8 * math.log(8 / 250))
        self.assertAlmostEqual(lr, hand, places=10)
        self.assertAlmostEqual(lr, 7.7335, places=3)   # ll0 = -39.273542, ll1 = -35.406867
        self.assertAlmostEqual(pv, float(stats.chi2.sf(hand, 1)), places=12)

    def test_kupiec_zero_violations(self):
        lr, _ = te.kupiec(0, 100, 0.01)
        self.assertAlmostEqual(lr, -2 * 100 * math.log(0.99), places=10)

    def test_christoffersen_independent_vs_clustered(self):
        h = np.zeros(1000, int)
        h[[100, 300, 500, 700, 900]] = 1
        self.assertGreater(te.christoffersen(h)[1], 0.5)
        h2 = np.zeros(1000, int)
        h2[500:505] = 1
        self.assertLess(te.christoffersen(h2)[1], 1e-3)

    def test_fz0_is_minimised_by_true_var_es(self):
        rng = np.random.default_rng(5)
        x = np.abs(rng.standard_t(5, 400000))
        q = 0.975
        v, e = te.empirical_var_es(x, q)
        base = te.fz0(x, v, e, q).mean()
        for dv, de in ((1.1, 1.0), (0.9, 1.0), (1.0, 1.1), (1.0, 0.9)):
            self.assertGreater(te.fz0(x, v * dv, e * de, q).mean(), base)

    def test_comparative_zone_signs(self):
        rng = np.random.default_rng(6)
        better = rng.normal(0, 1, 500)
        self.assertEqual(te.comparative_zone(better - 0.5, better)["zone"], "green")
        self.assertEqual(te.comparative_zone(better + 0.5, better)["zone"], "red")


class LeverageTests(unittest.TestCase):
    def test_policy_leverage_hand_case(self):
        # ES 20%, mm 5%, buffer 5%: L = 1/0.30 = 3.33 -> capped at 2; ES 60%: L = 1/0.70 = 1.4286
        np.testing.assert_allclose(te.policy_leverage([0.2, 0.6], 0.05, 0.05, 2.0), [2.0, 1 / 0.7])

    def test_pair_notional_uses_whole_stake(self):
        n, cl, cs = te.pair_notional(1000.0, 2.0, 1.5)
        self.assertAlmostEqual(cl + cs, 1000.0)
        self.assertAlmostEqual(n, 1000.0 / (0.5 + 1 / 1.5))
        self.assertAlmostEqual(n / cl, 2.0)


class AllocatorHookTests(unittest.TestCase):
    def test_hook_recovers_pareto_and_runs_in_allocator(self):
        days, alpha, x0d, x0u = 1268, 3.5, 0.30, 0.25
        p0 = 1.5 / days
        x = np.array([0.1, 0.15, 0.2, 0.3, 0.4, 0.5])
        hook = te.allocator_basket(x, p0 * (x / x0d) ** -alpha, p0 * (x / x0u) ** -alpha, days)
        self.assertAlmostEqual(hook["alpha"], alpha, places=9)
        self.assertAlmostEqual(hook["down"], x0d, places=9)
        self.assertAlmostEqual(hook["up"], x0u, places=9)
        base = al.scenario_base([al.Book("C", 1.0, 0.1, levered=True)], [], {"events": 1, "exposure_years": 3.5},
                                {**hook, "crash_down": 0.4, "crash_up": 0.3}, S=200, seed=1)
        self.assertEqual(base["move_down"].shape, (200,))

    def test_hook_takes_the_heavier_tail(self):
        days = 1268
        p0 = 1.5 / days
        x = np.array([0.15, 0.2, 0.3, 0.4])
        hook = te.allocator_basket(x, p0 * (x / 0.3) ** -3.0, p0 * (x / 0.3) ** -6.0, days)
        self.assertAlmostEqual(hook["alpha"], 3.0, places=9)
        self.assertAlmostEqual(hook["alpha_by_side"]["up"], 6.0, places=9)


if __name__ == "__main__":
    unittest.main()
