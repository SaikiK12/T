"""R581 twin_shares_v1: the rule by hand, on made-up gaps."""
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_twin_shares as R  # noqa: E402

NAN = float("nan")


def col(*c):
    return np.array(c, float).T


class Distance(unittest.TestCase):
    def test_a_step_is_seen_after_three_closes_and_fades_with_the_window(self):
        v = np.r_[np.zeros(20), np.full(20, 100.0)]
        d = R.distance(v, windows=(10,), smooth=5, first=10)
        self.assertTrue(np.isnan(d[8]) and d[9] == 0 and d[21] == 0)                  # two closes of five: the median has not moved
        self.assertAlmostEqual(d[22], 100 - 10)                                       # third close: median 100, one of the ten medians is 100
        self.assertAlmostEqual(d[31], 0)                                              # ten medians at 100

    def test_mean_of_the_windows_and_short_history(self):
        v = np.arange(30.0)
        d = R.distance(v, windows=(4, 100), smooth=1, first=5)
        self.assertAlmostEqual(d[9], 9 - np.mean([np.mean([6, 7, 8, 9]), np.mean(np.arange(10))]))

    def test_never_reads_a_later_close(self):
        rng = np.random.default_rng(1)
        v = rng.standard_normal(300).cumsum() * 20
        w = v.copy()
        w[200:] += rng.standard_normal(100) * 500
        np.testing.assert_array_equal(R.distance(v)[:200], R.distance(w)[:200])

    def test_a_split_starts_the_history_again_and_a_crash_does_not(self):
        for jump in (6931.0 + 290, -6931.0 + 290, 10986.0, 23026.0):                    # two for one, one for two, three, ten
            d = R.distance(np.r_[np.zeros(150), np.full(150, jump)])
            self.assertTrue(np.isnan(d[150:150 + R.FIRST - 1]).all())
            self.assertEqual(d[150 + R.FIRST - 1], 0)
        d = R.distance(np.r_[np.zeros(150), np.full(150, 6100.0)])                      # large, near no split: it counts
        self.assertAlmostEqual(d[152], 6100 - np.mean([6100 / 125, 6100 / 149, 6100 / 149]))   # 149 medians known, the last one at 6,100


class Book(unittest.TestCase):
    half = np.array([[1.0, 2.0], [3.0, 4.0]])

    def test_one_place_by_hand(self):
        # pair 0 starts 1,000 bp under its usual gap (first class cheap), pair 1 becomes the wide one, dear in its first class
        V = col([0, 10, 30, 30, 30], [0, 0, 0, -50, -90])
        D = col([-1000, -1000, 0, 0, 0], [500, 500, 2000, 2000, 2000])
        b = R.book(V, D, self.half, places=1, back=0.2, fee=10.0)
        self.assertEqual(list(b["on"]), [False, True, True, True, False])
        self.assertEqual([m[:3] for m in b["moves"]], [(3, (0, 1), (1, -1))])          # seen at close 2, moved at close 3
        self.assertAlmostEqual(b["gain"][1], (30 - 10) / 2)                            # holds the first class of pair 0: half of the rise of the gap
        self.assertAlmostEqual(b["gain"][3], -(-90 + 50) / 2)                          # holds the other class of pair 1: half of the fall
        self.assertAlmostEqual(b["cost"][1], 5 + 1)                                    # the first purchase: half the fee, the first class of pair 0
        self.assertAlmostEqual(b["cost"][3], (10 + 1 + 4) + (5 + 4))                   # the first class of pair 0 sold and the other of pair 1 bought; the last sale

    def test_a_move_must_bring_more_than_its_own_cost(self):
        # expected 0.2 x 400 / 2 = 40 against 0.2 x 250 / 2 = 25: 15 more, the cost is 15
        D = col([-250] * 4, [400] * 4)
        D[0] = [-250, 0]
        self.assertEqual(len(R.book(np.zeros((4, 2)), D, self.half, places=1, back=0.2, fee=10.0)["moves"]), 0)
        self.assertEqual(len(R.book(np.zeros((4, 2)), D, self.half, places=1, back=0.2, fee=9.9)["moves"]), 1)

    def test_the_dear_class_held_counts_against_its_place(self):
        # the held pair crosses to the other side: 0.2 x 100 / 2 = 10, twice that between its classes = 20
        D = col([-300, 100, 100, 100], [0, 0, 0, 0])
        moves = R.book(np.zeros((4, 2)), D, self.half, places=1, back=0.2, fee=16.9)["moves"]
        self.assertEqual([m[:3] for m in moves], [(2, (0, 1), (0, -1))])
        self.assertEqual(R.book(np.zeros((4, 2)), D, self.half, places=1, back=0.2, fee=17.1)["moves"], [])

    def test_an_expensive_pair_does_not_hide_a_cheaper_one(self):
        half = np.array([[1.0, 1.0], [500.0, 500.0], [1.0, 1.0]])
        D = col([-100] * 4, [-3000] * 4, [-2000] * 4)
        D[0] = [-3000, -100, -100]
        moves = R.book(np.zeros((4, 3)), D, half, places=1, back=0.2, fee=10.0)["moves"]
        self.assertEqual([m[2] for m in moves], [(2, 1)])

    def test_a_day_without_quotes_moves_nothing_and_cannot_trade(self):
        D = col([-1000, -1000, NAN, -1000, -1000], [500] * 5)
        V = col([0, 0, 0, 0, 0], [0, 0, 0, 0, 0])
        self.assertEqual(R.book(V, D, self.half, places=1)["moves"], [])               # the last known distance stands
        V = col([0, 0, NAN, 20, 20], [0, 0, 0, 0, 0])
        D = col([-1000, 0, 0, 0, 0], [500, 2000, 2000, 2000, 2000])
        b = R.book(V, D, self.half, places=1)
        self.assertEqual([m[0] for m in b["moves"]], [3])                              # decided for day 2, the old class has no quote before day 3
        self.assertAlmostEqual(b["gain"][2], 10)                                       # and what the gap did meanwhile is counted when the quote is back

    def test_the_first_choice_counts_the_price_of_the_purchase(self):
        half = np.array([[500.0, 500.0], [1.0, 1.0]])
        self.assertEqual(R.book(np.zeros((3, 2)), col([-1000] * 3, [-900] * 3), half, places=1)["who"][1, 0], 1)

    def test_a_distance_is_kept_ten_days_and_no_more(self):
        D = col([-1000] * 2 + [NAN] * 18, [500] * 20)
        self.assertEqual([m[:3] for m in R.book(np.zeros((20, 2)), D, self.half, places=1)["moves"]], [(13, (0, 1), (1, -1))])   # known at closes 0 to 11, forgotten at 12

    def test_a_pair_without_a_quote_today_cannot_be_bought(self):
        V = col([0] * 6, [0, 0, NAN, NAN, 0, 0])
        D = col([-100] * 6, [500, 2000, 2000, 2000, 2000, 2000])
        D[0] = [-1000, 500]
        self.assertEqual([m[0] for m in R.book(V, D, self.half, places=1)["moves"]], [4])

    def test_a_split_is_not_a_gain_and_a_squeeze_is_a_loss(self):
        D = col([1000] * 4, [500] * 4)                                                  # the first class of pair 0 is dear: the other one is held
        b = R.book(col([0, 0, 6931, 6931], [0] * 4), D, self.half, places=1)
        self.assertEqual((b["gain"][1], b["raw"][1, 0]), (0, -6931))                    # not counted, but kept to be listed
        self.assertAlmostEqual(R.book(col([0, 0, 6100, 6100], [0] * 4), D, self.half, places=1)["gain"][1], -3050)

    def test_after_a_split_the_old_distance_is_forgotten(self):
        V = col([0, 0, 0, 6931, 6931, 6931, 6931], [0] * 7)
        D = col([-1000, -1000, -1000, NAN, NAN, NAN, NAN], [500] * 7)
        b = R.book(V, D, self.half, places=1, fee=1.0)
        self.assertEqual([m[:3] for m in b["moves"]], [(3, (0, 1), (1, -1))])          # it leaves the pair the day of the split and does not come back on the old distance

    def test_needs_twice_as_many_pairs_as_places(self):
        self.assertFalse(R.book(np.zeros((5, 3)), np.full((5, 3), -100.0), np.ones((3, 2)), places=2)["on"].any())
        self.assertTrue(R.book(np.zeros((5, 4)), np.full((5, 4), -100.0), np.ones((4, 2)), places=2)["on"].any())


class Reading(unittest.TestCase):
    def test_score_by_hand(self):
        days = ["2020-01-01", "2020-03-31", "2020-04-01", "2020-07-01"]
        s = R.score(days, np.array([1.0, 3.0, 2.0, 9.0]), np.array([True, True, True, False]))
        self.assertAlmostEqual(s["mean"], 2.0)
        self.assertEqual((s["quarters"], s["days"]), (2, 3))
        self.assertEqual(R.score(["2020-04-01", "2020-06-30"], np.ones(2), np.ones(2, bool))["quarters"], 1)
        self.assertEqual(R.score(["2020-06-30", "2020-07-01", "2021-07-01"], np.ones(3), np.ones(3, bool))["quarters"], 3)
        s = R.score(days, np.array([1.0, 3.0, 5.0, 9.0]), np.array([True, True, True, False]))
        self.assertAlmostEqual(s["se"], math.sqrt(((4 - 6) ** 2 + (5 - 3) ** 2) * 2) / 3)

    def test_mark_is_students(self):
        for d, t in ((10, 1.8125), (20, 1.7247), (26, 1.7056)):                       # a table of Student's law
            self.assertAlmostEqual(R.mark(d + 1), t, delta=0.002)

    def test_words(self):
        for m, se, w in ((1.0, 0.58, "PAYS"), (1.0, 0.59, "UNDECIDED"), (-0.2, 0.41, "DOES NOT PAY"), (-0.2, 0.42, "UNDECIDED")):
            self.assertEqual(R.word(dict(mean=m, se=se, quarters=27)), w)

    def test_a_word_must_stand_without_the_moves_above_1500(self):
        days = [f"{y}-{m:02d}-01" for y in (2020, 2021, 2022) for m in (1, 4, 7, 10)]
        b = lambda part, raw: dict(part=part, raw=raw, gain=part.sum(axis=1), cost=np.full(12, 1.0), on=np.ones(12, bool))
        part = np.tile([[3.0, 0.0], [3.2, 0.0]], (6, 1))                                  # +2 to +2.2 net in every quarter
        for raw, w, mean in ((1500.0, "PAYS", 2.1), (1501.0, "UNDECIDED", -1.0), (-1501.0, "UNDECIDED", -1.0)):   # the gain sits in moves of this size
            got, less = R.verdict(days, b(part, np.tile([[raw, 0.0]], (12, 1))))
            self.assertEqual(got, w)
            self.assertAlmostEqual(less["mean"], mean)
        self.assertEqual(R.verdict(days, b(-part, np.zeros((12, 2))))[0], "DOES NOT PAY")
        lone = np.zeros((12, 2))
        lone[3, 1] = 2000.0
        part[3, 1] = 100.0                                                                # one large gain widens the error: undecided with it, PAYS without
        self.assertEqual(R.verdict(days, b(part, lone))[0], "UNDECIDED")

    def test_the_second_number_has_a_word_only_after_a_first_that_pays(self):
        self.assertEqual([R.second(f, "PAYS") for f in ("PAYS", "UNDECIDED", "DOES NOT PAY")], ["PAYS", "no word", "no word"])
        self.assertEqual(R.second("PAYS", "DOES NOT PAY"), "DOES NOT PAY")

    def test_what_the_holder_lives_leaves_out_a_split_and_keeps_a_crash(self):
        names, days = ["Volvo"], ["2020-01-01", "2020-01-02", "2020-01-03", "2020-01-06"]
        _, _, a, _, c, _ = R.PAIRS["Volvo"]
        quotes = {a: dict(zip(days, (100.0, 50.0, 20.0, 20.0))), c: dict(zip(days, (100.0, 110.0, 110.0, 110.0)))}   # the first line splits in two, then loses 60%
        b = dict(days=days, names=names, on=np.array([True] * 3 + [False]), who=np.zeros((4, 1), int), side=np.ones((4, 1), int), cost=np.array([10.0, 0, 0, 0]))
        with mock.patch.object(R, "load", quotes.get):
            got = R.outright(b)
        self.assertAlmostEqual(got["held"]["year"], (math.log(0.4) - 0.001) / 3 * 252)
        self.assertAlmostEqual(got["held"]["deepest_fall"], 0.4 - 1)
        self.assertAlmostEqual(got["every pair, half and half"]["year"], (math.log(1.1) + math.log(0.4)) / 2 / 3 * 252)

    def test_the_cut(self):
        self.assertLess(R.LEARN_END, "2020-01-01")
        self.assertEqual(R.CUT, "2026-09-30")
        ids = [p[k] for p in R.PAIRS.values() for k in (2, 4)]
        self.assertEqual(len(ids), len(set(ids)))


class Files(unittest.TestCase):
    def test_gap_of_five_registered_shares_for_one_bearer_and_nothing_after_the_cut(self):
        _, _, a, _, b, r = R.PAIRS["Swatch"]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(R, "DATA", Path(d)):
            (Path(d) / f"{a}.csv").write_text("date,mid\n2020-01-02,250.0\n2020-01-03,255.0\n2020-01-06,250.0\n2026-10-01,250.0\n")
            (Path(d) / f"{b}.csv").write_text("date,mid\n2020-01-02,50.0\n2020-01-03,50.0\n2026-10-01,40.0\n")
            days, V = R.panel(["Swatch"], "2000-01-01", "2030-01-01")
        self.assertEqual((r, days), (5, ["2020-01-02", "2020-01-03"]))
        np.testing.assert_allclose(V[:, 0], [0, 1e4 * math.log(1.02)])

    def test_spreads_are_the_middle_of_the_snapshots_of_open_markets(self):
        (_, _, ua, _, ub, _), (_, _, ea, _, eb, _) = R.PAIRS["Alphabet"], R.PAIRS["Volvo"]
        rows = [("13:40", ua, 90), ("14:50", ua, 10), ("15:50", ua, 14), ("18:00", ua, 60), ("13:40", ub, 50), ("13:40", ea, 3), ("14:50", ea, 5), ("15:50", ea, 40), ("16:37", ea, 400), ("18:00", ea, 300)]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(R, "LANE", Path(d)):
            (Path(d) / "spreads.csv").write_text("time,id,half_spread_bp,eur_bid,eur_ask\n" + "".join(f"2026-12-23T{h}Z,{i},{v},1,1\n" for h, i, v in rows))
            np.testing.assert_array_equal(R.spreads(["Alphabet", "Volvo"]), [[14, 50], [5, R.DEFAULT_SPREAD]])
            np.testing.assert_array_equal(R.spreads(["Alphabet", "Volvo"], shut=True), [[90, 50], [350, R.DEFAULT_SPREAD]])

    def test_half_spread_in_bp(self):
        self.assertAlmostEqual(R.half_spread(99, 101), 100)


class Formula(unittest.TestCase):
    def test_the_best_threshold_is_the_best(self):
        for sd, hl, c in ((100, 10, 20), (400, 90, 40)):
            z = R.best_threshold(c / sd)
            y = lambda q: math.log(2) / hl * (q * sd - c) / (math.sqrt(2 * math.pi) * R.integral(q))
            self.assertAlmostEqual(y(z), R.formula_yield(sd, hl, c), places=4)
            self.assertGreater(y(z), max(y(z * 0.9), y(z * 1.1)))
        self.assertAlmostEqual(R.best_threshold(0.01), 0.03 ** (1 / 3), places=2)

    def test_the_formula_against_a_made_up_gap(self):
        sd, hl, c, dt = 100.0, 10.0, 20.0, 0.05
        k, rng = math.log(2) / hl, np.random.default_rng(3)
        a, n = math.exp(-k * dt), 1_200_000
        e = rng.standard_normal(n) * sd * math.sqrt(1 - a * a)
        x = np.zeros(n)
        for t in range(1, n):
            x[t] = a * x[t - 1] + e[t]
        got, _ = R.switch_one(x, R.best_threshold(c / sd) * sd, c)
        self.assertAlmostEqual(got / dt, R.formula_yield(sd, hl, c), delta=0.1)


if __name__ == "__main__":
    unittest.main()
