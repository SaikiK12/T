"""Offline tests for scripts/run_x_goldweekend.py (R947) on made-up hourly bars."""
import unittest

import numpy as np
import pandas as pd

from scripts import run_x_goldweekend as g


def made(friday: str, up_bp: float, back_bp: float) -> pd.DataFrame:
    """Flat at 100 until Saturday noon, then up by up_bp until Sunday 21:00, then back by back_bp."""
    index = pd.date_range(pd.Timestamp(friday), periods=80, freq="h")
    price = np.full(80, 100.0)
    price[36:69] *= np.exp(up_bp / 1e4)
    price[69:] = price[68] * (1 - back_bp / 1e4)
    return pd.DataFrame({"open": np.r_[price[0], price[:-1]], "close": price, "trades": 5.0}, index=index)


class GoldWeekendTests(unittest.TestCase):
    def test_a_rise_that_comes_back_pays(self):
        t = g.trades(made("2021-01-08", 50, 30), 20, *g.RULE)
        self.assertEqual(len(t), 1)
        self.assertAlmostEqual(t.move[0], 50.0, places=6)
        self.assertAlmostEqual(t.gross[0], 30.0, places=6)

    def test_a_small_move_or_a_silent_hour_gives_no_trade(self):
        self.assertEqual(len(g.trades(made("2021-01-08", 10, 30), 20, *g.RULE)), 0)
        k = made("2021-01-08", 50, 30)
        k.loc[pd.Timestamp("2021-01-11 00:00"), "trades"] = 0
        self.assertEqual(len(g.trades(k, 20, *g.RULE)), 0)

    def test_the_word(self):
        self.assertEqual(g.word(np.full(29, 50.0)), "UNDECIDED")
        rng = np.random.default_rng(2)
        self.assertEqual(g.word(rng.normal(20, 40, 150)), "HOLDS")
        self.assertEqual(g.word(rng.normal(-20, 40, 150)), "FADED")
        one_big = np.r_[np.full(99, -0.01), 500.0]
        self.assertEqual(g.word(one_big), "UNDECIDED")

    def test_the_winter_clock(self):
        days = pd.Series(pd.to_datetime(["2021-01-08", "2021-07-09"]))
        self.assertEqual(g.winter(days).tolist(), [True, False])

    def test_no_month_outside_the_window(self):
        self.assertEqual((g.MONTHS[0], g.MONTHS[-1], len(g.MONTHS)), ("2021-01", "2026-09", 69))


if __name__ == "__main__":
    unittest.main()
