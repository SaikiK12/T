"""Known-answer tests for lab/indexgap.py (INDEXGAP, experiments/x_indexgap_v1). Hand-computed cases for units and signs."""
import math
import unittest

import numpy as np

from lab import indexgap as ig


class TestIndexGap(unittest.TestCase):
    def test_identity_and_signs(self):
        # index 1% above G, perp on G: premium -1% = -100 bp, all of it from the index term (H-INDEX)
        p, a, c = ig.terms([100.0], [101.0], [100.0])
        self.assertAlmostEqual(p[0], 1e4 * math.log(100 / 101), 9)
        self.assertAlmostEqual(a[0], 0.0, 12)
        self.assertAlmostEqual(c[0], p[0], 9)
        # perp 1% below G, index on G: the same premium, all of it from the perp term (H-FLOW)
        p, a, c = ig.terms([99.0], [100.0], [100.0])
        self.assertAlmostEqual(c[0], 0.0, 12)
        self.assertAlmostEqual(a[0], p[0], 9)
        self.assertAlmostEqual(p[0], -100.503358535, 6)

    def test_identity_random(self):
        rng = np.random.default_rng(1)
        m, i, g = (1 + 0.01 * rng.standard_normal(50) for _ in range(3))
        p, a, c = ig.terms(m, i, g)
        self.assertLess(np.abs(p - a - c).max(), 1e-9)

    def test_pow10(self):
        self.assertEqual(ig.pow10_factor([0.00001], [0.01]), 0.001)   # HL kPEPE quotes 1000 PEPE
        self.assertEqual(ig.pow10_factor([1.02, 0.99], [1.0, 1.0]), 1.0)

    def test_var_share(self):
        pbar = np.array([-1.0, -3.0, -5.0, 1.0])
        self.assertAlmostEqual(ig.var_share(pbar, pbar), 1.0, 12)          # index term = premium
        self.assertAlmostEqual(ig.var_share(pbar, 0 * pbar + 2), 0.0, 12)  # constant index term carries no variance
        self.assertAlmostEqual(ig.var_share(pbar, 0.25 * pbar), 0.25, 12)
        self.assertAlmostEqual(ig.level_share(pbar, 0.25 * pbar + 0.5), 0.25 + 0.5 / -2.0, 12)

    def test_boot(self):
        pbar = np.linspace(-5, 1, 40)
        lo, hi, sd = ig.boot(pbar, 0.6 * pbar, n=200)
        self.assertAlmostEqual(lo, 0.6, 9)
        self.assertAlmostEqual(hi, 0.6, 9)

    def test_classify(self):
        self.assertEqual(ig.classify(-4.0, -2.0), "index")    # half of the discount from the index: index-driven
        self.assertEqual(ig.classify(-4.0, -1.9), "flow")
        self.assertEqual(ig.classify(-4.0, 1.0), "flow")      # index below G: the perp carries more than all of it
        self.assertEqual(ig.classify(0.5, -1.0), "unclassified")

    def test_funding_units(self):
        # premium -2.5 bp: hourly rate -2.5/8 bp, 24 hours -> -7.5 bp/day paid by longs (longs receive 7.5)
        self.assertAlmostEqual(ig.funding_bp_day(-2.5), -7.5, 12)


if __name__ == "__main__":
    unittest.main()
