"""Known-answer tests for lab/rebalance.py (REBALANCE, docs/reviews/rebalance_20261223.md)."""
import math
import random
import unittest

from lab import margin
from lab import rebalance as rb

MM_K, MM_H = 0.05, 0.10


class MillerOrr(unittest.TestCase):
    def test_closed_form_is_the_grid_minimum(self):
        F, s2, r = 2.0, 1.0e6, 1.0e-4
        mo = rb.miller_orr(F, s2, r)
        self.assertAlmostEqual(mo["z"], (3 * 2.0 * 1.0e6 / (4 * 1.0e-4)) ** (1 / 3), places=9)   # 2466.21
        self.assertAlmostEqual(mo["h"] / mo["z"], 3.0, places=12)
        best = min((rb.band_cost(F, s2, r, z, h), z, h)
                   for z in range(1500, 3500, 10) for h in range(4000, 11000, 30) if h > z)
        self.assertLess(abs(best[1] / mo["z"] - 1), 0.01)
        self.assertLess(abs(best[2] / mo["h"] - 1), 0.01)
        self.assertLessEqual(mo["cost_per_day"], best[0] + 1e-12)
        # hand: E[T] = z (h - z) / s2 = 2 z^2 / s2; mean balance 4 z / 3; cost = F s2 / (2 z^2) + 4 r z / 3
        z = mo["z"]
        self.assertAlmostEqual(mo["interval_days"], 2 * z * z / s2, places=9)
        self.assertAlmostEqual(mo["cost_per_day"], F * s2 / (2 * z * z) + 4 * r * z / 3, places=12)

    def test_random_walk_exit_time_and_mean_balance(self):
        rng = random.Random(20261223)
        z, h = 10, 30                     # steps of size 1, variance 1 per step
        times = []
        for _ in range(3000):
            x, n = z, 0
            while 0 < x < h:
                x += 1 if rng.random() < 0.5 else -1
                n += 1
            times.append(n)
        self.assertLess(abs(sum(times) / len(times) / rb.exit_time(z, 0, h, 1.0) - 1), 0.05)   # 200 steps
        x, acc, steps = z, 0, 400_000
        for _ in range(steps):
            x += 1 if rng.random() < 0.5 else -1
            if x <= 0 or x >= h:
                x = z
            acc += x
        self.assertLess(abs(acc / steps / ((h + z) / 3) - 1), 0.03)                             # 13.33

    def test_baumol(self):
        self.assertAlmostEqual(rb.baumol(10.0, 1.0e6, 0.05), 20_000.0, places=6)


class TwoAccounts(unittest.TestCase):
    def test_centre_split_matches_bisection_and_equalises(self):
        el, es = rb.centre_split(100.0, 100.0, MM_K, MM_H)
        self.assertAlmostEqual(el, 100 * (0.95 * 0.9 + 1.1 * 0.05) / 2.05, places=10)        # 44.3902
        self.assertAlmostEqual(el + es, 100.0, places=12)
        bl, bs = margin.split(100.0, 100.0, MM_K, MM_H)
        self.assertAlmostEqual(el, bl, places=6)
        dl, ds = rb.distance(el, 100, MM_K, 1), rb.distance(es, 100, MM_H, -1)
        self.assertAlmostEqual(dl, ds, places=10)
        self.assertAlmostEqual(dl, (0.443902439 - 0.05) / 0.95, places=8)                    # 0.41463

    def test_signs_a_fall_moves_equity_to_the_short(self):
        down = rb.replay([(-0.20, 0.20, -0.20, 0.0)], 100, 100, MM_K, MM_H, {"kind": "none"})
        self.assertAlmostEqual(down["e_long"], 44.3902439 - 20, places=6)                      # Kraken lost
        self.assertAlmostEqual(down["e_short"], 55.6097561 + 20, places=6)                     # HL gained
        up = rb.replay([(0.10, 0.0, 0.10, 0.10)], 100, 100, MM_K, MM_H, {"kind": "none"})
        self.assertAlmostEqual(up["e_long"], 54.3902439, places=6)
        self.assertAlmostEqual(up["e_short"], 45.6097561, places=6)
        self.assertEqual(down["transfers"] + up["transfers"], 0)

    def test_hand_case_one_transfer(self):
        # -20% day, daily calendar: HL sends 20 + cost to Kraken; cost = 1 + 0.1% x 20 = 1.02
        o = rb.replay([(-0.20, 0.20, -0.20, 0.0)], 100, 100, MM_K, MM_H, {"kind": "calendar", "every": 1},
                      fixed=1.0, prop=0.001)
        self.assertEqual(o["transfers"], 1)
        self.assertAlmostEqual(o["moved"], 20.0, places=9)
        self.assertAlmostEqual(o["cost"], 1.02, places=12)
        self.assertAlmostEqual(o["total_end"], 98.98, places=9)
        self.assertAlmostEqual(o["e_long"], (0.95 * 98.98 - 0.95 * 0.1 * 100 + 1.1 * 0.05 * 100) / 2.05, places=9)
        self.assertAlmostEqual(rb.distance(o["e_long"], 100, MM_K, 1), rb.distance(o["e_short"], 100, MM_H, -1),
                               places=10)                                                       # 0.40966 both

    def test_liquidation_threshold_and_loss(self):
        d = (0.443902439 - 0.05) / 0.95
        safe = rb.replay([(-0.1, d - 0.005, -0.1, 0.0)], 100, 100, MM_K, MM_H, {"kind": "none"})
        hit = rb.replay([(-0.1, d + 0.005, -0.1, 0.0)], 100, 100, MM_K, MM_H, {"kind": "none"})
        self.assertEqual((safe["liq"], hit["liq_long"], hit["liq_short"]), (0, 1, 0))
        short = rb.replay([(0.1, 0.0, 0.1, d + 0.005)], 100, 100, MM_K, MM_H, {"kind": "none"})
        self.assertEqual(short["liq_short"], 1)
        # loss against the same bar unliquidated: the long would hold 44.39 - 30 = 14.39 at the close
        o = rb.replay([(-0.30, 0.50, -0.30, 0.0)], 100, 100, MM_K, MM_H, {"kind": "none"}, fixed=1.0)
        self.assertAlmostEqual(o["loss_liq"], 44.3902439 - 30.0, places=6)
        self.assertAlmostEqual(o["total_end"], 55.6097561 + 30.0 - 1.0, places=6)              # re-split paid 1
        self.assertEqual((o["transfers"], o["forced"]), (1, 1))

    def test_latency_leaves_the_poor_account_exposed(self):
        bars = [(-0.20, 0.20, -0.20, 0.0), (0.0, 0.25, 0.0, 0.0)]
        pol = {"kind": "calendar", "every": 1}
        now = rb.replay(bars, 100, 100, MM_K, MM_H, pol, fixed=1.0, latency=0)
        late = rb.replay(bars, 100, 100, MM_K, MM_H, pol, fixed=1.0, latency=1)
        self.assertEqual(now["liq"], 0)                    # distance after the transfer 0.4097 > 0.25
        self.assertEqual(late["liq_long"], 1)              # in flight: (0.2439 - 0.05) / 0.95 = 0.204 < 0.25

    def test_band_triggers_only_below_s(self):
        pol = {"kind": "band", "s": 0.5, "rho": 1.0, "every": 1}
        small = rb.replay([(-0.10, 0.10, -0.10, 0.0)], 100, 100, MM_K, MM_H, pol, fixed=1.0)   # 0.309/0.415 = 0.75
        big = rb.replay([(-0.25, 0.25, -0.25, 0.0)], 100, 100, MM_K, MM_H, pol, fixed=1.0)     # 0.152/0.415 = 0.37
        self.assertEqual((small["transfers"], big["transfers"]), (0, 1))
        half = rb.replay([(-0.25, 0.25, -0.25, 0.0)], 100, 100, MM_K, MM_H, dict(pol, rho=0.5), fixed=1.0)
        gap = 44.3902439 - (44.3902439 - 25)
        self.assertAlmostEqual(half["moved"], 0.5 * gap, places=6)
        self.assertAlmostEqual(half["e_long"], 44.3902439 - 25 + 0.5 * gap, places=6)
        self.assertAlmostEqual(half["e_short"], 55.6097561 + 25 - 0.5 * gap - 1.0, places=6)

    def test_uncovered_loss_charge(self):
        # Kraken holds 44.39 of EUR collateral; after -20% the 20 loss is not backed by USD for one 24 h bar
        bars = [(-0.20, 0.20, -0.20, 0.0), (0.0, 0.0, 0.0, 0.0)]
        o = rb.replay(bars, 100, 100, MM_K, MM_H, {"kind": "none"}, neg_rate=0.000025, eur_long=44.3902439)
        self.assertAlmostEqual(o["charge"], 0.000025 * 24 * 20.0, places=9)                    # 0.012
        self.assertTrue(math.isfinite(o["charge"]))


if __name__ == "__main__":
    unittest.main()
