"""Tests for scripts/run_gex_autocorr.py (R540): the daily autocorrelation, the units and timing of gib, and the
sign of the mechanical prediction."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import run_gex_autocorr as G  # noqa: E402


def klines(rets, start="2023-01-01", qv=1e9):
    t = pd.date_range(start, periods=len(rets), freq="5min")
    close = 100 * np.exp(np.cumsum(rets))
    return pd.DataFrame({"t": (t.view("int64") // 1_000_000), "close": close, "quote_volume": qv / 288})


class TestAutocorr(unittest.TestCase):
    def test_ar1_recovers_rho(self):
        rng = np.random.default_rng(0)
        n, rho = 288 * 40, 0.3
        e = rng.normal(0, 1e-3, n)
        r = np.zeros(n)
        for i in range(1, n):
            r[i] = rho * r[i - 1] + e[i]
        k = klines(r)
        close = pd.Series(k.close.to_numpy(), index=pd.to_datetime(k.t, unit="ms"))
        ac, m = G.autocorr_by_day(close, 5)
        self.assertEqual(len(ac), 40)
        self.assertAlmostEqual(float(ac.mean()), rho, delta=0.03)
        self.assertAlmostEqual(float(m.mean()), float(np.abs(r).mean()), delta=1e-4)

    def test_pairs_stay_inside_the_day(self):
        # one jump at the first bar of day 2: its pair with the last bar of day 1 must not enter any day
        r = np.zeros(288 * 2)
        r[288] = 0.05
        r[287] = 0.05
        k = klines(r + np.random.default_rng(1).normal(0, 1e-5, len(r)))
        close = pd.Series(k.close.to_numpy(), index=pd.to_datetime(k.t, unit="ms"))
        ac, _ = G.autocorr_by_day(close, 5)
        self.assertTrue((ac.abs() < 0.2).all())


class TestGibAndMech(unittest.TestCase):
    def test_gib_units_and_timing(self):
        days = 30
        r = np.random.default_rng(2).normal(0, 1e-3, 288 * days)
        k = klines(r, qv=2e9)
        hours = pd.date_range("2023-01-01", periods=24 * days, freq="h")
        gex = pd.Series(-4e6, index=(hours.view("int64") // 1_000_000))
        gex[gex.index == int(pd.Timestamp("2023-01-25").value // 1_000_000)] = -8e6   # 00:00 of 01-25
        d = G.daily_frame(k, gex)
        # ADV = 2e9 (each day's volume), gib = -4e6 / 2e9 * 100 = -0.2 percent
        self.assertAlmostEqual(float(d.loc["2023-01-24", "gib"]), -0.2, places=6)
        self.assertAlmostEqual(float(d.loc["2023-01-25", "gib"]), -0.4, places=6)
        self.assertTrue(np.isnan(d.loc["2023-01-10", "gib"]))           # fewer than 18 prior days

    def test_mech_sign_and_size(self):
        # dealers short gamma: positive predicted shift; the R540 Fermi example: gib -0.109, sigma 1.87%, m 6.9 bp
        v = G.mech(pd.Series([-0.109, 0.109]), pd.Series([0.0187, 0.0187]), pd.Series([0.00069, 0.00069]))
        self.assertGreater(v[0], 0)
        self.assertLess(v[1], 0)
        self.assertAlmostEqual(float(v[0]), 0.9 * 0.0187 * np.sqrt(0.109 / 0.00069), places=9)
        self.assertAlmostEqual(float(v[0]), 0.2115, delta=0.002)

    def test_decide(self):
        r = {"slope": 0.05, "se": 0.02, "t": 2.5, "BTC": {"slope": 0.04}, "ETH": {"slope": 0.06}}
        null = {"slope": 0.01, "se": 0.02, "t": 0.5, "BTC": {"slope": 0.01}, "ETH": {"slope": 0.01}}
        v = G.decide(r, null)
        self.assertEqual((v["T1"], v["T1x"], v["T1m"]), ("CONFIRMED", "NULL", "REJECTED"))
        self.assertEqual(G.decide(dict(r, t=2.1), r)["T1"], "NULL")          # below the 2.24 bar
        self.assertEqual(G.decide(dict(r, ETH={"slope": -0.01}), r)["T1"], "NULL")
        r3 = {"slope": -0.05, "se": 0.02, "t": -2.5, "BTC": {"slope": -0.04}, "ETH": {"slope": -0.06}}
        self.assertEqual(G.decide(null, r3)["T1x"], "REVERSED")
        r4 = {"slope": 0.5, "se": 0.05, "t": 10, "BTC": {"slope": 0.5}, "ETH": {"slope": 0.5}}
        self.assertEqual(G.decide(r4, r4)["T1m"], "HOLDS")
        self.assertEqual(G.decide(dict(r4, se=0.15), r4)["T1m"], "UNDECIDED")


if __name__ == "__main__":
    unittest.main()
