import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_late_hours as r

SAT = int(pd.Timestamp("2026-06-06").value // 10 ** 6)                     # Friday 5 June, 20:00 New York
MON = SAT + 48 * r.HOUR


def bars(coin, fri, sun, first, last, n=5, start=SAT - 10 * 24 * r.HOUR):
    rows = [(coin, start, fri, fri, 1), (coin, SAT - r.BAR, fri, fri, n), (coin, MON - r.BAR, fri, sun, n), (coin, MON, first, last, n)]
    return pd.DataFrame(rows, columns=["coin", "t", "o", "c", "n"])


class LateHours(unittest.TestCase):
    def test_moves_by_hand(self):
        d = r.moves(bars("A", 100., 101., 101.5, 100.), [pd.Timestamp("2026-06-05")])
        self.assertAlmostEqual(d.move[0], 1e4 * np.log(1.01), 6)
        self.assertAlmostEqual(d.after[0], 1e4 * np.log(100 / 101.5), 6)   # from the next trade, not from the last one

    def test_needs_age_and_trades(self):
        days = [pd.Timestamp("2026-06-05")]
        self.assertEqual(len(r.moves(bars("A", 100., 101., 101., 100., start=SAT - 6 * 24 * r.HOUR), days)), 0)
        self.assertEqual(len(r.moves(bars("A", 100., 101., 101., 100., n=0), days)), 0)

    def test_relative_and_side(self):
        f = pd.Timestamp("2026-06-05")
        common = pd.DataFrame({"friday": [f] * 3, "coin": list("XYZ"), "move": [0., 10., 200.], "after": [-3., 5., 9.]})
        d = pd.DataFrame({"friday": [f] * 3, "coin": list("ABC"), "move": [70., -45., 59.], "after": [-25., 15., 0.]})
        k = r.trades(r.table(d, common))                                   # relative moves +60, -55, +49: the last one is not traded
        self.assertEqual(list(k.coin), ["A", "B"])
        self.assertEqual(list(k.after), [30., 10.])                        # sold: -(-25-5); bought: 15-5

    def test_words(self):
        up = pd.Series([30., 40., 50.] * 4)
        self.assertEqual(r.word(up), "THERE")
        self.assertEqual(r.word(up[:11]), "UNDECIDED")
        self.assertEqual(r.word(-up), "ABSENT")
        self.assertEqual(r.word(pd.Series([100., -90.] * 6)), "UNDECIDED")

    def test_net_takes_cost_and_hedge_and_drops_dear_books(self):
        f = pd.date_range("2026-05-01", periods=12, freq="W-FRI")
        d = pd.DataFrame({"friday": list(f) * 2, "coin": ["A"] * 12 + ["B"] * 12, "rel": 60., "after": [-30. - i % 2 for i in range(12)] + [-500.] * 12})
        out = r.report(d, {"A": 20., "B": 100.})
        self.assertIn("contracts that cost 40 bp or less: PAYS", out[0])
        self.assertIn("+6.5 bp", out[3])                                   # 30.5 less 20 less 4

    def test_slope(self):
        f = pd.date_range("2026-05-01", periods=6, freq="W-FRI")
        d = pd.DataFrame({"friday": f, "rel": [100., -100., 50., -60., 30., 900.], "after": [-20., 20., -10., 12., -6., -100.]})
        self.assertAlmostEqual(r.slope(d)[0], -.2, 6)                      # 900 counts as 500


if __name__ == "__main__":
    unittest.main()
