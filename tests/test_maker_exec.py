import unittest

import pandas as pd

from scripts import run_maker_exec as X
from scripts import run_passive_kraken as R513

T0 = 1_800_000_000_000 - (1_800_000_000_000 % R513.DAY)
M5 = R513.M5_MS


def candles(rows):
    """rows: (minutes after t0, open, high, low, close, volume)."""
    return pd.DataFrame([{"t": T0 + m * 60_000, "open": o, "high": h, "low": lo, "close": c, "volume": v}
                         for m, o, h, lo, c, v in rows])


def marks():
    return pd.DataFrame({"t": [T0, T0 + R513.H_MS, T0 + 6 * R513.H_MS], "open": [100.0, 100.5, 101.0]})


def buy(d, h=1, lat=0):
    return d[(d.side == "buy") & (d.h == h) & (d.lat == lat)].iloc[0]


class TestMakerExec(unittest.TestCase):
    # mid 100, hs 10 bp: the buy limit is 99.9, the sell limit 100.1
    def test_open_only_flag(self):
        tr = candles([(-10, 98.0, 98.0, 98.0, 98.0, 5), (0, 98.0, 100.0, 98.0, 99.95, 5)])
        r = buy(X.orders(tr, marks(), 10.0, 15.0, [T0]))
        self.assertTrue(r.filled and r.open_only)
        self.assertEqual(r.first_tt, T0)

    def test_real_low_not_flagged(self):
        tr = candles([(-10, 98.0, 98.0, 98.0, 98.0, 5), (0, 98.0, 100.0, 97.5, 99.95, 5)])
        r = buy(X.orders(tr, marks(), 10.0, 15.0, [T0]))
        self.assertTrue(r.filled and not r.open_only)          # the low 97.5 is below the open: a trade

    def test_close_through_not_flagged(self):
        tr = candles([(-10, 98.0, 98.0, 98.0, 98.0, 5), (0, 98.0, 100.0, 98.0, 99.8, 5)])
        self.assertFalse(buy(X.orders(tr, marks(), 10.0, 15.0, [T0])).open_only)

    def test_later_candle_not_flagged(self):
        tr = candles([(-10, 98.0, 98.0, 98.0, 98.0, 5), (0, 98.0, 100.0, 98.0, 99.95, 5),
                      (20, 99.95, 100.0, 99.7, 99.95, 5)])
        r = buy(X.orders(tr, marks(), 10.0, 15.0, [T0]))
        self.assertTrue(r.filled and not r.open_only)

    def test_first_candle_later_and_empty_candles(self):
        tr = candles([(-10, 98.0, 98.0, 98.0, 98.0, 5), (0, 98.0, 98.0, 98.0, 98.0, 0),
                      (10, 98.0, 100.2, 98.0, 100.1, 5)])
        r = buy(X.orders(tr, marks(), 10.0, 15.0, [T0]))
        self.assertTrue(r.open_only)
        self.assertEqual(r.first_tt, T0 + 10 * 60_000)

    def test_latency_five(self):
        tr = candles([(-10, 100.0, 100.0, 100.0, 100.0, 5), (0, 100.0, 100.0, 99.5, 99.8, 5),
                      (5, 99.8, 100.3, 99.8, 100.2, 5)])
        d = X.orders(tr, marks(), 10.0, 15.0, [T0])
        self.assertFalse(buy(d, lat=0).open_only)            # a real trade at 99.5 after 00:00
        r = buy(d, lat=5)
        self.assertTrue(r.open_only)                         # at 00:05 only the carried 99.8 is through
        self.assertEqual(r.first_tt, T0 + 5 * 60_000)

    def test_saving_values(self):
        tr = candles([(-10, 98.0, 98.0, 98.0, 98.0, 5), (0, 98.0, 100.0, 98.0, 99.95, 5)])
        r = buy(X.orders(tr, marks(), 10.0, 15.0, [T0]))
        taker = 15.0 + R513.TAKER_BP
        self.assertAlmostEqual(r.sav_fill, taker - (-10.0 + R513.MAKER_BP))
        self.assertAlmostEqual(r.sav_miss, taker - ((100.5 / 100 - 1) * 1e4 + taker))

    def test_confirm(self):
        px = [(T0 + 1000, 99.9, 0.0), (T0 + 2000, 99.95, 0.0)]
        self.assertFalse(X.confirm("buy", 99.9, T0, T0, px))       # at the limit is not through it
        px.append((T0 + 3000, 99.89, 0.0))
        self.assertTrue(X.confirm("buy", 99.9, T0, T0, px))
        self.assertFalse(X.confirm("buy", 99.9, T0 + 4000, T0, px))   # before arrival
        self.assertFalse(X.confirm("buy", 99.9, T0, T0, [(T0 + M5, 99.0, 0.0)]))   # after the candle
        self.assertTrue(X.confirm("sell", 100.1, T0, T0, [(T0 + 10, 100.2, 0.0)]))

    def test_correct_and_verdict(self):
        tr = candles([(-10, 98.0, 98.0, 98.0, 98.0, 5), (0, 98.0, 100.0, 98.0, 99.95, 5)])
        d = X.orders(tr, marks(), 10.0, 15.0, [T0])
        d["saving_bp"] = d.sav_fill.where(d.filled, d.sav_miss)
        oo = d[d.open_only]
        x = X.correct(d, {i: False for i in oo.index})
        self.assertFalse(x.loc[oo.index, "fill_x"].any())
        self.assertTrue((x.loc[oo.index, "saving_x"] == x.loc[oo.index, "sav_miss"]).all())
        self.assertTrue((x.loc[oo.index, "saving_stale0"] == x.loc[oo.index, "sav_miss"]).all())   # 5+ min old
        tr2 = candles([(-5, 98.0, 98.0, 98.0, 98.0, 5), (0, 98.0, 100.0, 98.0, 99.95, 5)])
        d2 = X.orders(tr2, marks(), 10.0, 15.0, [T0])
        d2["saving_bp"] = d2.sav_fill.where(d2.filled, d2.sav_miss)
        o2 = d2[d2.open_only]
        z = X.correct(d2, {i: False for i in o2.index})
        self.assertTrue((z.loc[o2.index, "saving_stale0"] == 0.0).all())   # the last trade's candle ended at 00:00
        y = X.correct(d, {i: True for i in oo.index})
        self.assertTrue(y.loc[oo.index, "fill_x"].all())
        self.assertEqual(X.verdict({"days": 40, "mean_bp": -1.0, "nw_t": -3.0}, 0.0), "ARTIFACT")
        self.assertEqual(X.verdict({"days": 40, "mean_bp": 2.0, "nw_t": 2.5}, 0.0), "CONFIRMED")
        self.assertEqual(X.verdict({"days": 40, "mean_bp": 2.0, "nw_t": 1.0}, 0.0), "WEAK")
        self.assertEqual(X.verdict({"days": 40, "mean_bp": 2.0, "nw_t": 2.5}, 0.06), "INCOMPLETE")
        self.assertEqual(X.verdict({"days": 20}, 0.0), "UNREADABLE")

    def test_sell_open_only_and_bad_as_miss(self):
        tr = candles([(-10, 102.0, 102.0, 102.0, 102.0, 5), (0, 102.0, 102.0, 99.9, 100.05, 5)])
        d = X.orders(tr, marks(), 10.0, 15.0, [T0])
        r = d[(d.side == "sell") & (d.h == 1) & (d.lat == 0)].iloc[0]
        self.assertTrue(r.filled and r.open_only)               # the high 102 is the carried open
        d["saving_bp"] = d.sav_fill.where(d.filled, d.sav_miss)
        oo = d[d.open_only]
        x = X.correct(d, {i: None for i in oo.index})           # a bad window: not confirmed, read as a miss
        self.assertFalse(x.loc[oo.index, "fill_x"].any())
        self.assertTrue(x.loc[oo.index, "confirmed"].isna().all())

    def test_arrival_alignment(self):
        tr = candles([(0, 100.0, 100.0, 100.0, 100.0, 5)])
        t1 = T0 + 60_000
        mk = pd.DataFrame({"t": [t1, t1 + R513.H_MS, t1 + 6 * R513.H_MS], "open": [100.0, 100.0, 100.0]})
        with self.assertRaises(AssertionError):
            X.orders(tr, mk, 10.0, 15.0, [t1])


if __name__ == "__main__":
    unittest.main()
