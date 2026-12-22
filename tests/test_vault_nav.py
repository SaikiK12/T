"""Known-answer tests for lab/vault_nav.py (VAULTS unit, 2026-12-22): hand-computed cases for units and signs."""
import math
import unittest

import pandas as pd

from lab import vault_nav as vn


class TestReturns(unittest.TestCase):
    def test_share_price_returns(self):
        # 1.00 -> 1.10 is +10%; 1.10 -> 0.99 is -10%
        r = vn.share_price_returns([1.0, 1.1, 0.99])
        self.assertAlmostEqual(r.iloc[0], 0.10, places=12)
        self.assertAlmostEqual(r.iloc[1], -0.10, places=12)

    def test_pnl_step_returns_by_hand(self):
        # A: 100 -> 120 -> 110; P: 0 -> 5 -> 2.
        # Step 1: dP = 5, flow = 20 - 5 = 15 (a deposit), simple 5/100 = 5%, Dietz 5/(100 + 7.5) = 4.6512%.
        # Step 2: dP = -3, flow = -10 + 3 = -7 (a withdrawal), simple -3/120 = -2.5%, Dietz -3/(120 - 3.5).
        st = vn.pnl_step_returns([100.0, 120.0, 110.0], [0.0, 5.0, 2.0])
        self.assertAlmostEqual(st.flow.iloc[0], 15.0)
        self.assertAlmostEqual(st.simple.iloc[0], 0.05)
        self.assertAlmostEqual(st.dietz.iloc[0], 5 / 107.5)
        self.assertAlmostEqual(st.flow.iloc[1], -7.0)
        self.assertAlmostEqual(st.simple.iloc[1], -0.025)
        self.assertAlmostEqual(st.dietz.iloc[1], -3 / 116.5)

    def test_zero_start_is_undefined(self):
        st = vn.pnl_step_returns([0.0, 50.0], [0.0, 1.0])
        self.assertTrue(math.isnan(st.simple.iloc[0]))

    def test_per_day_conventions(self):
        # +7% over 14 days: 50 bp a day simple; compounded (1.07)^(1/14) - 1 = 48.44 bp
        self.assertAlmostEqual(1e4 * vn.per_day(0.07, 14), 50.0)
        self.assertAlmostEqual(1e4 * vn.compound_per_day([0.07], 14), 1e4 * (1.07 ** (1 / 14) - 1))
        self.assertAlmostEqual(1e4 * vn.compound_per_day([0.07], 14), 48.44, places=2)


class TestDrawdown(unittest.TestCase):
    def test_drawdown_and_time_under_water(self):
        # NAV 1.0, 1.2, 0.9, 1.0, 1.25, 1.1 on six consecutive days.
        # Peak 1.2 (day 1), trough 0.9 (day 2): -25%. Back above 1.2 on day 4: 3 days under water.
        # From the new peak 1.25 (day 4) the series ends below it: 1 day, still under water at the end.
        idx = pd.date_range("2026-01-01", periods=6, freq="D")
        d = vn.drawdown_stats(pd.Series([1.0, 1.2, 0.9, 1.0, 1.25, 1.1], index=idx))
        self.assertAlmostEqual(d["max_dd"], -0.25)
        self.assertEqual(d["peak"], idx[1])
        self.assertEqual(d["trough"], idx[2])
        self.assertEqual(d["recovered"], idx[4])
        self.assertAlmostEqual(d["longest_underwater_days"], 3.0)
        self.assertTrue(d["underwater_at_end"])

    def test_never_down(self):
        idx = pd.date_range("2026-01-01", periods=3, freq="D")
        d = vn.drawdown_stats(pd.Series([1.0, 1.1, 1.2], index=idx))
        self.assertEqual(d["max_dd"], 0.0)
        self.assertEqual(d["longest_underwater_days"], 0.0)


class TestTbill(unittest.TestCase):
    def test_discount_to_daily_with_lag(self):
        # DTB3 4.34 (discount) on 2026-12-21: coupon equivalent 365 x 0.0434 / (360 - 0.0434 x 91) = 4.4491%/yr,
        # 1.21893 bp a day, applied from 2026-12-22 with a one-day lag; 2026-12-21 itself has no earlier quote.
        q = pd.Series([4.34], index=pd.to_datetime(["2026-12-21"]))
        s = vn.tbill_daily_series(q, pd.date_range("2026-12-21", "2026-12-23"), lag_days=1)
        self.assertTrue(math.isnan(s.iloc[0]))
        self.assertAlmostEqual(1e4 * s.iloc[1], 1e4 * 365 * 0.0434 / (360 - 0.0434 * 91) / 365, places=10)
        self.assertAlmostEqual(1e4 * s.iloc[1], 1.21893, places=4)
        self.assertAlmostEqual(s.iloc[2], s.iloc[1])


class TestHaircut(unittest.TestCase):
    def test_expected_haircut(self):
        # 5% a year of losing 40% is 2% a year, 0.548 bp a day
        self.assertAlmostEqual(vn.expected_haircut(0.05, 0.4), 0.02)
        self.assertAlmostEqual(1e4 * vn.expected_haircut(0.05, 0.4) / 365, 0.5479, places=4)

    def test_one_in_twenty_below_and_above_the_hazard(self):
        # 3%/yr: no event with probability exp(-0.03) = 0.9704 >= 0.95, so the 1-in-20 event loss is 0.
        self.assertEqual(vn.annual_loss_quantile(0.03, [0.4]), 0.0)
        # 10%/yr, losses 38% or 100% equally likely: P(0) = 0.904837, P(one event of 38%) = 0.045242;
        # cumulative 0.950079 >= 0.95, so the 1-in-20 loss is 38%.
        self.assertAlmostEqual(math.exp(-0.1) + 0.1 * math.exp(-0.1) / 2, 0.950079, places=6)
        self.assertAlmostEqual(vn.annual_loss_quantile(0.10, [0.38, 1.0]), 0.38)

    def test_two_events_compound_on_what_is_left(self):
        # 200%/yr hazard with one loss size of 50%: two events leave 25%, a 75% loss; q 0.6 lands there
        # (P0 = 0.1353, P1 = 0.2707, P2 = 0.2707: cumulative 0.4060 after one event, 0.6767 after two).
        self.assertAlmostEqual(vn.annual_loss_quantile(2.0, [0.5], q=0.6), 0.75)


if __name__ == "__main__":
    unittest.main()
