"""scripts/run_token_premium.py: who sold and who bought in each kind of pool, at which price; which hours are sold; what is bought back; the four words."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_token_premium as t  # noqa: E402

P = {"a": dict(t0="0xshare", t1=t.USD, kind="v3", sym="AAA"), "b": dict(t0=t.USD, t1="0xshare", kind="v3", sym="AAA"), "c": dict(t0="0xshare", t1=t.USD, kind="v4", sym="AAA")}
SAT = "2026-07-11"
T = pd.Timestamp(SAT).timestamp()


def swap(pool, sold, dollars, price, hour):
    """One exchange `hour` hours after Saturday 00:00: v3 writes what the pool receives, v4 what the trader receives."""
    token, usd = dollars / price * 1e18 * (1 if sold else -1), dollars * 1e6 * (-1 if sold else 1)
    if P[pool]["kind"] == "v4":
        token, usd = -token, -usd
    a0, a1 = (usd, token) if P[pool]["t0"] == t.USD else (token, usd)
    return dict(pool=pool, a0=a0, a1=a1, ts=T + 3600 * hour)


class TokenPremium(unittest.TestCase):
    def test_who_sold_and_at_which_price(self):
        d = t.real(pd.DataFrame([swap(p, s, 500., 200., 0) for p in "abc" for s in (True, False)] + [dict(swap("a", True, 1., 1., 0), pool="other")]), P)
        self.assertEqual(d.sold.tolist(), [True, False] * 3)
        self.assertTrue(np.allclose(d.usd, 500) and np.allclose(d.usd / d.token, 200))

    def test_the_hours(self):
        d = t.real(pd.DataFrame([swap("a", True, 900., 110., 5.1), swap("b", True, 300., 100., 5.9), swap("a", False, 999., 120., 5.5), swap("c", False, 1000., 99., -1.), swap("a", True, 5000., 1., 52.)]), P)
        c = pd.DataFrame({"AAA": 100.}, index=pd.date_range("2026-07-10 12:00", "2026-07-13 04:00", freq="h"))
        c.loc["2026-07-11 06:00", "AAA"] = 102.
        h = t.hours(SAT, d, c).set_index("k")
        self.assertEqual(h.index.tolist(), [-1, 5])                             # the hour after 04:00 on Monday is not read
        self.assertAlmostEqual(h.sell[5], 1200 / (900 / 110 + 300 / 100) / 101)  # dollars over tokens, against the middle of 100 and 102
        self.assertTrue(np.isnan(h.buy[5]) and np.isnan(h.sell[-1]))            # 999 dollars bought are not enough
        self.assertAlmostEqual(h.buy[-1], .99)
        self.assertEqual(h.paid[5], 999)

    def book(self, sell, back=1.002, friday=1.):
        k = np.arange(-12, 52)
        s = np.array([sell.get(i, np.nan) for i in k])
        b = np.where(k < 0, friday, np.where(k == t.BACK, back, np.nan))
        return pd.DataFrame({"sym": "AAA", "k": k, "sell": s, "buy": b, "paid": np.where(k < 0, 1000., 0.)})

    def one(self, *a, **k):
        return t.holder(self.book(*a, **k)).iloc[0]

    def test_what_is_sold(self):
        self.assertEqual(self.one({5: 1.09}).gain, 0)                           # a single hour over the bar
        x = self.one({5: 1.09, 6: 1.04, 7: 1.5})                                # the second hour in a row, at its own price
        self.assertEqual((x.hour, x["last"]), (6, 0))
        self.assertAlmostEqual(x["first"], 400 - 20 - 15)
        self.assertAlmostEqual(x.gain, 182.5)
        x = self.one({0: 1.09, 1: 1.04, 2: 1.04})                               # the first hour of the closure only gives the sign
        self.assertEqual(x.hour, 1)
        x = self.one({45: 1.033, 46: 1.10, 47: 1.9}, back=1.01)                 # both halves from Sunday 22:00
        self.assertAlmostEqual(x.gain, 1000 - 100 - 15)
        self.assertEqual(self.one({5: 1.0299, 6: 1.5}).gain, 0)
        self.assertAlmostEqual(self.one({5: 1.031, 6: 1.031}, back=1.07)["first"], 310 - 700 - 15)      # bought back dearer: a loss is kept
        self.assertAlmostEqual(self.one({5: 1.04, 6: 1.04}, back=np.nan)["first"], 400 - 100 - 15)      # nobody bought on Monday: 1% dearer
        x = self.one({5: 1.09, 6: 1.09}, back=.25)
        self.assertTrue(x.split and x.gain == 0)
        self.assertTrue(t.holder(self.book({}).assign(paid=800.)).empty)        # 9,600 dollars bought on Friday: not held

    def test_words(self):
        w = lambda *g: t.word(np.array(g, float))
        self.assertEqual(w(200, 35, 0, 0, 0, 0, 0, 0), "PAYS")
        self.assertEqual(w(200, 0, 0, 0, 0, 0, 0, 0), "ONE WEEK-END")
        self.assertEqual(w(200, 34, 0, 0, 0, 0, 0, 0), "THIN")
        self.assertEqual(w(100, 50, 0, 0, 0, 0, 0, 0), "THIN")
        self.assertEqual(w(20, 5, 0, 0, 0, 0, 0, 0), "GONE")

    def test_the_two_sets_of_week_ends(self):
        self.assertEqual((len(t.LEARN), t.LEARN[0], t.LEARN[-1]), (10, "2026-07-11", "2026-09-12"))
        self.assertEqual((len(t.ASK), t.ASK[0], t.ASK[-1]), (8, "2026-09-19", "2026-11-07"))
        if not (t.LANE / "PREREG.sha256").exists():
            with self.assertRaises(SystemExit):
                t.main(["read"])


if __name__ == "__main__":
    unittest.main()
