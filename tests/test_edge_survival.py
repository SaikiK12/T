"""Known-answer tests of scripts/edge_survival.py (EDGESURVIVAL, 2026-12-22). Offline.

Freireich (Gehan 1965) leukaemia remission data, weeks; 6-MP arm with + = censored:
6 6 6 6+ 7 9+ 10 10+ 11+ 13 16 17+ 19+ 20+ 22 23 25+ 32+ 32+ 34+ 35+; placebo arm: 1 1 2 2 3 4 4 5 5 8 8 8 8 11 11 12
12 15 17 22 23 (all events). Textbook values: Kaplan-Meier of the 6-MP arm 0.857, 0.807, 0.753, 0.690, 0.627, 0.538,
0.448 at 6, 7, 10, 13, 16, 22, 23, medians 23 and 8 weeks; log-rank chi-square 16.79; Cox coefficient of placebo
1.572 (se 0.412, likelihood ratio 16.35) with Efron ties and 1.509 (se 0.410) with Breslow's (R survival::coxph).
"""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import edge_survival as es  # noqa: E402

MP_T = [6, 6, 6, 6, 7, 9, 10, 10, 11, 13, 16, 17, 19, 20, 22, 23, 25, 32, 32, 34, 35]
MP_E = [1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0]
PL_T = [1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23]
T = np.r_[MP_T, PL_T].astype(float)
E = np.r_[MP_E, [1] * 21]
X = np.r_[np.zeros(21), np.ones(21)]


class KaplanMeier(unittest.TestCase):
    def test_freireich_6mp(self):
        f = es.km(MP_T, MP_E)
        want = {6: 0.857, 7: 0.807, 10: 0.753, 13: 0.690, 16: 0.627, 22: 0.538, 23: 0.448}
        got = dict(zip(f["time"].tolist(), f["S"].tolist()))
        for t, s in want.items():
            self.assertAlmostEqual(got[t], s, places=3)
        self.assertEqual(f["median"], 23.0)
        # R survfit (conf.type 'log'): median 23, 95% interval [16, NA]
        self.assertEqual(f["median_lo"], 16.0)
        self.assertTrue(math.isnan(f["median_hi"]))
        # Greenwood at 6 weeks: S^2 x 3/(21 x 18), se 0.0764 (Kleinbaum & Klein)
        self.assertAlmostEqual(f["S"][0] * math.sqrt(f["greenwood"][0]), 0.0764, places=4)

    def test_freireich_placebo_and_logrank(self):
        self.assertEqual(es.km(PL_T, [1] * 21)["median"], 8.0)
        chi2, p = es.logrank(T, E, X)
        self.assertAlmostEqual(chi2, 16.79, places=2)
        self.assertLess(p, 1e-4)


class Cox(unittest.TestCase):
    def test_freireich_efron(self):
        c = es.cox_fit(T, E, X[:, None])
        self.assertAlmostEqual(c["beta"][0], 1.5721, places=3)
        self.assertAlmostEqual(c["se"][0], 0.4124, places=3)
        self.assertAlmostEqual(2 * (c["loglik"] - c["loglik0"]), 16.35, places=2)

    def test_freireich_breslow(self):
        c = es.cox_fit(T, E, X[:, None], ties="breslow")
        self.assertAlmostEqual(c["beta"][0], 1.5092, places=3)
        self.assertAlmostEqual(c["se"][0], 0.4096, places=3)

    def test_counting_process_split_is_invariant(self):
        # splitting every subject into daily rows (start, stop] with a constant covariate leaves the fit unchanged
        st, sp, ev, xx = [], [], [], []
        for t, e, x in zip(T, E, X):
            for a in range(1, int(t) + 1):
                st.append(a - 1)
                sp.append(a)
                ev.append(int(e and a == int(t)))
                xx.append(x)
        c = es.cox_fit(np.array(sp, float), np.array(ev), np.array(xx)[:, None], start=np.array(st, float))
        self.assertAlmostEqual(c["beta"][0], 1.5721, places=3)
        self.assertAlmostEqual(c["se"][0], 0.4124, places=3)

    def test_time_varying_covariate_and_ph_check(self):
        # simulated: hazard 0.05 x exp(0.7 z), z redrawn every day; the fit recovers 0.7 and PH is not rejected
        rng = np.random.default_rng(1)
        st, sp, ev, zz = [], [], [], []
        for _ in range(3000):
            a = 0
            while a < 60:
                z = rng.normal()
                a += 1
                dead = rng.random() < 1 - math.exp(-0.05 * math.exp(0.7 * z))
                st.append(a - 1)
                sp.append(a)
                ev.append(int(dead))
                zz.append(z)
                if dead:
                    break
        c = es.cox_fit(np.array(sp, float), np.array(ev), np.array(zz)[:, None], start=np.array(st, float))
        self.assertAlmostEqual(c["beta"][0], 0.7, delta=0.06)
        self.assertGreater(es.zph(c)["p"][0], 0.01)

    def test_ph_violation_detected(self):
        # the effect of x reverses with time: hazard ratio 4 before day 10 and 1/4 after
        rng = np.random.default_rng(2)
        st, sp, ev, xx = [], [], [], []
        for i in range(4000):
            x = i % 2
            a = 0
            while a < 40:
                a += 1
                hr = 4.0 if a <= 10 else 0.25
                dead = rng.random() < 1 - math.exp(-0.04 * (hr if x else 1.0))
                st.append(a - 1)
                sp.append(a)
                ev.append(int(dead))
                xx.append(x)
                if dead:
                    break
        c = es.cox_fit(np.array(sp, float), np.array(ev), np.array(xx, float)[:, None], start=np.array(st, float))
        self.assertLess(es.zph(c)["p"][0], 1e-6)

    def test_cluster_sandwich_runs(self):
        c = es.cox_fit(T, E, X[:, None], clusters={"pair": np.arange(42) // 2})
        self.assertTrue(np.isfinite(c["se_by"]["pair"][0]) and c["se_by"]["pair"][0] > 0)


class Parametric(unittest.TestCase):
    def test_exponential_special_case(self):
        # with the shape fixed at 1 the MLE rate is events / exposure; the free Weibull fit on placebo is near 1.37
        w = es.param_fit(PL_T, [1] * 21, "weibull")
        self.assertAlmostEqual(w["shape"], 1.37, delta=0.01)
        # score equations of the exact-time Weibull MLE: lambda^k = sum t^k / d and
        # 1/k + mean(log t over deaths) - sum t^k log t / sum t^k = 0
        t = np.array(PL_T, float)
        k, lam = w["shape"], w["scale"]
        self.assertAlmostEqual(lam ** k, (t ** k).sum() / 21, delta=1e-3 * lam ** k)
        self.assertAlmostEqual(1 / k + np.log(t).mean() - (t ** k * np.log(t)).sum() / (t ** k).sum(), 0, places=5)
        self.assertAlmostEqual(21 / t.sum(), 0.11538, places=5)

    def test_shape_recovery_interval_censored(self):
        rng = np.random.default_rng(3)
        for k in (0.6, 1.0, 1.8):
            t = 20.0 * rng.weibull(k, 20000)
            life = np.maximum(np.ceil(t), 1)
            cens = np.minimum(life, 120)
            ev = (life <= 120).astype(int)
            w = es.param_fit(cens, ev, "weibull", interval=True)
            self.assertAlmostEqual(w["shape"], k, delta=0.04)
            self.assertAlmostEqual(w["scale"], 20.0, delta=0.8)

    def test_loglogistic_and_residual_life(self):
        rng = np.random.default_rng(4)
        u = rng.random(20000)
        t = 10.0 * (u / (1 - u)) ** (1 / 2.0)          # log-logistic scale 10, shape 2
        ll = es.param_fit(t, np.ones(len(t), int), "loglogistic")
        self.assertAlmostEqual(ll["shape"], 2.0, delta=0.05)
        self.assertAlmostEqual(es.param_median(ll), 10.0, delta=0.3)
        # exponential (k = 1): memoryless, residual life = scale at every age
        for a in (0.0, 5.0, 50.0):
            self.assertAlmostEqual(float(es.residual_life_weibull(7.0, 1.0, a)), 7.0, places=5)
        # k < 1: residual life grows with age; k > 1: it shrinks
        e = es.residual_life_weibull(10.0, 0.5, np.array([0.0, 10.0, 50.0]))
        self.assertTrue(e[0] < e[1] < e[2])
        self.assertAlmostEqual(e[0], 10.0 * math.gamma(3.0), places=4)    # lambda Gamma(1 + 1/k)
        e = es.residual_life_weibull(10.0, 2.0, np.array([0.0, 10.0, 50.0]))
        self.assertTrue(e[0] > e[1] > e[2])


class CompetingRisks(unittest.TestCase):
    def test_aalen_johansen_hand_case(self):
        # times 1 (cause 1), 2 (cause 2), 3 (censored), 4 (cause 1); n = 4
        aj = es.aalen_johansen([1, 2, 3, 4], [1, 2, 0, 1])
        # t=1: CIF1 = 1/4; t=2: S(1-) = 3/4, CIF2 = 3/4 x 1/3 = 1/4; t=4: S(4-) = 1/2, CIF1 += 1/2 x 1/1
        self.assertAlmostEqual(aj["cif"][1][-1], 0.75)
        self.assertAlmostEqual(aj["cif"][2][-1], 0.25)
        self.assertAlmostEqual(aj["cif"][1][-1] + aj["cif"][2][-1], 1 - aj["S"][-1])

    def test_sum_equals_one_minus_km(self):
        cause = E * (1 + (X == 1))
        aj = es.aalen_johansen(T, cause)
        f = es.km(T, E)
        self.assertAlmostEqual(aj["cif"][1][-1] + aj["cif"][2][-1], 1 - f["S"][-1], places=12)


class Episodes(unittest.TestCase):
    def test_open_close_censor_on_hand_built_series(self):
        days = np.arange(100, 120)
        #     0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18 19
        g = [0, 0, 0, 3, 3, 3, 2, 1, 0, -2, -2, -2, 0, 6, 6, 6, -9, -9, 5, 5]
        eps, c = es.episodes_from_series(days, np.array(g, float), theta=2.0)
        # 3-day mean: index 4 = 2.0 (not > 2), 5 = 3 > 2 -> opens on day 105; first mean < 0 is index 9 ((1+0-2)/3)
        # -> close on 109, life 4, -1/3 above -2 -> convergence; reopens at 14 ((0+6+6)/3 = 4) and closes at 16
        # ((6+6-9)/3 = 1 >= 0, so 17: (6-9-9)/3 = -4 < -2) -> reversal, life 3; 18 (-9-9+5)/3 < 0, 19 (-9+5+5)/3 > 0
        self.assertEqual(len(eps), 2)
        a, b = eps
        self.assertEqual((days[a["open"]], days[a["close"]], a["life"], a["event"], a["cause"]),
                         (105, 109, 4, 1, "convergence"))
        self.assertEqual((days[b["open"]], days[b["close"]], b["life"], b["event"], b["cause"]),
                         (114, 117, 3, 1, "reversal"))
        self.assertEqual(c, {"left_censored": 0, "zero_life": 0})

    def test_censoring_by_data_end_and_by_break(self):
        days = np.r_[np.arange(0, 8), np.arange(10, 16)]
        g = np.array([0, 0, 0, 5, 5, 5, 5, 5, 0, 0, 0, 5, 5, 5], float)
        eps, _ = es.episodes_from_series(days, g, theta=2.0)
        # run 1: mean index 3 = 5/3 <= 2, index 4 = 10/3 > 2 -> opens on day 4, never closes, censored on day 7 (break)
        # run 2 (days 10..15): mean on 12 = 0, 13 = 5/3, 14 = 10/3 -> opens 14, censored at the end (15)
        self.assertEqual([(days[e["open"]], days[e["close"]], e["life"], e["event"], e["censor"]) for e in eps],
                         [(4, 7, 3, 0, "break"), (14, 15, 1, 0, "end")])

    def test_left_censored_run_is_dropped(self):
        days = np.arange(10)
        g = np.array([5, 5, 5, 5, -5, -5, 0, 5, 5, 5], float)
        eps, c = es.episodes_from_series(days, g, theta=2.0)
        # already open on the run's first mean (5 > 2): dropped; it closes at index 5 ((5-5-5)/3 < 0)
        # then index 8 ((0+5+5)/3 = 3.33 > 2, index 7 (-5+0+5)/3 = 0) opens on day 8, censored on 9
        self.assertEqual(c["left_censored"], 1)
        self.assertEqual([(e["open"], e["close"], e["event"]) for e in eps], [(8, 9, 0)])

    def test_competing_risk_labels_use_the_reversal_threshold(self):
        days = np.arange(8)
        g = np.array([0, 0, 0, 9, 0, -2, -4, -4], float)
        # mean: idx2 0, idx3 3 > 2.5 open; idx4 3, idx5 7/3, idx6 -2 < 0: reversal if -2 < -rev
        eps, _ = es.episodes_from_series(days, g, theta=2.5, rev=2.5)
        self.assertEqual(eps[0]["cause"], "convergence")
        eps, _ = es.episodes_from_series(days, g, theta=2.5, rev=1.0)
        self.assertEqual(eps[0]["cause"], "reversal")

    def test_static_rule_r275(self):
        days = np.arange(40)
        g = np.r_[np.zeros(14), np.full(10, 3.0), np.zeros(16)]
        tr = es.static_trades(days, g, th=1.37, lookback=14)
        # trailing 14-day mean reaches 1.37 when 7 days of 3.0 are in (21/14 = 1.5 >= 1.37, 18/14 < 1.37): day 20;
        # exits when the mean falls below 0.685: 9 days of 3.0 remain at 27/14, ... 3 days (9/14 = 0.64) on day 34
        self.assertEqual(tr, [(20, 34)])

    def test_design_class_from_radar_mechanism(self):
        self.assertEqual(es.design_class("kraken", "hyperliquid"), "design")
        self.assertEqual(es.design_class("hyperliquid", "kraken"), "inverse")
        self.assertEqual(es.design_class("binance", "hyperliquid"), "level")
        self.assertEqual(es.design_class("dydx", "deribit"), "level")


class HazardExit(unittest.TestCase):
    def test_osla_on_toy(self):
        # expected carry of the next day given survival, by age 0..5
        m_next = [4.0, 3.0, 2.0, 1.0, -0.5, -1.0]
        self.assertEqual(es.osla_exit_age(m_next, kappa=0.0), 4)
        self.assertEqual(es.osla_exit_age(m_next, kappa=1.5), 3)
        self.assertIsNone(es.osla_exit_age([1.0, 1.0, 1.0], kappa=0.0))

    def test_bellman_agrees_with_osla_when_monotone(self):
        # rising hazard, falling alive carry, death-day loss: the one-step rule is optimal (monotone case)
        A = 30
        h = np.minimum(0.02 * np.arange(A), 0.9)
        g_alive = 5.0 - 0.15 * np.arange(A)
        g_death = np.full(A, -6.0)
        m_next = (1 - h[1:]) * g_alive[1:] + h[1:] * g_death[1:]
        a_osla = es.osla_exit_age(np.r_[m_next, -1e9], kappa=0.0, min_age=0)
        V, stop = es.bellman_exit(h, g_alive, g_death, kappa=0.0, cost=7.0)
        self.assertEqual(min(stop), a_osla)
        # the exit cost is paid in every branch, so it does not move the stopping age
        _, stop0 = es.bellman_exit(h, g_alive, g_death, kappa=0.0, cost=0.0)
        self.assertEqual(min(stop0), a_osla)
        # a higher opportunity cost of capital stops earlier
        _, stop_k = es.bellman_exit(h, g_alive, g_death, kappa=2.0, cost=7.0)
        self.assertLess(min(stop_k), a_osla)

    def test_daily_book_accounting(self):
        # one position entered on day DAY_LO + 5 with carry 2, 3, -1 and a round trip of 10 bp: net = 4 - k x 10
        pos = [(es.DAY_LO + 5, np.array([2.0, 3.0, -1.0]), 10.0)]
        for k in (1, 2, 3):
            pnl, held = es.daily_book(pos, k)
            self.assertAlmostEqual(pnl.sum(), 4.0 - 10.0 * k)
            self.assertEqual(held.sum(), 3)
            self.assertAlmostEqual(pnl[5], -5.0 * k)          # half the round trip on the entry day
            self.assertAlmostEqual(pnl[8], -1.0 - 5.0 * k)    # last carry day = exit day


if __name__ == "__main__":
    unittest.main()
