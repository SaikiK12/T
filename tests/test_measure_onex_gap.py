import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lab import eu_perps as m  # noqa: E402
from scripts.measure_onex_gap import END, FLOOR  # noqa: E402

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
        x = m.coin_days(ot, m.midnight(ot), oth, 24, close)
        self.assertEqual(len(x), 2)
        np.testing.assert_allclose(x.gap, 3.0 - 1.2)                               # short gets 3, long pays 1.2
        self.assertTrue(np.isnan(x.price.iloc[0]))
        self.assertAlmostEqual(x.price.iloc[1], np.log(1.01) * 1e4)

    def test_a_missing_midnight_does_not_mix_one_day_with_two(self):
        d0 = 20_000 * m.DAY
        k = np.array([i for i in range(1, 25) if i != 12])                        # day 1's midnight is missing
        level = 100 * 1.1 ** ((k - 1) // 6)                                        # both venues rise 10% a day
        ot = pd.DataFrame({"t": d0 + 4 * H * k, "rate": 2e-5, "mark": level})
        days = d0 + m.DAY * np.arange(4)
        close = pd.Series(100 * 1.1 ** np.arange(4.0), index=pd.to_datetime(days, unit="ms"))
        x = m.coin_days(ot, m.midnight(ot), m.by_day(d0 + H * np.arange(1, 97), np.full(96, 1e-5)), 24, close)
        np.testing.assert_allclose(x.price.dropna(), 0, atol=1e-6)

    def test_short_days_are_left_out(self):
        d0 = 20_000 * m.DAY
        ot = pd.DataFrame({"t": d0 + 4 * H * np.arange(1, 7), "rate": 2e-5, "mark": 100.0})
        oth = m.by_day(d0 + H * np.arange(1, 24), np.full(23, 1e-5))
        self.assertEqual(len(m.coin_days(ot, m.midnight(ot), oth, 24, pd.Series(dtype=float, index=pd.DatetimeIndex([])))), 0)

    def test_paging_back_keeps_every_rate_once_and_none_after_the_end(self):
        end = int(END.timestamp())
        all_t = [end + 28_800 * k for k in range(-250, 5)]

        def fake(path, base, **q):
            if path.startswith("ohlc"):
                return {"data": {"ohlc": [{"timestamp": str(end - 86_400), "close": "2", "volume": "1"},
                                          {"timestamp": str(end), "close": "3", "volume": "1"}]}}
            t = [x for x in all_t if x <= q["until_timestamp"]][-q["limit"]:]
            return {"funding_rate_history": [{"timestamp": str(x), "funding_rate": "0.0001"} for x in t]}
        old, m.get = m.get, fake
        try:
            f, c = m.stamp_history("BTC", END, pause=0)
        finally:
            m.get = old
        self.assertEqual(f.t.tolist(), [x * 1000 for x in all_t if x < end])
        self.assertEqual(c.close.tolist(), [2.0])

    def test_floor_is_four_percent_a_year(self):
        self.assertAlmostEqual((1 + FLOOR / 6e4) ** 2190, 1.04)


if __name__ == "__main__":
    unittest.main()
