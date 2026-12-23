"""Known-answer tests for lab/hawkes.py (lane x_cascade_v1, R870; docs/reviews/cascade_20261223.md)."""
import math
import unittest

import numpy as np
from scipy.integrate import quad

from lab import hawkes as hk


class LikelihoodHandCase(unittest.TestCase):
    def test_exp_two_events_by_hand(self):
        # events 1, 2 on [0, 3]; mu 0.5, n 0.5, beta 1 (alpha 0.5):
        # lambda(1) = 0.5, lambda(2) = 0.5 + 0.5 e^-1; compensator 1.5 + 0.5 ((1 - e^-2) + (1 - e^-1))
        lam2 = 0.5 + 0.5 * math.exp(-1)
        hand = math.log(0.5) + math.log(lam2) - 1.5 - 0.5 * ((1 - math.exp(-2)) + (1 - math.exp(-1)))
        self.assertAlmostEqual(hand, -3.321425, places=5)
        self.assertAlmostEqual(hk.exp_loglik([1.0, 2.0], 3.0, 0.5, 0.5, 1.0), hand, places=10)

    def test_exp_matches_numerical_integral(self):
        t, T, mu, n, beta = np.array([0.3, 0.9, 1.0, 2.5, 4.0]), 5.0, 0.4, 0.6, 2.0
        lam = lambda s: mu + sum(n * beta * math.exp(-beta * (s - ti)) for ti in t if ti < s)  # noqa: E731
        brute = sum(math.log(lam(ti)) for ti in t) - quad(lam, 0, T, points=list(t), limit=200)[0]
        self.assertAlmostEqual(hk.exp_loglik(t, T, mu, n, beta), brute, places=8)

    def test_power_law_matches_numerical_integral(self):
        t, T, mu, n, eps, tau0 = np.array([0.2, 0.5, 1.7, 3.0]), 4.0, 0.3, 0.7, 0.8, 0.5
        c = n * eps * tau0 ** eps
        lam = lambda s: mu + sum(c * (s - ti + tau0) ** (-1 - eps) for ti in t if ti < s)  # noqa: E731
        brute = sum(math.log(lam(ti)) for ti in t) - quad(lam, 0, T, points=list(t), limit=200)[0]
        self.assertAlmostEqual(hk.pl_loglik(t, T, mu, n, eps, tau0), brute, places=8)

    def test_poisson_limit(self):
        # n -> 0: log L = N log mu - mu T
        t = np.array([1.0, 4.0, 7.0])
        self.assertAlmostEqual(hk.exp_loglik(t, 10.0, 0.3, 0.0, 1.0), 3 * math.log(0.3) - 3.0, places=12)


class Recovery(unittest.TestCase):
    def test_exp_recovers_n_within_ci(self):
        rng = np.random.default_rng(20261223)
        hits, est = 0, []
        for _ in range(40):
            t = hk.simulate(0.5, 0.6, 4000.0, rng, kernel="exp", beta=2.0)
            f = hk.fit_exp(t, 4000.0)
            est.append(f["n"])
            hits += abs(f["n"] - 0.6) <= 1.96 * f["se_n"]
        self.assertAlmostEqual(float(np.mean(est)), 0.6, delta=0.02)
        self.assertGreaterEqual(hits, 34)          # 95% CI coverage: >= 85% of 40 runs

    def test_power_law_recovers_n_within_ci(self):
        rng = np.random.default_rng(7)
        hits, est = 0, []
        for _ in range(8):
            t = hk.simulate(0.5, 0.5, 600.0, rng, kernel="pl", eps=1.0, tau0=0.5)
            f = hk.fit_pl(t, 600.0)
            est.append(f["n"])
            hits += abs(f["n"] - 0.5) <= 1.96 * f["se_n"]
        self.assertAlmostEqual(float(np.mean(est)), 0.5, delta=0.08)
        self.assertGreaterEqual(hits, 6)

    def test_count_estimator(self):
        rng = np.random.default_rng(3)
        t = hk.simulate(1.0, 0.5, 200000.0, rng, kernel="exp", beta=5.0)
        counts = np.bincount((t // 50.0).astype(int), minlength=4000)
        self.assertAlmostEqual(hk.count_branching(counts), 0.5, delta=0.05)
        self.assertEqual(hk.count_branching(rng.poisson(5.0, 4000)), 0.0)  # Poisson: not over-dispersed


class ClusteredLogit(unittest.TestCase):
    def test_recovers_coefficients(self):
        rng = np.random.default_rng(11)
        X = np.column_stack([np.ones(40000), rng.normal(size=40000)])
        y = rng.uniform(size=40000) < 1 / (1 + np.exp(-(X @ np.array([-2.0, 0.8]))))
        r = hk.logit_cluster(y, X, np.arange(40000))
        self.assertTrue(np.all(np.abs(r["b"] - [-2.0, 0.8]) < 3 * r["se"]))

    def test_duplicated_rows_keep_clustered_se(self):
        # m copies of each row in the same cluster: the naive SE shrinks by sqrt(m), the clustered SE does not move
        rng = np.random.default_rng(5)
        X = np.column_stack([np.ones(2000), rng.normal(size=2000)])
        y = (rng.uniform(size=2000) < 0.3).astype(float)
        g = np.arange(2000)
        a = hk.logit_cluster(y, X, g)
        b = hk.logit_cluster(np.tile(y, 3), np.tile(X, (3, 1)), np.tile(g, 3))
        np.testing.assert_allclose(b["b"], a["b"], rtol=1e-8)
        np.testing.assert_allclose(b["se"], a["se"], rtol=1e-8)
        np.testing.assert_allclose(b["se_naive"], a["se_naive"] / math.sqrt(3), rtol=1e-8)


if __name__ == "__main__":
    unittest.main()
