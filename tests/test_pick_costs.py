import unittest
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from scripts import run_pick_costs as R


class TestPickCosts(unittest.TestCase):
    def test_walk_one_level(self):
        bp, filled = R.walk_bp([(101.0, 100.0)], 1000, 100.0, "buy")
        self.assertAlmostEqual(bp, 100.0)
        self.assertTrue(filled)
        bp, filled = R.walk_bp([(99.0, 100.0)], 1000, 100.0, "sell")
        self.assertAlmostEqual(bp, 100.0)

    def test_walk_two_levels(self):
        bp, filled = R.walk_bp([(101.0, 500 / 101), (102.0, 100.0)], 1000, 100.0, "buy")
        vwap = 1000 / (500 / 101 + 500 / 102)
        self.assertAlmostEqual(bp, (vwap / 100 - 1) * 1e4)
        self.assertTrue(filled)

    def test_walk_short_depth_is_penalised(self):
        # $101 shown at 101, the other $899 at 101 x (1 + 50 bp)
        bp, filled = R.walk_bp([(101.0, 1.0)], 1000, 100.0, "buy")
        self.assertFalse(filled)
        pen = 101.0 * 1.005
        vwap = 1000 / (1.0 + 899 / pen)
        self.assertAlmostEqual(bp, (vwap / 100 - 1) * 1e4)
        self.assertGreater(bp, 100.0)
        bp, filled = R.walk_bp([(99.0, 1.0)], 1000, 100.0, "sell")
        self.assertGreater(bp, 100.0)

    def test_leg_cost_symmetric_book(self):
        bids, asks = [(99.9, 1e6)], [(100.1, 1e6)]
        cost, filled, hs = R.leg_cost(bids, asks, 1000, 5.0)
        self.assertAlmostEqual(hs, 10.0)
        self.assertAlmostEqual(cost, 15.0)
        self.assertTrue(filled)
        self.assertTrue(np.isnan(R.leg_cost([], asks, 1000, 5.0)[0]))

    def test_entry_costs_drops_imputes_and_binance(self):
        e = pd.DataFrame({"coin": ["A", "A", "B", "C"], "long": ["gate", "hyperliquid", "gate", "gate"],
                          "short": ["hyperliquid", "gate", "hyperliquid", "hyperliquid"]})
        cc = {("gate", "A"): 20.0, ("hyperliquid", "A"): 10.0, ("gate", "B"): 40.0, ("hyperliquid", "B"): 20.0}
        v, c, d = R.entry_costs(e, cc)
        self.assertEqual((len(v), d), (3, 1))
        self.assertAlmostEqual(v.mean(), (15 + 15 + 30) / 3)
        v, c, d = R.entry_costs(e, cc, impute={"gate": 90.0, "hyperliquid": 70.0})
        self.assertEqual((len(v), d), (4, 0))
        self.assertAlmostEqual(v[-1], 80.0)
        e2 = pd.DataFrame({"coin": ["A"], "long": ["binance"], "short": ["hyperliquid"]})
        self.assertEqual(R.entry_costs(e2, cc)[2], 1)                    # a decided book drops a Binance entry
        self.assertAlmostEqual(R.entry_costs(e2, cc, one_leg_ok=True)[0][0], 10.0)

    def test_verdict(self):
        th = {"breakeven_bp": 30.0, "cash_bp": 20.0}
        self.assertEqual(R.verdict(19.9, 10, 0, th), "CLEARS_CASH")
        self.assertEqual(R.verdict(20.0, 10, 0, th), "CLEARS_ZERO")
        self.assertEqual(R.verdict(30.0, 10, 0, th), "FAILS")
        self.assertEqual(R.verdict(10.0, 4, 6, th), "UNMEASURABLE")
        self.assertEqual(R.verdict(10.0, 5, 5, th), "CLEARS_CASH")

    def test_thresholds_follow_the_shrink(self):
        for name, th in R.THRESH.items():
            self.assertLess(th["shrunk"]["cash_bp"], th["as_measured"]["cash_bp"])
            self.assertIn(th["primary"], ("as_measured", "shrunk"))

    def test_book_entries_hold_years(self):
        t = pd.DataFrame({"strategy": ["s"] * 3, "coin": ["A", "B", "C"], "long": ["gate"] * 3,
                          "short": ["hyperliquid"] * 3, "entry": ["2023-12-31", "2024-01-01", "2025-01-01"],
                          "exit": ["2024-01-05"] * 3, "forced": [False] * 3})
        e = R.book_entries(t, {"X": [("2024", "s")]})
        self.assertEqual(e.coin.tolist(), ["B"])
        self.assertIn("exit", e.columns)

    def test_coin_costs_needs_two_passes(self):
        ob = {"bids": [[99.9, 1e6]], "asks": [[100.1, 1e6]]}
        snaps = [{"pass": i, "started_utc": "2026-12-03T12:00:00", "gate": {"A": ob, **({"B": ob} if i == 1 else {})},
                  "hyperliquid": {}} for i in (1, 2, 3)]
        cc, t = R.coin_costs(snaps, 1000)
        self.assertIn(("gate", "A"), cc)
        self.assertNotIn(("gate", "B"), cc)
        self.assertAlmostEqual(cc[("gate", "A")], 10.0 + R.TAKER_BP["gate"])

    def test_timing(self):
        t0 = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)
        with self.assertRaises(SystemExit):
            R.check_timing([t0], t0 + timedelta(minutes=60))
        R.check_timing([t0], t0 + timedelta(minutes=95))
        with self.assertRaises(SystemExit):
            R.check_timing([t0, t0 + timedelta(minutes=91)], t0 + timedelta(minutes=170))
        R.check_timing([t0, t0 + timedelta(minutes=91)], t0 + timedelta(minutes=185))

    def test_boot_ci_brackets_the_mean(self):
        v = np.array([10.0, 12.0, 30.0, 31.0, 50.0])
        c = np.array(["a", "a", "b", "b", "c"])
        lo, hi = R.boot_ci(v, c, n=500)
        self.assertLessEqual(lo, v.mean())
        self.assertGreaterEqual(hi, v.mean())

    def test_mid_mismatch(self):
        t = pd.DataFrame({"coin": ["A", "A", "B", "B"], "venue": ["gate", "hyperliquid"] * 2,
                          "mid": [1.0, 1000.0, 2.0, 2.5]})
        table = {"A": {"gate": ("A_USDT", 1000), "hyperliquid": ("kA", 1)}, "B": {}}
        self.assertEqual([x["coin"] for x in R.mid_mismatch(t, table)], ["B"])
        self.assertEqual(R.mid_mismatch(t[t.venue == "gate"], table), [])


if __name__ == "__main__":
    unittest.main()
