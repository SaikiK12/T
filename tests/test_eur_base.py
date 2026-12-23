"""Known-answer tests for lab/eur_base.py (EUR-base returns, CIP hedges, French after-tax cash)."""
import math
import unittest

import numpy as np

from lab import eur_base as eb


class Cip(unittest.TestCase):
    def test_forward_points_hand_case(self):
        # r_USD 4%, r_EUR 2%, one year: F/S - 1 = 1.02 / 1.04 - 1 = -0.0192307692...
        self.assertAlmostEqual(eb.forward_points(0.04, 0.02), 1.02 / 1.04 - 1, places=15)
        self.assertAlmostEqual(eb.forward_points(0.04, 0.02), -0.019230769230769, places=12)
        # a basis of -20 bp on the EUR leg: 1.018 / 1.04 - 1
        self.assertAlmostEqual(eb.forward_points(0.04, 0.02, basis=-0.002), 1.018 / 1.04 - 1, places=15)

    def test_hedged_bill_earns_the_eur_rate(self):
        # bill = OIS: 3 months at 4% hedged into EUR at 2% gives 2%: (1.01)(1.005 / 1.01) - 1 = 0.005 a quarter
        self.assertAlmostEqual(eb.hedged_bill(0.04, 0.04, 0.02, tau=0.25), 0.02, places=12)
        self.assertAlmostEqual(eb.hedged_bill(0.04, 0.04, 0.02, basis=-0.002, tau=1.0), 0.018, places=12)
        # a bill 28 bp above OIS keeps about that spread: (1.011125)(1.0061125 / 1.010425) - 1, over 0.25
        x = (1.011125 * 1.0061125 / 1.010425 - 1) / 0.25
        self.assertAlmostEqual(eb.hedged_bill(0.0445, 0.0417, 0.02445, tau=0.25), x, places=12)
        self.assertAlmostEqual(x, 0.02445 + 0.0028, delta=0.0002)

    def test_hedge_sign_on_wealth(self):
        # 1000 USD at EURUSD 1.07 -> 1.17; a LONG EURUSD perp of 934.58 EUR (1000 USD) offsets the fall of the USD
        p0, p1, usd = 1.07, 1.17, 1000.0
        w0 = usd / p0
        s = eb.usd_return_in_eur(p0, p1)
        self.assertAlmostEqual(s, 1.07 / 1.17 - 1, places=15)
        long_pnl_usd = (usd / p0) * (p1 - p0)
        w1 = (usd + long_pnl_usd) / p1
        self.assertAlmostEqual(w1 / w0 - 1, 0.0, places=12)
        self.assertAlmostEqual(float(eb.eur_return(0.0, s, h=1.0)), w1 / w0 - 1, places=12)
        # unhedged: -8.547%; a SHORT EURUSD position doubles the loss instead of hedging it
        self.assertAlmostEqual(float(eb.eur_return(0.0, s)), -0.0854700854700855, places=12)
        short_w1 = (usd - long_pnl_usd) / p1
        self.assertAlmostEqual(float(eb.eur_return(0.0, s, h=-1.0)), short_w1 / w0 - 1, places=12)

    def test_perp_hedge_carry(self):
        # long pays 0.5 bp/day for a year, 5 bp fee + 1 bp half-spread per side: -(182.5 + 12) bp
        self.assertAlmostEqual(eb.perp_hedge_carry(0.5, fee_bp=5, spread_bp=1), -0.01945, places=12)


class HedgeRatio(unittest.TestCase):
    def test_extremes(self):
        r, s = 0.06, -0.05
        self.assertAlmostEqual(float(eb.eur_return(r, s, h=0.0)), (1 + r) * (1 + s) - 1, places=15)
        # h = 1 with no carry: only the P&L stays exposed, R (1 + s)
        self.assertAlmostEqual(float(eb.eur_return(r, s, h=1.0)), r * (1 + s), places=15)
        self.assertAlmostEqual(float(eb.eur_return(r, s, h=1.0, c=-0.017)), r * (1 + s) - 0.017, places=15)
        # EUR margin (usd_share 0): the hedge does nothing, the USD-booked P&L is still converted
        self.assertAlmostEqual(float(eb.eur_return(r, s, h=1.0, usd_share=0.0)), r * (1 + s), places=15)
        # half the capital in USD, half hedged: r + (0.5 + r) s + 0.5 * 0.5 (-s)
        self.assertAlmostEqual(float(eb.eur_return(r, s, h=0.5, usd_share=0.5)), r + (0.5 + r) * s - 0.25 * s,
                               places=15)

    def test_variance_on_synthetic_fx(self):
        rng = np.random.default_rng(20261223)
        n, mu, sd_r, sd_s = 400_000, 0.06, 0.05, 0.074
        R = mu + sd_r * rng.standard_normal(n)
        s = sd_s * rng.standard_normal(n)
        for h in (0.0, 0.5, 1.0, 1.06):
            v = float(np.var(eb.eur_return(R, s, h=h)))
            self.assertAlmostEqual(v, eb.eur_variance(mu, sd_r, sd_s, h), delta=0.01 * v)
        hv = eb.min_variance_hedge(mu, sd_r, sd_s)
        self.assertAlmostEqual(hv, 1.06, places=12)
        v = {h: eb.eur_variance(mu, sd_r, sd_s, h) for h in (0.0, 1.0, hv)}
        self.assertLess(v[hv], v[1.0])
        self.assertLess(v[1.0], v[0.0])
        # unhedged FX adds sd_s^2 ((1 + mu)^2 + sd_r^2); at h* only sd_s^2 sd_r^2 is left
        self.assertAlmostEqual(v[hv] - sd_r ** 2, sd_s ** 2 * sd_r ** 2, places=15)
        # correlated case: the OLS slope of the unhedged EUR value on s is 1 + mu + rho sd_r / sd_s
        rho = -0.3
        z = rng.standard_normal(n)
        Rc = mu + sd_r * (rho * s / sd_s + math.sqrt(1 - rho ** 2) * z)
        y = (1 + Rc) * (1 + s)
        slope = float(np.cov(y, s)[0, 1] / np.var(s, ddof=1))
        self.assertAlmostEqual(slope, eb.min_variance_hedge(mu, sd_r, sd_s, rho), delta=0.01)


class Tax(unittest.TestCase):
    def test_after_tax(self):
        self.assertAlmostEqual(float(eb.after_tax(0.05)), 0.05 * 0.686, places=15)
        self.assertAlmostEqual(float(eb.after_tax(-0.02)), -0.02, places=15)        # no refund by default
        self.assertAlmostEqual(float(eb.after_tax(-0.02, loss_refund=1.0)), -0.02 * 0.686, places=15)
        self.assertAlmostEqual(float(eb.after_tax(0.017, rate=0.0)), 0.017, places=15)  # Livret A exempt
        self.assertEqual(eb.PFU, 0.314)

    def test_cash_ladder(self):
        ladder = [("livret_a", 0.017, 0.0, 22_950), ("ldds", 0.017, 0.0, 12_000), ("mmf", 0.02345, eb.PFU, None)]
        rate, placed = eb.cash_ladder(2_000, ladder)
        self.assertAlmostEqual(rate, 0.017, places=15)
        rate, placed = eb.cash_ladder(50_000, ladder)
        self.assertEqual([p[0] for p in placed], ["livret_a", "ldds", "mmf"])
        self.assertAlmostEqual(placed[2][1], 15_050, places=9)
        self.assertAlmostEqual(placed[2][2], 0.02345 * 0.686, places=15)
        self.assertAlmostEqual(rate, (34_950 * 0.017 + 15_050 * 0.02345 * 0.686) / 50_000, places=15)
        # a LEP at 2.5% (if eligible) is filled first
        rate, placed = eb.cash_ladder(50_000, ladder + [("lep", 0.025, 0.0, 10_000)])
        self.assertEqual(placed[0][0], "lep")


class Hook(unittest.TestCase):
    def test_allocate_eur_picks_free_hedge_and_skips_costly_one(self):
        rng = np.random.default_rng(1)
        S = 4000
        R = (0.06 + 0.05 * rng.standard_normal(S))[:, None]
        s = 0.074 * rng.standard_normal(S)
        kw = dict(c=0.10, ub=np.array([1.0]))
        best, rows = eb.allocate_eur(R, s, [1.0], [0.0], 0.017, hedge_grid=(0.0, 1.0), **kw)
        self.assertEqual(best["h"], 1.0)                 # a free hedge removes variance: more growth
        self.assertGreaterEqual(rows[1]["stats"]["growth"], rows[0]["stats"]["growth"])
        best, _ = eb.allocate_eur(R, s, [1.0], [-0.05], 0.017, hedge_grid=(0.0, 1.0), **kw)
        self.assertEqual(best["h"], 0.0)                 # a 5%/yr hedge costs more than the variance it removes
        # the matrix is the formula, column by column, and the tax is applied book by book
        M = eb.eur_matrix(R, s, [0.5], [0.5], [-0.01], tax=eb.PFU)
        raw = eb.eur_return(R[:, 0], s, 0.5, -0.01, 0.5)
        np.testing.assert_allclose(M[:, 0], eb.after_tax(raw), rtol=0, atol=1e-15)

    def test_units(self):
        self.assertAlmostEqual(eb.bp_day(0.017), 0.4657534246575343, places=12)   # allocation.json eur_cash_bp_day
        self.assertAlmostEqual(eb.annual(1.69), 0.061685, places=12)
        self.assertAlmostEqual(eb.p_above(1.0, 1.0, 1.0), 0.5, places=12)


if __name__ == "__main__":
    unittest.main()
