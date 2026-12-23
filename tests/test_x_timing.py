"""Known-answer tests for scripts/run_x_timing.py (R810 x_timing_v1), on synthetic data only."""
import importlib.util
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("run_x_timing", ROOT / "scripts" / "run_x_timing.py")
tm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tm)


class TestStats(unittest.TestCase):
    def test_ols_hc1_by_hand(self):
        # x 0..3, y 0,2,1,3: slope 0.8, intercept 0.3, residuals -0.3, 0.9, -0.9, 0.3;
        # HC0 var = sum (x - 1.5)^2 e^2 / 5^2 = 0.81 / 25, HC1 = x 4/2 -> se sqrt(0.0648)
        x = np.arange(4.0)
        b, se, df = tm.ols(np.array([0, 2, 1, 3.0]), np.column_stack([np.ones(4), x]))
        self.assertAlmostEqual(b[1], 0.8)
        self.assertAlmostEqual(b[0], 0.3)
        self.assertAlmostEqual(se[1], math.sqrt(0.0648))
        self.assertEqual(df, 2)

    def test_cr1_with_singleton_clusters_is_hc1(self):
        rng = np.random.default_rng(0)
        X = np.column_stack([np.ones(50), rng.normal(size=50)])
        y = X @ [1.0, 0.5] + rng.normal(size=50)
        _, se_h, _ = tm.ols(y, X)
        _, se_c, df = tm.ols(y, X, groups=np.arange(50))
        np.testing.assert_allclose(se_h, se_c)
        self.assertEqual(df, 49)

    def test_newey_west_lag0_is_hc0(self):
        rng = np.random.default_rng(1)
        X = np.column_stack([np.ones(40), rng.normal(size=40)])
        y = rng.normal(size=40)
        _, se_nw, _ = tm.ols(y, X, nw_lag=0)
        _, se_h, _ = tm.ols(y, X)
        np.testing.assert_allclose(se_nw * math.sqrt(40 / 38), se_h)

    def test_holm(self):
        adj, rej = tm.holm([0.01, 0.04, 0.03])
        np.testing.assert_allclose(adj, [0.03, 0.06, 0.06])
        self.assertEqual(list(rej), [True, False, False])

    def test_p_two(self):
        self.assertAlmostEqual(tm.p_two(2.0, 7), 0.0856193, places=6)

    def test_expanding_z(self):
        z = tm.expanding_z([1.0, 2.0, 3.0], min_n=2)
        self.assertTrue(math.isnan(z[0]))
        self.assertAlmostEqual(z[1], 0.5 / math.sqrt(0.5))
        self.assertAlmostEqual(z[2], 1.0)

    def test_forward_mean(self):
        f = tm.forward_mean([1, 2, 3, 4, 5.0], h=2)
        np.testing.assert_allclose(f[:3], [2.5, 3.5, 4.5])
        self.assertTrue(np.isnan(f[3:]).all())


class TestGauges(unittest.TestCase):
    def test_below_floor(self):
        r = [1.25e-5, 1.25e-5 - 2e-12, 1.2e-5, 1.3e-5, -1e-5]
        self.assertEqual(list(tm.below_floor(r)), [False, True, True, False, True])

    def test_mean_pair_corr_and_signs(self):
        a = np.sin(np.arange(25.0))
        W = np.column_stack([a, 2 * a + 1, -a])
        self.assertAlmostEqual(tm.mean_pair_corr(W, min_coins=3), -1 / 3)
        self.assertAlmostEqual(tm.mean_pair_corr(W * np.array([1, 1, -1.0]), min_coins=3), 1.0)
        self.assertTrue(math.isnan(tm.mean_pair_corr(W)))                  # fewer than 5 coins

    def test_cocarry_uses_past_window_only(self):
        rng = np.random.default_rng(2)
        y = rng.normal(size=(120, 8))
        held = {d: list(range(8)) for d in range(40, 120)}
        a = tm.cocarry(y, held)
        y2 = y.copy()
        y2[90:] = rng.normal(size=(30, 8)) * 50
        b = tm.cocarry(y2, held)
        for d in range(40, 90):
            self.assertEqual(a[d], b[d])
        self.assertNotEqual(a[100], b[100])

    def test_monthly_share(self):
        t = pd.to_datetime(["2026-01-31 23:00", "2026-02-01 00:00", "2026-02-01 01:00"]).astype("int64") // 10**6
        s = tm.monthly_share(t, [True, False, True])
        self.assertEqual(s.loc[pd.Period("2026-01", "M"), "hours"], 1)
        self.assertAlmostEqual(s.loc[pd.Period("2026-02", "M"), "share"], 0.5)


class TestManaged(unittest.TestCase):
    def book(self, seed=3):
        idx = pd.date_range("2026-01-01", "2026-04-30", freq="D")
        rng = np.random.default_rng(seed)
        r = rng.normal(0, 0.01, len(idx))
        r[(idx >= "2026-03-01") & (idx < "2026-04-01")] *= 1e-3          # a calm March: w for April hits the cap
        return pd.DataFrame({"gross": r * 2 * tm.K, "held": 10.0, "net_1x": 0.0, "net_2x": 0.0, "net_3x": 0.0},
                            index=idx)

    def test_weights_and_resizing_cost_by_hand(self):
        b = self.book()
        w, defined, man = tm.managed(b)
        # March's weight needs 40 days of r / RV(prev): February gives 28, so it is undefined (w = 1);
        # April's uses February + March (59 days) and RV(March) is tiny -> capped at 2.
        self.assertFalse(defined["2026-03-15"])
        self.assertTrue(defined["2026-04-01"])
        self.assertEqual(w["2026-04-01"], 2.0)
        # resizing on April 1: 14 bp x |2 - 1| x 2 legs x 10 pairs / (2 x 20 slots) = 7 bp of capital
        self.assertAlmostEqual(man["2x"]["2026-04-01"], -0.0014 * 1 * 2 * 10 / 40)
        self.assertAlmostEqual(man["2x"]["2026-04-02"], 0.0)
        self.assertAlmostEqual(man["1x"]["2026-04-01"], -0.00035)

    def test_weights_use_past_months_only(self):
        b = self.book()
        w1, _, _ = tm.managed(b)
        b2 = b.copy()
        b2.loc["2026-04-10":, "gross"] *= 100
        w2, _, _ = tm.managed(b2)
        pd.testing.assert_series_equal(w1, w2)                              # April's weight is set by March

    def test_constant_c_matches_formula(self):
        b = self.book(seed=4)
        r = b.gross / (2 * tm.K)
        rv = r.groupby(r.index.to_period("M")).var(ddof=1)
        q = r[(r.index >= "2026-02-01") & (r.index < "2026-04-01")]
        prev = np.where(q.index.month == 2, rv[pd.Period("2026-01", "M")], rv[pd.Period("2026-02", "M")])
        c = r[r.index < "2026-04-01"].std(ddof=1) / np.std(q.to_numpy() / prev, ddof=1)
        w, _, _ = tm.managed(b)
        self.assertAlmostEqual(w["2026-04-05"], min(c / rv[pd.Period("2026-03", "M")], 2.0))


class TestBookAndReader(unittest.TestCase):
    def test_khl_book_enters_long_first_venue_only(self):
        u = tm.dyn.synthetic(nd=400, n=10)
        book, trades = tm.khl_book(u)
        self.assertGreater(len(trades), 0)
        self.assertEqual(set(trades.long), {"va"})
        rows, tr = tm.v3.replay(u, tm.v3.Book([0, 1], 14, 0.05, tm.K), tm.v3.window_start(u, [0, 1], 14))
        self.assertIn("vb", {t["long"] for t in tr})                           # R275 itself takes both directions

    def test_reader_filters_reserved_rows(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.parquet"
            pd.DataFrame({"t": [tm.END_MS - 3_600_000, tm.END_MS, tm.END_MS + 1], "rate": [1.0, 2.0, 3.0]}).to_parquet(p)
            x = tm.read_rows(p, ["t", "rate"])
            self.assertEqual(x.rate.tolist(), [1.0])
            self.assertLess(tm.READS[-1]["last_t"], tm.END_MS)


if __name__ == "__main__":
    unittest.main()
