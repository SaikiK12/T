"""Known-answer liquidation tests from the venues' own documents (lab/liquidation.py), and the lab's leverage code
checked against them (lab/margin.py, lab/levcarry.py). Sources and read dates are in lab/liquidation.py."""
import unittest

import numpy as np

from lab import levcarry
from lab import liquidation as lq
from lab import margin
from lab import xfund


class BinanceDocumentedExample(unittest.TestCase):
    """The worked one-way cross-margin example of Binance's liquidation FAQ (wallet balance 1,535,443.01)."""

    def test_maintenance_margins(self):
        self.assertAlmostEqual(lq.binance_maintenance(4_918_775.081, 0.10, 135_365), 356_512.508, places=3)
        self.assertAlmostEqual(lq.binance_maintenance(3_500_032.458, 0.025, 16_300), 71_200.81145, places=4)
        self.assertAlmostEqual(lq.binance_maintenance(10 * 26_000, 0.01, 1_300), 1_300.0)

    def test_ethusdt_liquidates_at_1153_26(self):
        lp = lq.binance_liq_price(1_535_443.01, 1, 3_683.979, 1_456.84, 0.10, cum=135_365, tmm_other=71_200.81144,
                                  upnl_other=-56_354.57)
        self.assertAlmostEqual(lp, 1_153.26, delta=0.01)

    def test_btcusdt_liquidates_at_26316_89(self):
        lp = lq.binance_liq_price(1_535_443.01, 1, 109.488, 32_481.98, 0.025, cum=16_300, tmm_other=356_512.508,
                                  upnl_other=-448_192.89)
        self.assertAlmostEqual(lp, 26_316.89, delta=0.01)


class HyperliquidFormula(unittest.TestCase):
    def test_maintenance_rate_is_half_the_initial_rate_at_max_leverage(self):
        self.assertAlmostEqual(lq.hl_maintenance_rate(40), 0.0125)
        self.assertAlmostEqual(lq.hl_maintenance_rate(20), 0.025)        # the docs' own example
        self.assertAlmostEqual(lq.hl_maintenance_rate(3), 1 / 6)

    def test_hand_computed_long_and_short(self):
        # 1 BTC at 100,000, account value 10,000, BTC max leverage 40: maintenance 1,250, margin available 8,750
        mm = lq.hl_maintenance_rate(40)
        self.assertAlmostEqual(lq.hl_liq_price(100_000, 1, 10_000 - 1_250, 1.0, mm), 100_000 - 8_750 / 0.9875)
        self.assertAlmostEqual(lq.hl_liq_price(100_000, -1, 10_000 - 1_250, 1.0, mm), 100_000 + 8_750 / 1.0125)
        self.assertAlmostEqual(lq.hl_liq_price(100_000, 1, 8_750, 1.0, mm), 91_139.2405, places=3)


class LabCodeAgainstTheDocs(unittest.TestCase):
    def test_margin_liq_move_matches_both_venues_for_one_isolated_leg(self):
        for side in (1, -1):
            for lev, mm in ((3, 0.01), (10, 0.004), (5, 0.1)):
                n, e = 10_000.0, 10_000.0 / lev
                got = margin.liq_move(e, [(side * n, mm)])
                lp = lq.binance_liq_price(e, side, 1.0, n, mm)            # 1 unit at price n: notional n
                self.assertAlmostEqual(got, abs(lp / n - 1.0), places=12)
                hl = lq.hl_liq_price(n, side, e - n * mm, 1.0, mm)
                self.assertAlmostEqual(got, abs(hl / n - 1.0), places=12)
                self.assertAlmostEqual(got, lq.iso_liq_move(1 / lev, mm, side), places=12)

    def test_levcarry_threshold_ignores_the_move_in_the_maintenance_notional(self):
        """lab/levcarry.py:124 liquidates when 1/L - w <= mm: maintenance on the pre-move notional. At 3x and mm 1%
        the documented move is 32.01% for a short and 32.66% for a long; the lab uses 32.33% for both."""
        m, mm = 1 / 3, 0.01
        self.assertAlmostEqual(lq.flat_liq_move(m, mm), 0.323333, places=6)
        self.assertAlmostEqual(lq.iso_liq_move(m, mm, -1), 0.320132, places=6)
        self.assertAlmostEqual(lq.iso_liq_move(m, mm, +1), 0.326599, places=6)
        # a short that rises 32.2% in a day: liquidated by the venue's rule, kept by levcarry's (which liquidates
        # only from 32.33%)
        self.assertGreater(0.322, lq.iso_liq_move(m, mm, -1))
        self.assertEqual(self.levcarry_events(1.322, mm), [])
        self.assertEqual(self.levcarry_events(1.3235, mm), ["short"])

    @staticmethod
    def levcarry_events(jump, mm):
        close = np.array([1.0, 1.01, 0.99, 1.02, 1.0, 1.0, 1.0, 1.0])
        nd = len(close)
        series = [[xfund.Daily.build(close, np.ones(nd, bool), np.zeros(nd), np.ones(nd, np.int64)) for _ in range(2)]]
        hi = close.copy()
        hi[5] = jump                                    # the day after entry: the short venue's high
        ranges = [[(close.copy(), close.copy()), (hi, close.copy())]]
        u = xfund.Universe(["X"], ["A", "B"], series, 0, nd, corr_days=3, corr_min=-2.0, corr_obs=0)
        book = xfund.Book([0, 1], lookback=1, threshold=-1.0, slots=1)
        _, events = levcarry.run(u, ranges, book, 4, 3.0, "iso_daily", mm=mm)
        return [e["leg"] for e in events]

if __name__ == "__main__":
    unittest.main()
