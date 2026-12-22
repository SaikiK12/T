"""Known-answer tests for lab.power: closed forms, then small simulations for size and power."""
import math
import unittest

import numpy as np

from lab import anytime, power


class ClosedForms(unittest.TestCase):
    def test_normal_quantiles(self):
        self.assertAlmostEqual(power.z(0.95), 1.6448536, places=6)
        self.assertAlmostEqual(power.z(0.975), 1.9599640, places=6)
        self.assertAlmostEqual(power.z(0.8), 0.8416212, places=6)

    def test_t_quantile_against_tables(self):
        # Student-t table values: t_{0.975, 11} = 2.200985, t_{0.95, 10} = 1.812461, t_{0.975, 30} = 2.042272
        self.assertAlmostEqual(power.t_quantile(0.975, 11), 2.200985, delta=0.01)
        self.assertAlmostEqual(power.t_quantile(0.95, 10), 1.812461, delta=0.005)
        self.assertAlmostEqual(power.t_quantile(0.975, 30), 2.042272, delta=0.002)
        self.assertEqual(power.t_quantile(0.975, None), power.z(0.975))

    def test_mde_one_and_two_sided_by_hand(self):
        # one-sided 5%, 80%: (1.644854 + 0.841621) / sqrt(100) = 0.2486475
        self.assertAlmostEqual(power.mde(1.0, 100), 0.2486475, places=6)
        # two-sided 5%, 80%: (1.959964 + 0.841621) / 10 = 0.2801585 (the far tail adds < 1e-6 here)
        self.assertAlmostEqual(power.mde(1.0, 100, sided=2), 0.2801585, places=5)
        # units: sd 18 bp/day, 90 days, rule t >= 2: (2 + 0.841621) * 18 / sqrt(90) = 5.3921 bp/day
        self.assertAlmostEqual(power.mde(18.0, 90, crit=2.0), 2.841621 * 18 / math.sqrt(90), places=6)

    def test_power_at_mde_is_target_and_size_is_alpha(self):
        for sided in (1, 2):
            m = power.mde(9.3, 90, deff=1.7, sided=sided)
            self.assertAlmostEqual(power.power(m, 9.3, 90, deff=1.7, sided=sided), 0.8, places=6)
            self.assertAlmostEqual(power.power(0.0, 9.3, 90, deff=1.7, sided=sided), 0.05, places=9)
        # a negative effect has power below alpha for a one-sided rule, the same as + for two-sided
        self.assertLess(power.power(-1.0, 1.0, 50), 0.05)
        self.assertAlmostEqual(power.power(-0.3, 1.0, 50, sided=2), power.power(0.3, 1.0, 50, sided=2), places=12)

    def test_sample_size_by_hand(self):
        # (2.486475 / 0.25)^2 = 98.92 -> 99 clusters; with a design effect of 2 -> 197.84 -> 198
        self.assertEqual(power.sample_size(0.25, 1.0), 99)
        self.assertEqual(power.sample_size(0.25, 1.0, deff=2.0), 198)
        self.assertEqual(power.sample_size(0.0, 1.0), math.inf)
        # the answer meets the target and n - 1 does not
        n = power.sample_size(1.77, 9.3, crit=2.5)
        self.assertGreaterEqual(power.power(1.77, 9.3, n, crit=2.5), 0.8)
        self.assertLess(power.power(1.77, 9.3, n - 1, crit=2.5), 0.8)

    def test_expected_t(self):
        # 2 bp/day, sd 10, 100 days, D = 1: t = 2 / (10 / 10) = 2
        self.assertAlmostEqual(power.expected_t(2.0, 10.0, 100), 2.0)
        self.assertAlmostEqual(power.expected_t(2.0, 10.0, 100, deff=4.0), 1.0)

    def test_ar1_design_effect(self):
        self.assertAlmostEqual(power.ar1_design_effect(0.5), 3.0)
        self.assertAlmostEqual(power.ar1_design_effect(-0.2), 0.8 / 1.2)
        # n = 2: Var((x1 + x2)/2) = sigma^2 (1 + phi) / 2, so D_2 = 1 + phi
        self.assertAlmostEqual(power.ar1_design_effect(0.5, 2), 1.5)
        self.assertAlmostEqual(power.ar1_design_effect(0.0, 50), 1.0)
        # finite n approaches the limit from below for phi > 0
        self.assertLess(power.ar1_design_effect(0.5, 200), 3.0)
        self.assertGreater(power.ar1_design_effect(0.5, 200), 2.95)
        # exact: brute-force variance of the mean from the AR(1) covariance matrix
        n, phi = 7, 0.4
        cov = phi ** np.abs(np.subtract.outer(np.arange(n), np.arange(n)))
        self.assertAlmostEqual(power.ar1_design_effect(phi, n), cov.sum() / n, places=12)

    def test_nw_design_effect(self):
        self.assertAlmostEqual(power.nw_design_effect(0.3, 1), 1.3)          # 1 + 2 * (1/2) * 0.3
        self.assertAlmostEqual(power.nw_design_effect(0.0, 9), 1.0)
        self.assertAlmostEqual(power.nw_design_effect([0.2, 0.1], 2), 1 + 2 * (2 / 3 * 0.2 + 1 / 3 * 0.1))
        # Bartlett with a long lag approaches the AR(1) limit
        self.assertAlmostEqual(power.nw_design_effect(0.3, 2000), power.ar1_design_effect(0.3), delta=0.01)
        with self.assertRaises(ValueError):
            power.nw_design_effect([0.1], 3)

    def test_sample_size_with_finite_ar1(self):
        n = power.sample_size(0.2, 1.0, phi=0.3)
        self.assertLessEqual(2.486475 * math.sqrt(power.ar1_design_effect(0.3, n) / n), 0.2 + 1e-9)
        self.assertGreater(2.486475 * math.sqrt(power.ar1_design_effect(0.3, n - 1) / (n - 1)), 0.2)
        # never more than the constant-limit answer
        self.assertLessEqual(n, power.sample_size(0.2, 1.0, deff=power.ar1_design_effect(0.3)))

    def test_acf(self):
        x = power.ar1_paths(1, 20000, 0.0, 1.0, phi=0.5, seed=3)[0]
        r = power.acf(x, 3)
        np.testing.assert_allclose(r, [0.5, 0.25, 0.125], atol=0.03)


class Simulation(unittest.TestCase):
    """Rejection rates of a one-sided 5% test on AR(1) daily series, with the variance the formulas assume."""

    def _reject_rate(self, mu, phi, n, sims=4000, estimated=False, seed=11):
        x = power.ar1_paths(sims, n, mu, 1.0, phi, seed=seed)
        if estimated:
            sd = np.array([anytime.long_run_sd(row) for row in x])
            t = x.mean(axis=1) / (sd / math.sqrt(n))
        else:
            t = x.mean(axis=1) / power.se_mean(1.0, n, power.ar1_design_effect(phi, n))
        return float(np.mean(t >= power.z(0.95)))

    def test_size_and_power_oracle_variance(self):
        n, phi = 120, 0.3
        size = self._reject_rate(0.0, phi, n)
        self.assertAlmostEqual(size, 0.05, delta=0.012)       # 4000 draws: binomial sd 0.0034
        m = power.mde(1.0, n, deff=power.ar1_design_effect(phi, n))
        self.assertAlmostEqual(self._reject_rate(m, phi, n, seed=12), 0.8, delta=0.025)
        # ignoring the autocorrelation would overstate power: the i.i.d. MDE is too small
        m_iid = power.mde(1.0, n)
        self.assertLess(self._reject_rate(m_iid, phi, n, seed=13), 0.7)

    def test_size_and_power_estimated_hac(self):
        # with lab.anytime's Newey-West estimate (bandwidth n^(1/3)) the size is a little above nominal at phi 0.3
        n, phi = 250, 0.3
        size = self._reject_rate(0.0, phi, n, sims=1500, estimated=True)
        self.assertLess(size, 0.10)
        m = power.mde(1.0, n, deff=power.ar1_design_effect(phi, n))
        self.assertAlmostEqual(self._reject_rate(m, phi, n, sims=1500, estimated=True, seed=14), 0.8, delta=0.07)


class Anytime(unittest.TestCase):
    def test_boundary_matches_the_tuning_at_tstar(self):
        rho, s_star = anytime.tune_rho(90.0, 0.025)
        b = power.anytime_boundary([90], tstar=90.0, alpha=0.025, threshold=40.0, rho=rho)[0]
        self.assertAlmostEqual(b * math.sqrt(90), s_star, places=4)   # threshold 40 = 1/alpha
        # the boundary in t units is above the fixed one-sided 2.5% value: monitoring every day costs power
        self.assertGreater(b, power.z(0.975))
        ns = np.array([30, 90, 365, 730, 1000])
        bs = power.anytime_boundary(ns, rho=rho)
        self.assertTrue(np.all(bs > power.z(0.975)))
        # the mixture boundary is lowest near the tuning day and rises slowly after it (like sqrt(log n))
        self.assertEqual(int(np.argmin(power.anytime_boundary(np.arange(30, 400, 10), rho=rho))) * 10 + 30 in
                         range(60, 130), True)
        self.assertTrue(bs[4] > bs[3] > bs[2] > bs[1])
        # each boundary value really is the crossing point of the e-process
        for n, b in zip(ns, bs):
            s = b * math.sqrt(n)
            self.assertGreaterEqual(anytime.halfnormal_log_e([s + 1e-6], n, rho)[0], math.log(40.0))
            self.assertLess(anytime.halfnormal_log_e([s - 1e-3], n, rho)[0], math.log(40.0))

    def test_simulated_crossing_matches_monitor(self):
        x = power.ar1_paths(1, 200, 0.5, 1.0, seed=5)[0]
        self.assertEqual(power.simulate_anytime(x[None, :])[0], anytime.monitor(x)["first_cross"])

    def test_median_day_close_to_simulation_and_doc(self):
        # lab/anytime.py's docstring: sd 18 bp, mean 6.6 bp/day -> median crossing on day 47 (t5 tails, i.i.d.)
        x = power.ar1_paths(200, 150, 6.6, 18.0, seed=21)
        first = [f if f is not None else 10 ** 6 for f in power.simulate_anytime(x)]
        sim = float(np.median(first))
        self.assertAlmostEqual(sim, 47, delta=12)
        # the no-noise crossing day is later than the simulated median (conservative), within ~25 days here
        d = power.anytime_median_day(6.6, 18.0)
        self.assertGreaterEqual(d, sim)
        self.assertLess(d - sim, 25)
        # the table reproduces the direct simulation for the same theta
        table = power.crossing_table([6.6 / 18.0], horizon=150, n_paths=200, seed=21)
        med, share = power.table_lookup(table, 6.6 / 18.0, 150)
        self.assertEqual(med, int(sim))
        self.assertAlmostEqual(share, np.mean(np.array(first) <= 150), places=12)
        # a null drift rarely crosses within 150 days
        x0 = power.ar1_paths(200, 150, 0.0, 18.0, seed=22)
        rate = np.mean([f is not None for f in power.simulate_anytime(x0)])
        self.assertLess(rate, 0.06)

    def test_table_lookup_edges(self):
        table = {0.1: (None, np.zeros(10)), 0.4: (20, np.linspace(0, 1, 10))}
        self.assertEqual(power.table_lookup(table, 0.05, 5), (None, 0.0))
        med, share = power.table_lookup(table, 0.4, 10)
        self.assertEqual(med, 20)
        self.assertAlmostEqual(share, 1.0)
        med, share = power.table_lookup(table, 0.2, 10)     # w = log 2 / log 4 = 0.5
        self.assertAlmostEqual(share, 0.5)


if __name__ == "__main__":
    unittest.main()
