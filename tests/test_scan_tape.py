"""scripts/scan_tape.py against cases worked by hand (R1448)."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from scripts import scan_tape as s

DAY = pd.Timestamp("2025-11-19").value // 1_000_000                              # ms
H0 = DAY // 3_600_000


def raw(rows):
    """rows: (coin, hour, second, price, size, buyer crosses?, buyer, seller, start of buyer, start of seller[, fee of each, forced])"""
    out = []
    for r in rows:
        coin, h, sec, px, sz, up, a, b, sa, sb = r[:10]
        t = DAY + (h * 3600 + sec) * 1000
        for who, side, cross, start in ((a, "B", up, sa), (b, "A", not up, sb)):
            out.append(dict(coin=coin, price=str(px), size=str(sz), side=side, timestamp=t, fee="0.5", address=who, crossed=cross, start_position=str(start), is_liquidation=False if len(r) < 11 else r[10], twap_id=None if who != "tw" else 7, builder=None if who != "ap" else "x"))
    t = pa.table({k: [o[k] for o in out] for k in out[0]}, schema=pa.schema([(k, pa.int64() if k in ("timestamp", "twap_id") else pa.bool_() if k in ("crossed", "is_liquidation") else pa.string()) for k in out[0]]))
    f = Path(tempfile.mkdtemp()) / "d.parquet"
    pq.write_table(t, f)
    return s.day_fills(f)


class Fills(unittest.TestCase):
    def test_a_fill_is_read(self):
        x = raw([("BTC", 1, 0, 100., 2., True, "a", "b", 1., -3.), ("BTC", 0, 5, 90., 1., False, "tw", "ap", 0., 0., True)])
        self.assertEqual(x.px.tolist(), [90., 90., 100., 100.])                  # in time order
        self.assertEqual(x.q.tolist(), [1., -1., 2., -2.])
        self.assertEqual(x.maker.tolist(), [True, False, False, True])
        self.assertEqual(x.start.tolist(), [0., 0., 1., -3.])
        self.assertEqual(x.forced.tolist(), [True, True, False, False])
        self.assertEqual((x.twap.tolist(), x.app.tolist()), ([True, False, False, False], [False, True, False, False]))
        self.assertEqual(x.who.nunique(), 4)
        self.assertEqual(x.who[0], s.number("tw"))

    def test_dollars_beyond_the_order(self):
        x = raw([("ETH", 0, 0, 100., 1., True, "a", "b", 0, 0), ("ETH", 0, 50, 200., 1., True, "a", "b", 0, 0),      # hour 0 ends at 200
                 ("ETH", 1, 0, 198.1, 10., False, "a", "b", 0, 0),                # sold at 0.95% under: not beyond 1%
                 ("ETH", 1, 1, 197.9, 4., False, "a", "b", 0, 0),                 # sold 1.05% under: beyond 1%
                 ("ETH", 1, 2, 197.0, 5., True, "a", "b", 0, 0),                  # bought by a taker: serves no purchase
                 ("ETH", 1, 3, 193.0, 1., False, "a", "b", 0, 0),                 # beyond 1, 2 and 3%
                 ("ETH", 1, 4, 205.0, 3., True, "a", "b", 0, 0),                  # above 1 and 2%
                 ("ETH", 1, 5, 209.0, 7., False, "a", "b", 0, 0),                 # sold by a taker far above: serves no sale
                 ("ETH", 3, 0, 100., 9., False, "a", "b", 0, 0)])                 # no trade in hour 2: no order in hour 3
        close = np.full((168, 5), np.nan)
        o = s.far_dollars(x, close, H0, {"ETH": 0}).set_index("hour")
        self.assertEqual(o.close.tolist(), [200., 209., 100.])
        self.assertAlmostEqual(o.b100[H0 + 1], 4 * 197.9 + 193.)
        self.assertAlmostEqual(o.b200[H0 + 1], 193.)
        self.assertAlmostEqual(o.b300[H0 + 1], 193.)
        self.assertEqual(o.b500[H0 + 1], 0.)
        self.assertAlmostEqual(o.s200[H0 + 1], 615.)
        self.assertEqual(o.s300[H0 + 1], 0.)
        self.assertEqual((o.b100[H0], o.b100[H0 + 3]), (0., 0.))
        self.assertEqual((o.pb100[H0 + 1], o.pb200[H0 + 1], o.ps100[H0 + 1]), (197.9, 193., 205.))
        self.assertTrue(np.isnan(o.pb500[H0 + 1]))
        self.assertAlmostEqual(o.usd[H0 + 1], 1981 + 4 * 197.9 + 985 + 193 + 615 + 1463)

    def test_an_account_day(self):
        x = raw([("SOL", 0, 0, 100., 2., True, "a", "b", 1., 0.), ("SOL", 5, 0, 110., 3., False, "c", "a", 0., 3.), ("SOL", 6, 0, 120., 1., True, "c", "b", 3., -2.)])
        a = s.accounts(x).set_index("who").loc[s.number("a")]
        self.assertEqual((a.start, a.q, a.n, a.hours), (1., -1., 2, 2))
        self.assertAlmostEqual(a.cash, -200 + 330 - 1)                           # two fees of 0.5
        self.assertAlmostEqual(a.usd, 530.)
        self.assertAlmostEqual(a.mk, 0.)                                         # both times this one crossed
        self.assertAlmostEqual(a.big, 330.)                                      # three pieces at 110
        self.assertAlmostEqual(a.night, 0.)
        self.assertAlmostEqual(a.same, 129 - 120)                                # cash, plus one piece fewer at the last price
        b = s.accounts(x).set_index("who").loc[s.number("b")]
        self.assertAlmostEqual(b.mk, 320.)                                        # served twice
        self.assertAlmostEqual(b.night, 360.)


def hours(H, coins, price, usd=1e5, **far):
    """A made-up tape of hourly prices. price: array hours by coins."""
    b = pd.DataFrame({"hour": np.repeat(np.arange(H) + H0, len(coins)), "coin": coins * H, "usd": usd, "close": price.ravel()})
    for a in s.FAR:
        b[f"b{a}"] = b[f"s{a}"] = 0.
        b[f"pb{a}"] = b[f"ps{a}"] = np.nan
    return b


class Orders(unittest.TestCase):
    def only(self, *far):
        old, s.FAR = s.FAR, far                                                  # fewer cells, a faster test
        self.addCleanup(setattr, s, "FAR", old)

    def test_one_order_by_hand(self):
        p = np.full((200, 2), 100.)
        p[180:, 1], p[181:, 1], p[184:, 1] = 95., 97., 99.                       # ETH falls 5% in hour 180, then comes back
        p[180, 0], p[181:, 0], p[184:, 0] = 110., 101., 102.                     # Bitcoin moves inside the hour in which ETH falls: nobody could have that move
        b = hours(200, ["BTC", "ETH"], p)
        k = (b.hour == H0 + 180) & (b.coin == "ETH")
        b.loc[k, "b300"], b.loc[k, "b500"], b.loc[k, "pb300"] = 700., 699., 96.8
        o = s.waiting(b)
        self.assertEqual(o.served.tolist(), [True, False])                       # 699 dollars do not serve
        o = o.iloc[0]
        self.assertEqual((o.hour, o.side, o.far, o.group), (H0 + 180, 1, 300, 0))
        self.assertAlmostEqual(o.g1, 0.)                                         # bought at 97, left at 97
        self.assertAlmostEqual(o.g4, 1e4 * (99 / 97 - 1))
        self.assertAlmostEqual(o.r1, -1e4 * (101 / 110 - 1))                     # Bitcoin counts from the end of the hour, never from its start
        self.assertAlmostEqual(o.f1, -1e4 * (97 / 96.8 - 1))                   # the follower sold at the first price beyond, and pays the way back
        self.assertAlmostEqual(o.d4, -1e4 * (99 / 96.8 - 1) + 1e4 * (102 / 110 - 1))
        b.loc[k, "b300"], b.loc[k, "b500"], b.loc[k, "s300"], b.loc[k, "ps300"] = 0., 0., 900., 103.2                            # a sale instead: the fall pays it
        o = s.waiting(b).iloc[0]
        self.assertAlmostEqual(o.g1, -1e4 * (97 / 103 - 1))
        self.assertAlmostEqual(o.r4, -1e4 * (99 / 103 - 1) + 1e4 * (102 / 110 - 1))
        self.assertAlmostEqual(o.f1, 1e4 * (97 / 103.2 - 1) * -1 * -1)
        b.loc[b.hour == H0 + 100, "b300"] = 5000.
        self.assertEqual(len(s.waiting(b)), 1)                                   # no order in the first seven days: no volume known

    def test_groups_follow_past_dollars(self):
        coins = ["BTC"] + [f"C{i:02d}" for i in range(69)]
        b = hours(180, coins, np.full((180, 70), 100.))
        b["usd"] = np.tile(np.arange(70, 0, -1) * 1e4, 180)
        b.loc[b.hour == H0 + 170, "b100"] = 1000.
        g = s.waiting(b).groupby("group").coin.agg(["min", "max"])
        self.assertEqual(g.values.tolist(), [[0, 9], [10, 59], [60, 69]])

    def made(self, first, second):
        """Orders at 300 bp on middle coins every day, with a mean gain before costs in each half."""
        r, day0 = np.random.default_rng(1), s.FIRST.value // 86_400_000_000_000
        d = np.repeat(np.arange(s.WEEKS * 7), 6)
        g = np.where(d < 7 * s.HALF, first, second) + r.normal(0, 60, len(d))
        return pd.DataFrame({"hour": (day0 + d) * 24 + np.tile(np.arange(6), len(d) // 6), "coin": 1, "side": 1, "far": 300, "group": 1, "served": True, **{f"{c}{z}": g if c in "gr" else -g for c in "grfd" for z in s.HOLD}})

    def test_the_rule(self):
        t = s.table_a(self.made(50, 50))
        self.assertEqual(len(t), 2 * 3 * 5 * 2 * 4)
        self.assertEqual(set(t[t.held].far), {300})
        self.assertEqual(int(t.held.sum()), 8)
        self.only(300)
        self.assertFalse(s.table_a(self.made(50, 0)).held.any())
        f = s.table_a(self.made(-70, -70))                                       # the push goes on: only the follower earns
        self.assertEqual(set(f[f.held].how), {"follows", "follows, hedged"})
        self.assertEqual(dict(zip(f.how, f.cost)), {"waits": 12., "waits, hedged": 22., "follows": 25., "follows, hedged": 35.})
        lost = self.made(50, 50).assign(served=False)
        self.assertFalse(s.table_a(lost).chosen.any())                           # a level crossed by too few dollars serves nobody
        self.assertTrue(s.table_a(self.made(50, 0)).chosen.any())
        self.assertFalse(s.table_a(self.made(0, 50)).chosen.any())
        self.assertFalse(s.table_a(self.made(12, 12)).chosen.any())              # costs only
        self.assertFalse(s.table_a(self.made(50, 13)).held.any())                # above costs, but no more than by luck
        weak = s.table_a(self.made(19, 50))
        self.assertTrue((weak.t1net.between(1, 3) & ~weak.chosen).any())
        self.assertTrue(((weak.m1 > weak.cost) & ~weak.held).any())
        x = t[t.held & (t.when == "all") & (t.hold == 1) & (t.how == "waits")].iloc[0]
        self.assertEqual((x.days1, x.days2, x.n1), (161, 154, 966))
        self.assertAlmostEqual(x.t1net, x.t1 * (x.m1 - 12) / x.m1)
        self.assertAlmostEqual(x.eur2, 6 * 200 * (x.m2 - 12) / 1e4, delta=.2)
        o = self.made(50, 50)
        e = s.euros(o[o.hour // 24 >= s.FIRST.value // 86_400_000_000_000 + 7 * s.HALF], "g1", 1, 12.).sort_values()
        self.assertAlmostEqual(x.less5, e.iloc[:-5].sum() / 154)
        self.assertAlmostEqual(x.worst2, e.iloc[0])

    def test_euros_hold_ten_lines_at_most(self):
        x = pd.DataFrame({"hour": [48] * 40 + [49], "g1": [112.] * 40 + [12.], "g4": 62.})
        self.assertAlmostEqual(s.euros(x, "g1", 1, 12.).sum(), 5 * 200 * .01)
        self.assertAlmostEqual(s.euros(x, "g4", 4, 12.).iloc[0], (2 + 1) * 200 * .005)

    def test_the_week_end(self):
        self.only(300)
        o = self.made(50, 50)
        t = s.table_a(o)
        w = t[(t.when == "week-end") & (t.group == 1) & (t.far == 300)].iloc[0]
        self.assertEqual(w.days1, 2 * s.HALF)                                    # Saturdays and Sundays
        o.loc[pd.to_datetime(o.hour, unit="h").dt.dayofweek >= 5, "g1"] = 500.
        w = s.table_a(o)
        self.assertAlmostEqual(w[(w.when == "week-end") & (w.group == 1) & (w.far == 300) & (w.hold == 1) & (w.how == "waits")].iloc[0].m1, 500.)


    def test_a_price_is_carried_forward_only(self):
        p = np.full((200, 2), 100.)
        p[181:184, 1], p[184:, 1] = np.nan, 90.
        b = hours(200, ["BTC", "ETH"], p).dropna(subset=["close"])
        b.loc[(b.hour == H0 + 180) & (b.coin == "ETH"), "b200"] = 900.
        o = s.waiting(b).iloc[0]
        self.assertAlmostEqual(o.g1, 1e4 * (100 / 98 - 1))                                       # no trade since: the last price, not the next one
        self.assertAlmostEqual(o.g4, 1e4 * (90 / 98 - 1))

    def test_a_week_leaves_the_reserved_names_out(self):
        rows = [(c, h, 0, 100. + h, 1., True, "a", "b", 2 + h, -5 - h) for c in ("BTC", "MNT") for h in range(3)]      # two pieces held before the week, five sold before it
        old = s.day_fills, s.get, s.LAST, s.len if hasattr(s, "len") else len
        try:
            x = raw(rows)
            s.day_fills, s.get, s.LAST, s.len = (lambda _: x), (lambda _: b""), s.FIRST, (lambda v: 10 ** 6 if v is x else old[3](v))
            d = tempfile.mkdtemp()
            s.one_week(0, d)
        finally:
            s.day_fills, s.get, s.LAST = old[:3]
            del s.len
        h, w = pd.read_parquet(Path(d) / "hours_00.parquet"), pd.read_parquet(Path(d) / "who_00.parquet").set_index("who")
        self.assertEqual((set(h.coin), h.close.tolist()), ({"BTC"}, [100., 101., 102.]))
        self.assertAlmostEqual(w.pnl[s.number("a")], 3 * 102 - 303 - 1.5 + 2 * 2)    # three bought at 100, 101 and 102, valued 102, three fees, and the two held went from 100 to 102
        self.assertAlmostEqual(w.pnl[s.number("b")], -(3 * 102 - 303) - 1.5 - 5 * 2)


class Accounts(unittest.TestCase):
    def test_a_position_kept_without_trading(self):
        w = pd.DataFrame({"who": [1, 1, 2], "coin": ["ETH"] * 3, "week": [0, 3, 43], "end": [2., 0., -1.], "pnl": [10., 5., 1.], "big": [200., 210., 90.], "usd": 1., "mk": 0., "night": 0., "days": 1})
        p = pd.DataFrame({"coin": "ETH", "week": range(45), "first": 100. + np.arange(45), "last": 101. + np.arange(45)})
        x = s.whole(w, p)
        a = x[x.who == 1].sort_values("week")
        self.assertEqual(a.week.tolist(), [0, 1, 2, 3])
        self.assertEqual(a.pnl.tolist(), [10., 2., 2., 5.])
        self.assertEqual(a.big.tolist()[1], 2 * 102.)
        self.assertEqual(x[x.who == 2].pnl.tolist(), [1., -1.])

    def test_styles(self):
        f = pd.DataFrame({"who": [1] * 5 + [2] * 5 + [3] * 3, "week": [0, 1, 2, 3, 4] * 2 + [0, 1, 2], "usd": 1000., "mk": [100.] * 5 + [900.] * 5 + [0.] * 3, "night": [10.] * 5 + [600.] * 5 + [0.] * 3, "days": 1, "big": [1000.] * 5 + [30000.] * 5 + [1.] * 3, "pnl": [10., 11., 9., 10., 10.] + [-5., 4., -5., 4., -5.] + [1.] * 3})
        a = s.styles(f)
        self.assertEqual(a[["wait", "keep", "size", "past"]].values.tolist(), [["takes", "same day", "small", "t 2 or more"], ["waits", "long", "large", "below zero"]])

    def test_a_way_is_counted_by_week(self):
        n = 60
        st = pd.DataFrame({"wait": "waits", "keep": "long", "size": "small", "past": "above zero", "big": 500.}, index=range(n))
        x = pd.DataFrame({"who": np.tile(range(n), 22), "week": np.repeat(range(23, 45), n), "pnl": np.tile([5.] * 40 + [-2.5] * 20, 22)})
        r = s.table_b(x, st).set_index("way")
        self.assertAlmostEqual(r.week["small"], (40 * 10 - 20 * 5) / 60)
        self.assertAlmostEqual(r.above["small, waits"], 40 / 60)
        self.assertEqual(r.accounts["small, waits, long, above zero"], 60)
        self.assertAlmostEqual(r.uncut["small"], 5.)
        gone = s.table_b(x[x.who >= 25], st).set_index("way")                    # 25 accounts stop: they count, at zero
        self.assertEqual((gone.accounts["small"], round(gone.above["small"], 6)), (60, round(15 / 60, 6)))
        rich = s.table_b(x.assign(pnl=x.pnl.where(x.who > 0, 5000.)), st).set_index("way")
        self.assertAlmostEqual(rich.week["small"], (1000 + 39 * 10 - 20 * 5) / 60)
        self.assertAlmostEqual(rich.uncut["small"], (10000 + 39 * 10 - 20 * 5) / 60)
        half = s.table_b(x[x.week % 2 == 0], st).set_index("way")
        self.assertAlmostEqual(half.week["small"], 2.5)                          # weeks without a trade count zero


if __name__ == "__main__":
    unittest.main()
