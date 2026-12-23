"""Known-answer tests of lab/carry_sizing.py (SIZING, experiments/x_sizing_v1). Offline, hand-computed cases."""
import math
import unittest

import numpy as np

from lab import carry_sizing as cs
from lab import rebalance as rb


class Units(unittest.TestCase):
    def test_book_return_is_xfund_net_times_leverage(self):
        # daily.csv 2025-12-08: gross 0.0656231, 40 legs, 7 bp a leg -> (0.0656231 - 0.028) / 40 = 0.00094058
        self.assertAlmostEqual(float(cs.book_return(0.06562313057775364, 40.0, 1.0, 7e-4)), 0.000940578264443841,
                               places=15)
        self.assertAlmostEqual(float(cs.book_return(0.06562313057775364, 40.0, 2.0, 7e-4)), 2 * 0.000940578264443841,
                               places=15)

    def test_switch_cost(self):
        # one unit of leverage on capital C moves C/2 of notional on each leg at 25.6 bp (both legs): 12.8 bp of NAV
        self.assertAlmostEqual(cs.switch_cost(1.0), 0.00128, places=12)
        self.assertAlmostEqual(cs.switch_cost(-0.5), 0.00064, places=12)

    def test_liquidation_loss_matches_allocator(self):
        # HL short at 2x: 0.5 x 2 x (0.1667 x 1.286 + 0.00175) = 0.2161262 (allocator v2 review: 21.6%)
        self.assertAlmostEqual(cs.liq_loss(2.0, 0.1667, 0.286), 0.2161262, places=9)


class CPPI(unittest.TestCase):
    def test_leverage_rule(self):
        self.assertAlmostEqual(cs.cppi_lev(4)(1.0, 0.9), 0.4, places=12)
        self.assertAlmostEqual(cs.cppi_lev(40, 3.0)(1.0, 0.9), 3.0, places=12)   # capped at L_max
        self.assertEqual(cs.cppi_lev(4)(0.85, 0.9), 0.0)                          # below the floor: out

    def test_constant_path_by_hand(self):
        # L 2 on (+1%, -2%): day 0 pays the entry 2 x 12.8 bp, then 1.02; day 1 0.96
        out = cs.run_policy([0.01, -0.02], cs.const_lev(2.0))
        g0, g1 = (1 - 0.00256) * 1.02, 0.96
        self.assertAlmostEqual(out["nav"][-1], g0 * g1, places=12)
        self.assertAlmostEqual(out["log"].sum(), math.log(g0) + math.log(g1), places=12)
        self.assertEqual(list(out["lev"]), [2.0, 2.0])

    def test_gap_risk_threshold_is_one_over_m(self):
        # m 4, cushion 10%: exposure 0.4; a day of -30% (> 1/m = 25% of exposure) breaches, -20% does not
        b = cs.run_policy([-0.30], cs.cppi_lev(4))
        self.assertAlmostEqual(b["nav"][0], (1 - 0.00128 * 0.4) * (1 - 0.12), places=12)
        self.assertEqual(b["breaches"], [0])
        self.assertEqual(cs.run_policy([-0.20], cs.cppi_lev(4))["breaches"], [])

    def test_path_stats(self):
        lr = np.log([1.01, 0.98, 1.02])
        st = cs.path_stats(lr, ["2026-01", "2026-01", "2026-02"])
        self.assertAlmostEqual(st["max_dd"], 0.02, places=12)
        self.assertAlmostEqual(st["worst_month"], 1.01 * 0.98 - 1, places=12)


class Kelly(unittest.TestCase):
    def test_carry_like_two_point_exact(self):
        # +1% w.p. 0.98, -30% w.p. 0.02: 0.98 x 0.01 / (1 + 0.01 f) = 0.02 x 0.3 / (1 - 0.3 f) -> f = 0.0038 / 0.003
        grid = np.round(np.arange(0.0, 3.0, 1e-4), 4)
        f, _ = cs.kelly_exact([0.01, -0.30], grid, weights=[0.98, 0.02])
        self.assertAlmostEqual(f, 0.0038 / 0.003, places=3)
        x = np.array([0.01] * 98 + [-0.30] * 2)
        self.assertAlmostEqual(cs.mu_over_var(x), 0.0038 / (0.98 * 1e-4 + 0.02 * 0.09 - 0.0038 ** 2), places=9)

    def test_jump_makes_zero_optimal(self):
        grid = np.array([0.0, 0.5, 1.0])
        f, g = cs.kelly_exact([0.0], grid, jumps=lambda f: 0.1 * f)
        self.assertEqual((f, g), (0.0, 0.0))

    def test_ruin_is_minus_infinity(self):
        c = cs.kelly_curve([0.01, -0.5], [1.0, 2.0], weights=[0.99, 0.01])
        self.assertTrue(math.isfinite(c[0]))
        self.assertEqual(c[1], -math.inf)


class MixedReplay(unittest.TestCase):
    def test_pre_positioning_moves_once(self):
        # 2x, N 1: centre split e_K 0.40155 (distance 0.3348); a 5% shift leaves 0.2872 > 0.6 x 0.3348: no band
        # transfer; the trigger on day 1 re-centres once (off-centre 0.05 > 1% of the total), paying the fixed fee
        e_k, _ = rb.centre_split(1.0, 1.0, 0.05, 0.1667)
        self.assertAlmostEqual(e_k, (0.95 * (1 - 0.1667) + 1.1667 * 0.05) / (0.95 + 1.1667), places=12)
        args = ([-0.05, 0.0], [0.0, 0.0], [0.05, 0.0], [0.0, 0.0], 2.0, 0.05, 0.1667)
        a = cs.replay_mixed(*args, fixed=0.001)
        self.assertEqual((a["transfers"], a["pre"], a["liq"]), (0, 0, 0))
        b = cs.replay_mixed(*args, fixed=0.001, trigger=[False, True])
        self.assertEqual((b["transfers"], b["pre"], b["liq"]), (1, 1, 0))
        self.assertAlmostEqual(b["total_end"], 1.0 - 0.001, places=12)

    def test_liquidation_and_near_days(self):
        # an excursion of 0.40 >= the Kraken distance 0.3348 at 2x liquidates; 0.28 counts as a near day (>= 0.8)
        o = cs.replay_mixed([0.0, 0.0], [0.28, 0.40], [0.0, 0.0], [0.0, 0.0], 2.0, 0.05, 0.1667)
        self.assertEqual(o["liq"], 1)
        self.assertEqual(o["near"], 2)
        self.assertGreaterEqual(o["transfers"], 1)    # the forced re-split


if __name__ == "__main__":
    unittest.main()
