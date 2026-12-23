"""Known-answer tests for lab/vault_lvr.py and the R891 runner's cut-at-read-time reader (VAULTLVR, 2026-12-23)."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np

from lab import vault_lvr as vl

ROOT = Path(__file__).resolve().parents[1]


def _runner():
    spec = importlib.util.spec_from_file_location("run_x_vaultlvr", ROOT / "scripts" / "run_x_vaultlvr.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestLVR(unittest.TestCase):
    def test_cpmm_lvr_at_5pct_day(self):
        # sigma 5%/day: variance 0.0025, LVR = 0.0025 / 8 = 3.125e-4 = 3.125 bp/day (ATLAS-E check 3.129 by simulation)
        self.assertAlmostEqual(float(vl.lvr_per_day(0.05 ** 2)) * 1e4, 3.125, places=12)

    def test_slope_and_multiple(self):
        self.assertAlmostEqual(vl.predicted_slope(), -0.125)
        self.assertAlmostEqual(vl.cpmm_multiple(-0.125), 1.0)
        self.assertAlmostEqual(vl.cpmm_multiple(-1.0), 8.0)
        self.assertAlmostEqual(vl.cpmm_multiple(0.25), -2.0)  # a positive slope is a negative multiple

    def test_order_book_scale(self):
        # a maker quoting depth such that P^2 |x'| = equity (b = 1) loses sigma^2 / 2: 12.5 bp/day at 5%/day
        self.assertAlmostEqual(float(vl.lvr_per_day(0.0025, scale=1.0)) * 1e4, 12.5)


class TestHurdle(unittest.TestCase):
    def test_livret_and_after_tax(self):
        self.assertAlmostEqual(vl.livret_bp_day(), 0.017 / 365 * 1e4)  # 0.46575 bp/day
        self.assertAlmostEqual(vl.pretax_hurdle_bp_day(), 0.4657534 / 0.686, places=6)  # 0.67894
        self.assertAlmostEqual(vl.pretax_hurdle_bp_day(hazard_bp=1.0), 1.0 + 0.4657534 / 0.686, places=6)


class TestOLS(unittest.TestCase):
    def test_exact_line(self):
        x = np.arange(10.0)
        o = vl.ols_robust(1.0 + 2.0 * x, np.column_stack([np.ones(10), x]), 3)
        np.testing.assert_allclose(o["beta"], [1.0, 2.0], atol=1e-12)
        np.testing.assert_allclose(o["se_hc1"], [0.0, 0.0], atol=1e-10)

    def test_mean_hand_case(self):
        # y = 1, 3, 2, 6: mean 3, u = -2, 0, -1, 3; sum u^2 = 14; sum u_t u_t-1 = -3
        # HC1 var = 14 / (4 x 3) = 1.16667; NW lag 1: (14 + 2 x 0.5 x -3) / 16 x 4/3 = 0.91667
        o = vl.ols_robust(np.array([1.0, 3.0, 2.0, 6.0]), np.ones((4, 1)), 1)
        self.assertAlmostEqual(o["beta"][0], 3.0)
        self.assertAlmostEqual(o["se_hc1"][0], np.sqrt(14 / 12))
        self.assertAlmostEqual(o["se_nw"][0], np.sqrt(11 / 16 * 4 / 3))

    def test_recovers_lvr_slope(self):
        rng = np.random.default_rng(7)
        rv = rng.gamma(2.0, 0.0005, 4000)
        y = 3e-4 - 0.125 * rv + rng.normal(0, 1e-4, 4000)
        o = vl.ols_robust(y, np.column_stack([np.ones(4000), rv]), 5)
        self.assertLess(abs(o["beta"][1] + 0.125), 4 * o["se_nw"][1])

    def test_mde(self):
        self.assertAlmostEqual(vl.mde_slope(1.0, 1.0, 1), 1.959964 + 0.841621, places=6)
        self.assertAlmostEqual(vl.mde_slope(2.0, 1.0, 4, deff=4.0), 2 * (1.959964 + 0.841621), places=6)


class TestHelpers(unittest.TestCase):
    def test_overlap(self):
        # Kraken UTC day [0, 24h) against an LLP window (-3h, 21h]: 21/24; the day before: 3/24
        self.assertAlmostEqual(float(vl.overlap_fraction(0, 24, -3, 21)), 0.875)
        self.assertAlmostEqual(float(vl.overlap_fraction(-24, 24, -3, 21)), 0.125)
        self.assertAlmostEqual(float(vl.overlap_fraction(30, 24, -3, 21)), 0.0)

    def test_holm(self):
        np.testing.assert_allclose(vl.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])

    def test_deposit_scores_hand_case(self):
        # period 1 in (no switch): 0.686 (5 - 1) - 0.46575 = 2.27825; period 2 out with a switch: -0.686 x 6 / 7
        s, sw = vl.deposit_scores([5.0, 0.0], [1, 0], [7, 7], 6.0)
        self.assertAlmostEqual(s[0], 0.686 * 4 - vl.livret_bp_day(), places=10)
        self.assertAlmostEqual(s[1], -0.686 * 6 / 7, places=10)
        np.testing.assert_array_equal(sw, [0, 1])

    def test_expanding_predictions_real_time(self):
        x = np.arange(20.0)
        y = 2.0 + 3.0 * x
        p = vl.expanding_predictions(x[:, None], y, 5)
        self.assertTrue(np.isnan(p[:5]).all())
        np.testing.assert_allclose(p[5:], y[5:], atol=1e-9)
        # a later target never changes an earlier prediction
        y2 = y.copy()
        y2[15:] = -100.0
        p2 = vl.expanding_predictions(x[:, None], y2, 5)
        np.testing.assert_allclose(p2[:16], p[:16], atol=1e-9)


def _synthetic_panel(n, days, seed):
    import pandas as pd
    rng = np.random.default_rng(seed)
    t0 = 1735689600000 + np.arange(n) * int(days * 86400000)
    rv = rng.gamma(2.0, 0.0004, n)
    log_liq = 16 + 2000 * rv + rng.normal(0, 0.5, n)
    ret_day = 3e-4 - 0.125 * rv + 1e-4 * (log_liq - log_liq.mean()) + rng.normal(0, 2e-4, n)
    f = pd.DataFrame({"t0": t0, "t1": t0 + int(days * 86400000), "days": float(days), "rv_mkt": rv,
                      "rv_univ": rv * 1.5, "liq_usd_day": np.exp(log_liq), "log_liq": log_liq,
                      "ret": ret_day * days, "ret_day": ret_day})
    end = pd.to_datetime(f["t1"], unit="ms", utc=True)
    f["quarter"] = [f"{d.year}Q{(d.month - 1) // 3 + 1}" for d in end]
    f["half"] = [f"{d.year}H{1 if d.month <= 6 else 2}" for d in end]
    f["zL"] = (f["log_liq"] - f["log_liq"].mean()) / f["log_liq"].std(ddof=1)
    f["lowL"] = f["log_liq"] <= f["log_liq"].median()
    return f


class TestPipelineSynthetic(unittest.TestCase):
    def test_regressions_and_rule_run_on_synthetic_panels(self):
        run = _runner()
        for vault, n, days in (("LLP", 600, 1.0), ("HLP", 95, 14.0)):
            f = _synthetic_panel(n, days, 11)
            reg = run.regressions(vault, f)
            self.assertEqual(len(reg), 10)
            self.assertLess(reg["M1_rv_mkt_bL"]["coef"] * 0, 1)  # finite
            self.assertTrue(np.isfinite(reg["M1_rv_mkt_bRV"]["t"]))
            dep, tab = run.deposit_rule(vault, f)
            self.assertEqual([c["cost_mult"] for c in dep["costs"]], [1, 2, 3])
            self.assertEqual(len(tab), dep["periods"])
            self.assertTrue(all(np.isfinite(c["diff_bp_day"]) for c in dep["costs"]))


class TestReader(unittest.TestCase):
    def test_csv_stops_at_cut_without_parsing(self):
        run = _runner()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.csv")
            with open(path, "w") as f:
                f.write("ts_ms,v\n1,0.5\n%d,0.7\n%d,not_a_number\n" % (run.CUT_MS - 1, run.CUT_MS))
            _, rows = run.read_csv_before(path)
        self.assertEqual([r[0] for r in rows], ["1", str(run.CUT_MS - 1)])

    def test_cut_is_2026_10_01(self):
        run = _runner()
        import pandas as pd
        self.assertEqual(pd.Timestamp(run.CUT_MS, unit="ms", tz="UTC").isoformat(), "2026-10-01T00:00:00+00:00")


if __name__ == "__main__":
    unittest.main()
