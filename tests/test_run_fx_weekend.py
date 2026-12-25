"""R1401: the rule on made-up candles, every number worked out by hand."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_fx_weekend as R  # noqa: E402

FRI = pd.Timestamp("2026-01-09")                                              # winter: New York reopens at 22:00 UTC


def candles(rows, hours):
    """rows: (day after Friday, hour UTC, open, close, volume)"""
    t = [R.ms(FRI + pd.Timedelta(days=d, hours=h)) for d, h, *_ in rows]
    return pd.DataFrame({"t": t, "o": [r[2] for r in rows], "h": 0.0, "l": 0.0, "c": [r[3] for r in rows], "v": [float(r[4]) for r in rows]})


class Rule(unittest.TestCase):
    def test_four_hour_marks(self):
        d = candles([(0, 16, 9, 9, 5), (0, 20, 1, 1.0, 5), (1, 0, 9, 9, 5), (2, 16, 9, 1.002, 5), (2, 20, 1.0019, 1.001, 5), (3, 0, 9, 9, 5)], 4)
        e = R.events(d, 4, [FRI]).iloc[0]
        self.assertAlmostEqual(e.drift, 1e4 * np.log(1.002), 6)
        self.assertAlmostEqual(e.after, 1e4 * (1.001 / 1.002 - 1), 6)
        self.assertAlmostEqual(e.after_next, 1e4 * (1.001 / 1.0019 - 1), 6)

    def test_hourly_needs_a_trade_before_and_after_the_reopening(self):
        rows = [(0, 20, 1, 1.0, 5), (0, 21, 7, 7, 0), (0, 22, 9, 9, 5), (2, 17, 9, 1.002, 5), (2, 20, 7, 7, 0), (2, 21, 1.0021, 1.003, 5), (2, 22, 1.003, 1.0005, 5), (2, 23, 7, 7, 0)]
        e = R.events(candles(rows, 1), 1, [FRI]).iloc[0]                      # candles without volume are never prices
        self.assertAlmostEqual(e.after_next, 1e4 * (1.0005 / 1.0021 - 1), 6)
        self.assertAlmostEqual(e.drift, 1e4 * np.log(1.002), 6)
        self.assertEqual(len(R.events(candles([r for r in rows if r[:2] != (2, 21)], 1), 1, [FRI])), 0)
        self.assertEqual(len(R.events(candles([r for r in rows if r[:2] != (2, 22)], 1), 1, [FRI])), 0)

    def test_summer_reopens_an_hour_earlier(self):
        f = pd.Timestamp("2026-04-10")
        d = candles([(0, 20, 1, 1.0, 5), (0, 21, 9, 9, 5), (2, 19, 9, 1.002, 5), (2, 20, 1.002, 1.001, 5), (2, 21, 1.001, 1.0, 5)], 1).assign(t=lambda x: x.t + R.ms(f) - R.ms(FRI))
        e = R.events(d, 1, [f]).iloc[0]
        self.assertAlmostEqual(e.drift, 1e4 * np.log(1.002), 6)               # shut at 21:00 UTC
        self.assertEqual(len(R.events(d[d.t != R.ms(f + pd.Timedelta(days=2, hours=20))], 1, [f])), 0)  # the first trade after 20:00 comes when the market is open again

    def test_a_last_trade_over_four_hours_old_is_no_price(self):
        d = candles([(0, 17, 1, 1.0, 5), (2, 19, 9, 1.002, 5), (2, 20, 1.002, 1.001, 5), (2, 22, 1.001, 1.0, 5)], 1)
        self.assertEqual(len(R.events(d, 1, [FRI])), 0)
        d = candles([(0, 20, 1, 1.0, 5), (2, 15, 9, 1.002, 5), (2, 20, 1.002, 1.001, 5), (2, 22, 1.001, 1.0, 5)], 1)
        self.assertEqual(len(R.events(d, 1, [FRI])), 0)

    def test_book_trades_against_the_drift_and_pays(self):
        with tempfile.TemporaryDirectory() as tmp:
            keep, R.DATA = R.DATA, Path(tmp)
            try:
                for name, end in (("up", 1.002), ("down", 0.998), ("small", 1.0009)):
                    candles([(0, 20, 1, 1.0, 5), (2, 16, 1, end, 5), (2, 20, end, 1.0, 5)], 4).to_parquet(Path(tmp) / f"{name}.parquet")
                b = R.book({"up": (4, 3.0), "down": (4, 5.0), "small": (4, 1.0)}, [FRI]).set_index("name")
            finally:
                R.DATA = keep
        self.assertEqual(sorted(b.index), ["down", "up"])                     # nine bp do not trade
        self.assertAlmostEqual(b.gross["up"], 1e4 * (1 - 1 / 1.002), 6)
        self.assertAlmostEqual(b.gross["down"], 1e4 * (1 / 0.998 - 1), 6)
        self.assertAlmostEqual(b.net["down"], b.gross["down"] - 5, 9)
        self.assertAlmostEqual(R.weeks(b, "net").iloc[0], (b.net["up"] + b.net["down"]) / 2, 9)

    def test_a_trade_without_exit_is_counted(self):
        R.LOST[0] = 0
        self.assertEqual(len(R.events(candles([(0, 20, 1, 1.0, 5), (2, 19, 9, 1.002, 5), (2, 20, 1.002, 1.001, 5)], 1), 1, [FRI])), 0)
        self.assertEqual(R.LOST[0], 1)

    def test_control_moves_the_trade_a_day_earlier(self):
        d = candles([(0, 20, 1, 1.0, 5), (1, 16, 1, 1.004, 5), (1, 20, 1.003, 1.001, 5), (2, 16, 1, 5, 5), (2, 20, 5, 5, 5)], 4)
        e = R.events(d, 4, [FRI], shift=1).iloc[0]
        self.assertAlmostEqual(e.drift, 1e4 * np.log(1.004), 6)
        self.assertAlmostEqual(e.after_next, 1e4 * (1.001 / 1.003 - 1), 6)

    def test_word(self):
        good = pd.Series([5.0, 7.0] * 6)
        self.assertEqual(R.word(good, good - 1), "PAYS")
        self.assertEqual(R.word(good, good - 7), "RETURNS")
        self.assertEqual(R.word(good[:9], good[:9]), "UNDECIDED")
        self.assertEqual(R.word(good - 7, good - 9), "ABSENT")
        self.assertEqual(R.word(good - 6, good - 6.1), "UNDECIDED")           # under zero, but a gain above the cost is not excluded
        x = pd.Series([1.0] * 5 + [-1.0] * 5) * 10                            # deviation 10.54, error 3.33: the bar of Student with 9 degrees is 1.833 errors, 6.11
        self.assertEqual(R.word(x + 6.0, x + 5.0), "UNDECIDED")
        self.assertEqual(R.word(x + 6.2, x + 6.0), "RETURNS")
        self.assertEqual(R.word(x + 9.0, x + 6.2), "PAYS")


if __name__ == "__main__":
    unittest.main()
