import math
import unittest

from lab import rent


def rk4_capital(theta, W0, m, eta, h, k0, k1, T, n=20000):
    """Integrate dW/dt = (k0 + k1 W) max(R(W) - h, 0) with R = (theta - W/m)/eta; return W(T)."""
    def f(W):
        R = (theta - W / m) / eta
        return (k0 + k1 * W) * max(R - h, 0.0)
    dt = T / n
    W = W0
    for _ in range(n):
        a = f(W)
        b = f(W + 0.5 * dt * a)
        c = f(W + 0.5 * dt * b)
        d = f(W + dt * c)
        W += dt * (a + 2 * b + 2 * c + d) / 6.0
    return W


def excess_numeric(theta, W0, m, eta, h, k0, k1, t):
    W = rk4_capital(theta, W0, m, eta, h, k0, k1, t) if t > 0 else W0
    return (theta - W / m) / eta - h


PARAMS = [
    # theta, W0, m, eta, h, k0, k1
    (10.0, 2.0, 0.5, 2.0, 0.5, 0.3, 0.8),     # young rent: little capital, c large
    (10.0, 4.0, 0.5, 2.0, 0.5, 0.3, 0.8),     # old rent: capital near equilibrium K = 4.5, c small
    (6.0, 0.1, 1.0, 1.0, 0.2, 0.0, 0.5),      # pure proportional entry (k0 = 0)
    (6.0, 1.0, 1.0, 1.5, 0.2, 2.0, 0.05),     # mostly constant inflow
]


class RentEquilibriumTests(unittest.TestCase):
    def test_binding_branch_is_linear_and_floored(self):
        self.assertAlmostEqual(rent.rent_binding(10, 2, 0.5, 2), (10 - 4) / 2)
        self.assertEqual(rent.rent_binding(1, 100, 0.5, 2), 0.0)

    def test_slack_branch_tends_to_cost_floor(self):
        self.assertAlmostEqual(rent.rent_slack(5.0, 2.0, 1e9, 0.3), 0.3, places=6)
        self.assertGreater(rent.rent_slack(5.0, 2.0, 1.0, 0.3), 0.3)

    def test_branches_join_continuously(self):
        theta, m, eta, lam, k = 8.0, 0.5, 2.0, 3.0, 0.4
        r_slack = rent.rent_slack(theta, eta, lam, k)
        W_switch = m * lam * (r_slack - k)
        self.assertAlmostEqual(rent.rent_binding(theta, W_switch, m, eta), r_slack, places=10)
        r_a, bind_a = rent.rent_equilibrium(theta, W_switch * 1.01, m, eta, lam, k)
        r_b, bind_b = rent.rent_equilibrium(theta, W_switch * 0.99, m, eta, lam, k)
        self.assertFalse(bind_a)
        self.assertTrue(bind_b)
        self.assertLess(abs(r_a - r_b), 0.05)

    def test_more_capital_never_raises_rent(self):
        prev = math.inf
        for W in [0.0, 1.0, 2.0, 4.0, 8.0, 16.0]:
            r, _ = rent.rent_equilibrium(10.0, W, 0.5, 2.0, 3.0, 0.4)
            self.assertLessEqual(r, prev + 1e-12)
            prev = r


class LogisticClosedFormTests(unittest.TestCase):
    def test_closed_form_matches_numerical_ode(self):
        for theta, W0, m, eta, h, k0, k1 in PARAMS:
            p = rent.logistic_constants(theta, W0, m, eta, h, k0, k1)
            for t in (0.0, 0.5, 2.0, 7.0):
                closed = rent.excess_rent(t, p["E0"], p["c"], p["rho"])
                num = excess_numeric(theta, W0, m, eta, h, k0, k1, t)
                self.assertAlmostEqual(closed, num, places=5, msg=f"{(theta, W0, m, eta, h, k0, k1)} t={t}")

    def test_half_life_matches_numerical_ode(self):
        for theta, W0, m, eta, h, k0, k1 in PARAMS:
            p = rent.logistic_constants(theta, W0, m, eta, h, k0, k1)
            th = rent.half_life(p["c"], p["rho"])
            num = excess_numeric(theta, W0, m, eta, h, k0, k1, th)
            self.assertAlmostEqual(num / p["E0"], 0.5, places=5)

    def test_time_to_fraction_inverts_excess_rent(self):
        c, rho, E0 = 3.0, 0.7, 5.0
        for q in (0.9, 0.5, 0.1, 0.01):
            t = rent.time_to_fraction(q, c, rho)
            self.assertAlmostEqual(rent.excess_rent(t, E0, c, rho) / E0, q, places=10)
        self.assertAlmostEqual(rent.time_to_fraction(0.5, c, rho), rent.half_life(c, rho))

    def test_limit_c_to_zero_is_exponential(self):
        rho, E0 = 0.4, 3.0
        for t in (0.0, 1.0, 5.0):
            self.assertAlmostEqual(rent.excess_rent(t, E0, 0.0, rho), E0 * math.exp(-rho * t))
        self.assertAlmostEqual(rent.half_life(0.0, rho), math.log(2) / rho)

    def test_limit_k1_to_zero_is_exponential_at_k0_over_m_eta(self):
        theta, W0, m, eta, h, k0 = 10.0, 2.0, 0.5, 2.0, 0.5, 0.3
        lam = rent.exponential_rate(m, eta, k0)
        p = rent.logistic_constants(theta, W0, m, eta, h, k0, 1e-9)
        self.assertAlmostEqual(p["rho"], lam, places=5)
        self.assertLess(abs(p["c"]), 1e-6)
        self.assertAlmostEqual(rent.half_life(p["c"], p["rho"]), math.log(2) / lam, places=5)
        # and the exponential law matches the ODE with k1 = 0
        W = rk4_capital(theta, W0, m, eta, h, k0, 0.0, 3.0)
        E = (theta - W / m) / eta - h
        self.assertAlmostEqual(E, p["E0"] * math.exp(-lam * 3.0), places=6)

    def test_young_rent_lives_longer_than_old_rent(self):
        young = rent.logistic_constants(10.0, 0.2, 0.5, 2.0, 0.5, 0.0, 0.8)
        old = rent.logistic_constants(10.0, 4.0, 0.5, 2.0, 0.5, 0.0, 0.8)
        self.assertGreater(rent.half_life(young["c"], young["rho"]), rent.half_life(old["c"], old["rho"]))

    def test_no_entry_when_capital_is_above_equilibrium(self):
        theta, m, eta, h = 10.0, 0.5, 2.0, 0.5
        K = m * (theta - eta * h)
        W = rk4_capital(theta, K * 1.2, m, eta, h, 0.3, 0.8, 5.0)
        self.assertAlmostEqual(W, K * 1.2)


class PresentValueTests(unittest.TestCase):
    def test_exponential_pv_matches_quadrature(self):
        R0, bar, lam = 12.0, 5.5, 0.38
        T = rent.date_gone(R0, bar, lam)
        for r in (0.0, 0.04, 0.10):
            closed = rent.pv_excess_exponential(R0, bar, lam, r)
            num = rent.pv_numeric(lambda t: R0 * math.exp(-lam * t) - bar, T, r)
            self.assertAlmostEqual(closed, num, places=6)

    def test_pv_is_zero_when_already_below_the_bar(self):
        self.assertEqual(rent.pv_excess_exponential(4.0, 5.5, 0.38), 0.0)
        self.assertEqual(rent.date_gone(4.0, 5.5, 0.38), 0.0)

    def test_faster_decay_lowers_pv_and_date(self):
        slow = rent.pv_excess_exponential(12.0, 5.5, 0.2, 0.04)
        fast = rent.pv_excess_exponential(12.0, 5.5, 0.9, 0.04)
        self.assertGreater(slow, fast)
        self.assertGreater(rent.date_gone(12.0, 5.5, 0.2), rent.date_gone(12.0, 5.5, 0.9))

    def test_logistic_pv_closed_form_matches_quadrature(self):
        E0, c, rho = 4.0, 5.0, 0.9
        for T in (1.0, 4.0, 30.0):
            closed = rent.pv_logistic_undiscounted(E0, c, rho, T)
            num = rent.pv_numeric(lambda t: rent.excess_rent(t, E0, c, rho), T)
            self.assertAlmostEqual(closed, num, places=6)
        self.assertAlmostEqual(rent.pv_logistic_undiscounted(E0, 0.0, rho), E0 / rho)
        self.assertAlmostEqual(rent.pv_logistic_undiscounted(E0, c, rho), E0 * (1 + c) / (c * rho) * math.log(1 + c))

    def test_date_gone_inverts_the_path(self):
        R0, bar, lam, R_inf = 12.0, 5.5, 0.38, 1.0
        t = rent.date_gone(R0, bar, lam, R_inf)
        self.assertAlmostEqual(rent.rent_path_exponential(t, R0, lam, R_inf), bar)
        self.assertTrue(math.isinf(rent.date_gone(12.0, 5.5, 0.38, R_inf=6.0)))


class CapacityTests(unittest.TestCase):
    def test_capacity_is_the_zero_profit_stake(self):
        adv, rent_, fee, sigma = 3e5, 0.0042, 0.0013, 0.045
        q = rent.capacity_stake(adv, rent_, fee, sigma, Y=1.0, sides=2.0)
        self.assertAlmostEqual(q, adv * ((rent_ - fee) / (2 * sigma)) ** 2)
        self.assertAlmostEqual(rent.net_profit(q, adv, rent_, fee, sigma, 1.0, 2.0), 0.0, places=8)
        self.assertGreater(rent.net_profit(0.5 * q, adv, rent_, fee, sigma, 1.0, 2.0), 0.0)
        self.assertLess(rent.net_profit(1.5 * q, adv, rent_, fee, sigma, 1.0, 2.0), 0.0)

    def test_optimal_stake_is_four_ninths_and_maximises_profit(self):
        adv, rent_, fee, sigma = 1e6, 0.006, 0.001, 0.04
        q = rent.capacity_stake(adv, rent_, fee, sigma, sides=2.0)
        qo = rent.optimal_stake(q)
        self.assertAlmostEqual(qo, 4.0 / 9.0 * q)
        p = lambda x: rent.net_profit(x, adv, rent_, fee, sigma, 1.0, 2.0)
        self.assertGreater(p(qo), p(qo * 0.95))
        self.assertGreater(p(qo), p(qo * 1.05))
        self.assertAlmostEqual(p(qo), qo * (rent_ - fee) / 3.0, places=8)

    def test_scaling_laws(self):
        base = rent.capacity_stake(1e6, 0.006, 0.001, 0.04)
        self.assertAlmostEqual(rent.capacity_stake(2e6, 0.006, 0.001, 0.04), 2 * base)       # linear in ADV
        self.assertAlmostEqual(rent.capacity_stake(1e6, 0.006, 0.001, 0.08), base / 4)        # inverse square in sigma
        self.assertAlmostEqual(rent.capacity_stake(1e6, 0.006, 0.001, 0.04, Y=0.5), 4 * base)  # inverse square in Y
        self.assertAlmostEqual(rent.capacity_stake(1e6, 0.011, 0.001, 0.04), 4 * base)       # square of net rent

    def test_no_net_rent_means_no_capacity_and_participation_cap(self):
        self.assertEqual(rent.capacity_stake(1e6, 0.001, 0.002, 0.04), 0.0)
        self.assertEqual(rent.capacity_stake(1e6, 0.001, 0.001, 0.04), 0.0)
        capped = rent.capacity_stake(1e4, 0.02, 0.001, 0.01, max_participation=0.1)
        self.assertAlmostEqual(capped, 1e3)


if __name__ == "__main__":
    unittest.main()
