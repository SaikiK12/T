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

    def test_the_edges(self):
        x, _ = one([(0, 9, 100, 50, True), (1, 1, 96.5, 1, False), (1, 4, 93, 1, False), (1, 5, 92, 900, False), (1, 6, 91.9, 100, False)])
        self.assertAlmostEqual(x.iloc[0].u800_3, 100.)                           # a trade at our price is not beyond it
        x, _ = one([(0, 9, 100, 50, True), (1, 1, 96.5, 1, False), (1, 4, 92, 1, False), (1, 6, 91.9, 100, False)])
        self.assertAlmostEqual(x.iloc[0].u800_3, 0.)                             # at the very millisecond the order arrives the price is on it: refused
        self.assertAlmostEqual(x.iloc[0].u800_1, 100.)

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


def table(rows, n=12):
    c = pd.DataFrame(100., index=range(H0, H0 + n), columns=["A", "B"])
    for h, coin, v in rows:
        c.loc[H0 + h, coin] = v
    return c


def push(h, coin, side, usd, w=5000, level=800, delay=3):
    return {"hour": H0 + h, "coin": coin, "side": side, f"u{level}_{delay}": usd, f"w{level}_{delay}": w}


class Account(unittest.TestCase):
    def test_the_gain_of_an_order(self):
        c = table([(6, "A", 95.), (5, "A", 50.), (7, "A", 50.)])
        o = r.orders(pd.DataFrame([push(2, "A", 1, 700.), push(2, "B", -1, 699.), push(8, "A", 1, 900.)]), c)
        self.assertEqual(len(o), 1)                                              # 699 dollars are not enough; the way out of the third is after the table
        self.assertAlmostEqual(o.gain[0], 1e4 * (95 / 92 - 1) - 12)              # bought at 92, sold at the last price of the fourth hour after
        self.assertEqual((o["at"][0], o["out"][0]), ((H0 + 2) * 3600000 + 5000, (H0 + 7) * 3600000))
        o = r.orders(pd.DataFrame([push(2, "A", -1, 700.)]), table([(6, "A", 100.)]), cost=24.)
        self.assertAlmostEqual(o.gain[0], 1e4 * (1 - 100 / 108) - 24)            # sold at 108
        self.assertEqual(len(r.orders(pd.DataFrame([push(7, "A", 1, 900.)]), c)), 1)

    def test_a_coin_that_stops_trading_leaves_at_its_last_price(self):
        c = table([(h, "A", np.nan) for h in (3, 4, 5, 6)] + [(2, "A", 90.)])
        self.assertAlmostEqual(r.orders(pd.DataFrame([push(2, "A", 1, 900.)]), c).gain[0], 1e4 * (90 / 92 - 1) - 12)

    def test_the_book(self):
        day = H0 // 24 * 24
        o = pd.DataFrame([(day * 3600000 + a, day * 3600000 + b, c, 1, g) for a, b, c, g in ((0, 100, "A", 100.), (1, 50, "B", 200.), (2, 100, "C", 400.), (3, 100, "A", 800.), (50, 90, "C", 1600.), (60, 30 * 3600000, "D", 3200.))], columns=["at", "out", "coin", "side", "gain"])
        d, n = r.account(o, (day // 24, day // 24 + 2), line=100., most=2)
        self.assertEqual(n, 3)                                                   # C finds two lines open, A is held, C comes back when B is out, D finds no place
        self.assertAlmostEqual(d.iloc[0], 100 * (100 + 200 + 1600) / 1e4)
        d, n = r.account(o, (day // 24, day // 24 + 2), line=100., most=9)
        self.assertEqual((n, len(d)), (4, 3))                                    # C is still held at 50
        self.assertAlmostEqual(d.iloc[1], 32.)
        self.assertAlmostEqual(r.account(o, (day // 24, day // 24), line=100., most=9)[0].iloc[0], 100 * (100 + 200 + 400 + 3200) / 1e4)

    def test_the_fresh_days_are_all_there(self):
        a, b = (r.FRESH.value // 3_600_000_000_000, (r.LAST[1].value // 3_600_000_000_000) + 24)
        c = pd.DataFrame({"A": 1.}, index=range(a, b))
        r.whole(c, 1)
        for bad, look in ((c, 2), (c.iloc[:-24], 1), (c[c.index // 24 != a // 24 + 9], 1), (c.reindex(range(a, b + 24), fill_value=1.), 1)):
            self.assertRaises(SystemExit, r.whole, bad, look)
        r.whole(table([]), 1)                                                    # weeks already read are not asked
        self.assertEqual(((b - a) // 24, (r.LAST[2] - r.FRESH).days + 1), (82, 183))

    def test_the_words(self):
        up = pd.Series([1., 2., 3., 2.] * 5)
        self.assertEqual(r.word(up, 1), "PAYS")
        self.assertEqual(r.word(-up, 1), "LOSES")
        self.assertEqual(r.word(-up, 2), "LOSES")
        z = pd.Series(np.r_[np.ones(50), -np.ones(50)])
        at = lambda x: z * (99 / 100) ** .5 + x / 10                             # noqa: E731   a series of 100 days whose t is x
        self.assertAlmostEqual(r.t(at(1.9)), 1.9, 6)
        self.assertEqual([r.word(at(x), 1) for x in (2.01, 1.99, .01, -.99, -1.01)], ["PAYS", "CONTINUE", "CONTINUE", "CONTINUE", "LOSES"])
        self.assertEqual([r.word(at(x), 2) for x in (1.76, 1.74, .01, -.01)], ["PAYS", "UNDECIDED", "UNDECIDED", "LOSES"])


if __name__ == "__main__":
    unittest.main()
