import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_copper_weekend as r  # noqa: E402


def book(friday, ref, sunday, buy, out, thursday=None):
    f = pd.Timestamp(friday)
    d = pd.Timedelta(days=1)
    k = {r.utc(f, 16): (1, ref), r.utc(f + 2 * d, 16): (1, sunday), r.utc(f + 2 * d, 20): (buy, 9), r.utc(f + 3 * d, 0): (out, 9)}
    if thursday:
        k[r.utc(f - d, 16)] = (1, thursday)
    return pd.DataFrame(k, index=["o", "c"]).T.assign(n=5)


class Copper(unittest.TestCase):
    def test_a_rise_is_sold_at_the_next_price(self):
        t = r.trades(book("2026-01-16", 100, 101, 100.9, 100.4), "2026-01-16", "2026-01-16")
        self.assertAlmostEqual(t.move[0], 99.503, 2)
        self.assertAlmostEqual(t.back[0], 1e4 * np.log(100.9 / 100.4), 6)
        self.assertTrue(t.traded[0])

    def test_a_fall_is_bought_and_a_small_move_left(self):
        t = r.trades(book("2026-01-16", 100, 99, 99, 99.5), "2026-01-16", "2026-01-16")
        self.assertGreater(t.back[0], 50)
        self.assertFalse(r.trades(book("2026-01-16", 100, 100.19, 100, 99), "2026-01-16", "2026-01-16").traded[0])
        self.assertTrue(r.trades(book("2026-01-16", 100, 100.21, 100, 99), "2026-01-16", "2026-01-16").traded[0])

    def test_good_friday_starts_on_thursday(self):
        t = r.trades(book("2026-04-03", 50, 101, 101, 100, thursday=100), "2026-04-03", "2026-04-03")
        self.assertAlmostEqual(t.move[0], 99.503, 2)

    def test_a_missing_bar_is_no_week_end(self):
        k = book("2026-01-16", 100, 101, 101, 100)
        self.assertEqual(len(r.trades(k.iloc[1:], "2026-01-16", "2026-01-23")), 0)

    def test_a_bar_without_a_deal_is_not_traded(self):
        k = book("2026-01-16", 100, 101, 101, 100)
        self.assertTrue(r.trades(k, "2026-01-16", "2026-01-16").traded[0])
        k.iloc[2, 2] = 0
        self.assertFalse(r.trades(k, "2026-01-16", "2026-01-16").traded[0])

    def test_flip_by_hand(self):
        self.assertAlmostEqual(r.p_flip([1, 2, 3]), 1 / 8)
        self.assertAlmostEqual(r.p_flip([-1, 2, 3]), 2 / 8)
        self.assertLess(r.p_flip([5.0] * 18), .001)

    def test_words(self):
        self.assertEqual(r.word([60, 50, 40, 70, 55, 45])[0], "HOLDS")
        self.assertEqual(r.word([9, -30, 5, 6, 7, 1])[0], "FADED")
        self.assertEqual(r.word([60, -50, 40, -20, 55, 45])[0], "UNDECIDED")
        self.assertEqual(r.word([60, 50, 40, 70, 55])[0], "UNDECIDED")
        self.assertEqual(r.word([60] + [7] * 7)[0], "UNDECIDED")   # one trade carries it
        self.assertEqual(r.word([58, 57, -3, 56, 55, 54, 59, 53], cost=8)[0], "HOLDS")

    def test_costs_are_charged(self):
        self.assertEqual(r.word([7] * 8)[0], "FADED")
        self.assertEqual(r.word([9] * 8)[0], "HOLDS")


if __name__ == "__main__":
    unittest.main()
