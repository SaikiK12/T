"""R570's own pieces, against numbers worked out by hand. The rule itself is R516's (tests/test_run_xfund_listing.py)."""
import unittest

import numpy as np
import pandas as pd

from scripts import run_listing_young as ry

v1, v2 = ry.v1, ry.v2


def daily(first, nd=80, rate=0.0, price=None, price_first=None, last=None):
    """A contract funded once a day from day `first`; prices from `price_first`; both stop after `last`."""
    last = nd - 1 if last is None else last
    k = np.arange(nd)
    fresh = (k >= (first if price_first is None else price_first)) & (k <= last)
    close = np.where(k >= (first if price_first is None else price_first), 100.0 if price is None else price, np.nan)
    f = np.where((k >= first) & (k <= last), rate, 0.0)
    return v2.Daily.build(close, fresh, f, ((k >= first) & (k <= last)).astype(float))


def universe(series, names=("binance", "gate", "kucoin"), nd=80, t0="2025-01-01"):
    return v1.Universe([f"C{i}" for i in range(len(series))], list(names), series, int(pd.Timestamp(t0, tz="UTC").value // 10**6), nd)


def frame(net2, used, start="2025-01-01"):
    i = pd.date_range(start, periods=len(net2))
    return pd.DataFrame({"net2": net2, "used": used}, index=i, dtype=float)


def trade(coin, net2, entry, price=0.0):
    return {"coin": coin, "net2": net2, "entry": pd.Timestamp(entry), "price_pnl": price}


class Listing(unittest.TestCase):
    def setUp(self):
        # C0: gate funded from day 0, binance from day 40. C1 gives binance and kucoin their first day (0).
        self.u = universe([[daily(40), daily(0), None], [daily(0), None, daily(0)]])
        self.vset = [0, 1, 2]

    def test_event_is_dated_on_the_young_venue(self):
        la, back = ry.launches(self.u, self.vset)
        e = ry.events(self.u, self.vset, la)
        self.assertEqual((len(e), e.coin[0], e.young[0], e.old[0], back), (1, "C0", "binance", "gate", 0))
        self.assertEqual(str(e.listed[0].date()), "2025-02-10")          # day 40 from 1 January

    def test_29_days_apart_is_not_an_event(self):
        u = universe([[daily(29), daily(0), None], [daily(0), None, None]])
        self.assertEqual(len(ry.events(u, self.vset, ry.launches(u, self.vset)[0])), 0)

    def test_price_older_than_funding_is_held_back(self):
        for first, n in ((32, 0), (33, 1)):                              # 8 days before the first funding, then 7
            u = universe([[daily(40, price_first=first), daily(0), None], [daily(0), None, None]])
            la, back = ry.launches(u, self.vset)
            self.assertEqual((len(ry.events(u, self.vset, la)), back), (n, 1 - n))

    def test_partner_that_first_trades_with_the_young_one_is_no_partner(self):
        for first, n in ((17, 1), (18, 0)):                              # 23 days before the listing of day 40, then 22
            u = universe([[daily(40), daily(0, price_first=first), None], [daily(0), None, None]])
            self.assertEqual(len(ry.events(u, self.vset, ry.launches(u, self.vset)[0])), n)

    def test_a_contract_that_never_traded_is_no_listing(self):
        u = universe([[daily(40, price_first=99), daily(0), None], [daily(0), None, None]])
        self.assertEqual(len(ry.events(u, self.vset, ry.launches(u, self.vset)[0])), 0)

    def test_young_share(self):
        # C0's younger leg is born on day 40, 35 days old on day 74: of days 65..84, ten are young
        tr = pd.DataFrame([{"coin": "C0", "long": "binance", "short": "gate", "entry_day": 65, "exit_day": 85}])
        self.assertAlmostEqual(ry.young_share(self.u, tr), 0.5)

    def test_an_old_contract_already_closed_is_no_partner(self):
        u = universe([[daily(40), daily(0, last=30), None], [daily(0), None, None]])
        self.assertEqual(len(ry.events(u, self.vset, ry.launches(u, self.vset)[0])), 0)

    def test_partner_must_live_on_the_third_day(self):
        for last, n in ((42, 1), (41, 0)):                               # the young contract is 3 days old on day 42
            u = universe([[daily(40), daily(0, last=last), None], [daily(0), None, None]])
            self.assertEqual(len(ry.events(u, self.vset, ry.launches(u, self.vset)[0])), n)

    def test_the_window_is_all_the_young_life_up_to_14_days(self):
        # gate pays 1% a day through day 42, then 0.02% (7.3% a year): the mean since day 40 stays above half of 20% a year to day 53
        g = daily(0)
        k = np.arange(80)
        g = v2.Daily.build(np.full(80, 100.0), np.ones(80, bool), np.where(k <= 42, 0.01, 0.0002), np.ones(80))
        u = universe([[daily(40), g, None], [daily(0), None, daily(0)]])
        old, ry.BOOK_START = ry.BOOK_START, "2025-01-01"
        try:
            tr = ry.books(u, self.vset, ry.launches(u, self.vset)[0])["young"][1]
        finally:
            ry.BOOK_START = old
        # day 53: window 40..53 holds three days at 1%; day 54: two (2.24% / 14 = 58% a year); day 55: one (32%); day 56: none (7.3%)
        self.assertEqual((tr.entry_day[0], tr.exit_day[0], tr.reason[0]), (42, 56, "spread"))

    def test_book_enters_young_and_leaves_by_day_35(self):
        # gate pays 0.2% a day, binance (day 40 on) nothing: short gate, long binance, 73% a year
        u = universe([[daily(40), daily(0, rate=0.002), None], [daily(0), None, daily(0)]])
        old = ry.BOOK_START
        ry.BOOK_START = "2025-01-01"
        try:
            got = ry.books(u, self.vset, ry.launches(u, self.vset)[0])
        finally:
            ry.BOOK_START = old
        t, tr = got["young"]
        self.assertEqual((len(tr), tr.long[0], tr.short[0], tr.entry_day[0], tr.exit_day[0], tr.reason[0]),
                         (1, "binance", "gate", 42, 75, "phase_end"))     # age 3 on day 42, age 36 on day 75
        self.assertAlmostEqual(tr.funding_pnl[0], 33 * 0.002)
        self.assertAlmostEqual(tr.net2[0], 33 * 0.002 - 4 * 0.0014)
        self.assertAlmostEqual(t.net2.sum(), (33 * 0.002 - 4 * 0.0014) / 20)   # ten slots, two legs each
        self.assertAlmostEqual(t.used.sum(), 3.3)
        self.assertGreaterEqual(got["ordinary"][1].entry_day.min() if len(got["ordinary"][1]) else 99, 53)

    def test_merge_refuses_a_shared_coin_and_keeps_the_order(self):
        a, b = universe([[None, None, None]]), universe([[None, None, None]])
        with self.assertRaises(ValueError):
            ry.merge(a, b)
        b.keys = ["D"]
        with self.assertRaises(ValueError):
            other = universe([[None, None]], names=("binance", "gate"))
            other.keys = ["E"]
            ry.merge(a, other)
        self.assertEqual(ry.merge(a, b).keys, ["C0", "D"])


class Decision(unittest.TestCase):
    def test_used_yield_and_excess(self):
        a = frame([0.0001, 0.0003] * 45, [0.5] * 90)                     # 2 bp a day on half the capital: 4 bp
        b = frame([0.0001] * 90, [1.0] * 90)
        self.assertAlmostEqual(ry.used_yield(a), 4.0)
        x = ry.excess(a, b)
        self.assertAlmostEqual(x["bp_day"], 3.0)
        self.assertEqual(x["months"], 3)                                 # January, February, March

    def test_excess_standard_error_by_hand(self):
        a = pd.concat([frame([0.0001 * k] * n, [1.0] * n, s) for k, n, s in ((1, 31, "2025-01-01"), (4, 28, "2025-02-01"))])
        b = frame([0.0] * 59, [1.0] * 59)
        # leaving a month out gives 4 and 1; jackknife se = sqrt(1/2 * (1.5^2 + 1.5^2)) = 1.5; estimate (31 + 112) / 59
        x = ry.excess(a, b)
        self.assertAlmostEqual(x["t"], (143 / 59) / 1.5)

    def test_excess_standard_error_with_three_months(self):
        a = pd.concat([frame([0.0001 * k] * 28, [1.0] * 28, s) for k, s in ((1, "2025-01-01"), (2, "2025-02-01"), (6, "2025-03-01"))])
        b = frame([0.0] * 90, [1.0] * 90)
        # leave-one-out means 4, 3.5, 1.5 (mean 3): squares 1 + 0.25 + 2.25 = 3.5; se = sqrt(2/3 * 3.5); estimate 3
        self.assertAlmostEqual(ry.excess(a, b)["t"], 3 / np.sqrt(2 / 3 * 3.5))

    def test_a_book_without_capital_raises(self):
        with self.assertRaises(ValueError):
            ry.excess(frame([0.0] * 60, [0.0] * 60), frame([0.0] * 60, [1.0] * 60))

    def test_without(self):
        t = frame([0.001] * 10, [1.0] * 10)
        tr = pd.DataFrame([trade("A", 0.10, "2025-01-05"), trade("B", 0.04, "2025-01-06"), trade("A", 9.0, "2024-12-31")])
        self.assertAlmostEqual(ry.without(t, tr, tr.coin == "A"), (0.01 - 0.10 / 20) / 10 * 1e4)   # the 2024 entry is outside

    def got(self, net2, tr):
        t = frame(net2, [1.0] * len(net2))
        return {"young": (t, pd.DataFrame(tr)), "ordinary": (frame([0.0] * len(net2), [1.0] * len(net2)), None)}

    def test_verdicts(self):
        n = [0.0009, 0.0011] * 100
        small = [trade(c, 0.01, "2025-03-01") for c in "ABCD"]
        self.assertEqual(ry.decide(self.got(n, small))["T1"], "PASS")
        self.assertEqual(ry.decide(self.got(n, small))["T2"], "COUNTS")
        self.assertEqual(ry.decide(self.got([-x for x in n], small))["T2"], "REVERSED")
        self.assertEqual(ry.decide(self.got([-x for x in n], small))["T1"], "FAIL")
        r = np.tile([0.0101, -0.0099], 100) * np.repeat([1.0, -1.0], [104, 96])   # mean 0.004 bp a day
        self.assertGreater(r.mean(), 0)
        self.assertEqual(ry.decide(self.got(r, [trade(c, 0.0, "2025-03-01") for c in "ABCD"]))["T1"], "NULL")   # above 0, not beyond chance
        g = self.got(n, small)                                           # losses before 2025 are not read
        g["young"] = (pd.concat([frame([-0.01] * 200, [1.0] * 200, "2024-01-01"), g["young"][0]]), g["young"][1])
        self.assertAlmostEqual(ry.decide(g)["T1_read"]["bp_day"], 10.0)
        big = [trade("A", 3.0, "2025-03-01"), trade("B", 2.0, "2025-03-01"), trade("C", 0.01, "2025-03-01")]
        self.assertEqual(ry.decide(self.got(n, big))["T1"], "NULL")      # two coins carry more than the whole net (0.2 x 20 = 4)
        parted = [trade(c, 0.9, "2025-03-01", price=0.51) for c in "ABCDEF"]
        self.assertEqual(ry.decide(self.got(n, parted))["T1"], "NULL")   # 5.4 of 4.0 comes from legs that parted by more than half
        self.assertEqual(ry.decide(self.got(n, [{**x, "price_pnl": 0.5} for x in parted]))["T1"], "PASS")


if __name__ == "__main__":
    unittest.main()
