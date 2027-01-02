import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import measure_resting_cost as m                                                 # noqa: E402


class RestingCost(unittest.TestCase):
    def test_maker_in_taker_out_is_below_two_taker_crosses(self):
        half = 3.0
        maker_taker = m.MAKER_G + half + m.TAKER_G
        taker_both = 2 * m.TAKER_G + 2 * half
        self.assertLess(maker_taker, taker_both)
        self.assertAlmostEqual(maker_taker, 4.2)
        self.assertAlmostEqual(taker_both, 7.8)

    def test_standard_fee_names_pay_ten_times_the_growth_fee(self):
        self.assertAlmostEqual(m.TAKER_S / m.TAKER_G, 10)
        self.assertAlmostEqual(m.MAKER_S / m.MAKER_G, 10)

    def test_weekend_hours_are_the_forty_eight_hours_from_saturday(self):
        h = m.weekend_hours("2026-11-13")
        self.assertEqual(len(h), 48)
        self.assertEqual(h[0], pd.Timestamp("2026-11-14", tz="UTC"))
        self.assertEqual(h[-1], pd.Timestamp("2026-11-15 23:00", tz="UTC"))

    def test_nearest_keeps_a_snapshot_within_three_quarters_of_an_hour(self):
        t = pd.DataFrame({
            "name": ["TSLA", "TSLA"],
            "when": [pd.Timestamp("2026-11-16 04:10", tz="UTC"), pd.Timestamp("2026-11-16 06:00", tz="UTC")],
            "buy_1000_bp": [2.0, 9.0],
            "sell_1000_bp": [2.0, 9.0],
        }, index=[0, 0])
        n = m.nearest(t, pd.Timestamp("2026-11-16 04:00", tz="UTC"), {"TSLA"})
        self.assertEqual(len(n), 1)
        self.assertAlmostEqual(n.buy_1000_bp.iloc[0], 2.0)
        empty = m.nearest(t, pd.Timestamp("2026-11-16 08:00", tz="UTC"), {"TSLA"})
        self.assertTrue(empty.empty)


if __name__ == "__main__":
    unittest.main()
