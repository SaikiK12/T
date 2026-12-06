"""Simulation tests for lab/evidence.py.

Every Monte Carlo test uses a fixed seed and states its tolerance. The size tolerance is three Monte Carlo standard
errors, 3 sqrt(alpha (1 - alpha) / n_paths), on top of the nominal level. A "mutation" test runs a deliberately broken
version of a rule through the same check and requires the check to fail, so a passing size test means something.
"""
import math
import unittest

import numpy as np
from scipy import stats

from lab import anytime, evidence as ev


def size_tol(alpha, n):
    return 3.0 * math.sqrt(alpha * (1.0 - alpha) / n)


class Arithmetic(unittest.TestCase):
    def test_direction_table(self):
        """docs/DIRECTION.md: days for an expected t of 2 at annual Sharpe 1, 1.5, 2, 3 are 1,460, 650, 365, 160."""
        for sharpe, days in ((1.0, 1460), (1.5, 650), (2.0, 365), (3.0, 160)):
            self.assertAlmostEqual(ev.days_to_t(sharpe / math.sqrt(365.0), 1.0), days, delta=0.015 * days)

    def test_power_arithmetic_roundtrip(self):
        n = ev.days_for_power(0.1, 1.0, 0.025, 0.8)
        self.assertAlmostEqual(ev.required_mean(n, 1.0, 0.025, 0.8), 0.1, places=12)
        self.assertAlmostEqual(n, (1.959964 + 0.841621) ** 2 / 0.01, delta=0.05)
        self.assertEqual(ev.days_to_t(0.0, 1.0), float("inf"))
        self.assertEqual(ev.days_to_t(-1.0, 1.0), float("inf"))
        with self.assertRaises(ValueError):
            ev.days_for_power(0.1, 1.0, alpha=1.5)
        with self.assertRaises(ValueError):
            ev.days_to_t(1.0, 0.0)

    def test_power_curve_monotone_in_days_and_effect(self):
        mus = np.linspace(0.02, 0.4, 12)
        p = [stats.norm.sf(stats.norm.isf(0.025) - m * 10.0) for m in mus]
        self.assertTrue(all(b > a for a, b in zip(p, p[1:])))
        days = [ev.days_for_power(m, 1.0) for m in mus]
        self.assertTrue(all(b < a for a, b in zip(days, days[1:])))


class Mixture(unittest.TestCase):
    def test_matches_lab_anytime_and_inverts(self):
        for n in (1, 30, 90, 400):
            for s in (-1.0, 0.0, 2.0, 5.0):
                self.assertAlmostEqual(float(ev.mixture_log_e([s], n, 0.2)[0]),
                                       float(anytime.halfnormal_log_e([s], n, 0.2)[0]), places=9)
        rho = ev.tune_mixture_rho(90, 0.025)
        b = ev.mixture_z_boundary([30, 90, 365], 0.025, rho)
        for n, bz in zip((30, 90, 365), b):
            self.assertAlmostEqual(float(ev.mixture_log_e([bz * math.sqrt(n)], n, rho)[0]), math.log(40.0), places=7)

    def test_tuning_minimises_boundary_at_n_opt(self):
        rho = ev.tune_mixture_rho(90, 0.025)
        b0 = ev.mixture_z_boundary([90], 0.025, rho)[0]
        for f in (0.8, 1.25):
            self.assertLess(b0, ev.mixture_z_boundary([90], 0.025, rho * f)[0])
        self.assertAlmostEqual(rho, anytime.tune_rho(90, 0.025)[0], delta=0.01)

    def test_boundary_above_fixed_sample_bar_and_decreasing_in_alpha(self):
        n = np.arange(1, 400)
        rho = ev.tune_mixture_rho(90, 0.025)
        b = ev.mixture_z_boundary(n, 0.025, rho)
        self.assertTrue(np.all(b > stats.norm.isf(0.025)))
        self.assertTrue(np.all(ev.mixture_z_boundary(n, 0.01, rho) > b))
        with self.assertRaises(ValueError):
            ev.mixture_z_boundary([10], 0.0, rho)

    def test_type_i_error_under_continuous_monitoring(self):
        """Daily looks for 2,000 days, 20,000 null paths: P(ever cross) <= alpha + 3 MC se."""
        alpha, n_paths, horizon = 0.025, 20_000, 2000
        b = ev.mixture_z_boundary(np.arange(1, horizon + 1), alpha, ev.tune_mixture_rho(90, alpha))
        sim = ev.simulate_sequential(0.0, 1.0, horizon, {"m": b}, n_sims=n_paths, seed=11, chunk=1000)["m"]
        size = float(sim["passed"].mean())
        self.assertLessEqual(size, alpha + size_tol(alpha, n_paths))
        self.assertGreater(size, 0.008)                     # not vacuous: the boundary is not absurdly high

    def test_mutated_boundary_fails_the_size_check(self):
        """MUTATION: 0.8 x the boundary, and the naive z >= 1.96 every day, must both blow the size check."""
        alpha, n_paths, horizon = 0.025, 4000, 500
        b = ev.mixture_z_boundary(np.arange(1, horizon + 1), alpha, ev.tune_mixture_rho(90, alpha))
        s = ev.simulate_sequential(0.0, 1.0, horizon, {"low": 0.8 * b, "naive": np.full(horizon, 1.96)},
                                   n_sims=n_paths, seed=12)
        self.assertGreater(s["low"]["passed"].mean(), alpha + size_tol(alpha, n_paths))
        self.assertGreater(s["naive"]["passed"].mean(), 0.2)                       # about 0.25 over 500 daily looks

    def test_burn_in_cannot_inflate_size(self):
        alpha, n_paths, horizon = 0.025, 6000, 600
        b = ev.mixture_z_boundary(np.arange(1, horizon + 1), alpha, ev.tune_mixture_rho(90, alpha))
        b2 = b.copy()
        b2[:29] = np.inf
        s = ev.simulate_sequential(0.0, 1.0, horizon, {"a": b, "b": b2}, n_sims=n_paths, seed=13)
        self.assertLessEqual(s["b"]["passed"].mean(), s["a"]["passed"].mean())

    def test_e_process_is_a_supermartingale_in_expectation(self):
        """E[E_n] <= 1 under the null (Ville's premise), at several n, 40,000 paths, tolerance 4 se."""
        rng = np.random.default_rng(14)
        x = rng.normal(0.0, 1.0, size=(40_000, 120))
        e = np.exp(ev.mixture_e_process(x, 1.0, 0.3))
        for n in (10, 40, 120):
            col = e[:, n - 1]
            self.assertLessEqual(col.mean(), 1.0 + 4.0 * col.std() / math.sqrt(len(col)))

    def test_power_monotone_in_effect_with_common_random_numbers(self):
        b = ev.mixture_z_boundary(np.arange(1, 301), 0.025, ev.tune_mixture_rho(90, 0.025))
        power, med = [], []
        for mu in (0.0, 0.05, 0.1, 0.2, 0.4):
            s = ev.simulate_sequential(mu, 1.0, 300, {"m": b}, n_sims=4000, seed=15)["m"]
            power.append(s["passed"].mean())
            med.append(s["T"].mean())
        self.assertTrue(all(b_ >= a_ for a_, b_ in zip(power, power[1:])))
        self.assertTrue(all(b_ <= a_ for a_, b_ in zip(med, med[1:])))
        self.assertGreater(power[-1], 0.99)


class Stitched(unittest.TestCase):
    def test_closed_form_and_size(self):
        self.assertAlmostEqual(float(ev.stitched_z_boundary(1, 0.025)),
                               1.7 * math.sqrt(math.log(math.log(2.0)) + 0.72 * math.log(5.2 / 0.025)), places=12)
        alpha, n_paths, horizon = 0.025, 10_000, 3000
        b = ev.stitched_z_boundary(np.arange(1, horizon + 1), alpha)
        sim = ev.simulate_sequential(0.0, 1.0, horizon, {"s": b}, n_sims=n_paths, seed=21, chunk=1000)["s"]
        self.assertLessEqual(sim["passed"].mean(), alpha + size_tol(alpha, n_paths))
        self.assertTrue(np.all(b > stats.norm.isf(alpha)))
        with self.assertRaises(ValueError):
            ev.stitched_z_boundary(0.5, 0.025)

    def test_stitched_is_looser_than_the_tuned_mixture_where_it_is_tuned(self):
        rho = ev.tune_mixture_rho(90, 0.025)
        self.assertGreater(float(ev.stitched_z_boundary(90, 0.025)), float(ev.mixture_z_boundary([90], 0.025, rho)[0]))


class GaussianMixtureCS(unittest.TestCase):
    def test_coverage_uniform_in_time(self):
        """Miscoverage at any of 1,000 days, 10,000 paths, true mean 0.2: <= alpha + 3 MC se."""
        alpha, n_paths, T, mu = 0.05, 10_000, 1000, 0.2
        rng = np.random.default_rng(31)
        rho = ev.tune_gaussian_mixture_rho(100, alpha)
        bad = 0
        for _ in range(10):
            x = rng.normal(mu, 1.0, size=(n_paths // 10, T))
            lo, hi = ev.gaussian_mixture_cs(x, 1.0, alpha, rho, intersect=False)
            bad += int(np.sum(np.any((mu < lo) | (mu > hi), axis=1)))
        self.assertLessEqual(bad / n_paths, alpha + size_tol(alpha, n_paths))

    def test_mutated_width_undercovers_and_intersection_only_shrinks(self):
        alpha, n_paths, T, mu = 0.05, 4000, 500, 0.2
        rng = np.random.default_rng(32)
        x = rng.normal(mu, 1.0, size=(n_paths, T))
        rho = ev.tune_gaussian_mixture_rho(100, alpha)
        lo, hi = ev.gaussian_mixture_cs(x, 1.0, alpha, rho, intersect=False)
        mean = (lo + hi) / 2
        lo_m, hi_m = mean - 0.4 * (hi - lo) / 2, mean + 0.4 * (hi - lo) / 2           # MUTATION: 40% of the radius
        self.assertGreater(np.mean(np.any((mu < lo_m) | (mu > hi_m), axis=1)), alpha + size_tol(alpha, n_paths))
        lo2, hi2 = ev.gaussian_mixture_cs(x[0], 1.0, alpha, rho, intersect=True)
        self.assertTrue(np.all(np.diff(lo2) >= 0) and np.all(np.diff(hi2) <= 0))
        self.assertTrue(np.all(hi2 - lo2 <= hi[0] - lo[0] + 1e-12))

    def test_width_shrinks_and_matches_formula(self):
        x = np.zeros(400)
        lo, hi = ev.gaussian_mixture_cs(x, 2.0, 0.05, 0.1, intersect=False)
        w = hi - lo
        self.assertTrue(np.all(np.diff(w[50:]) < 0))
        n = 100.0
        rad = 2.0 / n * math.sqrt((n + 100.0) * (math.log1p(0.01 * n) + 2 * math.log(20.0)))
        self.assertAlmostEqual(w[99] / 2, rad, places=12)
        with self.assertRaises(ValueError):
            ev.gaussian_mixture_cs(x, 1.0, 1.0, 0.1)


class Betting(unittest.TestCase):
    @staticmethod
    def _null_paths(n_paths, T, seed, kind):
        rng = np.random.default_rng(seed)
        if kind == "skew":                                  # mean exactly 0: -1 w.p. .05, +1/19 w.p. .95
            return np.where(rng.random((n_paths, T)) < 0.05, -1.0, 1.0 / 19.0)
        return rng.uniform(-1.0, 1.0, size=(n_paths, T))

    def test_type_i_error_continuous_monitoring_bounded_data(self):
        alpha, n_paths, T = 0.05, 4000, 400
        for kind in ("skew", "uniform"):
            x = self._null_paths(n_paths, T, 41, kind)
            log_k = ev.betting_e_process(x, 0.0, -1.0, 1.0, alpha=alpha)
            size = float(np.mean(np.any(log_k >= math.log(1 / alpha), axis=1)))
            self.assertLessEqual(size, alpha + size_tol(alpha, n_paths), kind)

    def test_below_null_mean_is_safer(self):
        """H0 is mean <= m0: a series with a smaller mean crosses no more often."""
        alpha, n_paths, T = 0.05, 3000, 300
        base = self._null_paths(n_paths, T, 42, "uniform") * 0.5
        a = ev.betting_e_process(base, 0.0, -1.0, 1.0, alpha=alpha)
        b = ev.betting_e_process(base - 0.05, 0.0, -1.0, 1.0, alpha=alpha)
        self.assertLessEqual(np.mean(np.any(b >= math.log(20), axis=1)), np.mean(np.any(a >= math.log(20), axis=1)))

    def test_mutation_peeking_bet_breaks_validity(self):
        """MUTATION: a bet that looks at today's observation is not predictable; the size check must catch it."""
        alpha, n_paths, T = 0.05, 1000, 200
        x = self._null_paths(n_paths, T, 43, "uniform")
        peek = np.where(x > 0.0, 0.9, 0.0)
        log_k = ev.betting_e_process(x, 0.0, -1.0, 1.0, alpha=alpha, lambdas=peek)
        self.assertGreater(np.mean(np.any(log_k >= math.log(1 / alpha), axis=1)), 0.5)

    def test_no_look_ahead(self):
        """Changing future observations leaves the past of the log capital unchanged."""
        rng = np.random.default_rng(44)
        x = rng.uniform(-1, 1, 200)
        y = x.copy()
        y[100:] = rng.uniform(-1, 1, 100)
        a = ev.betting_e_process(x, 0.0, -1.0, 1.0)
        b = ev.betting_e_process(y, 0.0, -1.0, 1.0)
        np.testing.assert_allclose(a[:100], b[:100], rtol=0, atol=1e-12)
        self.assertGreater(np.max(np.abs(a[100:] - b[100:])), 1e-6)

    def test_power_monotone_in_mean_and_inputs_checked(self):
        rng = np.random.default_rng(45)
        noise = rng.uniform(-1, 1, size=(1500, 250))
        rate = []
        for mu in (0.0, 0.05, 0.1, 0.2):
            k = ev.betting_e_process(noise * 0.9 + mu, 0.0, -2.0, 2.0, alpha=0.05)
            rate.append(float(np.mean(np.any(k >= math.log(20), axis=1))))
        self.assertTrue(all(b >= a for a, b in zip(rate, rate[1:])))
        self.assertGreater(rate[-1], 0.95)
        with self.assertRaises(ValueError):
            ev.betting_e_process([0.0, 2.0], 0.0, -1.0, 1.0)         # outside the bound: no silent clipping
        with self.assertRaises(ValueError):
            ev.betting_e_process([0.0], 2.0, -1.0, 1.0)              # m0 outside
        with self.assertRaises(ValueError):
            ev.betting_e_process([0.0], 0.0, 1.0, -1.0)
        with self.assertRaises(ValueError):
            ev.betting_e_process([0.0], 0.0, -1.0, 1.0, side="x")

    def test_confidence_sequence_covers_and_shrinks(self):
        alpha, n_paths, T, p = 0.1, 200, 100, 0.3
        rng = np.random.default_rng(46)
        bad = 0
        widths = []
        for _ in range(n_paths):
            x = (rng.random(T) < p).astype(float)
            lo, hi = ev.betting_confidence_sequence(x, 0.0, 1.0, alpha=alpha, grid=121)
            bad += int(np.any(~((lo <= p) & (p <= hi))))
            widths.append(hi - lo)
        self.assertLessEqual(bad / n_paths, alpha + size_tol(alpha, n_paths))
        w = np.nanmean(np.array(widths), axis=0)
        self.assertLess(w[-1], w[9])
        self.assertTrue(np.all(w[1:] <= 1.0 + 1e-12))

    def test_cs_excludes_zero_once_the_e_process_rejects(self):
        """Duality at m = 0.5 on [0, 1]: the CS excludes 0.5 on day t when the hedged capital at 0.5 has crossed."""
        rng = np.random.default_rng(47)
        x = (rng.random(120) < 0.8).astype(float)
        lo, hi = ev.betting_confidence_sequence(x, 0.0, 1.0, alpha=0.05, grid=201)
        k = ev.betting_e_process(x, 0.5, 0.0, 1.0, alpha=0.05, side="upper")
        crossed = np.flatnonzero(k >= math.log(2 * 20))
        self.assertGreater(len(crossed), 0)
        t = crossed[0]
        self.assertTrue(np.isnan(lo[t]) or lo[t] >= 0.5 - 1.0 / 200 - 1e-9)       # excluded up to one grid step


class GroupSequential(unittest.TestCase):
    def test_published_boundaries(self):
        """Lan-DeMets OBF (gsDesign), Wang-Tsiatis OBF and Pocock constants, alpha 0.025 one-sided."""
        t3 = [1 / 3, 2 / 3, 1.0]
        np.testing.assert_allclose(ev.gs_boundaries(t3, 0.025, "obf")["upper"], [3.710, 2.511, 1.993], atol=0.002)
        np.testing.assert_allclose(ev.gs_boundaries(t3, 0.025, "wt_obf")["upper"], [3.471, 2.454, 2.004], atol=0.002)
        for k, c in ((2, 2.178), (3, 2.289), (5, 2.413)):
            np.testing.assert_allclose(ev.gs_boundaries(np.arange(1, k + 1) / k, 0.025, "wt_pocock")["upper"],
                                       c, atol=0.002)
        np.testing.assert_allclose(ev.gs_boundaries([0.5, 1.0], 0.025, "wt_obf")["upper"], [1.977 * math.sqrt(2), 1.977],
                                   atol=0.003)

    def test_single_look_is_the_fixed_test(self):
        for kind in ("obf", "pocock", "linear"):
            self.assertAlmostEqual(float(ev.gs_boundaries([1.0], 0.025, kind)["upper"][0]), stats.norm.isf(0.025),
                                   places=6)

    def test_spending_is_exact_and_shapes(self):
        info = [0.2, 0.45, 0.7, 1.0]
        for kind in ("obf", "pocock", "linear"):
            g = ev.gs_boundaries(info, 0.025, kind)
            np.testing.assert_allclose(g["cum_spent"], ev.spending_fraction(info, 0.025, kind), atol=1e-12)
            p_up, _ = ev.gs_stop_probs(g["upper"], info, 0.0)
            np.testing.assert_allclose(p_up, g["spent"], atol=2e-6)
            self.assertAlmostEqual(float(p_up.sum()), 0.025, places=6)
        obf = ev.gs_boundaries(info, 0.025, "obf")["upper"]
        poc = ev.gs_boundaries(info, 0.025, "pocock")["upper"]
        self.assertTrue(np.all(np.diff(obf) < 0))                  # OBF: demanding early, relaxed late
        self.assertGreater(obf[0], poc[0])
        self.assertLess(obf[-1], poc[-1])
        self.assertLess(float(np.ptp(poc)), 0.4)                   # Pocock-type: nearly flat
        hs = ev.gs_boundaries(info, 0.025, "hsd", gamma=-4.0)
        self.assertAlmostEqual(float(hs["cum_spent"][-1]), 0.025, places=12)
        self.assertGreater(float(ev.gs_boundaries(info, 0.01, "obf")["upper"][-1]), float(obf[-1]))

    def test_alpha_spent_agrees_with_simulation(self):
        """400,000 simulated null walks; per-look crossing probability within 4 se + 1e-4 of the integral and the
        spending function."""
        info = [0.2, 0.45, 0.7, 1.0]
        n = 400_000
        for kind in ("obf", "pocock"):
            g = ev.gs_boundaries(info, 0.025, kind)
            mc = ev.gs_alpha_spent_mc(g["upper"], info, n_sims=n, seed=51)
            se = np.sqrt(g["spent"] * (1 - g["spent"]) / n)
            self.assertTrue(np.all(np.abs(mc - g["spent"]) <= 4 * se + 1e-4), (kind, mc, g["spent"]))
            self.assertLessEqual(float(mc.sum()), 0.025 + size_tol(0.025, n))

    def test_integration_matches_simulation_under_drift_and_futility(self):
        info = np.array([0.3, 0.6, 1.0])
        upper = np.array([3.0, 2.5, 2.1])
        lower = np.array([0.0, 0.5, -np.inf])
        for drift in (1.0, 2.5):
            p_up, p_lo = ev.gs_stop_probs(upper, info, drift, lower)
            rng = np.random.default_rng(52)
            n = 300_000
            dt = np.diff(np.r_[0.0, info])
            z = np.cumsum(rng.normal(drift * dt, np.sqrt(dt), size=(n, 3)), axis=1) / np.sqrt(info)
            up_hit = z >= upper
            lo_hit = z <= lower
            first_up = np.where(up_hit.any(1), up_hit.argmax(1), 9)
            first_lo = np.where(lo_hit.any(1), lo_hit.argmax(1), 9)
            for k in range(3):
                mc_up = np.mean((first_up == k) & (first_up <= first_lo))
                mc_lo = np.mean((first_lo == k) & (first_lo < first_up))
                self.assertAlmostEqual(mc_up, p_up[k], delta=4e-3)
                self.assertAlmostEqual(mc_lo, p_lo[k], delta=4e-3)
            self.assertLessEqual(float(p_up.sum() + p_lo.sum()), 1.0 + 1e-9)

    def test_frozen_r551_family_wise_alpha_matches_its_prereg(self):
        """Flat z >= 2 at 180 and 365 days: the PREREG says about 0.038 (0.0228 each, joint 0.0074)."""
        p = ev.gs_stop_probs([2.0, 2.0], [180 / 365, 1.0], 0.0)[0]
        self.assertAlmostEqual(float(p.sum()), 0.0381, delta=3e-4)
        r = math.sqrt(180 / 365)
        both = stats.multivariate_normal(mean=[0, 0], cov=[[1, r], [r, 1]]).cdf([-2.0, -2.0])   # P(both > 2) by symmetry
        self.assertAlmostEqual(float(p.sum()), 2 * stats.norm.sf(2.0) - float(both), delta=3e-4)

    def test_mutated_fixed_bar_at_every_look_overspends(self):
        """MUTATION: z = 1.96 at each of 5 looks (no correction) spends about 0.071, nearly 3 x the 0.025 level."""
        info = np.arange(1, 6) / 5
        total = float(ev.gs_stop_probs(np.full(5, 1.959964), info, 0.0)[0].sum())
        self.assertGreater(total, 0.06)
        mc = ev.gs_alpha_spent_mc(np.full(5, 1.959964), info, n_sims=100_000, seed=53).sum()
        self.assertAlmostEqual(float(mc), total, delta=5e-3)

    def test_operating_characteristics(self):
        days = np.array([30, 60, 90, 120, 180.0])
        g = ev.gs_boundaries(days / 180, 0.025, "obf")["upper"]
        power, exp_days = [], []
        for mu in (0.0, 0.05, 0.1, 0.15, 0.25, 0.4):
            o = ev.gs_operating(days, g, mu, 1.0)
            power.append(o["power"])
            exp_days.append(o["expected_days"])
            self.assertLessEqual(o["expected_days"], 180.0 + 1e-9)
            self.assertAlmostEqual(float(o["cum_power"][-1]), o["power"], places=12)
        self.assertAlmostEqual(power[0], 0.025, places=5)
        self.assertTrue(all(b > a for a, b in zip(power, power[1:])))
        self.assertTrue(all(b <= a + 1e-9 for a, b in zip(exp_days, exp_days[1:])))
        self.assertGreater(power[-1], 0.999)
        with self.assertRaises(ValueError):
            ev.gs_operating([60, 30], [2.0, 2.0], 0.1, 1.0)
        with self.assertRaises(ValueError):
            ev.gs_boundaries([0.5, 0.4, 1.0], 0.025)
        with self.assertRaises(ValueError):
            ev.gs_boundaries([0.5, 0.9], 0.025)
        with self.assertRaises(ValueError):
            ev.gs_boundaries([1.0], 0.025, "nope")
        with self.assertRaises(ValueError):
            ev.gs_stop_probs([2.0, 2.0], [0.5, 1.0], 0.0, lower=[3.0, -np.inf])

    def test_no_sequential_design_beats_the_sprt_bound(self):
        """Wald's SPRT minimises expected days at its two hypotheses: a 20-look OBF design with the same error rates
        cannot do better than the SPRT at the design effect (3% slack for Wald's overshoot approximation)."""
        delta = 0.1
        info = np.arange(1, 21) / 20
        b = ev.gs_boundaries(info, 0.025, "obf", grid=801)["upper"]
        from scipy import optimize
        n_max = optimize.brentq(lambda n: ev.gs_operating(info * n, b, delta, 1.0, grid=801)["power"] - 0.8, 300, 1500)
        o = ev.gs_operating(info * n_max, b, delta, 1.0, grid=801)
        self.assertGreater(o["expected_days"], 0.97 * ev.wald_sprt_asn(delta, delta, 0.025, 0.2))
        self.assertLess(o["expected_days"], ev.days_for_power(delta, 1.0, 0.025, 0.8))     # and it does beat fixed n

    def test_sequential_cost_of_looks_ordering(self):
        """More looks inflate the maximum sample (OBF a little, Pocock a lot) for the same power."""
        def n_max_factor(kind, k):
            info = np.arange(1, k + 1) / k
            b = ev.gs_boundaries(info, 0.025, kind, grid=801)["upper"]
            from scipy import optimize
            d = optimize.brentq(lambda dd: ev.gs_stop_probs(b, info, dd, None, 801)[0].sum() - 0.8, 2.0, 4.5)
            return (d / (stats.norm.isf(0.025) + stats.norm.ppf(0.8))) ** 2
        obf3, obf5, poc3 = n_max_factor("obf", 3), n_max_factor("obf", 5), n_max_factor("pocock", 3)
        self.assertTrue(1.0 < obf3 < obf5 < 1.05)
        self.assertGreater(poc3, 1.12)


class Sprt(unittest.TestCase):
    def test_wald_asn_against_simulation(self):
        delta1, alpha, beta = 0.1, 0.025, 0.2
        a, b = math.log((1 - beta) / alpha), math.log(beta / (1 - alpha))
        rng = np.random.default_rng(61)
        horizon = 4000
        for true in (0.0, 0.05, 0.1, 0.15):
            x = rng.normal(true, 1.0, size=(3000, horizon))
            llr = delta1 * np.cumsum(x, axis=1) - np.arange(1, horizon + 1) * delta1 ** 2 / 2
            hit = (llr >= a) | (llr <= b)
            n_stop = np.where(hit.any(1), hit.argmax(1) + 1, horizon)
            pred = ev.wald_sprt_asn(delta1, true, alpha, beta)
            ratio = float(n_stop.mean()) / pred                  # Wald ignores overshoot: simulation is 4-6% higher
            self.assertTrue(0.99 <= ratio <= 1.09, f"true {true}: simulated / Wald = {ratio:.3f}")
        self.assertAlmostEqual(ev._sprt_p_accept_h1(0.1, 0.0, alpha, beta), alpha, delta=0.002)
        self.assertAlmostEqual(ev._sprt_p_accept_h1(0.1, 0.1, alpha, beta), 1 - beta, delta=0.002)


class AnytimeCost(unittest.TestCase):
    def test_always_valid_costs_days_at_a_matched_effect(self):
        r = ev.anytime_vs_fixed(365, 90, n_sims=4000, n_max=1100, seed=71)
        self.assertLessEqual(r["size_by_n_max"], 0.025 + size_tol(0.025, 4000))
        self.assertLess(r["power_by_n_fixed"], 0.8)             # the fixed test has 0.8 by then
        self.assertGreater(r["p80_ratio"], 1.3)                 # and the mixture needs materially more to reach 0.8
        big = ev.anytime_vs_fixed(365, 90, effect_multiple=2.0, n_sims=4000, n_max=1100, seed=72)
        self.assertGreater(big["power_by_n_fixed"], 0.99)       # a larger-than-planned effect ends it well inside n_fixed


class Pooling(unittest.TestCase):
    def test_effective_bets(self):
        self.assertAlmostEqual(ev.k_eff_common_rho(5, 0.0), 5.0)
        self.assertAlmostEqual(ev.k_eff_common_rho(5, 1.0), 1.0)
        self.assertAlmostEqual(ev.k_eff_common_rho(2, -0.04), 2 / 0.96)               # R508 vs R519
        self.assertAlmostEqual(ev.k_eff_common_rho(12, 0.17), 12 / (1 + 11 * 0.17))   # lab median over 12 pairs
        self.assertLess(ev.k_eff_common_rho(10_000, 0.17), 1 / 0.17)                  # bounded by 1 / rho
        with self.assertRaises(ValueError):
            ev.k_eff_common_rho(3, -0.5)
        k = 6
        corr = np.full((k, k), 0.2) + 0.8 * np.eye(k)
        self.assertAlmostEqual(ev.k_eff_corr(corr), ev.k_eff_common_rho(k, 0.2))
        self.assertTrue(np.all(np.diff([ev.k_eff_common_rho(4, r) for r in (-0.2, 0.0, 0.2, 0.5, 0.9)]) < 0))

    def test_pooled_sharpe_matches_simulation(self):
        rng = np.random.default_rng(81)
        mu = np.array([0.04, 0.04, 0.04])
        sd = np.array([1.0, 2.0, 0.5])
        rho = 0.17
        corr = np.full((3, 3), rho) + (1 - rho) * np.eye(3)
        cov = corr * np.outer(sd, sd)
        n = 1_000_000
        x = rng.multivariate_normal(mu * sd, cov, size=n)                # equal Sharpe 0.04 each
        p = ev.pool_sleeves(mu * sd, sd, corr, "equal_risk")
        series = x @ (1 / sd)
        emp = series.mean() / series.std()
        self.assertAlmostEqual(emp, p["sharpe_daily"], delta=4.0 / math.sqrt(n))          # 4 se of a sample Sharpe
        self.assertAlmostEqual(p["sharpe_daily"], 0.04 * math.sqrt(ev.k_eff_common_rho(3, rho)), places=10)
        self.assertEqual(p["weights"].shape, (3,))
        self.assertAlmostEqual(ev.pooled_days_to_t(mu * sd, sd, corr), ev.days_to_t(0.04, 1.0) / ev.k_eff_common_rho(3, rho),
                               places=6)

    def test_max_sharpe_dominates_other_weights(self):
        rng = np.random.default_rng(82)
        for _ in range(100):
            k = 4
            a = rng.normal(size=(k, k))
            cov = a @ a.T + 0.3 * np.eye(k)
            sd = np.sqrt(np.diag(cov))
            corr = cov / np.outer(sd, sd)
            mu = rng.normal(0.02, 0.05, k)
            best = ev.pool_sleeves(mu, sd, corr, "max_sharpe")["sharpe_daily"]
            for w in ("equal_risk", "equal"):
                self.assertLessEqual(ev.pool_sleeves(mu, sd, corr, w)["sharpe_daily"], best + 1e-9)

    def test_pooled_test_size_and_power_on_simulated_sleeves(self):
        """Two sleeves, rho = 0.17, fixed n = 150: the pooled z test keeps size and gains the predicted power."""
        rng = np.random.default_rng(83)
        n_paths, n = 20_000, 150
        cov = np.array([[1.0, 0.17], [0.17, 1.0]])
        for mu in (0.0, 0.12):
            x = rng.multivariate_normal([mu, mu], cov, size=(n_paths, n))
            pooled = x.sum(axis=2)
            z_pool = pooled.sum(1) / math.sqrt(n * (2 + 2 * 0.17))
            z_one = x[:, :, 0].sum(1) / math.sqrt(n)
            if mu == 0.0:
                self.assertLessEqual(float(np.mean(z_pool >= 1.96)), 0.025 + size_tol(0.025, n_paths))
            else:
                exp_gain = math.sqrt(ev.k_eff_common_rho(2, 0.17))
                self.assertAlmostEqual(z_pool.mean() / z_one.mean(), exp_gain, delta=0.03)
                self.assertGreater(np.mean(z_pool >= 1.96), np.mean(z_one >= 1.96) + 0.1)


class VarianceReduction(unittest.TestCase):
    def test_cuped_variance_ratio_and_ess(self):
        rng = np.random.default_rng(91)
        n = 200_000
        x = rng.normal(0, 1, n)
        for rho in (0.0, 0.5, 0.8, 0.95):
            y = 0.1 + rho * x + math.sqrt(1 - rho ** 2) * rng.normal(0, 1, n)
            adj, th = ev.cuped_adjust(y, x, 0.0)
            self.assertAlmostEqual(th, rho, delta=0.01)
            self.assertAlmostEqual(adj.var() / y.var(), ev.cuped_variance_ratio(rho), delta=0.01)
            self.assertAlmostEqual(adj.mean(), y.mean(), delta=0.01)
        self.assertEqual(ev.cuped_variance_ratio(1.0), 0.0)
        self.assertEqual(ev.cuped_ess(10, 1.0), float("inf"))
        self.assertAlmostEqual(ev.cuped_ess(100, 0.8), 100 / 0.36)
        with self.assertRaises(ValueError):
            ev.cuped_variance_ratio(1.2)
        with self.assertRaises(ValueError):
            ev.cuped_adjust([1.0, 2.0], [1.0], 0.0)

    def test_r530_balancing_in_cuped_terms(self):
        """R530's balanced book cut the weekend SD from 49.7 to 27.7 bp (A) and 106.1 to 35.9 (B): sd ratio 0.56 and
        0.34, so the equivalent control-variate correlation is 0.83 and 0.94, and the days fall to 31% and 11%."""
        for raw, bal, rho, days in ((49.7, 27.7, 0.830, 0.311), (106.1, 35.9, 0.941, 0.114)):
            self.assertAlmostEqual(math.sqrt(1 - (bal / raw) ** 2), rho, delta=0.002)
            self.assertAlmostEqual(ev.cuped_variance_ratio(rho), days, delta=0.005)

    def test_cuped_size_power_and_mutation(self):
        """With the control's true mean 0 the adjusted t test keeps size and gains power; with a wrong control mean
        (MUTATION: 0.3 sd off) the adjusted series is biased by exactly -theta d and the size check fails."""
        rng = np.random.default_rng(92)
        n_paths, n, rho = 20_000, 60, 0.8
        x = rng.normal(0, 1, (n_paths, n))
        e = rng.normal(0, 1, (n_paths, n))
        for mu in (0.0, 0.2):
            y = mu + rho * x + math.sqrt(1 - rho ** 2) * e
            adj = y - rho * (x - 0.0)
            t_raw = y.mean(1) / (y.std(1, ddof=1) / math.sqrt(n))
            t_adj = adj.mean(1) / (adj.std(1, ddof=1) / math.sqrt(n))
            if mu == 0.0:
                self.assertLessEqual(float(np.mean(t_adj >= 1.645)), 0.05 + size_tol(0.05, n_paths))
            else:
                self.assertGreater(float(np.mean(t_adj >= 1.645)), float(np.mean(t_raw >= 1.645)) + 0.2)
        y0 = rho * x + math.sqrt(1 - rho ** 2) * e
        wrong, th = ev.cuped_adjust(y0, x, 0.3, theta=rho)
        self.assertAlmostEqual(float(wrong.mean() - y0.mean()), rho * 0.3, delta=0.01)
        t_bad = wrong.mean(1) / (wrong.std(1, ddof=1) / math.sqrt(n))
        self.assertGreater(float(np.mean(t_bad >= 1.645)), 0.05 + size_tol(0.05, n_paths))

    def test_ess_ar1_and_autocorr(self):
        self.assertAlmostEqual(ev.ess_ar1(100, 0.0), 100.0)
        self.assertAlmostEqual(ev.ess_ar1(100, 0.5), 100 / 3)
        self.assertGreater(ev.ess_ar1(100, -0.3), 100.0)
        with self.assertRaises(ValueError):
            ev.ess_ar1(100, 1.0)
        rng = np.random.default_rng(93)
        n = 200_000
        for phi in (0.0, 0.4, -0.3):
            e = rng.normal(0, 1, n)
            x = np.empty(n)
            x[0] = e[0]
            for i in range(1, n):
                x[i] = phi * x[i - 1] + e[i]
            self.assertAlmostEqual(ev.ess_autocorr(x), ev.ess_ar1(n, phi), delta=0.10 * ev.ess_ar1(n, phi))
        with self.assertRaises(ValueError):
            ev.ess_autocorr(np.ones(50))

    def test_ess_matches_the_lab_long_run_sd(self):
        rng = np.random.default_rng(94)
        x = rng.normal(0, 1, 500)
        x[1:] += 0.3 * x[:-1]
        implied = len(x) * float(np.var(x)) / anytime.long_run_sd(x) ** 2
        self.assertAlmostEqual(ev.ess_autocorr(x), implied, places=9)

    def test_stratified_mean(self):
        rng = np.random.default_rng(95)
        wk = {"weekend": 2 / 7, "weekday": 5 / 7}
        n_paths = 3000
        err_s, err_r, ratio = [], [], []
        for _ in range(n_paths):
            strata = np.array(["weekend"] * 30 + ["weekday"] * 30)               # sample over-represents weekends
            y = np.where(strata == "weekend", rng.normal(1.0, 0.5, 60), rng.normal(0.0, 0.5, 60))
            m, se, vr = ev.stratified_mean(y, strata, wk)
            err_s.append(m - 2 / 7)
            err_r.append(y.mean() - 2 / 7)
            ratio.append(vr)
        self.assertAlmostEqual(float(np.mean(err_s)), 0.0, delta=0.01)             # unbiased for the population mean
        self.assertGreater(abs(float(np.mean(err_r))), 0.15)                       # the raw mean is not
        self.assertLess(float(np.mean(ratio)), 0.7)
        with self.assertRaises(ValueError):
            ev.stratified_mean(np.arange(10.0), np.array(list("aaaaabbbbb")), {"a": 0.4, "b": 0.4})
        with self.assertRaises(ValueError):
            ev.stratified_mean(np.arange(3.0), np.array(list("aab")), {"a": 0.5, "b": 0.5})


class Bayes(unittest.TestCase):
    def test_posterior_limits(self):
        m, s = ev.normal_posterior(2.0, 1.0, 0.0, 1e6)
        self.assertAlmostEqual(float(m), 2.0, places=5)
        self.assertAlmostEqual(s, 1.0, places=5)
        m, s = ev.normal_posterior(2.0, 1e6, 0.5, 1.0)
        self.assertAlmostEqual(float(m), 0.5, places=5)
        m, s = ev.normal_posterior(2.0, 1.0, 0.0, 1.0)
        self.assertAlmostEqual(float(m), 1.0)
        self.assertAlmostEqual(s, math.sqrt(0.5))
        with self.assertRaises(ValueError):
            ev.normal_posterior(0.0, 0.0, 0.0, 1.0)

    def test_credible_interval_and_predictive_calibration(self):
        """Draw the effect from the prior; the 90% credible interval covers 0.90 +- 0.005 and the mean predicted pass
        probability equals the realised pass frequency +- 0.005 (n = 300,000, seeded)."""
        rng = np.random.default_rng(101)
        n, pm, ps, sd, n1, n2, zf = 300_000, 0.10, 0.05, 1.0, 60, 150, 2.0
        theta = rng.normal(pm, ps, n)
        xbar = rng.normal(theta, sd / math.sqrt(n1))
        post_m, post_s = ev.normal_posterior(xbar, sd / math.sqrt(n1), pm, ps)
        cover = np.mean(np.abs(theta - post_m) <= 1.6448536 * post_s)
        self.assertAlmostEqual(float(cover), 0.90, delta=0.005)
        future = rng.normal(theta, sd / math.sqrt(n2 - n1))
        final_mean = (n1 * xbar + (n2 - n1) * future) / n2
        passed = final_mean >= zf * sd / math.sqrt(n2)
        pred = ev.predictive_pass_prob(xbar, n1, n2, sd, zf, pm, ps)
        self.assertAlmostEqual(float(pred.mean()), float(passed.mean()), delta=0.005)
        hi = pred > 0.5                                         # and it discriminates
        self.assertGreater(float(passed[hi].mean()), 0.5)
        self.assertLess(float(passed[~hi].mean()), 0.5)

    def test_mutation_wrong_prior_miscalibrates(self):
        """MUTATION: a prior twice too optimistic must fail the calibration check the true prior passes."""
        rng = np.random.default_rng(102)
        n, pm, ps, sd, n1, n2, zf = 200_000, 0.10, 0.05, 1.0, 60, 150, 2.0
        theta = rng.normal(pm, ps, n)
        xbar = rng.normal(theta, sd / math.sqrt(n1))
        future = rng.normal(theta, sd / math.sqrt(n2 - n1))
        passed = (n1 * xbar + (n2 - n1) * future) / n2 >= zf * sd / math.sqrt(n2)
        bad = ev.predictive_pass_prob(xbar, n1, n2, sd, zf, 2 * pm, ps)
        self.assertGreater(abs(float(bad.mean()) - float(passed.mean())), 0.15)
        with self.assertRaises(ValueError):
            ev.predictive_pass_prob(0.0, 100, 50, 1.0, 2.0, 0.0, 1.0)

    def test_prior_from_the_labs_decay_history(self):
        med, sd = ev.shrink_prior_from_ratios([0.00, 0.38, 0.52, 1.86, 0.50, 0.29, 0.76])   # R541's decision ratios
        self.assertAlmostEqual(med, 0.50)
        self.assertAlmostEqual(sd, 0.311, delta=0.001)
        med2, sd2 = ev.shrink_prior_from_ratios([0.00, 0.38, 0.52, 100.0, 0.50, 0.29, 0.76])  # one wild ratio
        self.assertAlmostEqual(sd2, sd, places=9)


class FrozenDesigns(unittest.TestCase):
    def test_inputs_reproduce_the_prereg_expectations(self):
        d = ev.FROZEN_DESIGNS["R551"]
        self.assertAlmostEqual(d["mu"] / d["sd"] * math.sqrt(361), 4.58, places=6)           # NW t 4.58 at 361 days
        self.assertAlmostEqual(ev.frozen_design_inputs("R551", 0.5)["mu"], d["mu"] / 2)
        d = ev.FROZEN_DESIGNS["R390"]
        self.assertAlmostEqual(d["mu"] / d["sd"] * math.sqrt(90), 2.1, delta=0.1)            # PREREG: expected t 2.1
        d = ev.frozen_design_inputs("R530", 0.5)
        self.assertAlmostEqual(d["mu"] / d["sd"] * math.sqrt(20), 2.5, delta=0.1)            # PREREG: about 2.5
        for nm, dd in ev.FROZEN_DESIGNS.items():
            self.assertEqual(len(dd["looks"]), len(dd["upper"]), nm)
            self.assertEqual(len(dd["looks"]), len(dd["lower"]), nm)

    def test_compare_methods_r551_half_effect(self):
        res = ev.compare_methods(ev.frozen_design_inputs("R551", 0.5), n_sims=3000, grid=601, seed=5)
        self.assertAlmostEqual(res["alpha_frozen"], 0.0381, delta=4e-4)
        rows = {r["method"]: r for r in res["rows"]}
        self.assertEqual(set(rows), {"frozen", "gs_obf_same", "gs_obf_step", "gs_pocock_step", "anytime",
                                     "pool_k2_rho-0.04", "pool_k2_rho+0.17", "pool_k2_rho+0.35"})
        for nm in ("frozen", "gs_obf_same", "gs_obf_step", "gs_pocock_step", "pool_k2_rho+0.17"):
            self.assertAlmostEqual(rows[nm]["alpha_h0"], res["alpha_frozen"], delta=1.5e-3, msg=nm)   # same guarantee
        self.assertLessEqual(rows["anytime"]["alpha_h0"], res["alpha_used"] + size_tol(res["alpha_used"], 3000))
        p = [rows[f"pool_k2_rho{r}"]["power"] for r in ("-0.04", "+0.17", "+0.35")]
        self.assertTrue(p[0] > p[1] > p[2] > rows["frozen"]["power"])                        # pooling helps, less if correlated
        self.assertGreater(rows["gs_obf_step"]["power"], rows["gs_pocock_step"]["power"])    # OBF keeps end power
        self.assertLess(rows["gs_pocock_step"]["expected_units"], rows["gs_obf_step"]["expected_units"])
        for r in rows.values():
            self.assertTrue(0.0 <= r["power"] <= 1.0)
            self.assertLessEqual(r["expected_units"], 365.0 + 1e-9)

    def test_compare_methods_full_effect_is_faster_than_half(self):
        full = {r["method"]: r for r in ev.compare_methods(ev.frozen_design_inputs("R551", 1.0), n_sims=3000, grid=601,
                                                           seed=6)["rows"]}
        half = {r["method"]: r for r in ev.compare_methods(ev.frozen_design_inputs("R551", 0.5), n_sims=3000, grid=601,
                                                           seed=6)["rows"]}
        for nm in full:
            self.assertLess(full[nm]["expected_units"], half[nm]["expected_units"], nm)
            self.assertGreater(full[nm]["power"], half[nm]["power"], nm)

    def test_union_of_spending_and_reserved_mixture_keeps_the_guarantee(self):
        """The protocol's 'plan plus extension': GS at 0.8 alpha on weekly looks and the mixture at 0.2 alpha daily,
        together at most alpha by the union bound, measured over 1,200 days."""
        a, n_paths, horizon = 0.0381, 12_000, 1200
        days = np.array(sorted(set(range(7, 366, 7)) | {365}), float)
        gs = ev.gs_boundaries(days / 365, 0.8 * a, "obf", grid=601)["upper"]
        mix = ev.mixture_z_boundary(np.arange(1, horizon + 1), 0.2 * a, ev.tune_mixture_rho(180, 0.2 * a))
        mix[:29] = np.inf
        comb = mix.copy()
        for d, b in zip(days, gs):
            comb[int(d) - 1] = min(comb[int(d) - 1], b)
        s = ev.simulate_sequential(0.0, 1.0, horizon, {"u": comb, "naive": np.full(horizon, 2.0)}, n_sims=n_paths,
                                   seed=111, chunk=1000)
        self.assertLessEqual(s["u"]["passed"].mean(), a + size_tol(a, n_paths))
        self.assertGreater(s["naive"]["passed"].mean(), 0.2)                                # MUTATION control


if __name__ == "__main__":
    unittest.main()
