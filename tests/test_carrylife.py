"""Known-answer tests for lab/carrylife.py (R943 x_carrylife_v1): hand-computed cases for units, signs and counts."""
import math
import unittest
from datetime import datetime, timezone

import numpy as np

from lab import carrylife as cl


def ms(y, m, d, h=0):
    return int(datetime(y, m, d, h, tzinfo=timezone.utc).timestamp() * 1000)


class TestCalendar(unittest.TestCase):
    def test_mondays_and_weeks(self):
        self.assertEqual(cl.monday_on_or_after(ms(2025, 12, 17)), ms(2025, 12, 22))     # Wednesday -> Monday
        self.assertEqual(cl.monday_on_or_after(ms(2025, 12, 22)), ms(2025, 12, 22))     # a Monday 00:00 itself
        self.assertEqual(cl.monday_on_or_after(ms(2025, 12, 22, 8)), ms(2025, 12, 29))  # Monday 08:00 -> next
        w = cl.week_starts(ms(2025, 12, 17, 8), ms(2026, 10, 1))
        self.assertEqual((int(w[0]), int(w[-1]), len(w)), (ms(2025, 12, 22), ms(2026, 9, 21), 40))
        self.assertTrue(int(w[-1]) + cl.WEEK <= ms(2026, 10, 1))

    def test_age_and_buckets(self):
        self.assertAlmostEqual(float(cl.age_weeks(ms(2026, 1, 5), ms(2025, 12, 22))), 2.0)
        self.assertAlmostEqual(float(cl.age_months(ms(2025, 1, 1) + int(30.4375 * cl.DAY), ms(2025, 1, 1))), 1.0)
        a = [-1, 0, 2.99, 3, 6, 11.9, 12, 23.99, 24, 50, np.nan]
        self.assertEqual(cl.bucket(a).tolist(), [-1, 0, 0, 1, 2, 2, 3, 3, 4, 4, -1])
        self.assertAlmostEqual(float(cl.log_age(math.e - 1)), 1.0)
        self.assertEqual(float(cl.log_age(-3.0)), 0.0)


class TestGap(unittest.TestCase):
    def test_side_and_sign(self):
        s = cl.side_from_trailing([10.0, 1.0, 2.0, np.nan], [5.0, 3.0, 2.0, 1.0])
        self.assertEqual(s[:3].tolist(), [1.0, -1.0, 0.0])
        self.assertTrue(np.isnan(s[3]))
        # the rule shorts Kraken when Kraken paid more: signed D = +1 x (Kraken - HL) > 0 is what it earns
        self.assertEqual(float(s[0] * 2.4), 2.4)
        self.assertEqual(float(s[1] * -2.4), 2.4)

    def test_weekly_gap_units(self):
        w = np.array([ms(2026, 1, 5), ms(2026, 1, 12)], np.int64)
        hours = w[0] + np.arange(100, dtype=np.int64) * cl.H                    # 100 hours inside week 0
        rk, rh = np.full(100, 2e-5), np.full(100, 1e-5)                         # rates per hour
        g = cl.weekly_gap(hours, rk, rh, w, min_hours=84)
        self.assertAlmostEqual(float(g[0]), 2.4)                                # 1e4 x 24 x 1e-5 = 2.4 bp/day
        self.assertTrue(np.isnan(g[1]))
        g = cl.weekly_gap(hours[:80], rk[:80], rh[:80], w, min_hours=84)        # too few matched hours
        self.assertTrue(np.isnan(g[0]))

    def test_trailing_mean(self):
        x = np.array([[1.0, np.nan, 3.0, 5.0, 7.0]])
        self.assertEqual(cl.trailing_mean(x, 2).tolist(), [[1.0, 1.0, 3.0, 4.0, 6.0]])


class TestBookPerCoin(unittest.TestCase):
    def test_coin_day_net_by_hand(self):
        trades = [{"coin": "A", "entry_day": 10, "exit_day": 13, "gross": [0.001, 0.002, -0.0005]},
                  {"coin": "B", "entry_day": 12, "exit_day": None, "gross": [0.001, 0.001, 0.001]}]
        net, held = cl.coin_day_net(trades, ["A", "B"], day0=10, n_rows=5, k=2, cost=7e-4)
        # A: (0.001 - 2 x 7e-4) / (2 x 2) x 1e4 = -1.0; 0.002 / 4 x 1e4 = 5.0; -1.25; exit legs -3.5; 0
        np.testing.assert_allclose(net[0], [-1.0, 5.0, -1.25, -3.5, 0.0])
        # B: entry legs on row 2, closing legs on the last row (still open at the end)
        np.testing.assert_allclose(net[1], [0.0, 0.0, -1.0, 2.5, -1.0])
        self.assertEqual(held.tolist(), [[True, True, True, False, False], [False, False, True, True, True]])

    def test_weekly_contribution_and_held(self):
        days = ms(2026, 1, 5) + np.arange(14, dtype=np.int64) * cl.DAY
        w = np.array([ms(2026, 1, 5), ms(2026, 1, 12)], np.int64)
        x = np.zeros((1, 14))
        x[0, :7] = 7.0
        x[0, 7:10] = 7.0
        np.testing.assert_allclose(cl.weekly_contribution(x, days, w), [[7.0, 3.0]])
        h = np.zeros((1, 14), bool)
        h[0, 9] = True
        self.assertEqual(cl.held_weekly(h, days, w).tolist(), [[False, True]])


class TestBirthsDeaths(unittest.TestCase):
    def test_death_outcome(self):
        held = np.array([[1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 0, 0]], bool)
        y, typ = cl.death_outcome(held)
        self.assertEqual(y[0, 0], 1.0)            # weeks 1-4 not held, all observed: gap death
        self.assertEqual(typ[0, 0], 1)
        self.assertEqual(y[0, 5], 0.0)            # held again the next week
        self.assertEqual(y[0, 6], 0.0)            # held again within 4 weeks (week 9)
        self.assertTrue(np.isnan(y[0, 9]))        # only 2 weeks observed after: censored
        self.assertTrue(np.isnan(y[0, 1]))        # not held: not at risk
        held = np.array([[1, 1, 0, 0, 0, 0, 0, 0]], bool)
        inu = np.array([[1, 1, 1, 0, 0, 0, 0, 0]], bool)
        y, typ = cl.death_outcome(held, inu)
        self.assertEqual((y[0, 0], y[0, 1], typ[0, 1]), (0.0, 1.0, 2))   # leaves the universe in week 3: venue death

    def test_births_and_revivals(self):
        held = np.array([[0, 1, 1, 0], [0, 0, 1, 0], [0, 0, 0, 0]], bool)
        first, ev = cl.births(held, [True, False, True])
        self.assertEqual(first.tolist(), [1, 2, -1])
        self.assertEqual(ev.tolist(), [True, False, False])   # coin 2 left-censored (no event); coin 3 never held
        self.assertEqual(cl.revivals(np.array([[1, 0, 0, 0, 0, 1], [1, 0, 0, 0, 1, 0]], bool)).tolist(), [1, 0])


class TestProfileProjectionKill(unittest.TestCase):
    def test_profile(self):
        p = cl.profile(np.array([[0, 0, 4, 4]]), np.array([[1, 0, 1, 1]], bool), np.array([[2.0, 0.0, 1.0, 3.0]]))
        self.assertEqual((p[0]["coin_weeks"], p[0]["q"], p[0]["g"], p[0]["pi"]), (2, 0.5, 2.0, 1.0))
        self.assertAlmostEqual(p[0]["income_share"], 2.0 / 6.0)
        self.assertEqual((p[4]["q"], p[4]["g"], p[4]["pi"]), (1.0, 2.0, 2.0))
        self.assertTrue(math.isnan(p[1]["q"]))

    def test_projection_by_hand(self):
        q, g = [1.0, 0.5, 0.5, 0.5, 0.25], [4.0, 3.0, 2.0, 2.0, 1.0]
        p = cl.project([30.0, 2.0], q, g, s_star=2.0, births_per_month=0.0, months=2)
        # h=1: ages 30.5 (24+), 2.5 (0-3): 2 x (0.25 x 1 + 1 x 4) / (0.25 + 1) = 6.8
        # h=2: ages 31.5 (24+), 3.5 (3-6): 2 x (0.25 + 0.5 x 3) / 0.75 = 4.6667
        np.testing.assert_allclose(p, [6.8, 2.0 * 1.75 / 0.75])
        p = cl.project([30.0, 2.0], q, g, 2.0, births_per_month=1.0, months=1)
        np.testing.assert_allclose(p, [2.0 * 8.25 / 2.25])       # one expected birth at age 0.5 (0-3)
        p = cl.project([30.0, 2.0], q, g, 2.0, 0.0, 1, half_life=1.0)
        np.testing.assert_allclose(p, [6.8 * 2 ** -0.5])
        p = cl.project([30.0, 2.0], q, g, 2.0, 0.0, 1, half_life=2.0, lag_months=1.5)
        np.testing.assert_allclose(p, [6.8 * 2 ** -1.0])
        self.assertEqual(cl.project([], q, g, 2.0, 0.0, 1).tolist(), [0.0])

    def test_kill_states(self):
        st = cl.kill_states([3.0, 2.0, 1.0, 1.2, 0.5, 0.4, 3.0])
        self.assertEqual(st, ["OK", "WATCH", "WATCH", "WATCH", "WATCH", "KILL", "KILL"])
        self.assertEqual((cl.months_until(st), cl.months_until(st, "WATCH")), (6, 2))
        self.assertEqual(cl.kill_states([1.0, np.nan, 1.0]), ["WATCH", "NO_DATA", "WATCH"])
        self.assertIsNone(cl.months_until(["OK", "WATCH"]))
        self.assertEqual(cl.kill_states([2.26]), ["OK"])          # exactly twice the hurdle is not WATCH


class TestHazardStats(unittest.TestCase):
    def test_auc_brier(self):
        self.assertAlmostEqual(cl.auc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]), 0.75)
        self.assertAlmostEqual(cl.auc([0, 1], [0.5, 0.5]), 0.5)
        self.assertTrue(math.isnan(cl.auc([1, 1], [0.2, 0.3])))
        self.assertAlmostEqual(cl.brier([0, 1], [0.2, 0.6]), 0.1)

    def test_logit(self):
        y = np.array([1, 0, 0, 0] * 50, float)
        b = cl.logit_fit(np.random.default_rng(0).normal(size=(200, 2)), y, lam=1e9)
        self.assertAlmostEqual(b[0], math.log(1 / 3), places=4)    # heavy ridge: intercept = logit of the mean
        self.assertLess(np.max(np.abs(b[1:])), 1e-6)
        rng = np.random.default_rng(1)
        x = rng.normal(size=20000)
        yy = (rng.random(20000) < 1 / (1 + np.exp(-(-1 + 2 * x)))).astype(float)
        b = cl.logit_fit(x[:, None], yy, lam=0.0)
        self.assertLess(abs(b[0] + 1), 0.08)
        self.assertLess(abs(b[1] - 2), 0.1)
        p = cl.logit_predict(np.array([[0.0]]), np.array([0.0, 1.0]))
        self.assertAlmostEqual(float(p[0]), 0.5)

    def test_standardize(self):
        tr, te = cl.standardize([[1.0], [3.0], [np.nan]], [[np.nan], [5.0]])
        sd = math.sqrt(2 / 3)
        np.testing.assert_allclose(tr.ravel(), [-1 / sd, 1 / sd, 0.0])
        np.testing.assert_allclose(te.ravel(), [0.0, 3 / sd])

    def test_block_draws_keep_groups(self):
        g = np.array([0, 0, 1, 2, 2, 2])
        for idx in cl.block_draws(g, 20, seed=3):
            counts = np.bincount(g[idx], minlength=3)
            self.assertTrue(all(c % s == 0 for c, s in zip(counts, (2, 1, 3))))


class TestSlopeHolm(unittest.TestCase):
    def test_twoway_fe_slope_exact(self):
        rng = np.random.default_rng(2)
        week = np.repeat(np.arange(6), 5)
        coin = np.tile(np.arange(5), 6)
        x = rng.normal(size=30)
        y = 3.0 * x + np.array([10, -2, 4, 0, 1, 7])[week]                 # week effects, no noise
        r = cl.twoway_fe_slope(y, x, week, coin)
        self.assertAlmostEqual(float(r["beta"][0]), 3.0, places=10)
        self.assertEqual((r["n"], r["weeks"], r["coins"]), (30, 6, 5))
        y2 = y + rng.normal(size=30)
        r2 = cl.twoway_fe_slope(y2, x, week, coin)
        self.assertTrue(np.isfinite(r2["se"][0]) and r2["se"][0] > 0)

    def test_holm(self):
        rej, adj = cl.holm([0.01, 0.04, 0.03])
        self.assertEqual(rej.tolist(), [True, False, False])
        np.testing.assert_allclose(adj, [0.03, 0.06, 0.06])
        self.assertAlmostEqual(cl.norm_sf(1.6448536), 0.05, places=6)


if __name__ == "__main__":
    unittest.main()
