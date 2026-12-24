"""R586: a rare share bought with cash when it is cheap twice. Every expected number is worked out by hand from made-up quotes."""
import csv
import gzip
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_brazil as B  # noqa: E402
import run_twin_twice as T  # noqa: E402
from test_twin_brazil import FALL, N, days, ln  # noqa: E402

VALUE = {"AAAA3": 200_000, "AAAA4": 900_000}


def shares(paths, value=VALUE, worth=100_000.0, below=float("inf"), half=0.005, hide=(), mute=(), quotes=()):
    """paths: code -> last prices; value: traded a day, or a list; quotes `half` around the last price; hide: (code, day) without a line in the file; mute: with a trade and no quote; quotes: (code, day) ->
    last, bid, ask of that day."""
    D, out = days(max(map(len, paths.values()))), []
    for c, p in paths.items():
        for t, x in enumerate(p):
            if (c, t) not in hide:
                v = value[c]
                h = 1.0 if (c, t) in mute else half                                             # a bid of zero is no quote
                p_, b_, a_ = quotes[c, t] if (c, t) in quotes else (x, x * (1 - h), x * (1 + h))
                out.append(dict(date=D[t], code=c, last=repr(p_), bid=repr(b_), ask=repr(a_), value=str(v[t] if isinstance(v, list) else v), issue="1"))
    return T.Shares(out, worth, below), D


BUY, SELL = 10 + ln(1.005, 1), 10 + ln(1, 0.995)


class Rule(unittest.TestCase):
    def setUp(self):
        self.M, self.D = shares({"AAAA3": FALL, "AAAA4": [20.0] * N})

    def test_one_place_by_hand(self):
        """The rare share falls from 10 to 8 on day 200, seen on day 202, bought at the ask of day 203; back at 10 on day 230, seen on day 232, sold at the bid of day 233. No order in the ordinary share."""
        b = T.hold(self.M, self.D[0], self.D[-1])
        self.assertEqual(len(b["trades"]), 1)
        q = b["trades"][0]
        self.assertEqual((q["since"], q["to"], q["side"], q["part"], q["end"]), (self.D[203], self.D[233], 1, 1.0, "back"))
        self.assertAlmostEqual(q["premium"], ln(8, 20), places=6)
        self.assertAlmostEqual(q["net"], ln(10, 8) - BUY - SELL, places=6)
        self.assertAlmostEqual(b["gain"].sum(), q["net"], places=6)
        self.assertAlmostEqual(b["gross"].sum(), ln(10, 8), places=6)
        self.assertEqual(b["out"].sum(), 30)
        self.assertAlmostEqual(b["gain"][203], -BUY, places=6)
        self.assertAlmostEqual(b["gain"][230], ln(10, 8), places=6)
        self.assertEqual(b["off"].any(), False)
        self.assertAlmostEqual(b["gain"][233], -SELL, places=6)

    def test_the_yardstick_sits_in_the_middle_of_its_quotes(self):
        """The ordinary share trades last at its ask the day the rare one is bought, at its bid the day it is sold: its last trade fell by a spread that nobody gained."""
        spread = ln(20.1, 19.9)
        for rare, other in (("AAAA3", "AAAA4"), ("AAAA4", "AAAA3")):
            v = {rare: 200_000, other: 900_000}
            M, D = shares({rare: FALL, other: [20.0] * N}, value=v, quotes={(other, 203): (20.1, 19.9, 20.1), (other, 233): (19.9, 19.9, 20.1)})
            net = [T.hold(M, D[0], D[-1], **kw)["trades"][0]["net"] for kw in ({}, dict(last=True), dict(four=True))]
            self.assertAlmostEqual(net[0], ln(10, 8) - BUY - SELL, places=6)
            self.assertAlmostEqual(net[1], ln(10, 8) - BUY - SELL + spread, places=6)
            self.assertAlmostEqual(net[2], ln(10, 8) - BUY - SELL - 20 - spread, places=6)
            b = T.hold(M, D[0], D[-1], four=True)
            self.assertAlmostEqual(b["gain"].sum(), net[2], places=6)
            self.assertAlmostEqual(sum(b["trades"][0]["path"]), net[2], places=6)
            self.assertAlmostEqual(T.hold(M, D[0], D[-1], four=True, mult=2.0)["trades"][0]["net"], ln(10, 8) - 40 - 2 * (BUY + SELL - 20) - 2 * spread, places=6)

    def test_quotes_too_far_apart_give_no_middle(self):
        """An ask of one and a half times the bid still gives a middle; a wider one is a filler: the last trade stays, and the four orders pay 500 bp for it."""
        first = (ln(20.1, 20) + ln(19.9, 20)) / 2                                              # the middle, by ratio, the day the rare share is bought
        for ask, mid, four in ((30.0, ln(30, 20) / 2, 10 + ln(30, 20) / 2), (30.1, 0.0, 510.0)):
            M, D = shares({"AAAA3": FALL, "AAAA4": [20.0] * N}, quotes={("AAAA4", 233): (20.0, 20.0, ask)})
            net = [T.hold(M, D[0], D[-1], **kw)["trades"][0]["net"] for kw in ({}, dict(four=True))]
            self.assertAlmostEqual(net[0], ln(10, 8) - BUY - SELL - mid + first, places=6)
            self.assertAlmostEqual(net[1], net[0] - (10 + ln(20.1, 19.9) / 2) - four, places=6)

    def test_all_the_money_counts_every_day_of_the_five_places(self):
        b = T.hold(self.M, self.D[0], self.D[-1])
        self.assertAlmostEqual(T.money([b])["mean"], (ln(10, 8) - BUY - SELL) / (5 * b["on"].sum()), places=9)
        self.assertEqual(b["on"].sum(), N - 1)
        out = B.quarters([b])
        self.assertAlmostEqual(out[:, 0].sum() / out[:, 1].sum(), (ln(10, 8) - BUY - SELL) / 30, places=9)

    def test_what_it_earns_in_money(self):
        """100 of cash into the rare share and back, 10 bp an order."""
        q = T.hold(self.M, self.D[0], self.D[-1])["trades"][0]
        self.assertAlmostEqual(q["net"], ln(10 * 0.995, 8 * 1.005) - 20, places=6)

    def test_under_above_all(self):
        """The same fall in a share worth twice the ordinary one is not cheap twice."""
        M, D = shares({"AAAA3": FALL, "AAAA4": [5.0] * N})
        n = {w: len(T.hold(M, D[0], D[-1], which=w)["trades"]) for w in ("under", "above", "all")}
        self.assertEqual(n, {"under": 0, "above": 1, "all": 1})
        self.assertEqual({w: len(T.hold(self.M, self.D[0], self.D[-1], which=w)["trades"]) for w in ("under", "above", "all")}, {"under": 1, "above": 0, "all": 1})
        even, D = shares({"AAAA3": FALL, "AAAA4": [8.0] * N})                                 # worth the same at the call: not under
        self.assertEqual({w: [q["since"] for q in T.hold(even, D[0], D[-1], which=w)["trades"]] for w in ("under", "above")}, {"under": [], "above": [D[203]]})

    def test_the_rare_share_can_be_the_second_one(self):
        M, D = shares({"AAAA3": [20.0] * N, "AAAA4": FALL}, {"AAAA3": 900_000, "AAAA4": 200_000})
        b = T.hold(M, D[0], D[-1])
        q = b["trades"][0]
        self.assertEqual((q["side"], len(b["trades"])), (-1, 1))
        self.assertAlmostEqual(q["premium"], ln(8, 20), places=6)
        self.assertAlmostEqual(q["net"], ln(10, 8) - BUY - SELL, places=6)

    def test_costs_of_each_side_by_hand(self):
        """A bid 1% under and an ask 2% over: the way in pays the ask, the way out the bid, times `mult`; the fee is not multiplied."""
        D, out = days(N), []
        for c, p in (("AAAA3", FALL), ("AAAA4", [20.0] * N)):
            out += [dict(date=D[t], code=c, last=repr(x), bid=repr(x * 0.99), ask=repr(x * 1.02), value=str(VALUE[c]), issue="1") for t, x in enumerate(p)]
        M = T.Shares(out, 100_000.0)
        q = T.hold(M, D[0], D[-1], mult=2.0)["trades"][0]
        self.assertAlmostEqual(q["paid"], 10 + 2 * ln(1.02, 1), places=6)
        self.assertAlmostEqual(q["gross"] - q["net"], 20 + 2 * ln(1.02, 1) + 2 * ln(1, 0.99), places=6)

    def test_half_of_the_distance_must_pay_the_two_orders(self):
        """The way in at that day's ask and the usual way out, known from the days before."""
        M, D = shares({"AAAA3": FALL, "AAAA4": [20.0] * N}, half=0.03)                         # 305 + 315 + 20 against 1,115
        self.assertEqual(len(T.hold(M, D[0], D[-1])["trades"]), 1)
        self.assertEqual(len(T.hold(M, D[0], D[-1], enter=1500.0)["trades"]), 1)
        cheap = [10.0] * 200 + [9.0] * 30 + [10.0] * (N - 230)                                 # 1,054 bp under: half of it does not pay 640
        M, D = shares({"AAAA3": cheap, "AAAA4": [20.0] * N}, half=0.03)
        self.assertEqual(T.hold(M, D[0], D[-1])["trades"], [])
        M, D = shares({"AAAA3": cheap, "AAAA4": [20.0] * N}, half=0.005)
        self.assertEqual(len(T.hold(M, D[0], D[-1])["trades"]), 1)

    def test_an_order_above_500_bp_is_never_sent(self):
        deep = [10.0] * 200 + [4.0] * 30 + [10.0] * (N - 230)                                  # 9,163 bp under
        M, D = shares({"AAAA3": deep, "AAAA4": [20.0] * N}, half=0.05)                         # 10 + 488 in, 10 + 513 out: bought, then held to the end
        q = T.hold(M, D[0], D[-1])["trades"]
        self.assertEqual([(x["since"], x["to"], x["end"]) for x in q], [(D[203], D[-1], "still held")])
        self.assertAlmostEqual(q[0]["net"], ln(10, 4) - 10 - ln(1.05, 1) - 10 - ln(1, 0.95), places=6)
        M, D = shares({"AAAA3": deep, "AAAA4": [20.0] * N}, half=0.051)                        # 10 + 497.4: over
        self.assertEqual(T.hold(M, D[0], D[-1])["trades"], [])

    def test_known_the_day_before_and_later(self):
        late = T.hold(self.M, self.D[0], self.D[-1], delay=4)["trades"][0]
        self.assertEqual((late["since"], late["to"]), (self.D[206], self.D[236]))

    def test_not_far_enough(self):
        self.assertEqual([len(T.hold(self.M, self.D[0], self.D[-1], enter=x)["trades"]) for x in (2200.0, 2240.0)], [1, 0])

    def test_the_evening_before_decides(self):
        """Three things change on the day of the order, and none of them stops it: the share is back at its price, above the ordinary one, or trades enough."""
        back = [10.0] * 200 + [8.0] * 3 + [10.0] * (N - 203)
        M, D = shares({"AAAA3": back, "AAAA4": [20.0] * N}, mute={("AAAA3", 203), ("AAAA3", 204)})      # the middle of five closes still sees the fall on day 204, no longer on day 205
        self.assertEqual([q["since"] for q in T.hold(M, D[0], D[-1])["trades"]], [D[205]])
        M, D = shares({"AAAA3": back, "AAAA4": [8.5] * N})
        self.assertEqual([q["since"] for q in T.hold(M, D[0], D[-1])["trades"]], [D[203]])
        above = [10.0] * 200 + [8.0] * 60
        M, D = shares({"AAAA3": above, "AAAA4": [7.0] * 203 + [9.0] * 57})                      # under the ordinary one from day 203: bought on day 204
        self.assertEqual([q["since"] for q in T.hold(M, D[0], D[-1])["trades"]], [D[204]])
        M, D = shares({"AAAA3": FALL, "AAAA4": [20.0] * N}, dict(VALUE, AAAA3=[200_000] * 203 + [0] * (N - 203)), below=200_000.0)
        self.assertEqual([q["since"] for q in T.hold(M, D[0], D[-1])["trades"]], [D[204]])

    def test_a_part_of_a_place_in_a_wild_gap(self):
        wild = [10.0 if (t // 30) % 2 else 11.0 for t in range(200)] + [8.0] * 40 + [10.0] * 30
        M, D = shares({"AAAA3": wild, "AAAA4": [20.0] * 270})
        cut, whole = (T.hold(M, D[0], D[-1], sized=x)["trades"][0] for x in (True, False))
        self.assertGreater(M.swing[202, 0], 600)
        self.assertAlmostEqual(cut["part"], 300 / M.swing[202, 0], places=12)
        self.assertEqual((whole["part"], cut["net"]), (1.0, whole["net"]))

    def test_only_the_lines_that_may_be_called(self):
        """Traded 200,000 a day: outside when only less than 200,000 may be called, inside when more is."""
        for below, n in ((200_000.0, 0), (200_001.0, 1)):
            M, D = shares({"AAAA3": FALL, "AAAA4": [20.0] * N}, below=below)
            self.assertEqual(len(T.hold(M, D[0], D[-1])["trades"]), n)
        M, D = shares({"AAAA3": FALL, "AAAA4": [20.0] * N}, worth=200_001.0)
        self.assertEqual((M.calls.any(), T.hold(M, D[0], D[-1])["trades"]), (False, []))
        self.assertEqual(B.WORTH, 100_000.0)                                                  # the frozen program is left as it was

    def test_a_place_is_kept_when_its_share_begins_to_trade_more(self):
        value = {"AAAA3": [50_000] * 210 + [9_000_000] * (N - 210), "AAAA4": 900_000_000}
        M, D = shares({"AAAA3": FALL, "AAAA4": [20.0] * N}, value, worth=15_000.0, below=100_000.0)
        q = T.hold(M, D[0], D[-1])["trades"]
        self.assertEqual([(x["since"], x["to"], x["end"]) for x in q], [(D[203], D[233], "back")])

    def test_sixty_days_without_quotes(self):
        gone = {("AAAA3", t) for t in range(220, 330)}
        M, D = shares({"AAAA3": FALL + [10.0] * 100, "AAAA4": [20.0] * (N + 100)}, hide=gone)
        q = T.hold(M, D[0], D[-1])["trades"]
        self.assertEqual((q[0]["to"], q[0]["end"]), (D[280], "no quotes"))                     # days 220 to 280 are sixty-one without quotes
        self.assertAlmostEqual(q[0]["net"], 0 - BUY - 500, places=6)
        twice = {("AAAA3", t) for t in [*range(220, 260), *range(261, 300)]}                   # forty days, one quote, thirty-nine more: held to the end
        low = [10.0] * 200 + [8.0] * 130
        M, D = shares({"AAAA3": low, "AAAA4": [20.0] * 330}, hide=twice)
        q = T.hold(M, D[0], D[-1])["trades"]
        self.assertNotIn("no quotes", [x["end"] for x in q])

    def test_what_a_share_without_quotes_is_sold_for(self):
        gone = {("AAAA3", t) for t in range(220, 330)}
        M, D = shares({"AAAA3": FALL + [10.0] * 100, "AAAA4": [20.0] * (N + 100)}, hide=gone)
        self.assertAlmostEqual(T.hold(M, D[0], D[-1], lost=5000.0)["trades"][0]["net"], -BUY - 5000, places=6)

    def test_sixty_days_without_the_other_share(self):
        """The ordinary share stops trading on day 220: days 220 to 280 are sixty-one without a gap of the day, and the rare one is sold at the bid of that day."""
        gone = {("AAAA4", t) for t in range(220, 330)}
        M, D = shares({"AAAA3": [10.0] * 200 + [8.0] * 130, "AAAA4": [20.0] * 330}, hide=gone, half=0.03)
        q = T.hold(M, D[0], D[-1])["trades"]
        self.assertEqual([(x["since"], x["to"], x["end"]) for x in q], [(D[203], D[280], "one share alone")])
        self.assertAlmostEqual(q[0]["net"], -20 - ln(1.03, 1) - ln(1, 0.97), places=6)
        back = {("AAAA4", t) for t in [*range(220, 260), *range(261, 300)]}                     # forty days, one day together, thirty-nine more: kept
        M, D = shares({"AAAA3": [10.0] * 200 + [8.0] * 130, "AAAA4": [20.0] * 330}, hide=back)
        self.assertEqual([x["end"] for x in T.hold(M, D[0], D[-1])["trades"]], ["still held"])

    def test_what_a_share_left_alone_does_counts(self):
        """The ordinary share stops on day 220; the rare one falls from 8 to 6 on day 250: the loss shows the day it is sold, against the last worth of the ordinary one, in whichever class it is."""
        for rare, other in (("AAAA3", "AAAA4"), ("AAAA4", "AAAA3")):
            M, D = shares({rare: [10.0] * 200 + [8.0] * 18 + [7.9] + [8.0] * 31 + [6.0] * 80, other: [20.0] * 330}, value={rare: 200_000, other: 900_000}, hide={(other, t) for t in range(220, 330)})
            b = T.hold(M, D[0], D[-1])
            q = b["trades"]
            self.assertEqual([(x["since"], x["to"], x["end"]) for x in q], [(D[203], D[280], "one share alone")])
            self.assertAlmostEqual(q[0]["net"], ln(6, 8) - BUY - SELL, places=6)
            self.assertAlmostEqual(b["gross"][280], ln(6, 8), places=6)
            self.assertAlmostEqual(b["gain"].sum(), q[0]["net"], places=6)
            self.assertAlmostEqual(sum(q[0]["path"]), q[0]["net"], places=6)
            self.assertEqual(b["leap"].any(), False)

    def test_bought_and_sold_only_on_a_day_both_trade(self):
        M, D = shares({"AAAA3": FALL, "AAAA4": [20.0] * N}, hide={("AAAA4", 203), ("AAAA4", 204)})
        self.assertEqual([x["since"] for x in T.hold(M, D[0], D[-1])["trades"]], [D[205]])
        M, D = shares({"AAAA3": FALL, "AAAA4": [20.0] * N}, hide={("AAAA4", 233), ("AAAA4", 234)})
        self.assertEqual([(x["to"], x["end"]) for x in T.hold(M, D[0], D[-1])["trades"]], [(D[235], "back")])

    def test_the_moves_above_1500_bp_are_kept_apart(self):
        """Down on day 200, up by 2,231 bp on day 230 in one move, or in two of 1,116 and 1,115."""
        b = T.hold(self.M, self.D[0], self.D[-1])
        self.assertAlmostEqual(b["leap"].sum(), ln(10, 8), places=6)
        self.assertEqual(list(np.where(b["leap"])[0]), [230])
        self.assertAlmostEqual(T.money(B.less([b], "leap"))["mean"], (-BUY - SELL) / (5 * b["on"].sum()), places=9)
        M, D = shares({"AAAA3": FALL[:230] + [80 ** 0.5] + [10.0] * (N - 231), "AAAA4": [20.0] * N})
        self.assertEqual(T.hold(M, D[0], D[-1])["leap"].any(), False)
        M, D = shares({"AAAA3": [10.0] * 200 + [8.0] * 20 + [6.0] * (N - 220), "AAAA4": [20.0] * N})
        self.assertAlmostEqual(T.hold(M, D[0], D[-1])["leap"].sum(), ln(6, 8), places=6)          # a jump against the place is kept apart too

    def test_still_held_on_the_last_day(self):
        M, D = shares({"AAAA3": FALL[:225], "AAAA4": [20.0] * 225})
        b = T.hold(M, D[0], D[-1])
        q = b["trades"][0]
        self.assertEqual((q["end"], q["to"]), ("still held", D[224]))
        self.assertAlmostEqual(q["net"], -BUY - SELL, places=6)
        self.assertAlmostEqual(b["gain"].sum(), q["net"], places=6)


class Places(unittest.TestCase):
    """Two companies: A falls by a fifth on day 200 and stays there, C by six tenths on day 215."""

    def setUp(self):
        self.p = {"AAAA3": [10.0] * 200 + [8.0] * 60, "AAAA4": [20.0] * 260, "CCCC3": [10.0] * 215 + [4.0] * 45, "CCCC4": [20.0] * 260}
        self.v = {"AAAA3": 200_000, "AAAA4": 900_000, "CCCC3": 200_000, "CCCC4": 900_000}
        self.M, self.D = shares(self.p, self.v)

    def test_a_place_that_stays_and_a_place_that_moves(self):
        one = T.hold(self.M, self.D[0], self.D[-1], places=1)["trades"]
        self.assertEqual([(q["line"][0], q["since"], q["end"]) for q in one], [("AAAA3", self.D[203], "still held")])
        two = T.hold(self.M, self.D[0], self.D[-1], places=1, move=2.5)["trades"]
        self.assertEqual([(q["line"][0], q["since"], q["to"], q["end"]) for q in two], [("AAAA3", self.D[203], self.D[218], "moved"), ("CCCC3", self.D[218], self.D[-1], "still held")])
        self.assertAlmostEqual(two[0]["net"], -BUY - SELL, places=6)
        more = (two[0]["at"] * 0 + abs(two[1]["at"])) - abs(self.M.dist[217, self.M.lines.index(("AAAA3", "AAAA4"))])
        self.assertEqual(len(T.hold(self.M, self.D[0], self.D[-1], places=1, move=more / (BUY + SELL) * 1.001)["trades"]), 1)
        self.assertEqual(len(T.hold(self.M, self.D[0], self.D[-1], places=1, move=more / (BUY + SELL) * 0.999)["trades"]), 2)
        self.assertEqual(len(T.hold(self.M, self.D[0], self.D[-1], places=2)["trades"]), 2)

    def test_the_one_that_leaves_the_most_goes_first(self):
        p = dict(self.p, CCCC3=[10.0] * 200 + [4.0] * 60)
        M, D = shares(p, self.v)
        self.assertEqual([q["line"][0] for q in T.hold(M, D[0], D[-1], places=1)["trades"]], ["CCCC3"])
        dear, D = shares(p, self.v)
        k = dear.lines.index(("CCCC3", "CCCC4"))
        dear.buy[0][:, k] = 480.0                                                              # 9,163 / 2 less 490 still leaves more than 2,231 / 2
        self.assertEqual([q["line"][0] for q in T.hold(dear, D[0], D[-1], places=1)["trades"]], ["CCCC3"])
        dear.buy[0][:, k] = 495.0                                                              # with the fee, over 500
        self.assertEqual([q["line"][0] for q in T.hold(dear, D[0], D[-1], places=1)["trades"]], ["AAAA3"])

    def test_one_place_a_company(self):
        p = {"AAAA3": [20.0] * 260, "AAAA5": [10.0] * 200 + [8.0] * 60, "AAAA6": [10.0] * 200 + [4.0] * 60}
        M, D = shares(p, {"AAAA3": 900_000, "AAAA5": 200_000, "AAAA6": 200_000})
        self.assertEqual([q["line"] for q in T.hold(M, D[0], D[-1])["trades"]], [("AAAA3", "AAAA6")])

    def test_without_a_company(self):
        W = T.without(self.M, "CCCC")
        self.assertEqual({q["line"][0] for q in T.hold(W, self.D[0], self.D[-1])["trades"]}, {"AAAA3"})
        self.assertEqual(len(T.hold(self.M, self.D[0], self.D[-1])["trades"]), 2)

    def test_the_paths_of_the_places_make_the_book(self):
        for kw in (dict(places=2), dict(places=1, move=2.5), dict(places=2, sized=True)):
            b = T.hold(self.M, self.D[0], self.D[-1], **kw)
            x = np.zeros(len(b["gain"]))
            for q in b["trades"]:
                x[q["first"]:q["first"] + len(q["path"])] += q["path"]
                self.assertAlmostEqual(sum(q["path"]), q["part"] * q["net"], places=6)
            np.testing.assert_allclose(x, b["gain"], atol=1e-9)

    def test_a_line_already_looked_at(self):
        """A place of something already looked at sat in A from day x to day y: its gains are those of the days after x, up to y."""
        a, d = ("AAAA3", "AAAA4"), self.D
        see = lambda x, y, **kw: [(q["line"][0], q["since"], q["to"], q["end"]) for q in T.hold(T.closed(self.M, {a: [(d[x], d[y])]}), d[0], d[-1], places=1, **kw)["trades"]]
        self.assertEqual(see(100, 203), [("AAAA3", d[203], d[-1], "still held")])                # sold on day 203: bought the same evening, nothing is shared
        self.assertEqual(see(100, 204), [("AAAA3", d[204], d[-1], "still held")])
        self.assertEqual(see(210, 230), [("AAAA3", d[203], d[210], "looked at"), ("CCCC3", d[218], d[-1], "still held")])      # the place freed on day 210 waits for the next call
        self.assertEqual(see(204, 212), [("AAAA3", d[203], d[204], "looked at"), ("AAAA3", d[212], d[-1], "still held")])
        self.assertEqual(see(0, 259), [("CCCC3", d[218], d[-1], "still held")])
        q = T.hold(T.closed(self.M, {a: [(d[210], d[230])]}), d[0], d[-1], places=1)["trades"][0]
        self.assertAlmostEqual(q["net"], -BUY - SELL, places=6)
        self.assertEqual(T.closed(self.M, {("AAAA3", "AAAA5"): [(d[0], d[-1])]}).shut.any(), False)
        self.assertEqual(self.M.shut.any(), False)

    def test_a_line_already_looked_at_without_a_quote_that_day(self):
        M, D = shares(self.p, self.v, hide={("AAAA3", 210)})
        q = T.hold(T.closed(M, {("AAAA3", "AAAA4"): [(D[210], D[230])]}), D[0], D[-1], places=1)["trades"][0]
        self.assertEqual((q["to"], q["end"]), (D[210], "looked at"))
        self.assertAlmostEqual(q["net"], -BUY - SELL, places=6)                               # at the usual price of the way out


class Words(unittest.TestCase):
    def test_word(self):
        s = lambda m, e: dict(mean=m, se=e)
        self.assertEqual([T.word(s(T.MARK + 0.01, 1.0)), T.word(s(T.MARK - 0.01, 1.0)), T.word(s(T.LEAST - T.MARK - 0.01, 1.0)), T.word(s(T.LEAST - T.MARK + 0.01, 1.0))], ["PAYS", "UNDECIDED", "DOES NOT PAY", "UNDECIDED"])

    def test_a_right_that_goes_off(self):
        """A dividend goes off the ordinary share on the day the gap closes: nothing was earned that day, and the word falls."""
        D, out = days(N), []
        for c, p in (("AAAA3", [10.0] * 200 + [8.0] * (N - 200)), ("AAAA4", [20.0] * 230 + [16.0] * (N - 230))):
            out += [dict(date=D[t], code=c, last=repr(x), bid=repr(x * 0.995), ask=repr(x * 1.005), value=str(VALUE[c]), issue="2" if c == "AAAA4" and t >= 230 else "1") for t, x in enumerate(p)]
        M = T.Shares(out, 100_000.0)
        b = [T.hold(M, D[0], D[-1])]
        self.assertAlmostEqual(b[0]["off"].sum(), ln(10, 8), places=6)
        self.assertAlmostEqual(b[0]["gross"].sum(), ln(10, 8), places=6)
        keep = T.word
        try:
            T.word = lambda s: "PAYS" if s["mean"] > 0 else "UNDECIDED"
            w, s = T.verdict(b)
            self.assertEqual(T.decide(s[0], s[0], dict(s[0], t=1.0)), "PAYS")
        finally:
            T.word = keep
        self.assertEqual(w, "UNDECIDED")
        self.assertAlmostEqual(s[1]["mean"], (-BUY - SELL) / (5 * b[0]["on"].sum()), places=9)
        self.assertEqual(s[0], T.money(b))

    def test_the_word_must_stand_twice_and_in_the_newest_set(self):
        s = lambda m, e: dict(mean=m, se=e, t=m / e)
        good, bad, low = s(5.0, 1.0), s(1.0, 1.0), s(-3.0, 1.0)
        self.assertEqual([T.decide(*x) for x in ((good, good, s(1.01, 1.0)), (good, good, s(0.99, 1.0)), (good, bad, good), (bad, good, good), (bad, bad, good), (low, low, low), (low, low, good), (low, bad, good))],
                         ["PAYS", "UNDECIDED", "UNDECIDED", "UNDECIDED", "UNDECIDED", "DOES NOT PAY", "DOES NOT PAY", "UNDECIDED"])

    def test_three_numbers_by_hand(self):
        """Two sets of one quarter-long book each: the third number is the second set alone, and every day of the five places counts."""
        D = [f"2001-{m:02d}-0{d}" for m in (1, 4, 7) for d in (1, 2)]
        one = dict(days=D, on=np.ones(6, bool), gain=np.array([10.0, 0, 20, 0, 30, 0]), off=np.array([10.0, 0, 0, 0, 0, 0]), out=np.ones(6), places=5)
        two = dict(one, days=[d.replace("2001", "2002") for d in D], gain=np.array([1.0, 0, 2, 0, 3, 0]), off=np.zeros(6))
        w, s = T.verdict([one, two])
        self.assertEqual([round(x["mean"], 9) for x in s], [round(66 / 60, 9), round(56 / 60, 9), round(6 / 30, 9)])
        self.assertEqual([x["quarters"] for x in s], [6, 6, 3])

    def test_the_years_as_pieces_by_hand(self):
        """Three years of 30 (six days, five places) that made 60, 6 and nothing: mean 66/90, error root of (38² + 16² + 22²) x 3/2, over 90."""
        D = [f"2001-{m:02d}-0{d}" for m in (1, 4, 7) for d in (1, 2)]
        x = [dict(days=["2000-12-29"] + [d.replace("2001", y) for d in D], on=np.array([False] + [True] * 6), gain=np.array([1000.0, *g]), places=5)
             for y, g in (("2001", (10, 0, 20, 0, 30, 0)), ("2002", (1, 0, 2, 0, 3, 0)), ("2003", (5, -5, 0, 0, 0, 0)))]
        s = T.yearly(x)
        self.assertAlmostEqual(s["mean"], 66 / 90, places=9)
        self.assertAlmostEqual(s["se"], (2184 * 1.5) ** 0.5 / 90, places=9)

    def test_what_was_already_looked_at(self):
        x = T.already()
        n = sum(map(len, x.values()))
        with open(T.LANE / "results" / "learn_seen.csv") as fh:
            mine = list(csv.DictReader(fh))
        self.assertEqual(n, 302 + 434 + 72 + 79 + len(mine))
        self.assertTrue(all(a <= z for v in x.values() for a, z in v))
        with open(T.LANE / "results" / "learn_trades.csv") as fh:
            for r in csv.DictReader(fh):
                self.assertIn((r["in"], r["out"]), x[r["first"], r["other"]])


class Worlds(unittest.TestCase):
    def test_made_up_gaps_start_where_the_real_ones_do(self):
        """Same size of every move, same distance as R582's worlds, and the first gap is the real one."""
        M, D = shares({"AAAA3": FALL, "AAAA4": [20.0] * N}, hide={("AAAA3", 0)})
        W, V = (f(M, np.random.default_rng(5), 0.0, False) for f in (T.turned, B.turned))
        self.assertAlmostEqual(W.gap[1, 0], ln(10, 20), places=9)
        self.assertEqual(V.gap[1, 0], 0.0)
        np.testing.assert_allclose(np.abs(np.diff(W.gap[1:, 0])), np.abs(np.diff(M.gap[1:, 0])), atol=1e-9)
        np.testing.assert_allclose(W.dist, V.dist, atol=1e-6)
        self.assertTrue(np.isnan(W.gap[0, 0]))
        M.mid[1][:, 0] = 7.0
        self.assertTrue(M.own[0].any())
        W = T.turned(M, np.random.default_rng(5), 0.0, False)
        self.assertFalse(any(x.any() for x in W.mid + W.own))


class Average(unittest.TestCase):
    def test_average_by_hand(self):
        """Two lines may be called; the day the first gains 100 bp on its ordinary share and the second nothing, the average gains 50; what may be called is known the day before."""
        class M:
            gap = np.array([[0.0, 0.0], [100.0, 0.0], [100.0, -40.0], [160.0, -40.0]])
            side = np.array([[1, -1]] * 4)
            calls = np.array([[True, True], [False, True], [False, False], [True, True]])
            shut = np.zeros((4, 2), bool)
            mid = (np.zeros((4, 2)), np.zeros((4, 2)))
        self.assertEqual(list(T.average(M, None)), [0.0, 50.0, 40.0, 0.0])
        self.assertEqual(list(T.average(M, None, 99.0)), [0.0, 0.0, 40.0, 0.0])                # the move of 100 left out: the other share alone, which did nothing
        M.mid[1][1, 0], M.mid[0][2, 1] = 30.0, 10.0                                           # the middle of the first line's ordinary share 30 bp above its last trade, of the second's 10 bp
        self.assertEqual(list(T.average(M, None)), [0.0, 35.0, 30.0, 0.0])
        M.mid[1][1, 0], M.mid[0][2, 1] = 0.0, 0.0
        M.shut[0, 0] = True
        self.assertEqual(list(T.average(M, None)), [0.0, 0.0, 40.0, 0.0])


class OldFiles(unittest.TestCase):
    def test_parts_of_the_market(self):
        keep = B.DATA
        try:
            with tempfile.TemporaryDirectory() as d:
                B.DATA = Path(d)
                for y in (1990, 1991):
                    with gzip.open(Path(d) / f"{y}.csv.gz", "wt", newline="") as fh:
                        w = csv.writer(fh, lineterminator="\n")
                        w.writerow(B.FIELDS)
                        if y == 1990:
                            w.writerow(["1990-05-02", "ACE 4", "02", "PN", "1", "1", "1", 3, 300.0, 1])
                            w.writerow(["1990-05-02", "TEL 5", "02", "PN *R/1", "1", "1", "1", 3, 5000.0, 1])       # a receipt under a digit of share: neither kept nor counted
                            w.writerow(["1990-05-02", "ACE 3", "02", "ON", "1", "1", "1", 3, 100.0, 1])
                        else:
                            w.writerow(["1991-05-02", "ACE 3", "02", "ON", "1", "1", "1", 3, 0.0, 1])
                r = T.before(1990, 1991)
                self.assertEqual([(x["date"], x["code"], x["value"]) for x in r], [("1990-05-02", "ACE 4", 7500.0), ("1990-05-02", "ACE 3", 2500.0), ("1991-05-02", "ACE 3", 0.0)])
        finally:
            B.DATA = keep


if __name__ == "__main__":
    unittest.main()
