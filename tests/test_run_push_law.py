"""R1451: the archive's files become the same orders as the parent's, on invented files."""
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from scripts import run_push_law as m

H, FIRST = 3600000, 447072                                                       # hour of 1 January 2021 00:00 UTC


def zipped(lines, title=""):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("x.csv", title + "\n".join(lines) + "\n")
    return b.getvalue()


def candle(h, o, hi, lo, c, n=5):
    return f"{(FIRST + h) * H},{o},{hi},{lo},{c},1,{(FIRST + h + 1) * H - 1},1,{n},1,1,0"


def deal(ms, px, q, maker):
    return f"1,{px},{q},1,1,{ms},{maker}"


class Law(unittest.TestCase):
    def test_hours_read_the_right_columns_with_or_without_titles(self):
        rows = [candle(0, 1, 9, 2, 5), candle(2, 5, 8, 4, 6), candle(3, 6, 6, 6, 6, n=0)]
        for title in ("", "open_time,open,high,low,close,volume,close_time,quote_volume,count,a,b,ignore\n"):
            x = m.hours(zipped(rows, title), FIRST, 4)
            np.testing.assert_array_equal(x[:, 0], [5, 2, 9])
            np.testing.assert_array_equal(x[:, 2], [6, 4, 8])
            self.assertTrue(np.isnan(x[:, [1, 3]]).all())                       # no line, or a line without a trade: no price

    def test_an_hour_is_asked_only_beyond_the_order_on_either_side(self):
        x = np.array([[100, 100, 100, 100, 100.], [99, 92, 91.9, 99, 50], [101, 101, 101, 108.1, 100]])
        self.assertEqual(m.reached(x).tolist(), [2, 3, 4])

    def test_the_sign_is_the_takers_and_only_the_hours_kept_stay(self):
        t0 = FIRST * H
        y = m.trades(zipped([deal(t0 + 5, 10, 2, "true"), deal(t0 + 6, 11, 3, "False"), deal(t0 + H, 12, 1, "true")]), [FIRST])
        self.assertEqual(y.values.tolist(), [[t0 + 5, 10, -2], [t0 + 6, 11, 3]])

    def month(self, deals, lows):
        """One contract, one month; hour 2 falls. Files are served from memory."""
        k = [candle(h, 100, 101, lows.get(h, 99), {2: 95, 6: 98}.get(h, 100)) for h in range(12)]
        web = {"monthly/klines/AAAUSDT/1h/AAAUSDT-1h-2021-01.zip": zipped(k), "daily/aggTrades/AAAUSDT/AAAUSDT-aggTrades-2021-01-01.zip": deals and zipped(deals)}
        d = tempfile.mkdtemp()
        with mock.patch.object(m, "names", lambda: ["AAAUSDT", "GONEUSDT"]), mock.patch.object(m, "get", lambda u: web.get(u.removeprefix(m.BASE))), mock.patch("builtins.print"):
            m.one_month(0, d)
        return d

    def test_a_push_becomes_one_order_with_its_gain(self):
        t = (FIRST + 2) * H
        d = self.month([deal(t, 99, 1, "true"), deal(t + 1000, 96.9, 1, "true"), deal(t + 3500, 91.5, 100, "true"), deal(t + 3900, 95, 1, "false"), deal(t + 5000, 91.9, 6, "false"), deal(t + 6000, 91.8, 9, "true"), deal(t + 9000, 95, 1, "false")], {2: 91.5})
        p, close = m.r.load(d)
        self.assertEqual((len(p), p.side[0], p.t0[0], p.touch[0], p.w800_3[0], p.n[0], p.ck[0]), (1, 1, 1000, 3500, 6000, 0, 0))     # what buyers took is not a sale; the first sale came before the order stood; alone, so no order in company
        self.assertAlmostEqual(p.u800_3[0], 9 * 91.8, places=3)
        o, c, alone = m.two(p, close)
        self.assertAlmostEqual(o.gain[0], 1e4 * (98 / 92 - 1) - 22)
        self.assertEqual((len(o), len(c), len(alone)), (1, 0, 1))
        self.assertEqual((Path(d) / "lost_00.txt").read_text(), "")

    def test_no_order_when_the_price_is_already_beyond(self):
        t = (FIRST + 2) * H
        p, close = m.r.load(self.month([deal(t, 96, 1, "true"), deal(t + 2000, 91, 1, "true"), deal(t + 6000, 90, 100, "true")], {2: 90}))
        self.assertEqual((p.u800_3[0], len(m.r.orders(p, close))), (0, 0))

    def test_a_missing_day_is_written_down(self):
        self.assertEqual((Path(self.month(None, {2: 91.5})) / "lost_00.txt").read_text(), "AAAUSDT 2021-01-01\n")

    def test_the_orders_are_the_parents_on_random_tapes(self):
        g, seen = np.random.default_rng(1), 0
        for _ in range(60):
            n = 400
            y = pd.DataFrame({"coin": "AAA", "t": (FIRST + 1) * H + np.sort(g.integers(0, 60000, n)), "px": (100 * np.exp(np.cumsum(g.normal(0, .012, n)))).round(2), "q": g.choice([-1., 1.], n) * g.integers(1, 9, n)})
            close = np.full((3, 1), 100.)
            want = m.r.pushes(y, close.copy(), FIRST, {"AAA": 0})
            got = m.arms(m.by_hour(y, close, FIRST, 0, "AAA"))
            if len(want):
                want = want[[bool((s * y.px < s * 100 * (1 - s * .08)).any()) for s in want.side]].sort_values("side").reset_index(drop=True)
            for k in ("side", "t0", "u800_3", "w800_3") if len(want) else ():
                np.testing.assert_allclose(got[k], want[k], rtol=1e-5, err_msg=k)
            self.assertEqual(len(got), len(want))
            seen += int((want.u800_3 > 0).sum()) if len(want) else 0
        self.assertGreater(seen, 30)

    def test_company_waits_for_two_others_and_three_seconds_more(self):
        def row(coin, touch, tt, inside, usd, t0=0, side=1, hour=5):
            return {"hour": hour, "coin": coin, "side": side, "t0": t0, "touch": touch, "tt": np.array(tt), "in": np.array(inside), "usd": np.array(usd, float)}
        quiet = lambda c, touch, **k: row(c, touch, [touch], [True], [0], **k)   # noqa: E731
        me = row("ME", 8000, [8000, 9000, 14000, 20000], [True, False, True, True], [900, 0, 800, 70])
        a = m.arms([me, quiet("B", 5000), quiet("C", 10000), quiet("D", 50000), quiet("E", 1, side=-1), quiet("F", 1, hour=6)]).set_index("coin").loc["ME"]
        self.assertEqual((a.u800_3, a.w800_3, a.n, a.others), (1770, 8000, 1, 3))              # alone but for one when it is reached
        self.assertEqual((a.ck, a.cw), (870, 14000))                              # second other at 10,000: it stands from 13,000 on
        a = m.arms([me, quiet("B", 5000), quiet("C", 12000)]).set_index("coin").loc["ME"]
        self.assertEqual((a.ck, a.cw), (0, -1))                                   # it would stand at 15,000, the price is already beyond
        a = m.arms([me, quiet("B", 5000), quiet("C", 7000)]).set_index("coin").loc["ME"]
        self.assertEqual((a.ck, a.cw, a.n), (870, 14000, 2))                      # 10,000: the price is back above, the order stands
        self.assertEqual(m.arms([me, quiet("B", 5000)]).set_index("coin").ck["ME"], 0)

    def test_the_gap_counts_a_day_once(self):
        day = lambda d, g: pd.DataFrame({"out": [d * 86400000] * len(g), "gain": g})      # noqa: E731
        a, b = pd.concat([day(1, [10., 10.]), day(2, [30., 30.])]), pd.concat([day(3, [0.]), day(4, [8.])])
        g, t = m.gap(a, b)
        self.assertEqual(g, 16)
        self.assertAlmostEqual(t, 16 / (2 * 5 ** 2 + 2 * 2 ** 2) ** .5)

    def test_a_day_shared_by_both_groups_cancels(self):
        day = lambda d, g: pd.DataFrame({"out": [d * 86400000] * len(g), "gain": g})      # noqa: E731
        a, b = pd.concat([day(1, [10.]), day(2, [30.])]), pd.concat([day(1, [0.]), day(2, [16.])])
        self.assertAlmostEqual(m.gap(a, b)[1], 12 / 2 ** .5)            # each day: 5 one way, 4 the other: 1 is left

    def test_a_trade_of_the_same_millisecond_was_known_when_the_order_arrived(self):
        x = {"tt": np.array([4000, 5000]), "in": np.array([True, True]), "usd": np.array([900., 900.])}
        self.assertEqual(m.served(x, 4000), (0., -1))

    def test_alone_means_fewer_than_two_others(self):
        close = pd.DataFrame({c: 100. for c in "ABC"}, index=range(FIRST, FIRST + 8))
        p = pd.DataFrame({"hour": FIRST + 1, "coin": list("ABC"), "side": 1, "u800_3": 900., "w800_3": [5000, 6000, 7000], "ck": [0, 0, 800.], "cw": [-1, -1, 7000], "n": [0, 1, 2], "others": 2})
        o, c, alone = m.two(p, close)
        self.assertEqual(["".join(x.coin) for x in (o, c, alone)], ["ABC", "C", "AB"])

    def test_the_first_of_a_crowd_are_not_lonely(self):
        hours = [FIRST + 24 * k + 1 for k in range(8)]
        close = pd.DataFrame(100., index=range(FIRST, FIRST + 24 * 9), columns=list("ABCD"))
        for i, h in enumerate(hours):
            close.loc[h:h + 9, ["A", "B"] if i < 4 else "D"] = 90. if i < 4 else 98. + i % 2      # the first of a crowd end far lower, the lonely ones a little
        rows = [{"hour": h, "coin": c, "side": 1, "u800_3": 900., "w800_3": 5000 + i, "ck": 900. * (i == 2), "cw": 5000 + i, "n": i, "others": 2} for h in hours[:4] for i, c in enumerate("ABC")]
        rows += [{"hour": h, "coin": "D", "side": 1, "u800_3": 900., "w800_3": 5000, "ck": 0., "cw": -1, "n": 0, "others": 0} for h in hours[4:]]
        say, _, t = m.tell(pd.DataFrame(rows), close, [("all", FIRST // 24, FIRST // 24 + 8)])
        self.assertIn("(4 orders", say[-1])
        self.assertIn("the first of a crowd: 8 orders, -239 bp", say[-1])        # 90 / 92, less 22
        g = [m.gap(*x) for x in [(m.two(pd.DataFrame(rows), close)[1], a) for a in (lambda z: (z, z[z.others < 2]))(m.two(pd.DataFrame(rows), close)[2])]]
        self.assertGreater(g[1][0], 0)
        self.assertLess(g[1][0], g[0][0])
        self.assertEqual(t, min(g[0][1], g[1][1]))
        self.assertEqual(say[-1].count(f"t {g[1][1]:.2f}"), 1)

    def test_a_hole_in_the_months_is_seen(self):
        c = pd.DataFrame({"A": 1., "B": 1.}, index=[int(d.value // 3_600_000_000_000) for d in pd.date_range("2021-01-01", "2021-04-30")])
        k = pd.to_datetime(c.index, unit="h").month
        c.loc[k == 2, "A"], c.loc[k == 1, "B"], c.loc[k == 4, "B"] = np.nan, np.nan, np.nan
        self.assertEqual(m.holes(c), (1, 6))                                     # born late or gone early is no hole

    def last_line(self, company, t, lost=0, months=None, hole=()):
        idx = pd.date_range("2021-01-01", "2025-10-31")
        close = pd.DataFrame({"A": 1., "B": np.where(idx.strftime("%Y-%m").isin(hole), np.nan, 1.)}, index=[d.value // 3_600_000_000_000 for d in idx])
        good = pd.Series(np.tile([1., 2.], len(idx) // 2 + 1)[:len(idx)])
        with tempfile.TemporaryDirectory() as d, mock.patch.object(m.r, "load", lambda s: (pd.DataFrame({"hour": np.arange(100) * 24, "coin": "A"}), close)), \
                mock.patch.object(m, "tell", lambda p, c, s: ([], [good, company(good), None], t)), mock.patch.object(m, "MONTHS", m.MONTHS if months is None else months):
            (Path(d) / "lost_00.txt").write_text("x\n" * lost)
            return m.read(d).splitlines()[-1]

    def test_a_sister_page_needs_the_three_answers_and_the_last_year(self):
        same, faded = (lambda g: g), lambda g: pd.Series(np.r_[g[:-365] * 9, np.full(365, -.01)])
        self.assertIn("; A SISTER PAGE", self.last_line(same, 2.))
        self.assertIn("company NOT SHOWN; its last 365 days +1.50; NO SISTER", self.last_line(same, 1.9))
        self.assertIn("company WORSE", self.last_line(same, -2.))
        self.assertIn("in company PAYS; company BETTER; its last 365 days -0.01; NO SISTER", self.last_line(faded, 3.))
        self.assertIn("in company LOSES; company BETTER", self.last_line(lambda g: -g, 3.))

    def test_no_word_when_files_are_missing(self):
        for k in ({"lost": 3}, {"months": m.MONTHS[1:]}, {"hole": ("2022-01", "2022-02", "2022-03")}):
            with self.assertRaises(SystemExit):
                self.last_line(lambda g: g, 3., **k)
        self.last_line(lambda g: g, 3., lost=2, hole=("2022-01", "2022-02"))

    def test_the_word(self):
        up = pd.Series(np.tile([1., 2.], 50))
        self.assertEqual(m.word(up), "PAYS")
        self.assertEqual(m.word(-up), "LOSES")
        self.assertEqual(m.word(pd.Series(np.r_[np.tile([-.1, -.2], 25), np.tile([1., 2.], 25)])), "UNDECIDED")
        self.assertEqual(m.word(pd.Series(np.tile([-9.9, 10.], 50))), "UNDECIDED")
        self.assertEqual(len(m.MONTHS), 58)


if __name__ == "__main__":
    unittest.main()
