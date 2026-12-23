"""Known-answer tests for scripts/atlas_traders_checks.py: the Kaminski-Lo stopping-premium identity and its random-walk
and AR(1) cases, the Goldman-Sosin-Gatto lookback straddle against Hull's printed example and Monte Carlo, the
Brownian range, the CPPI closed form, its gap rule and floor breaches, and Kelly under skew (two-point, continuous,
Vince's optimal f, the MacLean-Thorp-Ziemba drawdown probability), plus the power rows."""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("atlas_traders_checks", ROOT / "scripts" / "atlas_traders_checks.py")
tc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tc)


class StoppingPremium(unittest.TestCase):
    def test_rule_by_hand(self):
        # window 2, gamma 3%: the last two returns sum to -4% before period 2 -> out for period 2; re-enter after a
        # period with r >= delta (0): r[2] = +1% -> in again for period 3
        r = [-0.03, -0.01, 0.01, 0.02, -0.005]
        self.assertEqual(list(tc.stop_states(r, 0.03, 0.0, 2)), [0, 0, 1, 0, 0])

    def test_identity_is_exact(self):
        r = tc.ar1_returns(20_000, 5e-4, 0.01, 0.1, seed=3)
        s = tc.stop_states(r, 0.02, 0.0, 5)
        sp = tc.stopping_premium(r, s, rf=1e-4)
        self.assertAlmostEqual(sp["delta_mu"], sp["identity"], places=14)
        # hand case: out once with r = -2%, rf = 0 -> mean difference (0 - (-0.02)) / 4 = +0.005
        sp2 = tc.stopping_premium([0.01, -0.02, 0.03, 0.0], [0, 1, 0, 0], rf=0.0)
        self.assertAlmostEqual(sp2["delta_mu"], 0.005, places=15)
        self.assertAlmostEqual(sp2["identity"], 0.25 * 0.02, places=15)

    def test_random_walk_and_momentum(self):
        res = tc.stop_check(n=200_000)
        rw = res["rho_+0.0"]
        se = 0.01 / math.sqrt(rw["p_o"] * 200_000) * rw["p_o"]          # se of p_o * conditional mean
        self.assertLess(abs(rw["delta_mu"] - rw["rw_prop1"]), 4 * se)    # Proposition 1: -p_o (mu - rf)
        self.assertGreater(res["rho_+0.2"]["delta_mu"], 0)               # momentum: stops add value
        self.assertLess(res["rho_-0.2"]["delta_mu"], 0)                  # reversal: stops cost more than -p_o pi
        self.assertLess(res["rho_-0.2"]["delta_mu"], res["rho_-0.2"]["rw_prop1"])


class Lookback(unittest.TestCase):
    def test_hull_example(self):
        self.assertEqual(round(tc.lookback_call(50, 50, 0.10, 0.0, 0.40, 0.25), 2), 8.04)
        self.assertEqual(round(tc.lookback_put(50, 50, 0.10, 0.0, 0.40, 0.25), 2), 7.79)

    def test_monte_carlo_and_range(self):
        cf = tc.lookback_straddle(50, 0.10, 0.0, 0.40, 0.25)
        mc, se = tc.lookback_mc(50, 0.10, 0.40, 0.25, steps=500, paths=10000)
        self.assertLess(abs(mc - cf), 4 * se + 0.02)
        rmc, rse = tc.bm_range_mc(steps=500, paths=10000)
        self.assertLess(abs(rmc - 2 * math.sqrt(2 / math.pi)), 4 * rse + 0.005)

    def test_payoff_identity(self):
        path = np.array([100, 120, 90, 110.0])
        call, put = path[-1] - path.min(), path.max() - path[-1]
        self.assertEqual(call + put, path.max() - path.min())

    def test_month_at_50_vol_near_driftless_range(self):
        # one month at 50% a year: E[max - min] / S ~ 2 sigma sqrt(2T / pi) = 0.2303 for small drift
        v = tc.lookback_straddle(1.0, 0.04, 0.0, 0.5, 1 / 12)
        self.assertAlmostEqual(v, 2 * 0.5 * math.sqrt(2 / (12 * math.pi)), delta=0.01)


class Cppi(unittest.TestCase):
    def test_closed_form_vs_discrete(self):
        self.assertLess(tc.cppi_check(quick=True)["max_rel_err_discrete_vs_closed"], 0.015)

    def test_closed_form_hand_case(self):
        # m = 1 is buy-and-hold of the cushion: V = F e^{rT} + C0 S_T / S0
        v = tc.cppi_closed_form(1.5, 100.0, 80.0, 1.0, 0.03, 0.4, 1.0)
        self.assertAlmostEqual(v, 80 * math.exp(0.03) + 20 * 1.5, places=12)

    def test_gap_rule(self):
        self.assertAlmostEqual(tc.cppi_gap_cushion(1.0, 4.0, 0.30), -0.2, places=12)
        _, br = tc.cppi_discrete([1.0, 0.74], 100.0, 90.0, 4.0, 0.0, 1.0)        # 26% fall > 1/4: breach
        self.assertEqual(br, 1)
        path, br = tc.cppi_discrete([1.0, 0.76], 100.0, 90.0, 4.0, 0.0, 1.0)     # 24% fall < 1/4: no breach
        self.assertEqual(br, 0)
        self.assertAlmostEqual(path[-1], 90.0 + 10.0 * (1 - 4 * 0.24), places=12)


class Kelly(unittest.TestCase):
    def test_binary_and_two_point(self):
        self.assertAlmostEqual(tc.kelly_two_point(0.5, 2.0, 1.0), 0.25, places=15)
        self.assertAlmostEqual(tc.kelly_exact([0.01, -0.30], [0.98, 0.02]), 0.0038 / 0.003, places=9)
        self.assertAlmostEqual(tc.kelly_exact([-0.01, 0.30], [0.95, 0.05]), 0.0055 / 0.003, places=9)

    def test_skew_bias_of_mean_variance(self):
        self.assertAlmostEqual(tc.kelly_mv([0.01, -0.30], [0.98, 0.02]), 0.0038 / 0.001898, places=9)
        self.assertGreater(tc.kelly_mv([0.01, -0.30], [0.98, 0.02]), tc.kelly_exact([0.01, -0.30], [0.98, 0.02]))
        self.assertLess(tc.kelly_mv([-0.01, 0.30], [0.95, 0.05]), tc.kelly_exact([-0.01, 0.30], [0.95, 0.05]))

    def test_continuous_and_vince(self):
        k = tc.kelly_check(quick=True)
        self.assertAlmostEqual(k["continuous"]["numeric"], k["continuous"]["theory"], places=4)
        self.assertAlmostEqual(tc.vince_optimal_f([2.0, -1.0]), 0.25, places=9)
        self.assertEqual(round(tc.vince_optimal_f([9, 18, 7, 1, 10, -5, -3, -17, -7]), 2), 0.24)

    def test_drawdown_probability(self):
        self.assertAlmostEqual(tc.prob_fall_to(0.5, 1.0), 0.5, places=15)
        self.assertAlmostEqual(tc.prob_fall_to(0.5, 0.5), 0.125, places=15)
        self.assertLess(abs(tc.prob_fall_mc(0.5, 1.0, paths=2000, steps=2000) - 0.5), 0.04)


class Power(unittest.TestCase):
    def test_mde_formula(self):
        rows = tc.power_rows()
        r = rows["M932 Kaminski-Lo stop on carry pairs (stopped minus unstopped)"]
        self.assertAlmostEqual(r["mde"], (1.6448536 + 0.8416212) * 7.35 / math.sqrt(600), places=4)


if __name__ == "__main__":
    unittest.main()
