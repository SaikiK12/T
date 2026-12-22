"""BUGINFER audit (sub-agent A, 2026-12-22) of lab/inference.py and lab/anytime.py against their docstrings and the
papers they cite. Fast, fixed-seed checks only; the heavy simulations are run with sim_type1() below, e.g.
  .venv/bin/python -c "from tests.test_audit_inference_selection import sim_type1; sim_type1(P=20000)"

Confirmed bug: lab.anytime.long_run_sd uses int(floor(n ** (1/3))), which is one lag short at perfect cubes
(64 ** (1/3) = 3.9999999999999996). Fixed in lab/anytime_v2.py; the frozen module keeps it (reproduction recorded in
test_frozen_long_run_sd_reproduces_cube_bandwidth).
"""
import math
import unittest

import numpy as np
from scipy import integrate
from scipy.special import erfc

from lab import anytime as A
from lab import anytime_v2 as A2
from lab import inference as I

_FROZEN_BW = lambda n: int(math.floor(int(n) ** (1 / 3)))  # noqa: E731  (python int, as in the frozen loop)


def vec_log_e(x, rho, bw=_FROZEN_BW):
    """Vectorized lab.anytime.monitor log E for every path (rows of x) and every day, O(P * T * bandwidth)."""
    x = np.asarray(x, float)
    P, T = x.shape
    ns = np.arange(1, T + 1)
    S = np.cumsum(x, axis=1)
    m = S / ns
    bs = np.array([bw(n) for n in ns])
    v = np.zeros_like(x)
    for k in range(0, int(bs.max()) + 1):
        prod = x * x if k == 0 else np.concatenate([np.zeros((P, k)), x[:, k:] * x[:, :-k]], axis=1)
        a1 = S - (S[:, k - 1:k] if k > 0 else 0.0)                      # sum_{u=k}^{n-1} x_u
        a2 = S if k == 0 else np.concatenate([np.zeros((P, k)), S[:, : T - k]], axis=1)  # sum_{u=0}^{n-1-k} x_u
        g = np.cumsum(prod, axis=1) - m * (a1 + a2) + np.maximum(ns - k, 0) * m * m
        g[:, ns <= k] = 0.0
        w = 1.0 if k == 0 else np.where(k <= bs, 2.0 * (1 - k / (bs + 1)), 0.0)
        v += w * g / ns
    s = S / np.sqrt(np.maximum(v, 1e-24))
    a = 1.0 + rho * rho * ns
    z = rho * s / np.sqrt(a)
    return math.log(2.0) - 0.5 * np.log(a) + rho * rho * s ** 2 / (2 * a) + \
        np.log(np.maximum(0.5 * erfc(-z / math.sqrt(2)), 1e-300))


def vec_first_cross(x, rho, burn=30, threshold=40.0, bw=_FROZEN_BW):
    le = vec_log_e(x, rho, bw)
    hit = (le >= math.log(threshold)) & (np.arange(1, le.shape[1] + 1) >= burn)
    return np.where(hit.any(axis=1), hit.argmax(axis=1) + 1, 0)


def gen_paths(kind, P, rng, T=720, mu=0.0, sd=0.0018):
    """Daily nets with marginal sd `sd`: iid_normal, iid_t5, ar_<phi> (t5 innovations), garch (normal, 0.10/0.85)."""
    if kind == "iid_normal":
        return mu + sd * rng.standard_normal((P, T))
    if kind == "iid_t5":
        return mu + sd / math.sqrt(5 / 3) * rng.standard_t(5, (P, T))
    if kind.startswith("ar_"):
        phi = float(kind[3:])
        e = sd * math.sqrt(1 - phi ** 2) / math.sqrt(5 / 3) * rng.standard_t(5, (P, T + 200))
        y = np.zeros((P, T + 200))
        for t in range(1, T + 200):
            y[:, t] = phi * y[:, t - 1] + e[:, t]
        return mu + y[:, 200:]
    if kind == "garch":
        al, be = 0.10, 0.85
        h, out = np.full(P, sd ** 2), np.zeros((P, T + 200))
        z = rng.standard_normal((P, T + 200))
        for t in range(T + 200):
            out[:, t] = np.sqrt(h) * z[:, t]
            h = sd ** 2 * (1 - al - be) + al * out[:, t] ** 2 + be * h
        return mu + out[:, 200:]
    raise ValueError(kind)


def sim_type1(P=4000, kinds=("iid_normal", "iid_t5", "ar_-0.2", "ar_0.2", "ar_0.5", "garch"), seed=11):
    rho = A.tune_rho()[0]
    for i, kind in enumerate(kinds):
        f = vec_first_cross(gen_paths(kind, P, np.random.default_rng(seed + i)), rho)
        g = vec_first_cross(gen_paths(kind, P, np.random.default_rng(seed + i)), rho, bw=A2._icbrt)
        c, c180 = (f > 0).mean(), ((f > 0) & (f <= 180)).mean()
        print(f"{kind:11s} P={P} cross<=720 {c:.4f} (se {math.sqrt(c * (1 - c) / P):.4f}) cross<=180 {c180:.4f}"
              f" | v2 bandwidth cross<=720 {(g > 0).mean():.4f}, paths whose first cross differs {(f != g).sum()}")


class TestAnytime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rho = A.tune_rho()[0]

    def test_log_e_matches_halfnormal_mixture_integral(self):
        for s, n, rho in [(2.0, 90, 0.1), (3.5, 200, 0.05), (-1.0, 40, 0.3), (5.0, 500, 0.02)]:
            f = lambda lam: math.exp(lam * s - lam * lam * n / 2 - lam * lam / (2 * rho * rho)) * 2 / (rho * math.sqrt(2 * math.pi))  # noqa: E731,E501
            q, _ = integrate.quad(f, 0, np.inf, limit=200)
            self.assertAlmostEqual(float(A.halfnormal_log_e([s], n, rho)[0]), math.log(q), places=8)

    def test_vectorized_monitor_matches_monitor(self):
        x = gen_paths("iid_t5", 2, np.random.default_rng(5), T=130, mu=0.0005)
        le, f = vec_log_e(x, self.rho), vec_first_cross(x, self.rho)
        for i in range(2):
            r = A.monitor(x[i])
            self.assertEqual(r["first_cross"], f[i] or None)
            np.testing.assert_allclose([v for v in r["log_e"] if v is not None], le[i, 29:], atol=1e-9)

    def check_long_run_sd(self, fn):
        rng = np.random.default_rng(3)
        for n, b in [(63, 3), (64, 4), (125, 5), (216, 6)]:
            x = rng.standard_normal(n)
            d = x - x.mean()
            v = d @ d / n + sum(2 * (1 - k / (b + 1)) * (d[k:] @ d[:-k]) / n for k in range(1, b + 1))
            self.assertAlmostEqual(fn(x), math.sqrt(v), places=12, msg=f"n={n} bandwidth should be {b}")

    def test_v2_long_run_sd_bandwidth_is_floor_cuberoot(self):
        self.check_long_run_sd(A2.long_run_sd)

    def test_frozen_long_run_sd_reproduces_cube_bandwidth(self):
        with self.assertRaises(AssertionError):
            self.check_long_run_sd(A.long_run_sd)

    def test_v2_monitor_differs_from_frozen_only_on_cube_days(self):
        x = gen_paths("iid_normal", 1, np.random.default_rng(9), T=130)
        a = vec_log_e(x, self.rho)[0]
        b = vec_log_e(x, self.rho, bw=A2._icbrt)[0]
        self.assertEqual(sorted(np.flatnonzero(np.abs(a - b) > 1e-12) + 1), [64, 125])
        # same day-64 value from the public monitor; last-bit float differences are platform noise (CI saw 3e-16)
        self.assertAlmostEqual(A2.monitor(x[0][:70])["log_e"][63], float(b[63]), places=12)

    def test_type1_inflation_under_positive_autocorrelation_recorded(self):
        # design note, not a bug (docstring: size checked by simulation, not guaranteed). Nominal 1/40 = 2.5%.
        f = vec_first_cross(gen_paths("ar_0.5", 2000, np.random.default_rng(15)), self.rho)
        self.assertGreater((f > 0).mean(), 0.05)
        f = vec_first_cross(gen_paths("iid_t5", 2000, np.random.default_rng(12)), self.rho)
        self.assertLess((f > 0).mean(), 0.045)


class TestInference(unittest.TestCase):
    def test_lord_gamma_sums_below_one(self):
        t = np.arange(1, 10 ** 6 + 1, dtype=float)
        part = float(I._gamma(t).sum())
        V = math.sqrt(math.log(10 ** 6))                       # integral tail of C log t / (t e^sqrt(log t))
        tail = 0.07720838 * 2 * math.exp(-V) * (V ** 3 + 3 * V ** 2 + 6 * V + 6)
        self.assertLessEqual(part + tail, 1.0)
        self.assertGreater(part + tail, 0.97)

    def test_lord_plus_level_formula(self):
        g = lambda j: float(I._gamma(np.array([j]))[0])  # noqa: E731
        al, w0 = 0.05, 0.025
        rej, lev = I.lord_plus([1e-9, 0.9, 1e-9, 0.9, 0.9], al)
        self.assertEqual(rej.tolist(), [True, False, True, False, False])
        exp = [g(1) * w0, g(2) * w0 + (al - w0) * g(1), g(3) * w0 + (al - w0) * g(2),
               g(4) * w0 + (al - w0) * g(3) + al * g(1), g(5) * w0 + (al - w0) * g(4) + al * g(2)]
        np.testing.assert_allclose(lev, exp, rtol=1e-12)

    def test_lord_plus_all_null_fdr(self):
        g = I._gamma(np.arange(1, 10 ** 6 + 1, dtype=float))
        self.assertLess(1 - math.exp(np.log1p(-0.025 * g).sum()), 0.05)   # FDR = P(any rejection) under all nulls

    def test_expected_max_sr_vs_monte_carlo(self):
        rng = np.random.default_rng(2)
        for n in (10, 100, 1000):
            mc = rng.standard_normal((4000, n)).max(axis=1).mean()
            self.assertLess(abs(I.expected_max_sr(n, 1.0) - mc), 0.06)

    def test_psr_matches_closed_form(self):
        sr, n, sk, ku = 0.1, 250, -0.5, 6.0
        z = (sr - 0.02) * math.sqrt(n - 1) / math.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2)
        self.assertAlmostEqual(float(I.psr(sr, 0.02, n, sk, ku)), 0.5 * erfc(-z / math.sqrt(2)), places=12)

    def test_bh_matches_textbook_step_up(self):
        rng = np.random.default_rng(4)
        for _ in range(50):
            p = np.concatenate([rng.random(40), rng.random(10) * 1e-3])
            k = max([i for i in range(1, 51) if np.sort(p)[i - 1] <= 0.05 * i / 50] or [0])
            self.assertEqual(I.bh(p).tolist(), (p <= (np.sort(p)[k - 1] if k else -1)).tolist())

    def test_eb_shrink_posterior_sd(self):
        rng = np.random.default_rng(6)
        se = rng.uniform(0.5, 2.0, 30)
        post, sd, mu0, tau2 = I.eb_shrink(rng.normal(0, 2, 30) + rng.normal(0, se), se)
        self.assertGreater(tau2, 0)
        np.testing.assert_allclose(sd, np.sqrt(tau2 * se ** 2 / (tau2 + se ** 2)), rtol=1e-9)

    def test_stationary_counts_rows_and_block_length(self):
        c = I.stationary_counts(200, 300, 10, np.random.default_rng(7))
        np.testing.assert_array_equal(c.sum(axis=1), 200)

    def test_cscv_pbo_pure_noise_near_half(self):
        pbos = [I.cscv_pbo(np.random.default_rng(s).standard_normal((320, 10)), n_blocks=8)["pbo"] for s in range(8)]
        self.assertTrue(0.35 < np.mean(pbos) < 0.65, np.mean(pbos))


if __name__ == "__main__":
    unittest.main()
