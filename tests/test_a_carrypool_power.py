"""Known-answer tests for scripts/a_carrypool_power.py: the cut, the pooling and the effective-pairs formulas."""
import math
import unittest

import numpy as np
import pandas as pd

from scripts import a_carrypool_power as cp


class Cut(unittest.TestCase):
    def test_cut_is_2026_10_22_utc(self):
        self.assertEqual(pd.Timestamp(cp.CUT_MS, unit="ms", tz="UTC"), pd.Timestamp("2026-10-22", tz="UTC"))


class Pooling(unittest.TestCase):
    def series(self, rows):
        return pd.DataFrame(rows, columns=["date", "net1_bp"])

    def test_common_and_available_pooling(self):
        s = {("a", "x"): self.series([("d1", 2.0), ("d2", 4.0), ("d3", 6.0)]),
             ("b", "x"): self.series([("d2", 0.0), ("d3", 2.0)])}
        common, w = cp.pooled(s, [("a", "x"), ("b", "x")], "common")
        self.assertEqual(list(common.index), ["d2", "d3"])           # only the days both pairs are booked
        self.assertEqual(common.tolist(), [2.0, 4.0])                # (4+0)/2, (6+2)/2
        avail, _ = cp.pooled(s, [("a", "x"), ("b", "x")], "available")
        self.assertEqual(avail.tolist(), [2.0, 2.0, 4.0])            # d1 has one pair: its own value


class EffectivePairs(unittest.TestCase):
    def test_independent_pairs_count_fully(self):
        rng = np.random.default_rng(3)
        w = pd.DataFrame(rng.standard_normal((4000, 4)), columns=list("abcd"))
        out = cp.n_eff(w)
        self.assertAlmostEqual(out["daily_mean_corr"], 0.0, delta=0.03)
        self.assertAlmostEqual(out["daily_neff_formula"], 4.0, delta=0.4)
        self.assertAlmostEqual(out["daily_neff_var"], 4.0, delta=0.4)

    def test_identical_pairs_count_once(self):
        x = np.random.default_rng(4).standard_normal(500)
        w = pd.DataFrame({"a": x, "b": x, "c": x})
        out = cp.n_eff(w)
        self.assertAlmostEqual(out["daily_mean_corr"], 1.0, places=12)
        self.assertAlmostEqual(out["daily_neff_formula"], 1.0, places=12)
        self.assertAlmostEqual(out["daily_neff_var"], 1.0, places=12)

    def test_equicorrelated_formula(self):
        # N / (1 + (N - 1) rho) with N = 5, rho = 0.25 is 5 / 2 = 2.5
        rng = np.random.default_rng(5)
        common = rng.standard_normal(20000)
        w = pd.DataFrame({k: 0.5 * common + math.sqrt(0.75) * rng.standard_normal(20000) for k in "abcde"})
        out = cp.n_eff(w)
        self.assertAlmostEqual(out["daily_mean_corr"], 0.25, delta=0.02)
        self.assertAlmostEqual(out["daily_neff_formula"], 2.5, delta=0.15)


class Bandwidth(unittest.TestCase):
    def test_exact_cube_root_floor(self):
        self.assertEqual([cp.icbrt(n) for n in (63, 64, 124, 125, 999, 1000)], [3, 4, 4, 5, 9, 10])


if __name__ == "__main__":
    unittest.main()
