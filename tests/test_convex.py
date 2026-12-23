"""Known-answer tests for lab/convex.py (lane x_convex_v1, R881): Turtle N, the pyramid state machine, equal-exposure
scaling, the GSG lookback straddle, the owner profile and the clustered OLS. Hand-computed cases."""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from lab import convex

ROOT = Path(__file__).resolve().parents[1]


class TurtleN(unittest.TestCase):
    def test_hand_case_window_3(self):
        h = [10, 11, 12, 11, 13]
        lo = [9, 10, 10, 9, 11]
        c = [10, 10.5, 11, 10, 12.5]
        # TR from day 1: max(1, 1, 0) = 1; day 2: max(2, 1.5, 0.5) = 2; day 3: max(2, 0, 2) = 2; day 4: max(2, 3, 1) = 3
        n = convex.turtle_n(h, lo, c, window=3)
        self.assertTrue(np.isnan(n[:3]).all())
        self.assertAlmostEqual(n[3], (1 + 2 + 2) / 3)
        self.assertAlmostEqual(n[4], (2 * 5 / 3 + 3) / 3)

    def test_gap_restarts(self):
        c = [10, 11, np.nan, 12, 13, 14]
        n = convex.turtle_n([x + 1 for x in c], [x - 1 for x in c], c, window=2)
        self.assertTrue(np.isnan(n[:4]).all())  # day 3 has no previous close, day 4 is the first TR after the gap
        self.assertTrue(np.isfinite(n[5]))


class Pyramid(unittest.TestCase):
    # N = 2 every day: add when C >= e + 1, stop when C <= e - 4
    C = [99, 100, 100.5, 101.6, 101.0, 102.2, 103.0, 98.9, 99.5, 99.0, 99.2]
    S = [-1, 1, 1, 1, 1, 1, 1, 1, 1, -1, 1]

    def test_adds_stop_and_fresh_signal(self):
        k = convex.pyramid_units(self.C, self.S, [2.0] * 11, [True] * 11)
        # t1 enter; t2 fill 100.5; t3 101.6 >= 101.5 add; t4 fill 101.0; t5 102.2 >= 102 add; t6 fill 103;
        # t7 98.9 <= 99 stop; t8 no re-entry while s stays +; t9 s - ; t10 fresh signal
        self.assertEqual(list(k), [0, 1, 1, 2, 2, 3, 3, 0, 0, 0, 1])

    def test_one_unit_has_stop_from_its_single_fill(self):
        k = convex.pyramid_units(self.C, self.S, [2.0] * 11, [True] * 11, max_units=1)
        # single fill at 100.5: stop 96.5 never hit; exit on the signal at t9
        self.assertEqual(list(k), [0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1])

    def test_cap_at_four_and_reset(self):
        c = [100, 101, 103, 105, 107, 109, 111, 113, 115]
        ok = [True] * 8 + [False]
        k = convex.pyramid_units(c, [1] * 9, [2.0] * 9, ok)
        # enter t0 (first eligible day counts as fresh), fill t1 101; t2 103 >= 102 add, fill t3 105;
        # t4 107 >= 106 add, fill t5 109; t6 111 >= 110 add (4 units), fill t7; t8 not eligible -> flat
        self.assertEqual(list(k), [1, 1, 2, 2, 3, 3, 4, 4, 0])


class Scale(unittest.TestCase):
    def test_equal_mean_exposure(self):
        idx = pd.date_range("2024-01-01", periods=6)
        wp = pd.DataFrame({"A": [0.25, 0.5, 1.0, 0.0, 0.0, 0.0]}, index=idx)
        wf = pd.DataFrame({"A": [1.0, 1.0, 1.0, 0.0, 0.0, 0.0]}, index=idx)
        held = pd.DataFrame({"A": [False, True, True, True, True, False]}, index=idx)
        mask = np.ones(6, bool)
        c = convex.exposure_scale(wp, wf, held, 1, mask)
        # held days 1..4 see weights decided on days 0..3: P 0.25, 0.5, 1.0, 0 -> 1.75/4; F 1, 1, 1, 0 -> 3/4
        self.assertAlmostEqual(c["A"], 1.75 / 3.0)


class Lookback(unittest.TestCase):
    def test_hull_example(self):
        self.assertAlmostEqual(convex.lookback_call(50.0, 50.0, 0.10, 0.0, 0.40, 0.25), 8.04, places=2)
        self.assertAlmostEqual(convex.lookback_put(50.0, 50.0, 0.10, 0.0, 0.40, 0.25), 7.79, places=2)

    def test_same_as_atlas_kat(self):
        spec = importlib.util.spec_from_file_location("atc", ROOT / "scripts" / "atlas_traders_checks.py")
        atc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(atc)
        for sig in (0.3, 0.5, 0.8, 1.2):
            for t in (28 / 365, 31 / 365):
                self.assertAlmostEqual(convex.lookback_straddle(sig, t), atc.lookback_straddle(1.0, 0.04, 0.0, sig, t),
                                       places=12)

    def test_one_month_level(self):
        # ATLAS-T: a one-month straddle costs 23.0% of spot at 50% vol (r 4%)
        self.assertAlmostEqual(convex.lookback_straddle(0.5, 1 / 12), 0.230, places=3)


class Profile(unittest.TestCase):
    def test_hand_case(self):
        months = [0.2, -0.05, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01]
        idx = pd.date_range("2023-01-01", "2023-10-31")
        d = pd.Series(0.0, index=idx)
        for i, m in enumerate(months):
            d[pd.Timestamp(2023, i + 1, 15)] = m
        p = convex.profile(d, paths=2000)
        self.assertEqual(p["months"], 10)
        self.assertEqual(p["best10_months"], 1)
        self.assertAlmostEqual(p["best10_share"], 0.2 / 0.23)
        self.assertAlmostEqual(p["worst_month"], -0.05)
        self.assertAlmostEqual(p["maxdd"], 0.05)
        self.assertAlmostEqual(p["up_months"], 0.9)
        self.assertGreater(p["loss99_1y"], -1.0)

    def test_one_year_loss_constant(self):
        x = np.full(400, -0.001)
        self.assertAlmostEqual(convex.one_year_loss(x, paths=100), 1 - 0.999 ** 365, places=12)


class ClusterOLS(unittest.TestCase):
    def test_slope_and_singleton_clusters(self):
        rng = np.random.default_rng(3)
        x = rng.normal(size=40)
        y = 0.5 + 2.0 * x + rng.normal(size=40)
        r = convex.ols_cluster(y, x, np.arange(40))
        b, a = np.polyfit(x, y, 1)
        self.assertAlmostEqual(r["b"], b)
        self.assertAlmostEqual(r["a"], a)
        X = np.column_stack([np.ones(40), x])
        u = y - X @ np.array([a, b])
        xtx = np.linalg.inv(X.T @ X)
        meat = sum(np.outer(X[i] * u[i], X[i] * u[i]) for i in range(40))
        v = (40 / 39) * (39 / 38) * xtx @ meat @ xtx
        self.assertAlmostEqual(r["se_b"], math.sqrt(v[1, 1]))


if __name__ == "__main__":
    unittest.main()
