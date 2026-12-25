"""R1402: the rule on made-up candles, every number worked out by hand."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_twin_weekend as R  # noqa: E402

FRI = pd.Timestamp("2026-01-09")                                              # winter: the oils and metals reopen at 23:00 UTC


def candles(rows, friday=FRI):
    """rows: (day after Friday, hour UTC, open, close, volume)"""
    return pd.DataFrame({"t": [R.ms(friday + pd.Timedelta(days=d, hours=h)) for d, h, *_ in rows], "o": [r[2] for r in rows], "h": 0.0, "l": 0.0, "c": [r[3] for r in rows], "v": [float(r[4]) for r in rows]})


FOUR = [(0, 16, 9, 9, 5), (0, 20, 9, 1.0, 5), (1, 0, 9, 9, 5), (2, 16, 9, 1.02, 5), (2, 20, 1.019, 1.01, 5), (3, 0, 9, 9, 5)]
ONE = [(0, 23, 9, 1.0, 5), (1, 0, 9, 9, 5), (2, 19, 9, 1.02, 5), (2, 20, 7, 7, 0), (2, 22, 1.018, 1.015, 5), (2, 23, 1.015, 1.01, 5), (3, 0, 9, 9, 5)]


class Rule(unittest.TestCase):
    def test_marks_with_four_hour_candles(self):
        self.assertEqual(R.marks(candles(FOUR), "xyz", FRI, 18), [1.0, 1.02, 1.019, 1.01])
        for k in (1, 3, 4):
            self.assertIsNone(R.marks(candles([r for i, r in enumerate(FOUR) if i not in (k, k - 1 if k < 4 else k)]), "xyz", FRI, 18))

    def test_a_last_trade_over_four_hours_old_is_no_price(self):
        self.assertIsNone(R.marks(candles([(0, 18, 9, 1.0, 5) if r[:2] == (0, 23) else r for r in ONE]), "lighter", FRI, 18))
        self.assertIsNone(R.marks(candles([(2, 14, 9, 1.02, 5) if r[:2] == (2, 19) else r for r in ONE]), "lighter", FRI, 18))

    def test_marks_with_hourly_candles(self):
        self.assertEqual(R.marks(candles(ONE), "lighter", FRI, 18), [1.0, 1.02, 1.018, 1.01])
        self.assertIsNone(R.marks(candles([r for r in ONE if r[:2] != (2, 22)]), "lighter", FRI, 18))   # no trade between 20:00 and the reopening
        self.assertIsNone(R.marks(candles([r for r in ONE if r[:2] != (2, 23)]), "lighter", FRI, 18))   # no trade after it
        summer = pd.Timestamp("2026-05-08")                                   # reopens at 22:00 UTC: the trade of 22:00 comes too late to enter
        self.assertIsNone(R.marks(candles(ONE, summer), "lighter", summer, 18))
        self.assertEqual(R.marks(candles([(2, 21, 1.018, 1.015, 5) if r[:2] == (2, 22) else r for r in ONE], summer), "lighter", summer, 18), [1.0, 1.02, 1.018, 1.01])

    def test_control_is_a_day_earlier(self):
        rows = [(0, 20, 9, 1.0, 5), (1, 16, 9, 1.03, 5), (1, 20, 1.029, 1.025, 5), (2, 16, 9, 9, 5), (2, 20, 9, 9, 5)]
        self.assertEqual(R.marks(candles(rows), "xyz", FRI, 18, 1), [1.0, 1.03, 1.029, 1.025])

    def pair(self, a, b, sign=1, cost=2.0):
        with tempfile.TemporaryDirectory() as tmp:
            keep, R.DATA = R.DATA, Path(tmp)
            try:
                for name, (p1, o, p2) in (("A", a), ("B", b)):
                    candles([(0, 20, 1, 1.0, 5), (2, 16, 1, p1, 5), (2, 20, o, p2, 5)]).to_parquet(Path(tmp) / f"xyz_{name}.parquet")
                return R.pair_rows("x", ("xyz", ("A", "B"), (.6, .4), sign, cost, 18), [FRI])
            finally:
                R.DATA = keep

    def test_gap_and_its_fall(self):
        r = self.pair((1.01, 1.0099, 1.008), (1.0, 1.0001, 1.001)).iloc[0]
        self.assertAlmostEqual(r.gap, .6 * 1e4 * np.log(1.01), 6)
        self.assertAlmostEqual(r.back, -(.6 * 1e4 * (1.008 / 1.0099 - 1) - .4 * 1e4 * (1.001 / 1.0001 - 1)), 6)
        self.assertAlmostEqual(r.back_last, -(.6 * 1e4 * (1.008 / 1.01 - 1) - .4 * 1e4 * (1.001 - 1)), 6)
        self.assertAlmostEqual(r.common_back, -(.6 * 1e4 * (1.008 / 1.0099 - 1) + .4 * 1e4 * (1.001 / 1.0001 - 1)), 6)
        self.assertAlmostEqual(r.common, r.gap, 6)

    def test_a_leg_quoted_the_other_way(self):
        r = self.pair((1.01, 1.01, 1.01), (1.01, 1.01, 1.0), -1).iloc[0]
        self.assertAlmostEqual(r.gap, 1e4 * np.log(1.01), 6)
        self.assertAlmostEqual(r.common, .2 * 1e4 * np.log(1.01), 6)
        self.assertAlmostEqual(r.back, -.4 * 1e4 * (1 / 1.01 - 1), 6)

    def test_trades_take_the_side_of_the_return_and_pay(self):
        rows = pd.DataFrame({"friday": [1, 1, 2, 2], "pair": list("abab"), "gap": [10.0, -4.0, -3.9, -20.0], "back": [6.0, 1.0, 9.0, -5.0], "back_last": [7.0, 2.0, 9.0, -6.0], "cost": 2.0})
        k = R.trades(rows)
        self.assertEqual(list(k.gross), [6.0, -1.0, 5.0])                     # 3.9 is under twice the cost
        self.assertEqual(list(k["last"]), [7.0, -2.0, 6.0])
        self.assertEqual(list(k.net), [4.0, -3.0, 3.0])
        self.assertEqual(list(R.weeks(k, "net")), [.5, 3.0])

    def test_word(self):
        good = pd.Series([5.0, 7.0] * 8)
        self.assertEqual(R.word(good, good - 1), "PAYS")
        self.assertEqual(R.word(good, good - 7), "RETURNS")
        self.assertEqual(R.word(good[:14], good[:14]), "UNDECIDED")
        self.assertEqual(R.word(good[:15], good[:15]), "PAYS")
        self.assertEqual(R.word(good - 7, good - 9), "ABSENT")
        self.assertEqual(R.word(good - 6, good - 6.1), "UNDECIDED")
        x = pd.Series([1.0, -1.0] * 8) * 10                                   # deviation 10.33, error 2.58, bar of Student with 15 degrees 1.753: 4.53
        self.assertEqual(R.word(x + 4.4, x + 4.0), "UNDECIDED")
        self.assertEqual(R.word(x + 4.6, x + 4.4), "RETURNS")
        self.assertEqual(R.word(x + 6.0, x + 4.6), "PAYS")

    def test_nothing_already_read_is_counted_as_fresh(self):
        self.assertFalse(set(R.FRESH) & set(R.SUMMER))
        self.assertEqual((len(R.EARLY), len(R.SUMMER), len(R.AUTUMN)), (24, 24, 6))
        self.assertLess(R.FRESH.max() + pd.Timedelta(days=3), pd.Timestamp(R.END))
        calls, keep = [], R.pair_rows
        R.pair_rows = lambda k, v, f, shift=0: calls.append((k, f.min())) or pd.DataFrame()
        try:
            R.fresh()
        finally:
            R.pair_rows = keep
        self.assertEqual(dict(calls)["euro / yen"], R.AUTUMN.min())
        self.assertEqual(dict(calls)["gold / silver"], R.EARLY.min())
        self.assertLess(R.COUNTED["gold / silver"].max(), pd.Timestamp("2026-07-24"))


if __name__ == "__main__":
    unittest.main()
