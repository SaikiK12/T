import math
import unittest

import numpy as np

from lab import formulas as f


class Spreads(unittest.TestCase):
    def test_roll_recovers_bounce(self):
        rng = np.random.default_rng(1)
        s = 0.004
        p = 100 * (1 + s / 2 * rng.choice([-1, 1], 20000))
        self.assertAlmostEqual(f.roll_spread(p), s, delta=0.0003)

    def test_corwin_schultz_exact_without_volatility(self):
        s = 0.01
        h = np.full(50, 100 * (1 + s / 2))
        l = np.full(50, 100 * (1 - s / 2))
        self.assertTrue(np.allclose(f.corwin_schultz(h, l), s))

    def test_abdi_ranaldo_bounce(self):
        rng = np.random.default_rng(2)
        s = 0.01
        q = rng.choice([-1, 1], 5000)
        c = 100 * (1 + s / 2 * q)
        h, l = np.full(5000, 100 * (1 + s / 2)), np.full(5000, 100 * (1 - s / 2))
        self.assertAlmostEqual(f.abdi_ranaldo(c, h, l), s, delta=0.0005)


class Volatility(unittest.TestCase):
    @staticmethod
    def bars(sigma, n=3000, steps=200, seed=3):
        rng = np.random.default_rng(seed)
        o, h, l, c = [], [], [], []
        p = 100.0
        for _ in range(n):
            path = p * np.exp(np.cumsum(rng.normal(0, sigma / math.sqrt(steps), steps)))
            o.append(p), h.append(max(p, path.max())), l.append(min(p, path.min())), c.append(path[-1])
            p = path[-1]
        return map(np.array, (o, h, l, c))

    def test_range_estimators_near_truth(self):
        sigma = 0.02
        o, h, l, c = self.bars(sigma)
        for est in (f.parkinson(h, l), f.garman_klass(o, h, l, c), f.rogers_satchell(o, h, l, c),
                    f.yang_zhang(o, h, l, c)):
            self.assertAlmostEqual(math.sqrt(est), sigma, delta=0.0015)

    def test_garch_recovers_parameters(self):
        rng = np.random.default_rng(4)
        om, a, b = 1e-6, 0.08, 0.90
        r = np.empty(6000)
        s2 = om / (1 - a - b)
        for t in range(len(r)):
            r[t] = math.sqrt(s2) * rng.standard_normal()
            s2 = om + a * r[t] ** 2 + b * s2
        fit = f.garch11_fit(r)
        self.assertAlmostEqual(fit["alpha"], a, delta=0.03)
        self.assertAlmostEqual(fit["beta"], b, delta=0.04)
        fc = f.garch11_forecast(fit, r[-1], fit["uncond_var"], h=1000)
        self.assertAlmostEqual(fc, fit["uncond_var"], delta=fit["uncond_var"] * 0.05)


class Impact(unittest.TestCase):
    def test_kyle_lambda(self):
        rng = np.random.default_rng(5)
        q = rng.normal(0, 1000, 5000)
        dp = 2e-6 * q + rng.normal(0, 1e-3, 5000)
        lam, t = f.kyle_lambda(dp, q)
        self.assertAlmostEqual(lam, 2e-6, delta=2e-7)
        self.assertGreater(t, 10)

    def test_sqrt_impact(self):
        self.assertAlmostEqual(f.sqrt_impact(1e6, 1e8, 0.02, 1.0), 0.002)


class Covariance(unittest.TestCase):
    def test_ledoit_wolf_matches_sklearn(self):
        from sklearn.covariance import LedoitWolf
        X = np.random.default_rng(6).normal(size=(60, 10))
        cov, d = f.ledoit_wolf(X)
        sk = LedoitWolf().fit(X)
        self.assertTrue(np.allclose(cov, sk.covariance_, atol=1e-10))
        self.assertAlmostEqual(d, sk.shrinkage_, places=10)

    def test_hayashi_yoshida_equals_realized_cov_when_synchronous(self):
        rng = np.random.default_rng(7)
        t = np.arange(200.0)
        x, y = np.cumsum(rng.normal(size=200)), np.cumsum(rng.normal(size=200))
        self.assertAlmostEqual(f.hayashi_yoshida(t, x, t, y), float(np.sum(np.diff(x) * np.diff(y))))


class Testing(unittest.TestCase):
    def test_hlz_and_bonferroni(self):
        self.assertFalse(f.hlz_pass(2.95))
        self.assertTrue(f.hlz_pass(3.48))
        self.assertAlmostEqual(f.bonferroni_t(1, 0.05), 1.959964, places=5)
        self.assertGreater(f.bonferroni_t(1000), 4.0)

    def test_romano_wolf_flags_only_the_real_effect(self):
        rng = np.random.default_rng(8)
        boot = rng.normal(size=(2000, 5))
        p = f.romano_wolf([6.0, 0.5, 0.2, -0.3, 1.0], boot)
        self.assertLess(p[0], 0.01)
        self.assertTrue(all(p[i] > 0.2 for i in range(1, 5)))

    def test_cpcv_splits(self):
        splits = list(f.cpcv_splits(60, n_groups=6, k_test=2, embargo=3))
        self.assertEqual(len(splits), 15)
        for train, test in splits:
            self.assertFalse(set(train) & set(test))
            self.assertEqual(len(test), 20)


if __name__ == "__main__":
    unittest.main()
