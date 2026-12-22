"""Known-answer tests for scripts/truth_math.py (effective trials, shrinkage, calibration)."""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np
from scipy import stats as sps

_SPEC = importlib.util.spec_from_file_location(
    "truth_math", Path(__file__).resolve().parents[1] / "scripts" / "truth_math.py")
tm = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(tm)


def _blocks(sizes, rho_in=1.0):
    n = sum(sizes)
    C = np.zeros((n, n))
    i = 0
    for m in sizes:
        C[i:i + m, i:i + m] = rho_in
        i += m
    np.fill_diagonal(C, 1.0)
    return C


class ParticipationRatio(unittest.TestCase):
    def test_identity_gives_n(self):
        self.assertAlmostEqual(tm.participation_ratio(np.eye(7)), 7.0)

    def test_all_ones_gives_one(self):
        self.assertAlmostEqual(tm.participation_ratio(np.ones((5, 5))), 1.0)

    def test_equal_blocks_give_block_count(self):
        self.assertAlmostEqual(tm.participation_ratio(_blocks([4, 4, 4])), 3.0)

    def test_matches_eigenvalue_definition(self):
        rng = np.random.default_rng(3)
        C = np.corrcoef(rng.standard_normal((200, 6)), rowvar=False)
        lam = np.linalg.eigvalsh(C)
        self.assertAlmostEqual(tm.participation_ratio(C), lam.sum() ** 2 / (lam ** 2).sum(), places=10)


class Clustering(unittest.TestCase):
    def test_onc_recovers_synthetic_blocks(self):
        rng = np.random.default_rng(7)
        T, k, m = 1500, 4, 8
        f = rng.standard_normal((T, k))
        X = np.repeat(f, m, axis=1) + 0.5 * rng.standard_normal((T, k * m))
        C = np.corrcoef(X, rowvar=False)
        lab = tm.onc(C, n_init=3, seed=0)
        self.assertEqual(len(np.unique(lab)), k)
        for b in range(k):  # every block lands in one cluster, and blocks do not share one
            self.assertEqual(len(np.unique(lab[b * m:(b + 1) * m])), 1)
        self.assertEqual(len({lab[b * m] for b in range(k)}), k)

    def test_two_items_threshold_rule(self):
        self.assertEqual(tm.n_clusters(np.array([[1, 0.9], [0.9, 1]])), 1)
        self.assertEqual(tm.n_clusters(np.array([[1, 0.1], [0.1, 1]])), 2)

    def test_silhouette_of_separated_points(self):
        X = np.array([[0.0], [0.1], [10.0], [10.1]])
        s = tm.silhouette_samples(X, np.array([0, 0, 1, 1]))
        self.assertTrue(np.all(s > 0.98))


class Multiplicity(unittest.TestCase):
    def test_maxstat_count_inverts_iid_max(self):
        for n in (1, 10, 1000):
            q = sps.norm.ppf(0.95 ** (1 / n))
            self.assertAlmostEqual(tm.maxstat_count(q, 0.95), n, delta=1e-6 * n)
        q2 = sps.norm.ppf((1 + 0.95 ** (1 / 20)) / 2)
        self.assertAlmostEqual(tm.maxstat_count(q2, 0.95, sided=2), 20, delta=1e-6)

    def test_bonferroni_threshold(self):
        self.assertAlmostEqual(tm.bonferroni_t(1), 1.6448536, places=6)
        self.assertAlmostEqual(tm.bonferroni_t(9_786_570), 5.727, delta=0.001)

    def test_dsr_reproduces_r800_findings(self):
        # experiments/e_tsmom_long/FINDINGS.md:122: daily Sharpe 0.085, 2,556 days, N = 9,786,551 -> DSR 0.16
        self.assertAlmostEqual(tm.dsr_at(0.085, 2556, 9_786_551), 0.16, delta=0.005)

    def test_loglog_fit_and_band(self):
        N = np.array([2, 4, 8, 16, 32, 64])
        fit = tm.fit_loglog(N, 0.9 * N ** 0.5 * np.exp([0.1, -0.1, 0.1, -0.1, 0.1, -0.1]))
        self.assertAlmostEqual(fit["b"], 0.5, delta=0.05)
        c, lo, hi = tm.predict_loglog(fit, 1000)
        self.assertTrue(lo < c < hi <= 1000)


class Shrinkage(unittest.TestCase):
    def test_ratio_model_recovers_beta(self):
        rng = np.random.default_rng(11)
        n = 400
        is_ = rng.uniform(2, 10, n)
        se = rng.uniform(0.2, 1.0, n)
        oos = 0.3 * is_ + rng.normal(0, se) + rng.normal(0, 0.1 * is_)
        beta, tau = tm.fit_ratio(is_, oos, se)
        self.assertAlmostEqual(beta, 0.3, delta=0.03)
        self.assertAlmostEqual(tau, 0.1, delta=0.03)

    def test_ratio_model_without_heterogeneity(self):
        is_ = np.array([1.0, 2.0, 4.0])
        beta, tau = tm.fit_ratio(is_, 0.5 * is_, np.array([0.1, 0.1, 0.1]))
        self.assertAlmostEqual(beta, 0.5, places=6)
        self.assertEqual(tau, 0.0)

    def test_eiv_model_recovers_true_beta(self):
        rng = np.random.default_rng(5)
        n = 2000
        s = rng.uniform(0.5, 2.0, n)                  # in-sample standard errors (any units)
        theta = rng.normal(4.0, 1.5, n) * s           # true in-sample effects
        is_ = theta + rng.normal(0, 1, n) * s         # measured with error
        oos_se = 0.5 * s
        oos = 0.4 * theta + rng.normal(0, 1, n) * np.sqrt(oos_se ** 2 + (0.3 * s) ** 2)
        e = tm.fit_eiv(is_, s, oos, oos_se)
        self.assertAlmostEqual(e["beta"], 0.4, delta=0.05)
        self.assertAlmostEqual(e["mu"], 4.0, delta=0.15)
        self.assertAlmostEqual(e["omega"], 1.5, delta=0.15)

    def test_r509_conditional_reproduces_pending_power(self):
        # docs/reviews/pending_power_20261222.md: P(pass) 0.74 at 6.65 bp/day, 0.22 at half, sd 18, +1.19% seen
        self.assertAlmostEqual(tm.r509_conditional(6.65), 0.74, delta=0.01)
        self.assertAlmostEqual(tm.r509_conditional(3.325), 0.22, delta=0.01)


class Calibration(unittest.TestCase):
    def test_brier_by_hand(self):
        # (0.2-0)^2 + (0.7-1)^2 + (0.5-1)^2 = 0.04 + 0.09 + 0.25 = 0.38, over 3
        self.assertAlmostEqual(tm.brier([0.2, 0.7, 0.5], [0, 1, 1]), 0.38 / 3)

    def test_calibration_table_and_murphy(self):
        p = np.array([0.05, 0.05, 0.6, 0.6, 0.6, 0.9])
        o = np.array([0, 0, 1, 0, 1, 1])
        t = {r["bin"]: r for r in tm.calibration_table(p, o)}
        self.assertEqual(t["[0.0, 0.1)"]["n"], 2)
        self.assertAlmostEqual(t["[0.5, 0.7)"]["hit_rate"], 2 / 3)
        self.assertEqual(t["[0.7, 1.0)"]["hits"], 1)
        m = tm.murphy(p, o)
        self.assertAlmostEqual(m["uncertainty"], 0.25)
        # with one forecast value per bin the decomposition is exact
        self.assertAlmostEqual(m["reliability"] - m["resolution"] + m["uncertainty"], tm.brier(p, o))


if __name__ == "__main__":
    unittest.main()
