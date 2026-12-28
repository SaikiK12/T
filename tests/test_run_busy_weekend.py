import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_busy_weekend as b                                                     # noqa: E402

FRI = "2026-05-08"
SAT = int(pd.Timestamp("2026-05-09").value // 10 ** 6)


def bars(coin, week, wkend, move, after):
    """Seven days of `week` trades a bar at price 100, twelve bars of `wkend` ending at 100+move, one bar that opens there and ends `after` higher."""
    r = [(coin, SAT + k * b.BAR, 100., 100., 100., 100., 1., week) for k in range(-50, 0)]
    r += [(coin, SAT + k * b.BAR, 100., 100., 100., 100. + (move if k == 11 else 0), 1., wkend) for k in range(12)]
    r += [(coin, SAT + 12 * b.BAR, 100. + move, 100., 100., 100. + move + after, 1., 5)]
    return pd.DataFrame(r, columns="coin t o h l c v n".split())


class BusyWeekend(unittest.TestCase):
    def test_activity_is_the_log_of_the_ratio_and_a_missing_bar_counts_as_zero(self):
        p = bars("A", 99, 399, 0, 0)
        self.assertAlmostEqual(b.activity(p, [FRI]).busy[0], np.log(400 / 100))
        self.assertAlmostEqual(b.activity(p[p.t != SAT + 3 * b.BAR], [FRI]).busy[0], np.log((399 * 11 / 12 + 1) / 100))

    def test_the_week_before_and_the_hours_after_are_left_out(self):
        p = bars("A", 99, 99, 0, 0)
        p.loc[p.t < SAT - 42 * b.BAR, "n"] = 10 ** 6
        p.loc[p.t == SAT + 12 * b.BAR, "n"] = 10 ** 6
        self.assertAlmostEqual(b.activity(p, [FRI]).busy[0], 0)

    def test_a_busy_contract_has_its_move_cut_by_the_square_root(self):
        p = pd.concat([bars("A", 99, 99, 0, 0), bars("B", 99, 399, 1, 0), bars("C", 99, 99, -1, 0), bars("D", 99, 10 ** 6, 2, 0), bars("E", 99, 99, -2, 0)])
        d = b.table(p, [FRI]).set_index("coin")
        self.assertAlmostEqual(d.rel["B"], 1e4 * np.log(1.01), 6)
        self.assertAlmostEqual(d.corrected["B"], d.rel["B"] / 2, 6)              # four times the usual trades
        self.assertAlmostEqual(d.corrected["C"], d.rel["C"], 6)
        self.assertAlmostEqual(d.corrected["D"], d.rel["D"] / b.CAP, 6)

    def test_a_quiet_contract_is_raised_and_capped(self):
        p = pd.concat([bars("A", 99, 99, 0, 0), bars("B", 224, 99, 1, 0), bars("C", 99, 99, -1, 0), bars("D", 10 ** 5, 99, 2, 0), bars("E", 99, 99, -2, 0)])
        d = b.table(p, [FRI]).set_index("coin")
        self.assertAlmostEqual(d.corrected["B"] / d.rel["B"], 1.5, 6)
        self.assertAlmostEqual(d.corrected["D"] / d.rel["D"], b.CAP, 6)

    def test_the_book_by_hand(self):
        d = pd.DataFrame({"friday": "f", "rel": [-100., -300., 60., -49.], "after": [10., 30., 20., 999.]})
        self.assertAlmostEqual(b.book(d, "rel")["f"], ((10 * 100 + 30 * 300) / 400 - 20) / 2)
        self.assertAlmostEqual(b.book(d, "rel", False)["f"], (20 - 20) / 2)
        self.assertEqual(b.book(d[d.rel < 0], "rel")["f"], 0.)

    def test_the_words(self):
        x = pd.Series(np.tile([5., 15.], 13))
        self.assertEqual(b.word(x), "HELPS")
        self.assertEqual(b.word(-x), "NO HELP")
        self.assertEqual(b.word(pd.Series(np.tile([-48., 50.], 13))), "UNDECIDED")

    def test_the_interaction_finds_a_planted_link(self):
        rng = np.random.default_rng(1)
        d = pd.DataFrame({"friday": np.repeat(np.arange(30), 40), "rel": rng.normal(0, 150, 1200), "busy": rng.normal(0, 1, 1200)})
        d["after"] = -.3 * d.rel + .1 * d.rel * d.busy + rng.normal(0, 20, 1200)
        c, e = b.interaction(d)
        self.assertTrue(abs(c[0] + .3) < .02 and abs(c[1] - .1) < .02 and 0 < e[1] < .02)

    def test_the_week_ends_asked_are_not_the_learning_ones(self):
        learn = set(map(str, b.weekends(*b.LEARN)))
        ask = [str(f) for a in b.ASK for f in b.weekends(*a)]
        self.assertEqual((len(learn), len(ask), len(learn & set(ask))), (16, 26, 0))


if __name__ == "__main__":
    unittest.main()
