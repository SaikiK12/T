"""Hand-worked cases for scripts/run_new_shares.py (R587)."""
import datetime as dt
import unittest

import numpy as np

from scripts import run_new_shares as N


def day(i: int, start: str = "2015-03-02") -> str:
    """The i-th weekday from a Monday."""
    return (dt.date.fromisoformat(start) + dt.timedelta(days=i // 5 * 7 + i % 5)).isoformat()


def row(d: str, close: float, avg: float | None = None, vol: float = 100_000, change: float = 0.0, low=None, high=None, isin="X") -> dict:
    a = close if avg is None else avg
    twice = 2 if d < N.ONCE else 1
    return {"day": d, "name": "", "isin": isin, "open": close, "high": high or max(a, close) * 1.02, "low": low or min(a, close) * 0.98, "close": close, "change": change, "volume": vol,
            "trades": 5.0, "turnover": twice * a * vol / 1000}


def toy(start: str = "2015-03-02") -> tuple[dict, dict, dict]:
    old = [row(day(i, start), 10.0) for i in range(32)]
    old[31] = row(day(31, start), 10.6, avg=10.5, low=10.2, high=10.9)
    new = [row(day(25, start), 9.0), row(day(26, start), 9.9), row(day(27, start), 9.5), row(day(28, start), 9.5, vol=0), row(day(29, start), 9.7, avg=9.6, low=9.4, high=9.8), row(day(30, start), 9.8)]
    wig = {day(i, start): 100.0 for i in range(31)} | {day(31, start): 102.0}
    return {"ABC-PDA": new}, {"ABC": old}, wig


class Trade(unittest.TestCase):
    def test_by_hand(self):
        """First session passed over, 1% not enough, 5.26% calls, an empty session passed over, bought at 9.60, sold at 10.50: +937.5, less the market's 200 and two orders of 85."""
        for start in ("2015-03-02", "2007-03-05"):  # after and before the exchange stopped counting trades twice
            new, old, wig = toy(start)
            t = N.trade(N.events(new, old)[0], wig, False)
            self.assertEqual((t["signal"], t["in"], t["out"]), (day(27, start), day(29, start), day(31, start)))
            self.assertAlmostEqual(t["gap"], 10 / 9.5 - 1)
            self.assertAlmostEqual(t["got"], 937.5)
            self.assertAlmostEqual(t["market"], 200)
            self.assertAlmostEqual(t["net"], 567.5)
            self.assertAlmostEqual(t["closed"], 10_000 * (10 / 9.6 - 1))
            self.assertAlmostEqual(t["worst"], 10_000 * (10.2 / 9.8 - 1) - 200 - 170)

    def test_no_call(self):
        new, old, wig = toy()
        e = N.events(new, old)[0]
        self.assertIsNone(N.trade(e, wig, False, gap=0.06))                    # 5.26% is the widest after the first session
        self.assertEqual(N.trade(e, wig, False, small=950_000)["signal"], day(27))   # that day trades 950,000 zlotys
        self.assertEqual(N.trade(e, wig, False, small=950_001)["signal"], day(29))   # 960,000 zlotys, 3.09% under
        self.assertIsNone(N.trade(e, wig, False, small=960_001))                     # the last session is only 2% under
        new["ABC-PDA"][2]["close"] = 6.6                                # 51% apart is not the same thing
        new["ABC-PDA"][4]["close"] = new["ABC-PDA"][5]["close"] = 9.9
        self.assertIsNone(N.trade(e, wig, False))

    def test_the_order_waits_three_sessions(self):
        new, old, wig = toy()
        for i in (3, 4, 5):
            new["ABC-PDA"][i]["volume"] = new["ABC-PDA"][i]["turnover"] = 0.0
        self.assertIsNone(N.trade(N.events(new, old)[0], wig, False))

    def test_and_no_longer(self):
        """Three empty sessions after the call at 5.26%: the seller of the fourth one, a session later, comes too late; with two, he does not."""
        new, old, wig = toy()
        rows = new["ABC-PDA"][:3] + [row(day(28), 9.9, vol=0), row(day(29), 9.9, vol=0), row(day(29), 9.9, vol=0), row(day(30), 9.9)]
        self.assertIsNone(N.trade(N.events({"ABC-PDA": rows}, old)[0], wig, False))
        self.assertEqual(N.trade(N.events({"ABC-PDA": rows[:4] + rows[5:]}, old)[0], wig, False)["in"], day(30))

    def test_sold_later_or_never(self):
        """Two sessions wanted after the conversion and one in the file: that one; a share that comes back 40 days later is sold then; one that never does is worth nothing."""
        new, old, wig = toy()
        self.assertEqual(N.trade(N.events(new, old)[0], wig, False, wait=1)["out"], day(31))
        old["ABC"].append(row(day(32), 11.0, avg=11.04))
        wig[day(32)] = 100.0
        self.assertAlmostEqual(N.trade(N.events(new, old)[0], wig, False, wait=1)["net"], 10_000 * (11.04 / 9.6 - 1) - 170)
        old["ABC"].pop()
        old["ABC"][31]["day"] = "2015-05-20"
        wig["2015-05-20"] = 104.0
        t = N.trade(N.events(new, old)[0], wig, False)
        self.assertEqual(t["out"], "2015-05-20")
        self.assertAlmostEqual(t["net"], 937.5 - 400 - 170)
        old["ABC"].pop()
        t = N.trade(N.events(new, old)[0], wig, False)
        self.assertEqual((t["out"], t["got"]), ("never", -10_000))
        self.assertAlmostEqual(t["net"], -10_000 - 400 - 170)
        self.assertAlmostEqual(t["worst"], t["net"])

    def test_late(self):
        """LATE reads the last close but one (3.09%, day 29) and buys on the last session, at 9.8: +714.3 less the market's 200 and two orders of 85."""
        new, old, wig = toy()
        t = N.trade(N.events(new, old)[0], wig, True)
        self.assertEqual((t["signal"], t["in"], t["out"]), (day(29), day(30), day(31)))
        self.assertAlmostEqual(t["net"], 10_000 * (10.5 / 9.8 - 1) - 200 - 170)
        new["ABC-PDA"][4]["close"] = 9.9                                # wide two sessions earlier, closed since: no call
        self.assertIsNone(N.trade(N.events(new, old)[0], wig, True))
        new, old, wig = toy()                                           # a session of the exchange without a row between the last two: the end was not known
        new["ABC-PDA"][5]["day"] = day(31)
        self.assertIsNone(N.trade(N.events(new, old)[0], wig, True))
        new["ABC-PDA"] = [dict(r, close=9.0) for r in new["ABC-PDA"][4:5]] + toy()[0]["ABC-PDA"][5:]
        self.assertIsNone(N.trade(N.events(new, old)[0], wig, True))    # two sessions only

    def test_split_inside_a_call(self):
        """Ten for one on the day of the sale: sold at 1.05 each, the ten shares are worth 10.50 as before."""
        new, old, wig = toy()
        old["ABC"][31] = row(day(31), 1.06, avg=1.05, low=1.02, high=1.09, change=6.0)
        t = N.trade(N.events(new, old)[0], wig, False)
        self.assertAlmostEqual(t["net"], 567.5)
        self.assertAlmostEqual(t["worst"], 10_000 * (10.2 / 9.8 - 1) - 200 - 170)

    def test_split(self):
        """Ten shares for one: the reference price is a tenth, the close 1.05 is 5% above it; a dividend of 3% adds nothing."""
        old = [row(day(0), 10.0), row(day(1), 1.05, change=5.0), row(day(2), 1.0185, change=0.0)]
        self.assertAlmostEqual(N.split(old, day(0), day(2)), 10.0)
        self.assertEqual(N.split(old, day(1), day(2)), 1.0)
        group = [row(day(0), 1.0), row(day(1), 4.8, change=-4.0)]       # five for one: reference 5.00
        self.assertAlmostEqual(N.split(group, day(0), day(1)), 0.2)


class Events(unittest.TestCase):
    def test_which_lines(self):
        new, old, _ = toy()
        self.assertEqual([(e["first"], e["last"]) for e in N.events(new, old)], [(day(25), day(30))])
        self.assertEqual(N.events({"XYZ-PDA": new["ABC-PDA"]}, old), [])                    # no ordinary share of that name
        self.assertEqual(N.events(new, {"ABC": old["ABC"][6:]}), [])                        # 19 sessions before
        self.assertEqual(len(N.events(new, {"ABC": old["ABC"][5:]})), 1)                    # 20

    def test_two_numbers_and_a_hole(self):
        """Two security numbers on one line are two events; a hole in one of them is not."""
        new, old, _ = toy()
        r = [row(day(30 + i), 9.9, isin="Y") for i in range(3)] + [row(day(80 + i), 9.9, isin="Y") for i in range(2)]
        got = N.events({"ABC-PDAB": new["ABC-PDA"] + r}, old)
        self.assertEqual([(e["isin"], e["first"], e["last"], len(e["new"])) for e in got], [("X", day(25), day(30), 6), ("Y", day(30), day(81), 5)])

    def test_too_old(self):
        """The first event of 2002 is in, the last of 2001 is not."""
        for start, n in (("2002-01-01", 1), ("2001-12-31", 0)):
            old = [dict(row("2015-01-01", 10.0), day=(dt.date.fromisoformat(start) - dt.timedelta(days=20 - i)).isoformat()) for i in range(40)]
            self.assertEqual(len(N.events({"ABC-PDA": [dict(row("2015-01-01", 9.9), day=start)]}, {"ABC": old})), n)

    def test_still_quoted(self):
        """A line whose last session is after 20 September 2026 has no end in the file."""
        old = [dict(row("2015-01-01", 10.0), day=(dt.date(2026, 5, 1) + dt.timedelta(days=i)).isoformat()) for i in range(150)]
        for last, n in (("2026-09-20", 1), ("2026-09-21", 0)):
            rows = [dict(row("2015-01-01", 9.9), day=d) for d in ("2026-09-01", "2026-09-10", last)]
            self.assertEqual(len(N.events({"ABC-PDA": rows}, {"ABC": old})), n)


class Numbers(unittest.TestCase):
    def test_average_price(self):
        r = {"day": "2010-12-30", "volume": 1000.0, "turnover": 20.4, "low": 10.1, "high": 10.5}
        self.assertAlmostEqual(N.average(r), 10.2)
        self.assertAlmostEqual(N.average(dict(r, day="2011-01-03", turnover=10.2)), 10.2)
        self.assertAlmostEqual(N.average(dict(r, turnover=20.0)), 10.1)                     # never under the day's low
        self.assertAlmostEqual(N.average(dict(r, turnover=21.2)), 10.5)                     # nor above its high

    def test_error_by_month(self):
        """1, 3, -2, 6 in months a, a, b, c: mean 2, pieces 0, -4, 4; root of 32 x 3/2 over 4."""
        s = N.score(np.array([1.0, 3, -2, 6]), ["a", "a", "b", "c"])
        self.assertAlmostEqual(s["mean"], 2)
        self.assertAlmostEqual(s["se"], 48 ** 0.5 / 4)
        self.assertAlmostEqual(s["t"], 2 / (48 ** 0.5 / 4))

    def test_words(self):
        self.assertEqual(N.word({"t": 2.24}, 1.0), "PAYS")
        self.assertEqual(N.word({"t": 2.24}, -1.0), "PAYS, BUT BY THREE CALLS")
        self.assertEqual(N.word({"t": 2.23}, 1.0), "UNDECIDED")
        self.assertEqual(N.word({"t": -2.24}, -1.0), "LOSES")


if __name__ == "__main__":
    unittest.main()
