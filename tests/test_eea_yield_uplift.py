"""Known-answer tests for scripts/eea_yield_uplift.py (EEAYIELD unit, 2026-12-22): units and signs by hand."""
import unittest

from scripts import eea_yield_uplift as ey


class TestHyperliquidRates(unittest.TestCase):
    def test_supply_rate_by_hand(self):
        # 5% borrow x 60.16% utilization x 0.9 = 2.70720%: the live snapshot printed supplyYearlyRate 0.0270720032.
        self.assertAlmostEqual(ey.hl_supply_rate(0.05, 0.6016), 0.027072, places=12)
        self.assertAlmostEqual(ey.hl_supply_rate(0.05, 0.0), 0.0, places=12)
        with self.assertRaises(ValueError):
            ey.hl_supply_rate(0.05, 1.2)

    def test_borrow_kink(self):
        # flat 5% up to 80% utilization; at 90%: 0.05 + 4.75 x 0.10 = 52.5%
        self.assertAlmostEqual(ey.hl_borrow_rate(0.5), 0.05, places=12)
        self.assertAlmostEqual(ey.hl_borrow_rate(0.8), 0.05, places=12)
        self.assertAlmostEqual(ey.hl_borrow_rate(0.9), 0.525, places=12)
        # so below the kink a supplier earns at most 0.05 x 0.8 x 0.9 = 3.6%
        self.assertAlmostEqual(ey.hl_supply_rate(ey.hl_borrow_rate(0.8), 0.8), 0.036, places=12)


class TestBookRow(unittest.TestCase):
    def test_r510_with_both_yields_at_1x(self):
        # 3.66 + 0.0425/365 x 0.5 x 1e4 (0.582192) + 0.027072/365 x 0.5 x 1e4 (0.370849) = 4.613041
        r = ey.book_row(3.66, 1.0, 0.0425, 0.027072)
        self.assertAlmostEqual(r["yield_bp"], 0.5821918 + 0.3708493, places=6)
        self.assertAlmostEqual(r["book_bp"], 4.6130411, places=6)
        self.assertAlmostEqual(r["excess_cash_bp"], 4.6130411 - 1.13, places=6)
        self.assertAlmostEqual(r["excess_bar_bp"], 4.6130411 - 1.52, places=6)

    def test_leverage_scales_funding_not_yield(self):
        one, two = ey.book_row(1.8, 1.0, 0.0365, 0.0), ey.book_row(1.8, 2.0, 0.0365, 0.0)
        self.assertAlmostEqual(one["yield_bp"], 0.5, places=12)        # 3.65%/365 on half the stake = 0.5 bp
        self.assertAlmostEqual(two["yield_bp"], one["yield_bp"], places=12)
        self.assertAlmostEqual(two["book_bp"] - one["book_bp"], 1.8, places=12)

    def test_idle_share_zero_removes_the_venue_yield(self):
        r = ey.book_row(1.8, 1.0, 0.0, 0.05, earning_share_short=0.0)
        self.assertAlmostEqual(r["yield_bp"], 0.0, places=12)
        self.assertAlmostEqual(r["excess_cash_bp"], 1.8 - 1.13, places=12)

    def test_no_yield_is_below_bar_at_low_funding(self):
        self.assertLess(ey.book_row(1.0, 1.0, 0.0, 0.0)["excess_bar_bp"], 0.0)
        with self.assertRaises(ValueError):
            ey.book_row(1.0, 0.0, 0.0, 0.0)


class TestOkxDaily(unittest.TestCase):
    def test_daily_mean(self):
        rows = [{"ts": "1797937200000", "lendingRate": "0.0139", "rate": "0.04"},   # 2026-12-22 11:00 UTC
                {"ts": "1797933600000", "lendingRate": "0.0137", "rate": "0.04"},   # 2026-12-22 10:00 UTC
                {"ts": "1797850800000", "lendingRate": "0.0100", "rate": "0.03"}]   # 2026-12-21 11:00 UTC
        g = ey.okx_daily(rows).set_index("date")
        self.assertAlmostEqual(g.loc["2026-12-22", "lending_rate"], 0.0138, places=12)
        self.assertEqual(int(g.loc["2026-12-22", "hours"]), 2)
        self.assertAlmostEqual(g.loc["2026-12-21", "market_rate"], 0.03, places=12)


if __name__ == "__main__":
    unittest.main()
