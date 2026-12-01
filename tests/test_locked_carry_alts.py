"""R536 locked_carry_alts_v1 on invented numbers: the per-coin start, the per-coin checks and the lane verdict."""
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from scripts import run_locked_carry as L
from scripts import run_locked_carry_alts as A


class CoinStart(unittest.TestCase):
    def test_first_bar_with_enough_trades_and_no_price_read(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "data" / "coinm_1h").mkdir(parents=True)
            t = [L.T0 + k * L.H for k in range(5)]
            pd.DataFrame({"t": t, "count": [0, 3, 9, 10, 40]}).to_parquet(
                root / "data" / "coinm_1h" / "XYZUSD_210326.parquet")
            pd.DataFrame({"t": t, "count": [50, 50, 50, 50, 50]}).to_parquet(
                root / "data" / "coinm_1h" / "XYZUSD_201225.parquet")      # expired before the window: ignored
            self.assertEqual(A.coin_start("XYZ", root), L.T0 + 3 * L.H)
            self.assertIsNone(A.coin_start("NONE", root))


class Checks(unittest.TestCase):
    def test_half_of_own_years(self):
        row = dict(excess_2x=1.0, years_pos_2x=1)
        self.assertEqual(A.coin_verdict(row, 2), ("USEFUL", 1))
        self.assertEqual(A.coin_verdict(row, 3)[0], "NOT_USEFUL")
        self.assertEqual(A.coin_verdict(dict(excess_2x=0.99, years_pos_2x=6), 6)[0], "NOT_USEFUL")
        self.assertEqual(A.coin_verdict(dict(excess_2x=2.0, years_pos_2x=3), 6), ("USEFUL", 3))

    def test_lane_needs_a_listed_coin(self):
        self.assertEqual(A.lane_verdict({"ADA": "USEFUL", "BNB": "NOT_USEFUL"}), "NULL")
        self.assertEqual(A.lane_verdict({"SOL": "USEFUL"}), "DATA_PASS")
        self.assertEqual(A.lane_verdict({}), "NULL")


if __name__ == "__main__":
    unittest.main()
