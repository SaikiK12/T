"""scripts/run_carry_habits.py on small universes whose answers are computed by hand."""
import unittest

import numpy as np
import pandas as pd

from lab import xfund as v1
from lab import xfund_v2 as v2
from scripts import run_carry_habits as h

ND = 60


def universe(gap):
    """Equal prices on both venues; A pays nothing, B pays `gap` (days x coins, bp a day)."""
    rng, series = np.random.default_rng(1), []
    for c in range(gap.shape[1]):
        px, one = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, ND))), np.ones(ND)
        ok = np.ones(ND, bool)
        series.append([v2.Daily.build(px, ok, np.zeros(ND), one), v2.Daily.build(px, ok, gap[:, c] / 1e4, one)])
    return v1.Universe([f"C{c}" for c in range(gap.shape[1])], ["A", "B"], series, 0, ND, 30, 0.9, 20)


def trades(gap, **k):
    u = universe(gap)
    return pd.DataFrame(v2.replay(u, h.Habits(u, [0, 1], gap, **k), 35)[1])


class Rule(unittest.TestCase):
    def setUp(self):
        self.gap = np.zeros((ND, 3))
        self.gap[40:, 0] = 20.0             # mean 6.0 on day 40, 10.2 on day 41: enters on 41
        self.gap[45:, 0] = -20.0            # 16.64 on 44, then 5.65, -2.05, -7.43: leaves on 47

    def test_enters_at_seven_and_leaves_under_minus_three(self):
        t = trades(self.gap)
        t = t[t.coin == "C0"].iloc[0]
        self.assertEqual((t.entry_day, t.exit_day, t.long, t.short, t.reason), (41, 47, "A", "B", "spread"))

    def test_the_other_side_opens_once_the_gap_is_seven_the_other_way(self):
        t = trades(self.gap)
        self.assertEqual((t.iloc[1].entry_day, t.iloc[1].long, t.iloc[1].short), (47, "B", "A"))

    def test_late_acts_one_day_after(self):
        t = trades(self.gap, late=1).iloc[0]
        self.assertEqual((t.entry_day, t.exit_day), (42, 48))

    def test_the_widest_gap_takes_the_only_slot(self):
        self.gap[40:, 1] = 30.0
        t = trades(self.gap, slots=1)
        self.assertEqual(t.iloc[0].coin, "C1")              # 9.0 on day 40, before C0 reaches 7
        self.assertEqual(len(t), 1)

    def test_funding_earned_is_the_gap_after_the_entry(self):
        t = trades(self.gap).iloc[0]                         # days 42 to 47, on units fixed at the entry price
        px = 100 * np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.03, ND)))
        self.assertAlmostEqual(t.funding_pnl * 1e4, sum(self.gap[d, 0] * px[d - 1] / px[41] for d in range(42, 48)), places=6)
        self.assertAlmostEqual(t.price_pnl, 0.0)


class Table(unittest.TestCase):
    """pair() on seven coins whose gap opens on the same day: 20 slots take all of them, 5 slots take five."""

    def setUp(self):
        gap = np.zeros((ND, 7))
        gap[40:] = 20.0
        self.t, self.x = h.pair("A", "B", u=universe(gap))
        self.t = self.t.set_index("day")

    def test_slots_legs_and_the_late_book(self):
        t = self.t
        self.assertEqual((t.habits20_held[41], t.habits5_held[41], t.late20_held[41], t.late20_held[42]), (7, 5, 0, 7))
        self.assertEqual((t.habits20_legs[41], t.habits5_legs[41]), (14, 10))

    def test_capital_units_and_costs(self):
        t = self.t                                           # day 41 to 42 pays 20 bp on each pair, units at the entry price
        self.assertAlmostEqual(t.habits20_funding[41] * 1e4, 7 * 20 / 40)
        self.assertAlmostEqual(t.habits5_funding[41] * 1e4, 5 * 20 / 10)
        self.assertAlmostEqual(t.habits20_1x[41] * 1e4, 7 * 20 / 40 - 14 * 7 / 40)
        self.assertAlmostEqual(t.habits5_3x[41] * 1e4, 5 * 20 / 10 - 10 * 21 / 10)
        self.assertAlmostEqual(t.habits20_price[41], 0.0)


def table(days, **cols):
    base = {f"{b}_{c}x": 0.0 for b in h.BOOKS for c in "123"}
    return pd.DataFrame({"date": days, **base, **cols})


class Decision(unittest.TestCase):
    days = pd.date_range("2021-01-01", periods=1200)

    def tables(self, a, b, n=3):
        z = np.random.default_rng(0).normal(0, 1e-4, 1200)
        return {str(i): table(self.days, habits20_2x=a * 1e-4 + z, habits5_3x=(b if i else -b) * 1e-4 + z) for i in range(n)}

    def test_pass_harm_null(self):
        for a, want in ((1, "PASS"), (-1, "HARM"), (0, "NULL")):
            self.assertEqual(h.decide(self.tables(a, 0))["T1"], want)

    def test_slots_need_two_pairs_and_the_bar(self):
        got = h.decide(self.tables(0, 1))
        self.assertEqual((got["T2"], got["T2_pairs_up"]), ("COUNTS", 2))
        self.assertEqual(h.decide(self.tables(0, -1))["T2"], "NO")

    def test_reads_the_named_cost_levels(self):
        t = {str(i): table(self.days, fixed20_2x=-1e-4, habits20_3x=-3e-4 + np.arange(1200) * 1e-9) for i in range(3)}
        got = h.decide(t)
        self.assertAlmostEqual(got["T1_read"]["bp_day"], 1.0)
        self.assertAlmostEqual(got["T2_read"]["bp_day"], 3.0, places=1)

    def test_a_small_mean_decides_nothing(self):
        z = np.random.default_rng(0).normal(0, 1e-4, 1200)
        z = z - z.mean() + 3e-6                              # one standard error above 0
        t = {str(i): table(self.days, habits20_2x=z, habits5_3x=z) for i in range(3)}
        got = h.decide(t)
        self.assertTrue(0.5 < got["T1_read"]["t"] < got["T1_read"]["crit"])
        self.assertEqual((got["T1"], got["T2"]), ("NULL", "NO"))

    def test_one_pair_cannot_carry_the_slots(self):
        z = np.random.default_rng(0).normal(0, 1e-5, 1200)
        t = {str(i): table(self.days, habits5_3x=z + (9e-4 if i == 0 else -1e-4)) for i in range(3)}
        got = h.decide(t)
        self.assertGreater(got["T2_read"]["t"], got["T2_read"]["crit"])
        self.assertEqual((got["T2"], got["T2_pairs_up"]), ("NO", 1))

    def test_two_pairs_are_incomplete(self):
        self.assertEqual(h.decide(self.tables(1, 1, 2))["T1"], "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
