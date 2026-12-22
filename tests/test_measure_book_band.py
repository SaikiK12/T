"""scripts/measure_book_band.py on series whose answer is known."""
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from scripts import measure_book_band as m


class BookBand(unittest.TestCase):
    def test_costs_and_delay_by_hand(self):
        i = pd.date_range("2024-01-02", periods=80)
        x = pd.DataFrame({"A": np.r_[np.zeros(70), np.full(10, 10.0)]}, index=i)
        with mock.patch.object(m, "fit", return_value=(0.999, 0.9, 1.0, -1.0, 5.0)):
            pos, _ = m.positions(x, 7.0, first=62)
        self.assertEqual(pos.A[:63].notna().sum(), 0)
        self.assertEqual(list(pos.A[69:73]), [0, 0, 1, 1])            # yield jumps on day 70, position from day 71
        e = m.earn(x, pos, 7.0).A
        self.assertAlmostEqual(e.iloc[71], 10 - 7)
        self.assertAlmostEqual(e.iloc[72], 10)

    def test_no_look_ahead(self):
        rng = np.random.default_rng(0)
        i = pd.date_range("2022-01-01", periods=500)
        x = pd.DataFrame(rng.normal(1, 5, (500, 3)).cumsum(axis=0) * 0.05, index=i)
        a, _ = m.positions(x, 7.0)
        y = x.copy()
        y.iloc[450:] = 50.0
        b, _ = m.positions(y, 7.0)
        pd.testing.assert_frame_equal(a.iloc[:451], b.iloc[:451])

    def test_a_slow_swing_is_worth_switching(self):
        rng = np.random.default_rng(1)
        i = pd.date_range("2018-01-01", periods=2500)
        s = 3 * np.sin(np.arange(2500) / 2500 * 2 * np.pi * 4)[:, None]
        x = pd.DataFrame(s + rng.normal(0, 5, (2500, 4)), index=i)
        pos, _ = m.positions(x, 7.0)
        gain = (m.earn(x, pos, 7.0) - m.earn(x, pos.where(pos.isna(), 1.0), 7.0)).mean().mean()
        self.assertGreater(gain, 0.6)
        tested = pos[0].notna().to_numpy()
        perfect = np.maximum(-s[tested, 0], 0).mean() + 7 / tested.sum()   # out exactly while the swing is negative
        self.assertLess(gain, perfect)


if __name__ == "__main__":
    unittest.main()
