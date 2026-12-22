import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import measure_onex_gap as m  # noqa: E402

H = 3_600_000


class Days(unittest.TestCase):
    def test_midnight_closes_the_day_before(self):
        d0 = 20_000 * m.DAY
        t = [d0 + 4 * H * k for k in range(1, 7)] + [d0 + m.DAY + 4 * H]            # six of day 0, one of day 1
        x = m.by_day(np.array(t) + 9_000, [1, 1, 1, 1, 1, 5, 7.0])                  # nine seconds late
        self.assertEqual(x.n.tolist(), [6, 1])
        self.assertEqual(x.rate.tolist(), [10.0, 7.0])
        self.assertEqual(x.index[0], pd.to_datetime(d0, unit="ms"))

    def test_gap_and_price_leg_by_hand(self):
        d0 = 20_000 * m.DAY
        k = np.arange(1, 13)                                                       # two days of 4-hour settlements
        ot = pd.DataFrame({"t": d0 + 4 * H * k, "rate": 2e-5, "mark": 100.0})
        ot.loc[ot.t == d0 + 2 * m.DAY, "mark"] = 101.0                             # +1% over day 1
        oth = m.by_day(d0 + H * np.arange(1, 49), np.full(48, 1.25e-5))            # 24 a day: 3 bp
        close = pd.Series([200.0, 200.0], index=pd.to_datetime([d0, d0 + m.DAY], unit="ms"))
        x = m.coin_days(ot, oth, 24, close)
        self.assertEqual(len(x), 2)
        np.testing.assert_allclose(x.gap, 3.0 - 1.2)                               # short gets 3, long pays 1.2
        self.assertTrue(np.isnan(x.price.iloc[0]))
        self.assertAlmostEqual(x.price.iloc[1], np.log(1.01) * 1e4)

    def test_short_days_are_left_out(self):
        d0 = 20_000 * m.DAY
        ot = pd.DataFrame({"t": d0 + 4 * H * np.arange(1, 7), "rate": 2e-5, "mark": 100.0})
        oth = m.by_day(d0 + H * np.arange(1, 24), np.full(23, 1e-5))
        self.assertEqual(len(m.coin_days(ot, oth, 24, pd.Series(dtype=float, index=pd.DatetimeIndex([])))), 0)

    def test_floor_is_four_percent_a_year(self):
        self.assertAlmostEqual((1 + m.FLOOR / 6e4) ** 2190, 1.04)


if __name__ == "__main__":
    unittest.main()
