"""Audit (BUGINFER-D): Newey-West inference, full-pipeline null and placebo helpers.

Fast and deterministic (fixed seeds, small simulations). The heavy size simulations are in the audit report.
"""
import unittest
from types import SimpleNamespace

import numpy as np

from lab import nulls, stats, stats_v2


def reference_nw(x, lag):
    """Textbook Newey-West (1987): Var(mean) = (1/n^2) sum over observed pairs (t, s) of w(|t-s|) z_t z_s,
    w(l) = 1 - l/(lag+1) for l <= lag, z = deviation from the mean of the observed days, calendar lags."""
    x = np.asarray(x, dtype=float)
    idx = np.flatnonzero(~np.isnan(x))
    n = len(idx)
    mu = x[idx].mean()
    z = x[idx] - mu
    lagm = np.abs(idx[:, None] - idx[None, :])
    w = np.where(lagm <= lag, 1.0 - lagm / (lag + 1.0), 0.0)
    return n, mu, mu / (np.sqrt(z @ w @ z) / n)


def overlap_panel(rng, reps, n, h):
    """Null: iid N(0, 1) daily returns, x[d] = sum of the next h daily returns (overlapping, mean 0)."""
    e = rng.standard_normal((reps, n + h))
    cs = np.concatenate([np.zeros((reps, 1)), e.cumsum(1)], 1)
    return cs[:, h + 1:n + h + 1] - cs[:, 1:n + 1]


def check_overlap_size(tc, fn):
    """Two-sided 5% size of fn(x, lag=h) on the overlapping-horizon null, h = 7, n = 547 (the validation gate n).
    A size-correct t must reject at most 7.5% (Monte-Carlo sd 0.5% at 2000 replicas)."""
    rng = np.random.default_rng(20261222)
    x = overlap_panel(rng, 2000, 547, 7)
    t = np.array([fn(row, 7)[2] for row in x])
    rate = float(np.mean(np.abs(t) >= 1.959964))
    tc.assertGreater(rate, 0.03)
    tc.assertLess(rate, 0.075, f"two-sided 5% test rejects {rate:.3f}")


class TestNeweyWestReference(unittest.TestCase):
    def test_parity_with_textbook_reference_on_gappy_data(self):
        rng = np.random.default_rng(1)
        for gap in (0.0, 0.3, 0.7):
            for lag in (0, 1, 3, 7, 30):
                x = rng.standard_normal(400) * 0.02 + 0.001
                x[rng.random(400) < gap] = np.nan
                n, mu, t = stats.newey_west_t(x, lag)
                rn, rmu, rt = reference_nw(x, lag)
                self.assertEqual(n, rn)
                self.assertAlmostEqual(mu, rmu, places=14)
                self.assertAlmostEqual(t, rt, places=9)

    def test_edge_cases(self):
        f = stats.newey_west_t
        for x in ([], [np.nan] * 5, [0.1]):
            self.assertTrue(np.isnan(f(x, 3)[2]))
        self.assertTrue(np.isnan(f([0.01] * 50, 5)[2]))           # constant series
        self.assertTrue(np.isnan(f([0.01, np.nan] * 25, 5)[2]))   # constant with gaps
        with np.errstate(invalid="ignore"):
            self.assertTrue(np.isnan(f([1.0, np.inf, 0.5], 1)[2]))    # inf: mean inf, t undefined
        self.assertEqual(f([0.1, -0.2, 0.3, 0.05], 0)[2], f([0.1, -0.2, 0.3, 0.05], -2)[2])  # negative lag = 0


class TestOverlapSize(unittest.TestCase):
    def test_v2_overlap_t_is_size_correct(self):
        check_overlap_size(self, stats_v2.newey_west_t_overlap)

    def test_frozen_newey_west_t_reproduces_overlap_oversize(self):
        with self.assertRaises(AssertionError):
            check_overlap_size(self, stats.newey_west_t)

    def test_v2_matches_conventions(self):
        f = stats_v2.newey_west_t_overlap
        rng = np.random.default_rng(3)
        x = rng.standard_normal(300)
        x[rng.random(300) < 0.3] = np.nan
        self.assertEqual(f(x, 1), stats.newey_west_t(x, 0))      # h = 1: no overlap, iid variance
        for bad in ([], [np.nan], [0.2], [0.01] * 40, [1.0, np.inf]):
            self.assertTrue(np.isnan(f(bad, 7)[2]))
        n, mu, t = f(x, 7)
        self.assertEqual((n, mu), stats.newey_west_t(x, 7)[:2])


class TestNulls(unittest.TestCase):
    def test_search_verdict_size_is_3_95_over_61_not_5pct(self):
        # Exchangeable continuous counts: real > np.quantile(60 nulls, 0.95) when its rank is 59..61 of 61, and in
        # 95% of the rank-58 cases -> size (3 + 0.95)/61 = 6.48%. Documented rule, recorded as a design note.
        rng = np.random.default_rng(5)
        v = rng.standard_normal((20000, 61))
        q = np.quantile(v[:, 1:], 0.95, axis=1)
        size = float(np.mean(v[:, 0] > q))
        self.assertAlmostEqual(size, 3.95 / 61, delta=0.006)
        self.assertEqual(nulls.search_verdict(5, [0] * 57 + [4, 5, 6])[0], "SIGNAL")  # 4 nulls >= 5 is not 5%

    def test_familywise_p_strict_lt_is_size_correct_with_60_nulls(self):
        rng = np.random.default_rng(6)
        v = rng.standard_normal((20000, 61))
        p = np.array([nulls.familywise_p(r[0], r[1:]) for r in v])
        self.assertAlmostEqual(float(np.mean(p < 0.05)), 3 / 61, delta=0.005)   # = rank rule (1 + k)/61 <= 0.05
        self.assertAlmostEqual(float(np.mean(p <= 0.05)), 4 / 61, delta=0.006)  # <= would be 6.6%
        self.assertEqual(nulls.familywise_p(9.0, [1.0] * 60), 0.0)              # no +1: p can be 0

    def test_null_shifts_range_and_edge(self):
        s = nulls.null_shifts(2100, 500, 1)
        self.assertEqual(s[0], 0)
        self.assertTrue(all(180 <= v < 1920 for v in s[1:]))
        self.assertEqual(set(nulls.null_shifts(361, 20, 1)[1:]), {180})        # degenerate: one shift only
        with self.assertRaises(ValueError):
            nulls.null_shifts(360, 5, 1)


class TestSearchHelpers(unittest.TestCase):
    def test_era_nw_parity_with_stats_gap_free(self):
        from lab import search
        rng = np.random.default_rng(7)
        d = rng.standard_normal((4, 600)) * 0.01 + 0.0005
        edges = np.array([0, 180, 365, 600])
        for lag in (1, 3, 10):
            mean, tst = search.era_nw(d, edges, lag)
            for r in range(4):
                for e in range(3):
                    n, mu, t = stats.newey_west_t(d[r, edges[e]:edges[e + 1]], lag)
                    self.assertAlmostEqual(mean[r, e], mu, places=12)
                    self.assertAlmostEqual(tst[r, e], t, places=8)

    def test_shifted_returns(self):
        from lab import search
        ret = np.arange(40, dtype=float).reshape(20, 2)
        elig = np.ones((20, 2), bool)
        u = SimpleNamespace(ret=ret, elig=elig)
        out = search.shifted_returns(u, 3, 12)
        np.testing.assert_array_equal(out[:12], np.roll(ret[:12], -3, axis=0))
        self.assertTrue(np.isnan(out[12:]).all())
        self.assertIs(u.elig, elig)
        self.assertTrue(elig.all())
        np.testing.assert_array_equal(u.ret, np.arange(40, dtype=float).reshape(20, 2))  # input untouched

    def test_empirical_fdr_formula(self):
        from lab import search
        grid = np.array([2.0, 3.0, 9.0])
        real = np.array([2.5, 3.5, 4.0, 1.0])
        nullp = [np.array([2.1, 3.1]), np.array([2.2])]
        g, fdr, cnt = search.empirical_fdr(real, nullp, grid)
        np.testing.assert_array_equal(cnt, [3, 2, 0])
        self.assertAlmostEqual(fdr[0], 1.5 / 3)
        self.assertAlmostEqual(fdr[1], 0.5 / 2)
        self.assertTrue(np.isnan(fdr[2]))


if __name__ == "__main__":
    unittest.main()
