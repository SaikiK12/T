"""Tests for scripts/offer_monitor.py: contract filtering, the locked-excess formula against R335's arithmetic, the
tau window and trade floor, and the day summary. Synthetic data only."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import offer_monitor as M  # noqa: E402
from scripts import run_locked_carry as L  # noqa: E402


def frame(t, close, count=None):
    d = pd.DataFrame({"t": t, "close": close})
    if count is not None:
        d["count"] = count
    return d


class Contracts(unittest.TestCase):
    def test_dated_only(self):
        listing = ["BNBUSD_PERP", "BNBUSD_261225", "BNBUSD_270326", "BTCUSD_261225", "BNBUSDT"]
        self.assertEqual(M.contracts("BNB", listing), ["BNBUSD_261225", "BNBUSD_270326"])


class Offers(unittest.TestCase):
    def setUp(self):
        self.exp = L.expiry_ms("BNBUSD_270326")
        self.t = np.array([self.exp - 100 * L.DAY - L.H])          # bar closes 100 days before expiry

    def test_formula(self):
        o = M.offers(frame(self.t, [101.0], [50]), frame(self.t, [100.0]), self.exp, 0.04)
        want = (0.01 - L.COST) * 365 / 100 - 0.04
        self.assertAlmostEqual(o.excess.iloc[0], want)

    def test_trade_floor_and_tau(self):
        o = M.offers(frame(self.t, [101.0], [9]), frame(self.t, [100.0]), self.exp, 0.04)
        self.assertTrue(np.isnan(o.excess.iloc[0]))
        t = np.array([self.exp - 10 * L.DAY - L.H])                 # tau 10 days: outside the window
        o = M.offers(frame(t, [101.0], [50]), frame(t, [100.0]), self.exp, 0.04)
        self.assertTrue(np.isnan(o.excess.iloc[0]))


class DayRow(unittest.TestCase):
    def test_best_and_hours(self):
        a = pd.DataFrame({"t": [0, 1, 2], "tau": [90.0] * 3, "gross": [0] * 3, "excess": [0.01, 0.05, np.nan]})
        b = pd.DataFrame({"t": [1, 2], "tau": [180.0] * 2, "gross": [0] * 2, "excess": [0.02, 0.031]})
        r = M.day_row("BNB", "2026-11-30", {"A": a, "B": b})
        self.assertEqual(r["contract"], "A")
        self.assertAlmostEqual(r["best_excess_1x"], 0.05)
        self.assertEqual(r["hours_ge_3pct"], 2)


if __name__ == "__main__":
    unittest.main()
