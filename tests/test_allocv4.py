"""Known-answer tests for allocator v4 (ALLOCATOR4, lab/allocv4.py and its wiring in scripts/allocate.py).
Hand-computed cases; no network, no reserved row."""
import importlib.util
import json
import math
import sys
import types
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import allocator as al  # noqa: E402
from lab import allocv4 as v4  # noqa: E402

_spec = importlib.util.spec_from_file_location("allocate_v4_test", ROOT / "scripts" / "allocate.py")
allocate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(allocate)

LN2 = math.log(2.0)


class DecayMixture(unittest.TestCase):
    def test_window_mean_by_hand(self):
        self.assertEqual(v4.window_mean(None, -10.0, 5.0), 1.0)
        # H 10 over [0, 10]: 10 / (10 ln 2) (1 - 1/2) = 0.5 / ln 2
        self.assertAlmostEqual(v4.window_mean(10.0, 0.0, 10.0), 0.5 / LN2, places=12)
        # zero-length window at t = 5 with H = 5: 2^-1
        self.assertAlmostEqual(v4.window_mean(5.0, 5.0, 5.0), 0.5, places=12)
        # a past window [-365, 0] with H 365: (2^1 - 2^0) / ln 2
        self.assertAlmostEqual(v4.window_mean(365.0, -365.0, 0.0), 1.0 / LN2, places=12)
        # the allocator's decay_factor is the window [0, T]
        self.assertAlmostEqual(v4.window_mean(170.0, 0.0, 365.0), al.decay_factor(170.0, 365.0), places=12)

    def test_no_decay_model_is_the_allocator_posterior(self):
        prior = (0.15821, 0.04852, 0.28144, 0.10382)
        F = v4.model_posterior(6.65, 0.9719, (-380.0, -37.0), [(3.457, 1.3532, (-33.0, -3.0))], prior)
        m0, v0 = al.shrinkage_prior(6.65, 0.9719, *prior)
        m, v = al.normal_update(m0, v0, [(3.457, 1.3532)])
        self.assertAlmostEqual(F["m"], m, places=12)
        self.assertAlmostEqual(F["v"], v, places=12)
        self.assertEqual(F["factor"], 1.0)

    def test_simple_case_by_hand(self):
        # beta 1, sd_beta 0, tau 0: prior N(IS, se^2) = N(2, 1); one read 4 +- 1 -> N(3, 1/2);
        # marginal likelihood N(4; 2, 1 + 1) = exp(-1) / sqrt(4 pi)
        prior = (1.0, 1.0, 1.0, 0.0)
        F = v4.model_posterior(2.0, 1.0, (-365.0, 0.0), [(4.0, 1.0, (0.0, 0.0))], prior)
        self.assertAlmostEqual(F["m"], 3.0, places=12)
        self.assertAlmostEqual(F["v"], 0.5, places=12)
        self.assertAlmostEqual(F["log_ml"], -1.0 - 0.5 * math.log(4 * math.pi), places=12)
        # H 365: IS window mean 1 / ln 2, read at t = 0 (mean 1), so IS projects by ln 2: prior N(2 ln 2, ln2^2);
        # the forward year keeps 0.5 / ln 2 of the level at t = 0
        D = v4.model_posterior(2.0, 1.0, (-365.0, 0.0), [(4.0, 1.0, (0.0, 0.0))], prior, 365.0)
        m0, v0 = 2 * LN2, LN2 ** 2
        self.assertAlmostEqual(D["prior_m"], m0, places=12)
        self.assertAlmostEqual(D["prior_v"], v0, places=12)
        mp, vp = (m0 / v0 + 4.0) / (1 / v0 + 1.0), 1.0 / (1 / v0 + 1.0)
        f = 0.5 / LN2
        self.assertAlmostEqual(D["factor"], f, places=12)
        self.assertAlmostEqual(D["m"], f * mp, places=12)
        self.assertAlmostEqual(D["v"], f * f * vp, places=12)
        self.assertAlmostEqual(D["log_ml"], -0.5 * (math.log(2 * math.pi * (v0 + 1)) + (4 - m0) ** 2 / (v0 + 1)),
                               places=12)
        mx = v4.decay_mixture(2.0, 1.0, (-365.0, 0.0), [(4.0, 1.0, (0.0, 0.0))], prior, 365.0, 0.5)
        w = mx["weights"]
        r = math.exp(D["log_ml"] - F["log_ml"])
        self.assertAlmostEqual(w[1], r / (1 + r), places=12)
        self.assertAlmostEqual(mx["m"], w[0] * 3.0 + w[1] * f * mp, places=12)
        self.assertAlmostEqual(mx["v"], w[0] * (0.5 + 9) + w[1] * (f * f * vp + (f * mp) ** 2) - mx["m"] ** 2,
                               places=12)

    def test_bma_weights_and_implied_obs(self):
        np.testing.assert_allclose(v4.bma_weights([0.0, math.log(3.0)], [0.5, 0.5]), [0.25, 0.75], rtol=1e-12)
        np.testing.assert_allclose(v4.bma_weights([-5.0, 0.0], [1.0, 0.0]), [1.0, 0.0])
        # N(0, 1) updated with 2 +- 1 is N(1, 1/2); the inverse recovers the read
        x, se = v4.implied_obs(0.0, 1.0, 1.0, 0.5)
        self.assertAlmostEqual(x, 2.0, places=12)
        self.assertAlmostEqual(se, 1.0, places=12)
        with self.assertRaises(ValueError):
            v4.implied_obs(0.0, 1.0, 1.0, 1.0)

    def test_mixture_draw_by_hand(self):
        comps = [{"m": 1.0, "v": 4.0}, {"m": 10.0, "v": 0.0}]
        got = v4.mixture_draw([1.0, 1.0, 0.5], [0.1, 0.3, 0.9], comps, [0.25, 0.75])
        np.testing.assert_allclose(got, [3.0, 10.0, 10.0])

    def test_run_wiring_time_axis(self):
        self.assertEqual(allocate.days_from_ref(*allocate.R510_WINDOW), (-33.0, -3.0))
        self.assertEqual(allocate.days_from_ref("2026-12-23", "2026-12-23"), (0.0, 1.0))
        self.assertAlmostEqual(allocate.MIX_HALF_LIFE, 5.6 * 365.25 / 12, places=9)


class TransferFreeze(unittest.TestCase):
    def test_window_paths_and_excursion_by_hand(self):
        x, c = v4.window_paths([0.01, -0.02, 0.03], [0.0, 0.05, 0.01], [1], 3)
        np.testing.assert_allclose(x, [[0.05, 0.01, 0.0]])
        np.testing.assert_allclose(c, [[0.0, -0.02, 0.01]])
        # mm 0.25: terms 0.05, 0.01 + 0.02 / 1.25 = 0.026, 0 - 0.01 / 1.25 = -0.008 -> 0.05
        self.assertAlmostEqual(v4.freeze_excursion(x, c, 0.25)[0], 0.05, places=12)
        # a tail day of 0.10 on day 1: 0.10 + 0.02 / 1.25 = 0.116
        self.assertAlmostEqual(v4.freeze_excursion(x, c, 0.25, [0.10], [1])[0], 0.116, places=12)
        # a steady loss: R -0.1, -0.1, 0 and X 0, 0, 0.05: terms 0, 0.08, 0.05 + 0.2 / 1.25 = 0.21
        x2, c2 = v4.window_paths([-0.1, -0.1, 0.0], [0.0, 0.0, 0.05], [0], 3)
        self.assertAlmostEqual(v4.freeze_excursion(x2, c2, 0.25)[0], 0.21, places=12)

    def test_band_start_and_loss(self):
        self.assertAlmostEqual(v4.band_start(0.335, 0.6), 0.201, places=12)
        # v3's netted loss KAT: 0.5 x 2 x (0.05 (1 + 0.3348) + 0.00175) = 6.849%
        self.assertAlmostEqual(v4.netted_liq_loss(2.0, 0.05, 0.3348, 0.00175), 0.06849, places=12)

    def test_freeze_loss_end_to_end(self):
        # Kraken account loses 15% a day for 2 days, Hyperliquid gains it; the tail day is the grid's 1% move.
        # Kraken: Y = max(0, 0.15 / 1.05, tail 0.01 + {0, 0.15} / 1.05) >= 0.142857; HL: Y <= 0.01.
        rows = np.array([[-0.15, 0.0, 0.15, 0.0], [-0.15, 0.0, 0.15, 0.0]])
        acc = {"rows": rows, "x": [0.005, 0.01], "f_kraken": [1e6, 1e5], "f_hl": [1e6, 1e5]}
        carry = al.Book("CARRY_KHL", 1.0, 0.0, levered=True, mm=(0.05, 1 / 6), liq_extra=0.00175)
        base = {"S": 64}
        loss2, i2 = allocate.freeze_loss(acc, base, carry, 2.0, "band", days=2)
        d2 = al.mixed_liq_moves(2.0, 0.05, 1 / 6)
        self.assertAlmostEqual(i2["d_start"]["kraken"], 0.6 * d2[0], places=12)   # 0.6 x 33.5% = 20.1% > Y
        self.assertEqual((i2["p_liq_kraken_account"], i2["p_liq_hl_account"]), (0.0, 0.0))
        self.assertEqual(float(loss2.max()), 0.0)
        loss3, i3 = allocate.freeze_loss(acc, base, carry, 3.0, "band", days=2)
        d3 = al.mixed_liq_moves(3.0, 0.05, 1 / 6)
        self.assertLess(0.6 * d3[0], 0.15 / 1.05)                                   # 0.6 x 19.2% = 11.5%
        self.assertEqual((i3["p_liq_kraken_account"], i3["p_liq_hl_account"]), (1.0, 0.0))
        np.testing.assert_allclose(loss3, 0.5 * 3.0 * (0.05 * (1 + 0.6 * d3[0]) + 0.00175))
        # from the centre (19.2%) the same path does not liquidate
        _, ic = allocate.freeze_loss(acc, base, carry, 3.0, "centre", days=2)
        self.assertEqual(ic["p_liq_kraken_account"], 0.0)


class PricedTail(unittest.TestCase):
    def test_first_priced(self):
        self.assertEqual(v4.first_priced([0, 0, 0.1, 0], [0, 0, 0, 0.2]), 2)
        with self.assertRaises(ValueError):
            v4.first_priced([0, 0], [0, 0])

    def test_pooled_tail_pools_the_excursions(self):
        # identity filter (mu 0, sigma 1) and an empirical tail: W pooled = [1, 2] + [3, 4] (first day dropped);
        # P(W > 2.5) = 1/2 for both accounts, although account a's own excursions are all below 2.5
        def fit(R):
            return {"mu": 0.0, "phi": 0.0, "omega": 1.0, "a": 0.0, "b": 0.0, "ok": True}

        def filt(R, p):
            n = len(R)
            return np.zeros(n - 1), np.ones(n - 1), None, None, None

        class Emp:
            def __init__(self, w, frac=0.1):
                self.w = np.sort(np.asarray(w, float))

            def sf(self, x):
                return 1.0 - np.searchsorted(self.w, np.asarray(x, float), side="right") / len(self.w)
        (pa, pb), tm, fits = v4.pooled_tail([([0, 0, 0], [9, 1, 2]), ([0, 0, 0], [9, 3, 4])], fit, filt, Emp)
        np.testing.assert_allclose(tm.w, [1, 2, 3, 4])
        self.assertAlmostEqual(pa(2.5), 0.5, places=12)
        self.assertAlmostEqual(pb(2.5), 0.5, places=12)
        self.assertTrue(fits[0]["ok"])

    def test_priced_accounts_drop_the_zero_filled_days(self):
        # v4's fit, now the 'summer' stress fit: SIZING's file, 175 zero-filled days dropped
        na = allocate.netted_accounts(fit="summer")
        self.assertEqual(na["zero_filled_days_dropped"], 175)
        self.assertEqual((na["window"][0], na["days"]), ("2026-06-01", 122))
        self.assertLess(na["window"][1], "2026-10-01")
        self.assertEqual(len(na["net_share"]), 297)
        self.assertTrue((np.asarray(na["rows"])[:, 0] != 0).any())
        v3 = allocate.netted_accounts()
        self.assertEqual(v3["days"], 297)                 # the v3 call is unchanged
        with self.assertRaises(ValueError):
            allocate.netted_accounts(fit="122")

    def test_default_reads_sizing2_and_the_stress_row_reads_the_summer_fit(self):
        # v4.1 default: SIZING2's file (R928), 297 priced days, none dropped; experiments/x_sizing_v2/FINDINGS.md T3:
        # pooled xi 0.216 (59 of 592), P(liq)/yr at 2x Kraken 0.00064 / HL 0.00042
        na = allocate.netted_accounts(fit="priced")
        self.assertEqual(na["source"], "experiments/x_sizing_v2/results/accounts_daily.csv")
        self.assertEqual((na["window"], na["days"], na["zero_filled_days_dropped"]),
                         (["2025-12-08", "2026-09-30"], 297, 0))
        self.assertIs(allocate.netted_priced(), na)       # the freeze's fallback reads the same default
        g = na["fit"]["pooled_gpd"]
        self.assertEqual((g["k"], g["n"]), (59, 592))
        self.assertAlmostEqual(g["xi"], 0.216, places=3)
        # The lab host gives 0.000635 / 0.000421 and CI 0.000635 +- 1e-6 (BLAS differences), so compare with a 3%
        # band: it still separates this fit from the summer fit (0.023 / 0.017) by a factor of 36.
        self.assertAlmostEqual(na["p_liq_per_year"]["2.0"]["kraken"], 0.000635, delta=0.00002)
        self.assertAlmostEqual(na["p_liq_per_year"]["2.0"]["hl"], 0.000421, delta=0.000013)
        # the stress row 'summer 2026 regime': v4's 122-day fit (docs/reviews/allocator_v4_20261223.md section 3:
        # xi 0.40 on 242 points, 24 above u; 2x Kraken 0.023 / HL 0.017)
        su = allocate.netted_accounts(fit="summer")
        self.assertEqual(su["source"], "experiments/x_sizing_v1/results/accounts_daily.csv")
        self.assertEqual((su["fit"]["pooled_gpd"]["k"], su["fit"]["pooled_gpd"]["n"]), (24, 242))
        # The 122-day fit is numerically unstable across machines: the same 242 points and 24 exceedances give xi 0.404
        # on the lab host and 0.518 on GitHub's runner (the GARCH step converges elsewhere). Check only that it is the
        # heavy summer tail, far above the 297-day default (0.0006 a year at 2x).
        self.assertTrue(0.30 <= su["fit"]["pooled_gpd"]["xi"] <= 0.60, su["fit"]["pooled_gpd"]["xi"])
        self.assertTrue(0.01 <= su["p_liq_per_year"]["2.0"]["kraken"] <= 0.08, su["p_liq_per_year"]["2.0"])
        self.assertTrue(0.005 <= su["p_liq_per_year"]["2.0"]["hl"] <= 0.06, su["p_liq_per_year"]["2.0"])
        self.assertIn("summer 2026 regime", allocate.SUMMER_ROW)
        # the wiring: run's default options give CARRY_KHL SIZING2's tail; the stress row's change gives the summer fit
        pop = allocate.load_population()
        post = allocate.posteriors(pop)
        rates = json.loads(allocate.RATES.read_text())
        checks = allocate.load_checks(None)
        o = allocate.v2_options(types.SimpleNamespace())
        self.assertEqual(o["tail_fit"], "priced")
        for fit, want in (("priced", na), ("summer", su)):
            basket = allocate.build_v2(pop, post, checks, rates, 10000.0, {**o, "tail_fit": fit})[3]
            self.assertIs(basket["accounts"], want)


class LevelInput(unittest.TestCase):
    def test_level_inputs(self):
        pop = allocate.load_population()
        eff, se, win, _ = allocate.carry_level(pop, "whole")
        self.assertEqual((eff, se), (6.65, float(pop["CARRY_KHL"]["is_se"])))
        x = allocate.carry_daily(allocate.REGIME_START)
        self.assertEqual(len(x), 121)                     # 2026-06-02..2026-09-30
        self.assertEqual(len(allocate.carry_daily()), 297)
        eff, se, win, _ = allocate.carry_level(pop, "current")
        self.assertAlmostEqual(eff, float(x.mean()), places=12)
        self.assertAlmostEqual(se, float(x.std(ddof=1)) / math.sqrt(121), places=12)
        self.assertEqual(win, ("2026-06-02", "2026-09-30"))
        p = allocate.posteriors(pop, level="current")["CARRY_KHL"]
        m0, v0 = al.shrinkage_prior(eff, se, *(float(pop["CARRY_KHL"][k]) for k in ("beta", "beta_lo", "beta_hi",
                                                                                     "tau")))
        self.assertAlmostEqual(p[2], m0, places=12)
        self.assertAlmostEqual(p[3], v0, places=12)
        with self.assertRaises(ValueError):
            allocate.carry_level(pop, "recent")


if __name__ == "__main__":
    unittest.main()
