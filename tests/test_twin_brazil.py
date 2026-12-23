"""R582: the rare share against the ordinary one at the exchange's quotes. Every expected number is worked out by hand from made-up quotes."""
import datetime as dt
import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_twin_brazil as B  # noqa: E402
import run_twin_shares as R  # noqa: E402

ln = lambda a, b: 1e4 * math.log(a / b)


def days(n):
    d, out = dt.date(2001, 1, 1), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(1)
    return out


def market(paths: dict, value: dict, issue: dict | None = None, half: dict | None = None):
    """paths: code -> last prices (None: no line that day); value: reais traded a day, or a list of them; quotes 1% apart around the last price unless `half` says otherwise (one number, or what
    lies under it and what lies over it)."""
    n, out = max(map(len, paths.values())), []
    D = days(n)
    for c, p in paths.items():
        h, v = (half or {}).get(c, 0.005), value[c]
        lo, hi = h if isinstance(h, tuple) else (h, h)
        for t, x in enumerate(p):
            if x is not None:
                out.append(dict(date=D[t], code=c, last=str(x), bid=repr(x * (1 - lo)), ask=repr(x * (1 + hi)), value=str(v[t] if isinstance(v, list) else v), issue=str((issue or {}).get(c, {}).get(t, 1))))
    return B.Market(out), D


N = 260
FALL = [10.0] * 200 + [8.0] * 30 + [10.0] * (N - 230)             # the rare class loses a fifth for thirty days, then is worth its habit again


class Pieces(unittest.TestCase):
    def test_a_line_of_the_file(self):
        s = [" "] * 245
        def put(first, text):                                         # positions of the layout count from 1
            s[first - 1:first - 1 + len(text)] = text
        put(1, "01"), put(3, "20050512"), put(11, "02"), put(13, "CAFE4".ljust(12)), put(25, "010"), put(40, "PN      *".ljust(10))
        put(109, "0000000000202"), put(122, "0000000000200"), put(135, "0000000000219"), put(148, "00007"), put(171, "000000000000141400"), put(211, "0001000"), put(243, "121")
        self.assertEqual(B.parse("".join(s)), ("2005-05-12", "CAFE4", "02", "PN *", "0.00202", "0.002", "0.00219", 7, 1414.0, 121))
        put(25, "020")
        self.assertIsNone(B.parse("".join(s)))                        # the fractional market is not kept

    def test_the_class_its_digit_stands_for(self):
        self.assertEqual([B.sound(c, k) for c, k in (("TELB4", "PN *ED"), ("TEL 5", "PN *R/1"), ("BB  5", "BNS*A"), ("ARC 5", "PNA"), ("ELE 6", "PNB* INT"), ("AAAA3", "ON NM"), ("AAAA4", ""))],
                         [True, False, False, True, True, True, False])

    def test_old_and_new_codes_linked_by_isin(self):
        day = lambda d, *r: (d, *r)
        seen = [day("1998-03-13", "TEL 3", "ON *", "I1"), day("1998-03-13", "TEL 4", "PN *", "I2"), day("1998-03-13", "TEL 5", "PN *R/1", "I3"), day("1998-03-02", "ZZZ 4", "PN", "I9"),
                day("1998-03-16", "TELB4", "PN *", "I2"), day("1998-03-20", "TELB3", "ON *", "I1"), day("1998-03-16", "NEWS3", "ON", "I8")]
        self.assertEqual(B.link(seen), {"TEL ": "TELB"})
        self.assertRaises(ValueError, B.link, seen + [day("1998-03-13", "OLD 3", "ON", "I7"), day("1998-03-16", "OLDX5", "PNA", "I7")])      # the digit moved
        self.assertRaises(ValueError, B.link, seen + [day("1998-03-13", "TEL 6", "PNB", "I6"), day("1998-03-16", "OTHR6", "PNB", "I6")])     # one old root, two new ones
        self.assertRaises(ValueError, B.link, seen + [day("1998-03-13", "TEX 6", "PNB", "I6"), day("1998-03-16", "TELB6", "PNB", "I6")])     # two old roots, one new one

    def test_rows_under_the_codes_of_today(self):
        import gzip, tempfile
        keep = B.LANE, B.DATA
        try:
            with tempfile.TemporaryDirectory() as d:
                B.LANE = B.DATA = Path(d)
                (Path(d) / "old_codes.csv").write_text("TEL ,TELB\n")
                with gzip.open(Path(d) / "1998.csv.gz", "wt") as fh:
                    fh.write("date,code,kind\n1998-03-13,TEL 4,PN *\n1998-03-13,TEL 5,PN *R/1\n1998-03-16,TELB4,PN *ED\n1998-03-16,XXXX3,ON\n")
                self.assertEqual([(r["date"], r["code"]) for r in B.rows(1998, 1998)], [("1998-03-13", "TELB4"), ("1998-03-16", "TELB4"), ("1998-03-16", "XXXX3")])
        finally:
            B.LANE, B.DATA = keep

    def test_worth(self):
        self.assertEqual([B.worth(10, 9, 11), B.worth(8, 9, 11), B.worth(12, 9, 11), B.worth(98, 0.01, 100), B.worth(7, 0, 0), B.worth(7, 0, 6)], [10, 9, 11, 98, 7, 6])

    def test_same_distance_as_r581_without_a_split(self):
        v = np.cumsum(np.random.default_rng(1).normal(0, 60, 900))
        v[300:304] = np.nan
        want, got = R.distance(v), B.distance(v)
        np.testing.assert_allclose(got, want)

    def test_the_last_value_known_is_kept_ten_days(self):
        v = np.array([[1.0, np.nan]] + [[np.nan, 2.0]] + [[np.nan, np.nan]] * 12)
        self.assertEqual(list(B.kept(v)[:, 0][:11]), [1.0] * 11)
        self.assertTrue(np.isnan(B.kept(v)[11:, 0]).all())
        self.assertTrue(np.isnan(B.kept(v)[0, 1]))
        self.assertEqual(B.kept(v)[11, 1], 2.0)

    def test_swing_by_hand(self):
        """A gap at zero that jumps to 600 at close 100: until then nothing moves; the middle of five closes sees the jump at close 102, and twenty of the moves that follow carry it."""
        s = B.swing(np.array([0.0] * 100 + [600.0] * 300))
        self.assertTrue(np.isnan(s[:63]).all())
        self.assertEqual(s[63], 0.0)                                   # 64 closes: 60 middles, 40 moves
        self.assertAlmostEqual(s[102], 600 / 79 ** 0.5)                # 99 middles, 79 moves, one of 600
        self.assertAlmostEqual(s[140], 600 * (20 / 117) ** 0.5)
        self.assertAlmostEqual(s[340], 600 * (11 / 230) ** 0.5)        # moves 78 to 97 carry the jump; the last 230 known are moves 87 to 316
        self.assertEqual(s[399], 0.0)

    def test_usual_cost_knows_nothing_of_today(self):
        x = np.array([10.0] * 20 + [900.0, 10.0])
        self.assertTrue(np.isnan(B.usual(x)[:20]).all())
        self.assertEqual(list(B.usual(x)[20:]), [10.0, 10.0])
        self.assertEqual(B.usual(np.array([10.0] * 10 + [20.0] * 10 + [900.0]))[20], 15.0)

    def test_sum_of_the_last_days(self):
        x = np.ones((300, 1))
        self.assertEqual([B.back(x)[i, 0] for i in (0, 124, 125, 299)], [1, 125, 125, 125])
        self.assertEqual(B.back(np.ones((40, 2)))[39, 1], 40)


class Rule(unittest.TestCase):
    def setUp(self):
        self.value = {"AAAA3": 200_000, "AAAA4": 900_000}
        self.M, self.D = market({"AAAA3": FALL, "AAAA4": [20.0] * N}, self.value)

    def test_one_trade_by_hand(self):
        b = B.play(self.M, self.D[0], self.D[-1], places=1)
        self.assertEqual(len(b["trades"]), 1)
        q = b["trades"][0]
        # the fall is on day 200; the middle of five closes sees it on day 202; one day later the place is in, at the ask, the ordinary share sold at the bid
        self.assertEqual((q["since"], q["line"], q["side"]), (self.D[203], ("AAAA3", "AAAA4"), 1))
        # back to the habit on day 230, seen on day 232; out on day 233
        self.assertEqual((q["to"], q["end"]), (self.D[233], "back"))
        one_way = 10 + ln(1.005, 1) + ln(1, 0.995)
        self.assertEqual(q["part"], 1.0)                               # one move of 2,231 among 179: a swing of 167, under 300
        self.assertAlmostEqual(q["net"], ln(10, 8) - 2 * one_way, places=6)
        self.assertAlmostEqual(b["gain"].sum(), q["net"], places=6)
        self.assertEqual((b["out"].sum(), b["on"].sum()), (30, N - 2))
        self.assertAlmostEqual(b["leap"].sum(), ln(10, 8), places=6)   # the way back is one move above 1,500 bp

    def test_a_move_under_the_line_is_not_a_leap(self):
        """Back in three days, by a third of 2,231 each time: nothing to read apart."""
        M, D = market({"AAAA3": [10.0] * 200 + [8.0] * 30 + [8 * 1.25 ** (1 / 3), 8 * 1.25 ** (2 / 3)] + [10.0] * 28, "AAAA4": [20.0] * N}, self.value)
        b = B.play(M, D[0], D[-1])
        self.assertAlmostEqual(b["gross"].sum(), ln(10, 8), places=6)
        self.assertEqual(b["leap"].sum(), 0.0)

    def test_what_it_earns_is_what_the_orders_pay(self):
        """The same trade in money: sell the ordinary at its bid, buy the rare one at its ask, then the reverse, 5 bp an order."""
        q = B.play(self.M, self.D[0], self.D[-1], places=1)["trades"][0]
        shares = (20 * 0.995) / (8 * 1.005)                           # of the rare class for one of the ordinary
        again = shares * (10 * 0.995) / (20 * 1.005)
        self.assertAlmostEqual(q["net"], ln(again, 1) - 20, places=6)

    def test_a_part_of_a_place_in_a_wild_gap(self):
        """The rare class swings by a tenth every thirty days before it falls: only the part 300 / swing goes, and the two orders cost the same euros as for a whole place."""
        wild = [10.0 if (t // 30) % 2 else 11.0 for t in range(200)] + [8.0] * 40 + [10.0] * 30
        M, D = market({"AAAA3": wild, "AAAA4": [20.0] * 270}, self.value)
        b, whole = B.play(M, D[0], D[-1]), B.play(M, D[0], D[-1], sized=False)
        q, one = b["trades"][0], whole["trades"][0]
        w = 300 / M.swing[202, 0]
        self.assertGreater(M.swing[202, 0], 600)
        self.assertEqual((q["since"], one["since"]), (D[203], D[203]))
        self.assertAlmostEqual(q["part"], w, places=12)
        quotes = ln(1.005, 1) + ln(1, 0.995)
        self.assertAlmostEqual(q["paid"], 10 / w + quotes, places=6)
        self.assertAlmostEqual(q["part"] * (q["gross"] - q["net"]), 2 * (10 + w * quotes), places=6)
        self.assertAlmostEqual(b["gain"].sum(), q["part"] * q["net"], places=6)
        self.assertAlmostEqual(b["out"].sum(), w * whole["out"].sum(), places=6)
        self.assertAlmostEqual(b["leap"].sum(), w * whole["leap"].sum(), places=6)
        self.assertGreater(whole["leap"].sum(), 2000)
        self.assertAlmostEqual(one["gross"], q["gross"], places=6)
        M, D = market({"AAAA3": wild[:230], "AAAA4": [20.0] * 230}, self.value)      # and the same when it is still held at the end
        b = B.play(M, D[0], D[-1])
        self.assertLess(b["trades"][0]["part"], 0.5)
        self.assertAlmostEqual(b["gain"].sum(), b["trades"][0]["part"] * b["trades"][0]["net"], places=6)

    def test_what_is_known_is_known_the_day_before(self):
        """Size and distance come from the close before the order: another last close changes neither the entry nor its size."""
        other = FALL[:203] + [7.0] * (N - 203)
        M, D = market({"AAAA3": other, "AAAA4": [20.0] * N}, self.value)
        a, b = (B.play(m, D[0], D[-1])["trades"][0] for m in (self.M, M))
        self.assertEqual((a["since"], a["at"], a["part"]), (b["since"], b["at"], b["part"]))

    def test_dearer_or_later(self):
        far = B.play(self.M, self.D[0], self.D[-1], places=1, mult=12.0)  # 1,200 bp there and back: half of 2,231 does not pay it
        self.assertEqual(far["trades"], [])
        late = B.play(self.M, self.D[0], self.D[-1], places=1, delay=4)["trades"][0]
        self.assertEqual((late["since"], late["to"]), (self.D[206], self.D[236]))

    def test_the_rare_class_can_be_the_second_one(self):
        M, D = market({"AAAA3": [20.0] * N, "AAAA4": FALL}, {"AAAA3": 900_000, "AAAA4": 200_000})
        q = B.play(M, D[0], D[-1], places=1)["trades"][0]
        self.assertEqual(q["side"], -1)
        self.assertAlmostEqual(q["net"], B.play(self.M, self.D[0], self.D[-1], places=1)["trades"][0]["net"], places=6)

    def test_nothing_when_the_ordinary_class_is_the_cheap_one(self):
        M, D = market({"AAAA3": [20.0] * N, "AAAA4": FALL}, self.value)    # class 4 falls, and it is the most traded one
        self.assertEqual(B.play(M, D[0], D[-1], places=1)["trades"], [])

    def test_too_little_traded(self):
        M, D = market({"AAAA3": FALL, "AAAA4": [20.0] * N}, {"AAAA3": 99_000, "AAAA4": 900_000})
        self.assertEqual(B.play(M, D[0], D[-1], places=1)["trades"], [])

    def test_wide_quotes_stop_the_way_in(self):
        M, D = market({"AAAA3": FALL, "AAAA4": [20.0] * N}, self.value, half={"AAAA3": 0.06})
        self.assertEqual(B.play(M, D[0], D[-1], places=1)["trades"], [])

    def test_a_change_never_costs_more_than_500(self):
        """The rare class loses three quarters: half of 13,863 bp pays quotes 12% wide, but the way in alone costs 10 + 583 + 50."""
        deep = [10.0] * 200 + [2.5] * 60
        M, D = market({"AAAA3": deep, "AAAA4": [20.0] * N}, self.value, half={"AAAA3": 0.06})
        self.assertEqual(B.play(M, D[0], D[-1], sized=False)["trades"], [])
        M, D = market({"AAAA3": deep, "AAAA4": [20.0] * N}, self.value, half={"AAAA3": 0.04})
        self.assertEqual(len(B.play(M, D[0], D[-1], sized=False)["trades"]), 1)

    def test_no_way_out_on_a_day_without_quotes(self):
        """The rare class does not trade on the day it should be sold: the place goes home the day after, and nothing moves in between."""
        gap = [None if t == 233 else x for t, x in enumerate(FALL)]
        M, D = market({"AAAA3": gap, "AAAA4": [20.0] * N}, self.value)
        q = B.play(M, D[0], D[-1])["trades"][0]
        self.assertEqual((q["since"], q["to"]), (D[203], D[234]))
        self.assertAlmostEqual(q["net"], ln(10, 8) - 2 * (10 + ln(1.005, 1) + ln(1, 0.995)), places=6)

    def test_one_place_goes_to_the_gap_that_pays_most(self):
        """Two companies call on the same day, one 2,231 bp under its habit, the other 2,877: with one place, the second; with the same gap and wider quotes, the first."""
        more = [10.0] * 200 + [7.5] * 30 + [10.0] * 30
        value = {"AAAA3": 200_000, "AAAA4": 900_000, "BBBB3": 200_000, "BBBB4": 900_000}
        M, D = market({"AAAA3": FALL, "AAAA4": [20.0] * N, "BBBB3": more, "BBBB4": [20.0] * N}, value)
        self.assertEqual(B.play(M, D[0], D[-1], places=1)["trades"][0]["line"][0], "BBBB3")
        for wide, want in (("BBBB3", "AAAA3"), ("AAAA3", "BBBB3")):
            M, D = market({"AAAA3": FALL, "AAAA4": [20.0] * N, "BBBB3": FALL, "BBBB4": [20.0] * N}, value, half={wide: 0.01})
            self.assertEqual(B.play(M, D[0], D[-1], places=1)["trades"][0]["line"][0], want)

    def test_each_order_at_its_own_side_of_the_quotes(self):
        """Quotes not centred on the last price: in at the rare one's ask and the ordinary one's bid, out at the rare one's bid and the ordinary one's ask, whichever class is the rare one."""
        way_in, way_out = 10 + ln(1.010, 1) + ln(1, 0.996), 10 + ln(1, 0.998) + ln(1.003, 1)
        for rare, plain in (("AAAA3", "AAAA4"), ("AAAA4", "AAAA3")):
            M, D = market({rare: FALL, plain: [20.0] * N}, {rare: 200_000, plain: 900_000}, half={rare: (0.002, 0.010), plain: (0.004, 0.003)})
            q = B.play(M, D[0], D[-1])["trades"][0]
            self.assertAlmostEqual(q["paid"], way_in, places=6)
            self.assertAlmostEqual(q["net"], ln(10, 8) - way_in - way_out, places=6)
            M, D = market({rare: FALL[:230], plain: [20.0] * 230}, {rare: 200_000, plain: 900_000}, half={rare: (0.002, 0.010), plain: (0.004, 0.003)})
            self.assertAlmostEqual(B.play(M, D[0], D[-1])["trades"][0]["net"], -way_in - way_out, places=6)      # still held: the usual way back

    def test_half_of_the_distance_pays_there_and_back(self):
        """A fall of 943 bp: half of it is about 465. Two changes of 298 cost more, two of 179 less; one change of 298 alone would not stop it."""
        small = [10.0] * 200 + [9.1] * 60
        for h, n in ((0.024, 0), (0.012, 1)):
            M, D = market({"AAAA3": small, "AAAA4": [20.0] * N}, self.value, half={"AAAA3": h})
            self.assertEqual(len(B.play(M, D[0], D[-1])["trades"]), n)

    def test_which_class_is_rare_is_known_the_day_before(self):
        """The class with the votes becomes the most traded one on day 220 while the other is cheap: the call is heard on day 221. A line that becomes fit on day 215 is bought on day 216."""
        M, D = market({"AAAA3": [20.0] * N, "AAAA4": [10.0] * 200 + [8.0] * 60}, {"AAAA3": [200_000] * 220 + [100_000_000] + [200_000] * 39, "AAAA4": 900_000})
        self.assertEqual((M.side[219, 0], M.side[220, 0]), (1, -1))
        self.assertEqual(B.play(M, D[0], D[-1])["trades"][0]["since"], D[221])
        M, D = market({"AAAA3": FALL[:230], "AAAA4": [20.0] * 230}, {"AAAA3": [1_000] * 215 + [20_000_000] + [1_000] * 14, "AAAA4": 900_000})
        self.assertEqual((M.fit[214, 0], M.fit[215, 0]), (False, True))
        self.assertEqual(B.play(M, D[0], D[-1])["trades"][0]["since"], D[216])
        M, D = market({"AAAA3": FALL, "AAAA4": [20.0] * N}, {"AAAA3": [200_000] * 203 + [500_000_000] + [200_000] * 56, "AAAA4": 900_000})      # the rare class is the most traded one from the day of the order on
        self.assertEqual((M.side[202, 0], M.side[203, 0]), (1, -1))
        q = B.play(M, D[0], D[-1])["trades"][0]
        self.assertEqual((q["since"], q["side"], q["to"]), (D[203], 1, D[233]))
        self.assertAlmostEqual(q["net"], ln(10, 8) - 2 * (10 + ln(1.005, 1) + ln(1, 0.995)), places=6)

    def test_the_way_back_at_the_end_is_the_usual_one(self):
        """Still held on the last day: closed at the last worth and at the middle cost of the way back, not at that day's quotes."""
        M, D = market({"AAAA3": FALL[:230], "AAAA4": [20.0] * 230}, self.value)
        b = B.play(M, D[0], D[-1])
        M.to_b[-1] = M.to_b[-1] + 300
        c = B.play(M, D[0], D[-1])
        self.assertEqual(b["trades"][0]["net"], c["trades"][0]["net"])
        self.assertAlmostEqual(b["trades"][0]["net"], -2 * (10 + ln(1.005, 1) + ln(1, 0.995)), places=6)
        self.assertAlmostEqual(b["gain"].sum(), b["trades"][0]["net"], places=6)

    def test_both_classes_must_trade_often(self):
        half = [x if t % 3 == 0 else None for t, x in enumerate(FALL + FALL)]      # the rare class trades one day in three
        M, D = market({"AAAA3": half, "AAAA4": [20.0] * len(half)}, self.value)
        self.assertEqual(M.fit.sum(), 0)
        M, D = market({"AAAA3": FALL, "AAAA4": [x if t % 3 == 0 else None for t, x in enumerate([20.0] * N)]}, {"AAAA3": 200_000, "AAAA4": 9_000_000})
        self.assertEqual(M.fit.sum(), 0)
        M, D = market({"AAAA3": half, "AAAA4": [20.0] * len(half)}, {"AAAA3": 600_000, "AAAA4": 900_000})      # enough money, too few days
        self.assertEqual(M.fit.sum(), 0)

    def test_no_look_ahead(self):
        other = FALL[:215] + [3.0] * (N - 215)
        M, D = market({"AAAA3": other, "AAAA4": [20.0] * N}, self.value)
        a, b = B.play(self.M, self.D[0], self.D[-1], places=1), B.play(M, D[0], D[-1], places=1)
        np.testing.assert_allclose(a["gain"][:214], b["gain"][:214])
        self.assertEqual(b["trades"][0]["end"], "still held")          # and an open trade is in the list, at the last price
        self.assertAlmostEqual(b["trades"][0]["net"], ln(3, 8) - 2 * (10 + ln(1.005, 1) + ln(1, 0.995)), places=6)

    def test_a_right_going_off(self):
        """The ordinary class pays a dividend of a fifth on day 210 and the issue number of both moves: counted, then left out."""
        plain = [20.0] * 210 + [16.0] * (N - 210)
        tags = {c: {t: 2 for t in range(210, N)} for c in ("AAAA3", "AAAA4")}
        M, D = market({"AAAA3": FALL[:230] + [8.0] * (N - 230), "AAAA4": plain}, self.value, issue=tags)
        cost = 2 * (10 + ln(1.005, 1) + ln(1, 0.995))
        b = B.play(M, D[0], D[-1], places=1)
        self.assertAlmostEqual(b["trades"][0]["net"], ln(20, 16) - cost, places=6)
        self.assertAlmostEqual(b["off"].sum(), ln(20, 16), places=6)
        self.assertAlmostEqual(B.less([b], "off")[0]["gain"].sum(), -cost, places=6)
        wild = [10.0 if (t // 30) % 2 else 11.0 for t in range(200)] + [8.0] * 70      # a part of a place: the same part of the dividend
        M, D = market({"AAAA3": wild, "AAAA4": plain + [16.0] * 10}, self.value, issue={c: {t: 2 for t in range(210, 270)} for c in ("AAAA3", "AAAA4")})
        b = B.play(M, D[0], D[-1])
        self.assertLess(b["trades"][0]["part"], 0.5)
        self.assertAlmostEqual(b["off"].sum(), b["trades"][0]["part"] * ln(20, 16), places=6)

    def test_a_right_that_goes_off_while_the_rare_class_sleeps(self):
        """The ordinary class goes off its dividend on day 210; the rare one trades again on day 213 only, and that is when the gap moves."""
        rare = [None if t in (210, 211, 212) else x for t, x in enumerate(FALL[:230] + [8.0] * (N - 230))]
        M, D = market({"AAAA3": rare, "AAAA4": [20.0] * 210 + [16.0] * (N - 210)}, self.value, issue={"AAAA4": {t: 2 for t in range(210, N)}})
        self.assertEqual(list(np.where(M.right[:, 0])[0]), [213])
        b = B.play(M, D[0], D[-1])
        self.assertAlmostEqual(b["off"].sum(), ln(20, 16), places=6)

    def test_the_way_out_is_paid_on_the_last_day_out(self):
        """A place that comes home on the first day of a quarter leaves its cost in the quarter before."""
        b = B.play(self.M, self.D[0], self.D[-1])
        self.assertEqual([b["out"][t] for t in (202, 203, 232, 233)], [0, 1, 1, 0])
        self.assertAlmostEqual(b["gain"][232], -(10 + ln(1.005, 1) + ln(1, 0.995)), places=6)
        self.assertEqual(b["gain"][233], 0.0)

    def test_a_class_that_stops(self):
        M, D = market({"AAAA3": FALL[:210], "AAAA4": [20.0] * 290}, self.value)
        q = B.play(M, D[0], D[-1], places=1)["trades"][0]
        self.assertEqual((q["end"], q["to"]), ("no quotes", D[209 + 61]))
        self.assertAlmostEqual(q["net"], -(10 + ln(1.005, 1) + ln(1, 0.995)) - 500, places=6)

    def test_one_place_a_company(self):
        M, D = market({"AAAA3": FALL, "AAAA4": [20.0] * N, "AAAA5": [x * 0.9 for x in FALL], "BBBB3": FALL, "BBBB4": [20.0] * N},
                      {"AAAA3": 200_000, "AAAA4": 900_000, "AAAA5": 200_000, "BBBB3": 200_000, "BBBB4": 900_000})
        got = B.play(M, D[0], D[-1], places=5)["trades"]
        self.assertEqual(sorted(q["line"][0][:4] for q in got), ["AAAA", "BBBB"])
        self.assertEqual(len(B.play(M, D[0], D[-1])["trades"]), 2)
        self.assertEqual(len(B.play(M, D[0], D[-1], places=1)["trades"]), 1)
        self.assertEqual([q["line"][0][:4] for q in B.play(B.without(M, "AAAA"), D[0], D[-1])["trades"]], ["BBBB"])


class Reading(unittest.TestCase):
    def test_quarters_and_ratio_by_hand(self):
        b = dict(days=["2001-01-02", "2001-02-01", "2001-04-02", "2001-07-02", "2001-10-01"], on=np.array([True, True, True, True, False]), gain=np.array([10.0, 20.0, -6.0, 5.0, 99.0]), out=np.array([1.0, 2.0, 2.0, 0.0, 1.0]))
        a = B.quarters([b])
        self.assertEqual(a.tolist(), [[30.0, 3.0], [-6.0, 2.0]])               # the third quarter had no place out; the last day is not counted
        self.assertEqual(B.quarters([b], places=5).tolist(), [[30.0, 10.0], [-6.0, 5.0], [5.0, 5.0]])
        s = B.ratio(np.array([[30.0, 3.0], [-6.0, 2.0], [0.0, 1.0]]))
        self.assertAlmostEqual(s["mean"], 4.0)
        self.assertAlmostEqual(s["se"], ((18.0 ** 2 + 14.0 ** 2 + 4.0 ** 2) * 3 / 2) ** 0.5 / 6)

    def test_the_average_rare_class_by_hand(self):
        """Two companies: the rare class of one gains 2%, that of the other loses 1%, on day 200; the holder of both has the middle of the two moves."""
        M, D = market({"AAAA3": [10.0] * 200 + [10.2] * 60, "AAAA4": [20.0] * N, "BBBB3": [20.0] * N, "BBBB4": [10.0] * 200 + [9.9] * 60}, {"AAAA3": 200_000, "AAAA4": 900_000, "BBBB3": 900_000, "BBBB4": 200_000})
        x = B.average(M)
        self.assertAlmostEqual(x[199], (ln(10.2, 10) + ln(9.9, 10)) / 2, places=6)
        self.assertEqual(np.abs(np.delete(x, 199)).max(), 0.0)

    def test_a_quarter_with_no_place_out_is_not_a_piece(self):
        """Three quarters with a place out and one without: the error is that of three pieces."""
        b = dict(days=["2001-01-02", "2001-04-02", "2001-07-02", "2001-10-01"], on=np.ones(4, bool), gain=np.array([4.0, 0.0, 1.0, 1.0]), out=np.array([1.0, 0.0, 1.0, 1.0]))
        self.assertEqual(B.ratio(B.quarters([b]))["quarters"], 3)

    def test_what_a_command_prints_is_kept(self):
        import contextlib, io, tempfile
        keep = B.LANE
        try:
            with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as screen:
                B.LANE = Path(d)
                self.assertFalse(B.done("count"))
                B.told("count", lambda: print("three lines"))
                self.assertEqual(((Path(d) / "results" / "count.txt").read_text(), screen.getvalue()), ("three lines\n", "three lines\n"))
                self.assertTrue(B.done("count"))
        finally:
            B.LANE = keep

    def test_words(self):
        self.assertEqual([B.word(dict(mean=m, se=1.0), 2.0) for m in (2.1, 1.9, -0.9, -1.1)], ["PAYS", "UNDECIDED", "UNDECIDED", "DOES NOT PAY"])

    def test_two_different_words_decide_nothing(self):
        for owed, want in ((0.0, "PAYS"), (9.5, "UNDECIDED")):
            b = dict(days=[f"200{k}-0{m}-01" for k in range(4) for m in (1, 4, 7)], on=np.ones(12, bool), out=np.ones(12), gain=np.arange(12) % 2 + 9.0, off=np.full(12, owed))
            self.assertEqual(B.verdict([b], 2.0)[0], want)

    def test_a_turned_market_keeps_the_size_of_every_move(self):
        x = 10 * np.exp(np.cumsum(np.random.default_rng(3).normal(0, 0.01, N)))
        x = [None if t in (150, 151) else float(v) for t, v in enumerate(x)]
        M, D = market({"AAAA3": x, "AAAA4": [20.0] * N, "BBBB3": x, "BBBB4": [20.0] * N}, {"AAAA3": 200_000, "AAAA4": 900_000, "BBBB3": 200_000, "BBBB4": 900_000})
        W = B.turned(M, np.random.default_rng(0))
        a, b = (np.diff(B.filled(m.gap), axis=0) for m in (M, W))
        np.testing.assert_allclose(np.abs(a), np.abs(b), atol=1e-6)
        s = np.sign(a[:, 0] * b[:, 0])[np.abs(a[:, 0]) > 1e-6]
        self.assertTrue({-1.0, 1.0} == set(s))
        np.testing.assert_allclose(b[:, 0], b[:, 1], atol=1e-6)                # one draw for all lines: what they share stays shared
        self.assertTrue(np.isnan(W.gap[150]).all() and M.gap is not W.gap)
        self.assertFalse(np.allclose(np.diff(B.filled(B.turned(M, np.random.default_rng(0), each=True).gap), axis=0)[:, 0], b[:, 0]))

    def test_a_world_that_comes_back(self):
        """A jump of 1,000 bp and nothing else: with 1% of the distance given back a day, the first day gives back 1% of what stands between the gap and its habit."""
        M, D = market({"AAAA3": [10.0] * 125 + [10.0 * math.exp(0.1)] * (N - 125), "AAAA4": [20.0] * N}, {"AAAA3": 200_000, "AAAA4": 900_000})
        g = B.turned(M, np.random.default_rng(0), back=0.01).gap[:, 0]
        self.assertAlmostEqual(abs(g[125]), 1000.0, places=6)
        habit = g[125] * (1 / 125 + 1 / 126 + 1 / 126) / 3
        self.assertAlmostEqual(g[126], g[125] - 0.01 * (g[125] - habit), places=6)

    def test_the_last_look_needs_an_undecided_first_one(self):
        import json, tempfile
        keep = B.LANE, B.frozen
        try:
            with tempfile.TemporaryDirectory() as d:
                B.LANE, B.frozen = Path(d), lambda: None
                (Path(d) / "results").mkdir()
                (Path(d) / "results" / "run.json").write_text(json.dumps({"word": "PAYS"}))
                self.assertRaises(SystemExit, B.last)
                self.assertRaises(SystemExit, B.run)
                (Path(d) / "results" / "run.json").write_text(json.dumps({"word": "UNDECIDED"}))
                (Path(d) / "results" / "last.txt").write_text("begun")
                self.assertRaises(SystemExit, B.last)
        finally:
            B.LANE, B.frozen = keep


if __name__ == "__main__":
    unittest.main()
