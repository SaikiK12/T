"""scripts/run_catch_push.py against cases worked by hand (M669)."""
import unittest

import numpy as np
import pandas as pd

from scripts import run_catch_push as r

H0 = 490_000


def tape(rows):
    """(hour, seconds, price, dollars, buyer took?)"""
    return pd.DataFrame([dict(coin="ETH", t=(H0 + h) * 3600000 + int(1000 * sec), px=float(p), q=(1 if up else -1) * usd / p) for h, sec, p, usd, up in rows])


def one(rows):
    close = np.full((168, 5), np.nan)
    return r.pushes(tape(rows), close, H0, {"ETH": 0}), close


class Push(unittest.TestCase):
    def test_a_fall(self):
        x, close = one([(0, 9, 100, 50, True), (1, 10, 97.1, 50, False), (1, 20, 96.9, 50, False), (1, 22.5, 94.9, 400, False), (1, 24, 94.8, 30, True), (1, 25, 91.9, 800, False), (1, 40, 94.0, 600, False), (1, 50, 96, 9, True)])
        self.assertEqual(len(x), 1)
        a = x.iloc[0]
        self.assertEqual((a.hour, a.side, a.t0), (H0 + 1, 1, 20000))             # 97.1 does not wake the robot, 96.9 does
        self.assertAlmostEqual(a.u500_0, 1800.)                                  # sold by takers under 95: 400, 800, 600
        self.assertAlmostEqual(a.u500_1, 1800.)
        self.assertEqual(a.w500_1, 22500)
        self.assertEqual((a.u500_3, a.w500_3), (0., -1))                         # at 23 seconds the price is already under the level: refused
        self.assertEqual(a.u500_10, 0.)                                          # at 30 seconds the last trade is 91.9: refused
        self.assertAlmostEqual(a.u800_3, 800.)                                   # under 92
        self.assertEqual(a.w800_3, 25000)
        self.assertEqual((a.u800_10, a.u1200_0), (0., 0.))
        self.assertEqual((close[0, 0], close[1, 0]), (100., 96.))
        self.assertAlmostEqual(a.usd, 50 + 50 + 400 + 30 + 800 + 600 + 9)

    def test_after_a_first_wave(self):
        x, _ = one([(0, 9, 100, 50, True), (1, 0, 96.5, 1, False), (1, 2, 91, 100, False), (1, 5, 96, 1, True), (1, 30, 91.5, 900, False)])
        a = x.iloc[0]
        self.assertAlmostEqual(a.u800_1, 1000.)
        self.assertAlmostEqual(a.u800_10, 900.)                                  # the price had come back over the level at 10 seconds: the order stands, the second wave serves it
        self.assertEqual((a.w800_1, a.w800_10), (2000, 30000))
        self.assertEqual(a.u800_3, 0.)

    def test_a_rise_and_both(self):
        x, _ = one([(0, 9, 100, 50, True), (1, 1, 103.5, 1, True), (1, 8, 108.5, 750, True), (1, 9, 109, 60, False), (1, 60, 96, 1, False), (1, 70, 94, 70, False)])
        self.assertEqual(x.side.tolist(), [1, -1])
        up = x.iloc[1]
        self.assertAlmostEqual(up.u800_3, 750.)                                  # only those who bought there serve a sale
        self.assertAlmostEqual(up.u500_3, 750.)
        self.assertAlmostEqual(x.iloc[0].u500_3, 70.)
        self.assertAlmostEqual(x.iloc[0].t0, 60000)

    def test_no_price_before_no_order(self):
        x, _ = one([(0, 9, 100, 50, True), (2, 1, 80, 1, False)])
        self.assertEqual(len(x), 0)
        self.assertEqual(len(one([(0, 9, 100, 50, True), (1, 1, 97.0, 1, False)])[0]), 0)       # exactly 3% does not wake it


if __name__ == "__main__":
    unittest.main()
