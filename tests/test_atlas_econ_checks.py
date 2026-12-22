"""Known-answer tests for scripts/atlas_econ_checks.py: Kyle's equilibrium, Glosten-Milgrom quotes against Hasbrouck's
worked problems, the HMRW clamped-funding corollary and the Hyperliquid floor classifier, aggregate-impact binning and
exponent recovery on synthetic data, the reserved-window cut, skewness, the fundamental law, LVR and the BCS spread."""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("atlas_econ_checks", ROOT / "scripts" / "atlas_econ_checks.py")
ac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ac)


class Kyle(unittest.TestCase):
    def test_closed_form(self):
        self.assertEqual(ac.kyle_equilibrium(2.0, 5.0), (2.5, 0.2))

    def test_regression_and_best_response(self):
        r = ac.kyle_check(sigma_v=2.0, sigma_u=5.0, n=100_000, seed=4)
        self.assertLess(r["lambda_rel_err"], 0.02)
        self.assertLess(r["beta_rel_err"], 1e-3)
        self.assertAlmostEqual(r["insider_profit_per_trade"] / r["insider_profit_theory"], 1.0, delta=0.05)


class GlostenMilgrom(unittest.TestCase):
    def test_hasbrouck_problems(self):
        ask, _ = ac.gm_quotes(100.0, 110.0, 0.2, 0.1)
        self.assertAlmostEqual(ask, 100 + 10 * 0.11 / 0.47, places=12)      # P(110 | buy) = 0.11 / 0.47
        self.assertEqual(round(ask, 2), 102.34)
        ask2, _ = ac.gm_quotes(100.0, 110.0, 0.2, 0.1, p_buy_uninformed=0.3)
        self.assertAlmostEqual(ask2, 100 + 10 * 0.074 / 0.290, places=12)   # the source prints 0.265 for 0.255
        self.assertEqual(round(ask2, 2), 102.55)

    def test_even_prior_spread(self):
        a, b = ac.gm_quotes(99.0, 101.0, 0.5, 0.25)
        self.assertAlmostEqual(a - b, 0.25 * 2.0, places=12)
        self.assertAlmostEqual(a - 100.0, 100.0 - b, places=12)

    def test_break_even(self):
        r = ac.gm_check(n=200_000, seed=5)
        self.assertLess(abs(r["dealer_mean_pnl_per_trade"]), 4 * r["dealer_pnl_se"])


class HMRW(unittest.TestCase):
    def test_corollary_matches_root(self):
        for r8 in (0.0, 2e-5, 3.65e-5, 9e-5):
            p = ac.hmrw_premium(r8)
            self.assertAlmostEqual(p, r8 - ac.HL_GAMMA_8H, places=12)
            self.assertAlmostEqual(1 / (1 - p), 1 / (1 + ac.HL_GAMMA_8H - r8), places=12)

    def test_upper_branch_and_band(self):
        self.assertAlmostEqual(ac.hmrw_premium(3e-4), 3e-4 + ac.HL_GAMMA_8H, places=12)
        lo, hi = ac.hmrw_premium(ac.HL_IOTA_8H)
        self.assertAlmostEqual(lo, -4e-4, places=15)
        self.assertAlmostEqual(hi, 6e-4, places=15)
        self.assertAlmostEqual(float(ac.funding_rule(1e-4)), ac.HL_IOTA_8H, places=15)   # inside the band: iota

    def test_floor_classifier(self):
        floor = 1e-4 / 8
        got = ac.classify_hl_hours([floor, 1.0e-5, 2.0e-5, floor + 1e-13, -3e-5])
        self.assertEqual(list(got), [0, -1, 1, 0, -1])

    def test_check_values(self):
        r = ac.hmrw_check(0.04)
        self.assertAlmostEqual(r["floor_bp_per_day"], 3.0, places=12)
        self.assertLess(r["F_over_S_abs_err"], 1e-12)


class Impact(unittest.TestCase):
    def test_minute_bins_signs(self):
        df = pd.DataFrame({"price": [100.0, 101.0, 102.0, 101.0],
                           "quantity": [1.0, 2.0, 1.0, 1.0],
                           "transact_time": [0, 30_000, 60_000, 90_000],
                           "is_buyer_maker": ["false", "true", "false", "true"]})
        b = ac.minute_bins(df, 1)
        self.assertEqual(len(b), 1)                           # first bin has no previous close
        self.assertAlmostEqual(b["Q"].iloc[0], 102.0 - 101.0)  # buy 102 USD, sell 101 USD
        self.assertAlmostEqual(b["V"].iloc[0], 203.0)
        self.assertAlmostEqual(b["ret"].iloc[0], math.log(101.0 / 101.0))

    def test_exponent_recovery(self):
        rng = np.random.default_rng(6)
        n = 3000
        Q = rng.standard_t(3, n) * 1e4
        V = np.full(n, 1e6)
        q = Q / V.sum()
        resp = 0.8 * np.sign(q) * np.sqrt(np.abs(q))
        sigma_day = 0.03
        ret = resp * sigma_day + rng.normal(0, 1e-6, n)
        bins = pd.DataFrame({"Q": Q, "V": V, "ret": ret})
        # the function rescales ret by its own sigma estimate; the exponent is scale-free
        delta, _, tab = ac.impact_exponent(bins)
        self.assertAlmostEqual(delta, 0.5, delta=0.05)
        self.assertEqual(len(tab), 10)


class CarrySkew(unittest.TestCase):
    def test_cut(self):
        d = pd.DataFrame({"date": ["2026-09-30", "2026-10-01", "2026-12-01"], "x": [1, 2, 3]})
        self.assertEqual(list(ac.cut_pair_daily(d)["x"]), [1])

    def test_skew_kurt_hand_case(self):
        sk, ku = ac.skew_kurt([0.0, 0.0, 0.0, 3.0])
        self.assertAlmostEqual(sk, 2 / math.sqrt(3), places=12)
        self.assertAlmostEqual(ku, 7 / 3 - 3, places=12)

    def test_check_on_fixture(self):
        import tempfile
        rng = np.random.default_rng(7)
        dates = pd.date_range("2026-01-01", "2026-12-31").strftime("%Y-%m-%d")
        rows = []
        for pair, crash, fund in (("a>b", -200.0, 5.0), ("c>d", 0.0, 3.0)):
            g = rng.normal(5, 2, len(dates))
            g[100] += crash
            rows.append(pd.DataFrame({"pair": pair, "date": dates, "held": 1, "funding_bp": fund, "gross_bp": g,
                                      "net1_bp": g, "net2_bp": g, "net3_bp": g}))
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "pd.csv"
            pd.concat(rows).to_csv(p, index=False)
            t, _ = ac.carry_skew_check(p, min_days=100)
        self.assertTrue((t["last"] < ac.CUT).all())
        self.assertLess(t.set_index("pair").loc["a>b", "skew_daily"], -5)
        self.assertEqual(t.set_index("pair").loc["a>b", "worst_day"], dates[100])


class FundamentalLaw(unittest.TestCase):
    def test_theory(self):
        self.assertAlmostEqual(ac.flaw_theory(0.05, 100), 0.5, places=12)
        self.assertAlmostEqual(ac.flaw_theory(0.05, 100, 0.05), 0.5 / math.sqrt(1.25), places=12)

    def test_simulation(self):
        self.assertAlmostEqual(ac.flaw_ir(0.05, 100, periods=6000, seed=8), 0.5, delta=0.05)
        self.assertAlmostEqual(ac.flaw_ir(0.05, 100, 0.05, periods=6000, seed=9), 0.447, delta=0.05)


class LVRandBCS(unittest.TestCase):
    def test_lvr(self):
        m, se = ac.lvr_sim(sigma_day=0.05, steps=240, paths=200, seed=10)
        self.assertAlmostEqual(m, 0.05 ** 2 / 8 * 1e4, delta=max(4 * se, 0.15))

    def test_bcs_spread_invariant_in_n(self):
        s = [ac.bcs_spread(10.0, 1.0, 1.0, n) for n in (2, 7, 100)]
        self.assertAlmostEqual(s[0], s[1], places=12)
        self.assertAlmostEqual(s[0], s[2], places=12)
        self.assertAlmostEqual(10.0 * s[0] / 2, math.exp(-s[0] / 2), places=10)

    def test_duffie(self):
        self.assertAlmostEqual(ac.duffie_available(0.8, 32), 0.225, places=12)


if __name__ == "__main__":
    unittest.main()
