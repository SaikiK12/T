"""Known-answer tests for scripts/vault_hazard.py (VAULTHAZARD unit, 2026-12-22)."""
import math
import unittest

import numpy as np

from scripts import vault_hazard as vh

DAY = 86400.0


class Garwood(unittest.TestCase):
    """Exact Poisson 90% limits (two-sided, 5% in each tail); published table values (Gehrels 1986, Table 1/2)."""

    def test_known_answers(self):
        table = {0: (0.0, 2.996), 1: (0.0513, 4.744), 2: (0.355, 6.296), 3: (0.818, 7.754), 5: (1.970, 10.513)}
        for k, (lo, hi) in table.items():
            got = vh.garwood(k, 1.0, 0.90)
            self.assertAlmostEqual(got[0], lo, places=3, msg=k)
            self.assertAlmostEqual(got[1], hi, places=3, msg=k)

    def test_zero_events_closed_form_and_exposure(self):
        lo, hi = vh.garwood(0, 1.0, 0.90)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, -math.log(0.05), places=9)        # P(N = 0 | mu) = 0.05
        lo, hi = vh.garwood(1, 10.0, 0.90)                            # 1 event in 10 pool-years
        self.assertAlmostEqual(lo, 0.00513, places=5)
        self.assertAlmostEqual(hi, 0.4744, places=4)


class PoolYears(unittest.TestCase):
    """Fixture: daily points 0..9 at $20M, a 21-day hole, a point on day 30 at $20M, day 31 at $5M, end at day 33."""

    def setUp(self):
        self.t0 = 1_700_000_000.0
        days = list(range(10)) + [30, 31]
        self.ts = [self.t0 + d * DAY for d in days]
        self.tvl = [2e7] * 10 + [2e7, 5e6]
        self.end = self.t0 + 33 * DAY

    def test_threshold_10m(self):
        # days 0-8: 9 x 1 day; day 9: the hole is capped at 7 days; day 30: 1 day; day 31 is below $10M
        got = vh.pool_years(self.ts, self.tvl, 1e7, self.t0, self.end, max_gap_days=7.0)
        self.assertAlmostEqual(got, 17 / 365.25, places=12)

    def test_threshold_1m_and_clipping(self):
        # day 31 ($5M) now counts to the end (2 days): 19 days
        got = vh.pool_years(self.ts, self.tvl, 1e6, self.t0, self.end, max_gap_days=7.0)
        self.assertAlmostEqual(got, 19 / 365.25, places=12)
        # a window starting on day 5 drops days 0-4
        got = vh.pool_years(self.ts, self.tvl, 1e7, self.t0 + 5 * DAY, self.end, max_gap_days=7.0)
        self.assertAlmostEqual(got, 12 / 365.25, places=12)

    def test_unsorted_input(self):
        o = [3, 0, 11, 5, 1, 2, 4, 6, 7, 8, 9, 10]
        got = vh.pool_years([self.ts[i] for i in o], [self.tvl[i] for i in o], 1e7, self.t0, self.end, 7.0)
        self.assertAlmostEqual(got, 17 / 365.25, places=12)


class DrainVsWithdrawal(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(vh.classify_move(-0.40, 0.001), "withdrawal")   # TVL -40%, share price flat
        self.assertEqual(vh.classify_move(-0.40, -0.06), "drain")       # depositors lost 6%
        self.assertEqual(vh.classify_move(0.10, -0.05), "drain")        # inflows hide a 5% loss
        self.assertEqual(vh.classify_move(-0.02, -0.01), "none")
        self.assertEqual(vh.classify_move(-0.30, float("nan")), "withdrawal")

    def test_episodes_on_a_share_price(self):
        t = np.arange(40) * DAY
        p = np.ones(40)
        p[5:8] = [0.98, 0.95, 0.94]                 # -6% in 3 days, then recovers
        p[8:] = 1.0
        p[20:23] = [0.985, 0.97, 0.965]             # -3.5%: not a drain
        p[23:] = 1.0
        ep = vh.drain_episodes(t, p, 0.05, 7.0)
        self.assertEqual(len(ep), 1)
        self.assertAlmostEqual(ep[0][2], -0.06, places=12)
        self.assertEqual(ep[0][1], 7 * DAY)

    def test_slow_bleed_inside_seven_days(self):
        t = np.arange(12) * DAY
        fast = 0.99 ** np.arange(12)                # 7-day loss 1 - 0.99^7 = 6.79%
        slow = 0.995 ** np.arange(12)               # 7-day loss 3.45%, 11-day 5.4%: not a 7-day drain
        ep = vh.drain_episodes(t, fast, 0.05, 7.0)
        self.assertEqual(len(ep), 1)
        self.assertAlmostEqual(ep[0][2], 0.99 ** 7 - 1, places=12)
        self.assertEqual(vh.drain_episodes(t, slow, 0.05, 7.0), [])


class MonteCarlo(unittest.TestCase):
    def test_seed_reproducible(self):
        dr, ve = (2, 50.0, [0.1, 0.4]), (1, 80.0, [1.0])
        a = vh.simulate_option(7, 5000, dr, ve, "single")
        b = vh.simulate_option(7, 5000, dr, ve, "single")
        c = vh.simulate_option(8, 5000, dr, ve, "single")
        np.testing.assert_array_equal(a, b)
        self.assertFalse(np.array_equal(a, c))
        np.testing.assert_array_equal(vh.simulate_option(7, 5000, dr, ve, "half_indep"),
                                      vh.simulate_option(7, 5000, dr, ve, "half_indep"))

    def test_mean_matches_gamma_poisson_closed_form(self):
        # hazard ~ Gamma(k + 0.5, rate T), N ~ Poisson, constant severity s: E[(1-s)^N] = (1 + s/T)^-(k+0.5)
        k, T, s = 2, 10.0, 0.5
        loss = vh.simulate_option(11, 400000, (k, T, [s]), None, "single")
        self.assertAlmostEqual(loss.mean(), 1 - (1 + s / T) ** -(k + 0.5), delta=0.003)   # 0.11483
        self.assertTrue((loss >= 0).all() and (loss <= 1).all())

    def test_half_and_half_bounds(self):
        loss = vh.simulate_option(3, 20000, (5, 20.0, [1.0]), None, "half_indep")
        self.assertTrue(set(np.round(np.unique(loss), 12)) <= {0.0, 0.5, 1.0})


class Money(unittest.TestCase):
    def test_option_row_units_and_signs(self):
        # excess 2 bp/day; a constant loss of 3.65%/yr = 1 bp/day; 2k EUR fixed cost 12 EUR/yr = 0.16438 bp/day
        loss = np.full(1000, 0.0365)
        row = vh._option_row("c", "o", loss, 2.0, 1.0)
        self.assertAlmostEqual(row["expected_loss_bp_day"], 1.0, places=12)
        self.assertAlmostEqual(row["net_excess_bp_day_2k"], 1.0 - 12 / 2000 * 1e4 / 365, places=12)
        self.assertAlmostEqual(row["eur_yr_over_cash_2k"], 2000 * 0.0365 - 12.0, places=9)        # 61 EUR
        self.assertAlmostEqual(row["eur_yr_total_2k"], 2000 * 0.0365 * 2 - 12.0, places=9)        # + T-bill 1 bp
        self.assertAlmostEqual(row["one_in_20_pct"], 3.65, places=9)
        self.assertAlmostEqual(row["max_deposit_share_for_20pct"], 1.0)
        big = vh._option_row("c", "o", np.r_[np.zeros(90), np.full(10, 0.5)], 2.0, 1.0)
        self.assertAlmostEqual(big["one_in_20_pct"], 50.0)
        self.assertAlmostEqual(big["max_deposit_share_for_20pct"], 0.4)


class Cut(unittest.TestCase):
    def test_cut_drops_reserved_points(self):
        pts = [{"date": vh.CUT_S - 86400, "totalLiquidityUSD": 5.0}, {"date": vh.CUT_S, "totalLiquidityUSD": 9.0}]
        kept, dropped = vh.cut_tvl(pts)
        self.assertEqual(kept, [(vh.CUT_S - 86400, 5.0)])
        self.assertEqual(dropped, 1)


if __name__ == "__main__":
    unittest.main()
