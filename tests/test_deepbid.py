"""Known-answer tests for x_deepbid_v1 money formulas (scripts/deepbid_run.py), hand-computed."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import deepbid_run as dr  # noqa: E402


class TestDeepBid(unittest.TestCase):
    def test_liq_dist(self):
        self.assertAlmostEqual(dr.liq_dist(1), 1.0)                      # (1 - 0.05) / 0.95
        self.assertAlmostEqual(dr.liq_dist(2), 0.45 / 0.95)              # 0.473684...

    def test_rung_pnl_taker_exit(self):
        # long at 100, out at 110, 1x costs: +10% - (2 bp maker + 18 bp taker all-in) = 0.098
        self.assertAlmostEqual(dr.rung_pnl(100, 110, 1, False, 1, False, 0.0), 0.098)

    def test_rung_pnl_maker_exit_costs_2x_funding(self):
        # target exit (maker both sides) at 2x costs and 10 bp of funding paid: 0.10 - 2 x 4 bp - 0.001 = 0.0982
        self.assertAlmostEqual(dr.rung_pnl(100, 110, 1, False, 2, True, 0.001), 0.0982)

    def test_rung_pnl_liquidation(self):
        # 2x isolated long liquidated: loses its 1/L collateral, the re-entry extra and the entry maker fee
        self.assertAlmostEqual(dr.rung_pnl(100, 50, 2, True, 1, False, 0.0), -0.5 - 0.00175 - 0.0002)

    def test_hedged_pnl_sign(self):
        # Kraken long 100 -> 105 (+5%), Binance short flat at 120: 0.05 - (2 + 18 + 2 x 11) bp = 0.0458
        self.assertAlmostEqual(dr.hedged_pnl(100, 105, 120, 120, 1, 0.0), 0.0458)
        # Binance rallies 1% while short: the short leg loses 1%
        self.assertAlmostEqual(dr.hedged_pnl(100, 100, 100, 101, 1, 0.0), -0.01 - 0.0042)

    def test_first_below_strict(self):
        self.assertEqual(dr.first_below(np.array([5.0, 4.0, 3.0]), 4.0), 2)   # a print at the bid does not fill
        self.assertEqual(dr.first_below(np.array([5.0, 4.0]), 3.0), -1)

    def test_simulate_coin_fill_and_1h_exit(self):
        # one day, mark 100 at 00:00: the 5% bid (95) fills in hour 3 (low 94), 1h exit at hour 4's close 97
        t0 = dr.START_MS
        n = 60
        times = t0 + np.arange(n) * dr.H_MS
        g = pd.DataFrame({"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0}, index=times)
        g.loc[times[3], "low"] = 94.0
        g.loc[times[4], "close"] = 97.0
        mark = pd.Series({t0: 100.0})
        rows, listed = dr.simulate_coin("PF_TEST", g, mark, None)
        self.assertEqual(listed, [t0])
        r = [x for x in rows if x[2] == 0.05 and x[3] == "1h" and x[4] == 1 and x[5] == 1]
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0][6], int(times[3]))
        self.assertAlmostEqual(r[0][8], 97 / 95 - 1 - 0.002)
        self.assertFalse([x for x in rows if x[2] == 0.10])                 # low 94 > 90: no 10% fill


if __name__ == "__main__":
    unittest.main()
