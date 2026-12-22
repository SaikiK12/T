"""Known-answer tests for scripts/atlas_checks.py: each published update rule against an answer computed another way."""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np
from scipy import integrate, optimize

_SPEC = importlib.util.spec_from_file_location(
    "atlas_checks", Path(__file__).resolve().parents[1] / "scripts" / "atlas_checks.py")
ac = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(ac)


class ChangingParameters(unittest.TestCase):
    def test_bocpd_recursion_equals_enumeration(self):
        # A toy series with a jump in the mean after the fourth point.
        x = [0.1, -0.3, 0.2, 0.0, 2.1, 1.8, 2.4]
        for hazard in (0.05, 0.3):
            R, ev = ac.bocpd(x, hazard, mu0=0.0, kappa0=0.5, sigma=0.6)
            brute, ev_brute = ac.bocpd_bruteforce(x, hazard, mu0=0.0, kappa0=0.5, sigma=0.6)
            np.testing.assert_allclose(R[-1, :len(x) + 1], brute, atol=1e-12)
            self.assertAlmostEqual(ev / ev_brute, 1.0, places=10)
            np.testing.assert_allclose(R.sum(axis=1), 1.0, atol=1e-12)

    def test_bocpd_sees_the_jump(self):
        x = [0.1, -0.3, 0.2, 0.0, 2.1, 1.8, 2.4]
        R, _ = ac.bocpd(x, 0.05, mu0=0.0, kappa0=0.5, sigma=0.6)
        # After the jump, the run that started with x_5 (three points long) is the most probable one.
        self.assertEqual(int(np.argmax(R[-1])), 3)

    def test_hamilton_filter_equals_path_enumeration(self):
        y = [0.2, 0.1, 1.9, 2.2, 0.3, 2.0]
        P = [[0.9, 0.1], [0.2, 0.8]]
        xi0 = np.array([2 / 3, 1 / 3])        # ergodic probabilities of P
        xi, ll = ac.hamilton_filter(y, 0.0, c=(0.0, 2.0), phi=0.2, sigma=0.5, P=P, xi0=xi0)
        post, ll_brute = ac.hamilton_bruteforce(y, 0.0, c=(0.0, 2.0), phi=0.2, sigma=0.5, P=P, xi0=xi0)
        np.testing.assert_allclose(xi[-1], post, atol=1e-12)
        self.assertAlmostEqual(ll, ll_brute, places=10)

    def test_forgetting_is_age_weighted_least_squares(self):
        rng = np.random.default_rng(1)
        X = np.column_stack([np.ones(60), rng.normal(size=60)])
        y = X @ np.array([0.5, -1.0]) + rng.normal(scale=0.3, size=60)
        for lam in (0.9, 0.99, 1.0):
            theta, _ = ac.kalman_forgetting(X, y, lam, V=0.09, theta0=[0, 0], Sigma0=np.eye(2) * 10)
            ridge = ac.weighted_ridge(X, y, lam, V=0.09, theta0=[0, 0], Sigma0=np.eye(2) * 10)
            np.testing.assert_allclose(theta, ridge, rtol=1e-9, atol=1e-11)
        # Effective window 1/(1 - lambda): the weights lambda^i sum to it.
        self.assertAlmostEqual(sum(0.99 ** i for i in range(100000)), 1 / (1 - 0.99), places=6)


class OnlineLearning(unittest.TestCase):
    def test_hedge_bound_holds_on_any_sequence(self):
        rng = np.random.default_rng(7)
        T, N = 500, 8
        sequences = [rng.uniform(size=(T, N)),
                     np.tile(np.eye(N)[rng.integers(N, size=T)], 1),   # adversarial one-hot losses
                     np.repeat(rng.uniform(size=(5, N)), T // 5, axis=0)]  # piecewise-constant regimes
        for losses in sequences:
            for eps in (0.01, math.sqrt(math.log(N) / T), 0.5):
                self.assertGreaterEqual(ac.hedge_bound_slack(losses, eps), -1e-9)

    def test_hedge_tuned_regret_rate(self):
        rng = np.random.default_rng(3)
        T, N = 2000, 10
        losses = rng.uniform(size=(T, N))
        eps = math.sqrt(math.log(N) / T)
        xs = ac.hedge(losses, eps)
        regret = (xs * losses).sum() - losses.sum(axis=0).min()
        self.assertLessEqual(regret, 2 * math.sqrt(T * math.log(N)))

    def test_fixed_share_reduces_to_hedge_and_tracks_switches(self):
        rng = np.random.default_rng(5)
        losses = rng.uniform(size=(200, 4))
        np.testing.assert_allclose(ac.fixed_share(losses, 0.3, 0.0), ac.hedge(losses, 0.3), atol=1e-12)
        # The best expert changes every 250 steps: Fixed Share loses less than Hedge.
        T, N = 1000, 4
        sw = np.full((T, N), 0.8)
        for t in range(T):
            sw[t, (t // 250) % N] = 0.1
        hedge_loss = (ac.hedge(sw, 0.5) * sw).sum()
        share_loss = (ac.fixed_share(sw, 0.5, 1 / (2 * T) * 20) * sw).sum()
        self.assertLess(share_loss, hedge_loss)

    def test_olmar_prediction_is_moving_average_over_price(self):
        prices = np.array([[10.0, 5.0], [11.0, 4.0], [12.0, 6.0], [9.0, 5.5]])
        x_hat = ac.olmar_predict(prices, w=3)
        np.testing.assert_allclose(x_hat, [(11 + 12 + 9) / 3 / 9, (4 + 6 + 5.5) / 3 / 5.5])
        # Eq. 8 written with price relatives x_t = p_t / p_{t-1}: (1 + 1/x_t + 1/(x_t x_{t-1})) / w.
        rel = prices[1:] / prices[:-1]
        np.testing.assert_allclose(x_hat, (1 + 1 / rel[-1] + 1 / (rel[-1] * rel[-2])) / 3)

    def test_olmar_step_solves_its_quadratic_program(self):
        b = np.array([0.5, 0.3, 0.2])
        x_hat = np.array([1.08, 0.97, 1.01])
        eps = 1.05
        raw, proj = ac.olmar_step(b, x_hat, eps)
        cons = [{"type": "eq", "fun": lambda v: v.sum() - 1},
                {"type": "ineq", "fun": lambda v: v @ x_hat - eps}]
        qp = optimize.minimize(lambda v: 0.5 * ((v - b) ** 2).sum(), b, constraints=cons, method="SLSQP",
                               options={"ftol": 1e-14})
        np.testing.assert_allclose(raw, qp.x, atol=1e-7)
        self.assertAlmostEqual(raw @ x_hat, eps, places=10)           # active constraint holds with equality
        self.assertAlmostEqual(proj.sum(), 1.0, places=12)
        self.assertTrue((proj >= 0).all())
        # Passive when the current portfolio already clears the margin.
        raw2, _ = ac.olmar_step(b, x_hat, eps=0.9)
        np.testing.assert_allclose(raw2, b)

    def test_simplex_projection_is_nearest_point(self):
        v = np.array([0.9, 0.6, -0.4, 0.1])
        p = ac.simplex_projection(v)
        cons = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
        qp = optimize.minimize(lambda w: ((w - v) ** 2).sum(), np.full(4, 0.25), bounds=[(0, 1)] * 4,
                               constraints=cons, method="SLSQP", options={"ftol": 1e-14})
        np.testing.assert_allclose(p, qp.x, atol=1e-7)


class ControlWithCosts(unittest.TestCase):
    CASES = ((0.5, 2.0, 0.05, 0.1, 1.0), (0.01, 5.0, 0.01, 0.05, 0.04), (2.0, 0.3, 0.2, 0.5, 3.0))

    def test_trading_rate_matches_value_iteration(self):
        for gamma, lam, rho, phi, s2 in self.CASES:
            kx, _ = ac.gp_value_iteration(gamma, lam, rho, phi, s2)
            a = ac.gp_rate(gamma, lam, rho)
            self.assertAlmostEqual(kx, 1 - a / lam, places=10)
            self.assertLess(a / lam, 1)

    def test_aim_in_front_of_target_matches_value_iteration(self):
        for gamma, lam, rho, phi, s2 in self.CASES:
            kx, kf = ac.gp_value_iteration(gamma, lam, rho, phi, s2)
            a = ac.gp_rate(gamma, lam, rho)
            self.assertAlmostEqual(kf / (a / lam) / ac.gp_aim_coef(gamma, s2, phi, a), 1.0, places=9)
            # Slower alpha decay -> larger aim (Prop. 4).
            self.assertGreater(ac.gp_aim_coef(gamma, s2, phi / 2, a), ac.gp_aim_coef(gamma, s2, phi, a))

    def test_extracted_equation_9_is_the_other_timing(self):
        for gamma, lam, rho, phi, s2 in self.CASES:
            kx_alt, _ = ac.gp_value_iteration(gamma, lam, rho, phi, s2, cost_discounted=True)
            self.assertAlmostEqual(1 - kx_alt, ac.gp_rate_as_extracted(gamma, lam, rho) / lam, places=10)
        # The two conventions differ by about 2% of the rate at the paper's Figure-2 parameters.
        a5, a9 = ac.gp_rate(0.5, 2.0, 0.05) / 2.0, ac.gp_rate_as_extracted(0.5, 2.0, 0.05) / 2.0
        self.assertAlmostEqual(a5, 0.371079, places=5)
        self.assertAlmostEqual(a9, 0.378844, places=5)


class LearningUnderDrift(unittest.TestCase):
    def test_differential_sharpe_is_first_order_term(self):
        A, B = 0.002, 0.0004
        for R in (0.01, -0.03, 0.0):
            h = 1e-7
            S = lambda eta: ac.ema_sharpe(A + eta * (R - A), B + eta * (R * R - B))  # noqa: E731
            fd = (S(h) - S(-h)) / (2 * h)
            self.assertAlmostEqual(ac.differential_sharpe(R, A, B) / fd, 1.0, places=6)

    def test_aci_long_run_coverage_bound_under_shift(self):
        rng = np.random.default_rng(11)
        # Absolute residuals whose scale triples halfway: a fixed quantile under-covers after the shift.
        scores = np.abs(np.concatenate([rng.normal(scale=1.0, size=1500), rng.normal(scale=3.0, size=1500)]))
        alpha, gamma = 0.1, 0.005
        errs, _ = ac.aci(scores, alpha, gamma, window=250)
        for T in (50, 500, len(errs)):
            self.assertLessEqual(abs(errs[:T].mean() - alpha), ac.aci_bound(alpha, gamma, T) + 1e-12)
        fixed, _ = ac.aci(scores, alpha, 0.0, window=250)
        late = slice(1250, None)
        self.assertLess(abs(errs[late].mean() - alpha), abs(fixed[late].mean() - alpha))


class Tails(unittest.TestCase):
    def test_pot_quantile_inverts_the_tail_estimator(self):
        u, beta, xi, k, n = 2.0, 0.8, 0.25, 60, 500
        for q in (0.95, 0.99, 0.999):
            z, _ = ac.pot_var_es(u, beta, xi, k, n, q)
            self.assertAlmostEqual(ac.pot_tail_prob(z, u, beta, xi, k, n), 1 - q, places=12)

    def test_pot_expected_shortfall_is_tail_mean(self):
        u, beta, xi, k, n, q = 2.0, 0.8, 0.25, 60, 500, 0.99
        z, es = ac.pot_var_es(u, beta, xi, k, n, q)
        integral, _ = integrate.quad(lambda s: ac.pot_var_es(u, beta, xi, k, n, s)[0], q, 1, limit=200)
        self.assertAlmostEqual(es, integral / (1 - q), places=6)
        # The GPD mean-excess form: ES = VaR + (beta + xi (VaR - u)) / (1 - xi).
        self.assertAlmostEqual(es, z + (beta + xi * (z - u)) / (1 - xi), places=12)


class Decidability(unittest.TestCase):
    def test_power_table_uses_lab_power(self):
        rows = ac.power_table()
        carry = [r for r in rows if r[0].startswith("carry") and r[2] == 90][0]
        self.assertAlmostEqual(carry[1], 7.3, places=1)
        self.assertTrue(1.5 < carry[3] < 2.5)


if __name__ == "__main__":
    unittest.main()
