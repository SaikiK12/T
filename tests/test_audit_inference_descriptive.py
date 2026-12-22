"""Audit (unit BUGINFER, sub-agent B): inference and descriptive helpers checked against textbook formulas.

Each test uses a small fixed-seed case and an independent reference implementation (scipy or a direct formula).
"""
import math
import unittest

import numpy as np
from scipy import stats as sps

from lab import dependent_null, engine, policy


def _spearman_rows(A, B):
    return np.array([sps.spearmanr(a, b)[0] for a, b in zip(A, B)])


def _inactive_panel(seed=1, D=900, N=60):
    """Half the strategies never fire (exact zero returns); the other half are iid noise. No skill anywhere."""
    R = np.random.default_rng(seed).normal(0, 0.01, (D, N))
    R[:, : N // 2] = 0.0
    return R


class PersistenceTies(unittest.TestCase):
    """policy._row_ranks broke ties by argsort order. Inactive strategies (zero return) tie in both the trailing and
    the forward window, so index-order tie-breaking gave them identical ranks in both and inflated the rank IC."""

    def test_row_ranks_ties_get_average_rank(self):
        r = policy._row_ranks(np.array([[0.0, 0.0, 0.0, 1.0], [2.0, -1.0, 2.0, 0.0]]))
        np.testing.assert_allclose(r, [[1.0, 1.0, 1.0, 3.0], [2.5, 0.0, 2.5, 1.0]])

    def test_persistence_ic_matches_spearman_with_inactive_strategies(self):
        R = _inactive_panel()
        L, H, start = 60, 20, 310
        for gap in (0, 250):
            mean, se = policy.trailing_moments(R, L)
            c1, _ = policy._cum(R)
            dates = np.arange(max(start, L + gap), len(R) - H + 1, H)
            ref = _spearman_rows((mean / se)[dates - gap], (c1[dates + H] - c1[dates]) / H)
            ic, ics = policy.persistence_ic(R, L, H, gap, start=start)
            np.testing.assert_allclose(ics, ref, atol=1e-12)
            self.assertLess(abs(ic), 0.1)           # argsort ties gave 0.127 (gap 0) and 0.107 (gap 250) here


class TrailingAndPolicy(unittest.TestCase):
    def test_trailing_moments_window_and_ddof(self):
        R = np.random.default_rng(2).normal(size=(40, 3))
        mean, se = policy.trailing_moments(R, 10)
        self.assertTrue(np.isnan(mean[:10]).all())
        for t in (10, 25, 39):
            w = R[t - 10:t]
            np.testing.assert_allclose(mean[t], w.mean(0), atol=1e-12)
            np.testing.assert_allclose(se[t], w.std(0, ddof=1) / math.sqrt(10), atol=1e-12)

    def test_rolling_t_row_uses_days_through_t(self):
        R = np.random.default_rng(3).normal(size=(50, 2))
        t_roll = policy.rolling_t(R, 12)
        for t in (11, 30, 49):
            w = R[t - 11:t + 1]
            np.testing.assert_allclose(t_roll[t], w.mean(0) / (w.std(0, ddof=1) / math.sqrt(12)), atol=1e-10)

    def test_random_baseline_swaps_as_many_as_policy(self):
        R = np.random.default_rng(4).normal(0, 0.01, (300, 30))
        days, chosen = policy._sets(R, 60, 5, 7, True, 0)
        cost_pol = (policy._apply(R, days, chosen, 7, 5, 0.0) - policy._apply(R, days, chosen, 7, 5, 1.0))[days]
        swaps_pol = [5] + [len(set(b) - set(a)) for a, b in zip(chosen[:-1], chosen[1:])]
        np.testing.assert_allclose(cost_pol, [s * (1 if i == 0 else 2) / 5 for i, s in enumerate(swaps_pol)])
        self.assertGreater(sum(swaps_pol[1:]), 0)
        r1 = policy.random_policies(R, (days, chosen), 7, 1.0, n_rep=5, rng=np.random.default_rng(9))
        r0 = policy.random_policies(R, (days, chosen), 7, 0.0, n_rep=5, rng=np.random.default_rng(9))
        for a, b in zip(r0, r1):   # same rng stream, so the charged cost per rebalance day must equal the policy's
            np.testing.assert_allclose((a - b)[days], cost_pol, atol=1e-12)

    def test_nw_t_matches_textbook_bartlett(self):
        x = np.random.default_rng(5).normal(0.1, 1, 200)
        lag = 7
        e = x - x.mean()
        lrv = e @ e / 200 + 2 * sum((1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / 200 for k in range(1, lag + 1))
        self.assertAlmostEqual(engine.nw_t(x, lag), x.mean() / math.sqrt(lrv / 200), places=10)


class TearsheetConstant(unittest.TestCase):
    def test_constant_stream_has_no_sharpe(self):
        # 0.01 repeated has a float sd of ~1e-19, not 0, so the sd > 0 guards passed and Sharpe came out ~1e17
        m = __import__("lab.tearsheet", fromlist=["metrics"]).metrics([0.01] * 100)
        for k in ("sharpe", "t", "t_nw", "kelly", "sharpe_ac", "psr"):
            self.assertIsNone(m[k], k)
        self.assertAlmostEqual(m["ann_vol"], 0.0)
        curve = __import__("lab.tearsheet", fromlist=["tearsheet"]).tearsheet([0.01] * 100, window=90)["curve"]
        self.assertIsNone(curve[-1]["rolling_sharpe"])


class DependentNull(unittest.TestCase):
    def test_obm_matches_meketon_schmeiser(self):
        n = dependent_null.N
        x = np.random.default_rng(6).normal(size=(n, dependent_null.FAMILY))
        for b in dependent_null.BLOCKS:
            got = dependent_null.obm(x, np.arange(n), block=b)
            bm = np.array([x[j:j + b].mean(0) for j in range(n - b + 1)])     # n - b + 1 overlapping batches
            v = n * b / ((n - b + 1) * (n - b)) * ((bm - x.mean(0)) ** 2).sum(0)   # variance parameter sigma^2
            np.testing.assert_allclose(np.square(got["se"]), v / n, rtol=1e-10)

    def test_tolerance_order_identity(self):
        out = dependent_null.tolerance_order(500)
        k, m = out["order"], 500
        self.assertAlmostEqual(out["tail_probability"], sps.binom.sf(k - 1, m, 0.95), places=12)
        self.assertAlmostEqual(out["tail_probability"], sps.beta.cdf(0.95, k, m - k + 1), places=10)
        self.assertGreater(sps.binom.sf(k - 2, m, 0.95), out["cell_error_budget"])   # smallest admissible k

    def test_binomial_interval_is_clopper_pearson(self):
        for s, n in ((0, 50), (3, 50), (50, 50), (17, 400)):
            lo, hi = dependent_null.binomial_interval(s, n, comparisons=40)
            a = 0.05 / 80
            self.assertAlmostEqual(lo, 0.0 if s == 0 else sps.beta.ppf(a, s, n - s + 1), places=10)
            self.assertAlmostEqual(hi, 1.0 if s == n else sps.beta.ppf(1 - a, s + 1, n - s), places=10)


if __name__ == "__main__":
    unittest.main()
