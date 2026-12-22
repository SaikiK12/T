"""scripts/run_kraken_fast.py: the decision, the start guard and the book units, on answers computed by hand."""
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from scripts import run_kraken_fast as k
from tests import test_run_carry_habits as base

DAYS = pd.date_range("2026-10-01", "2027-06-30")
COLS = [f"{b}_{c}x" for b in ("fixed20", "band20", "fixed5", "late20") for c in "123"]


def tables(n=4, **cols):
    return {str(i): pd.DataFrame({c: 0.0 for c in COLS}, index=DAYS).assign(**cols) for i in range(n)}


class Decision(unittest.TestCase):
    z = np.random.default_rng(0).normal(0, 1e-4, len(DAYS))
    z = z - z.mean()

    def test_twenty_blocks_and_their_critical_value(self):
        r = k.read(tables(band20_2x=self.z + 2e-4), "band20_2x", "fixed20_2x")
        self.assertEqual((r["days"], r["blocks"]), (273, 20))
        self.assertAlmostEqual(r["crit"], 2.0930, places=3)
        self.assertAlmostEqual(r["bp_day"], 2.0)

    def test_t_by_hand(self):                                     # blocks at +1 and -1 around 3 bp, by turns
        s = np.where((np.arange(273) // 14) % 2 == 0, 4e-4, 2e-4)  # 10 blocks at 4, 9.5 at 2
        r = k.read(tables(band20_2x=s), "band20_2x", "fixed20_2x")
        m = (140 * 4 + 133 * 2) / 273                              # the last block has 7 days
        se = np.sqrt((10 * (14 * (4 - m)) ** 2 + 9 * (14 * (2 - m)) ** 2 + (7 * (2 - m)) ** 2) * 20 / 19) / 273
        self.assertAlmostEqual(r["t"], m / se, places=6)

    def test_verdicts(self):
        for x, want in ((2e-4, "PASS"), (-2e-4, "HARM"), (3e-6, "NULL")):
            got = k.decide(tables(band20_2x=self.z + x, fixed5_3x=self.z + x))
            self.assertEqual((got["T1"], got["T2"]), (want, want))

    def test_the_right_columns_decide(self):
        got = k.decide(tables(band20_2x=self.z + 2e-4, fixed20_2x=1e-4, band20_1x=-1.0, fixed5_3x=5e-4, fixed20_3x=self.z + 2e-4, fixed5_2x=-1.0))
        self.assertAlmostEqual(got["T1_read"]["bp_day"], 1.0)
        self.assertAlmostEqual(got["T2_read"]["bp_day"], 3.0)

    def test_a_loss_inside_the_noise_is_null(self):
        got = k.decide(tables(band20_2x=self.z - 3e-6))
        self.assertTrue(-got["T1_read"]["crit"] < got["T1_read"]["t"] < 0)
        self.assertEqual(got["T1"], "NULL")

    def test_the_best_day_is_the_one_left_out(self):
        r = tables(band20_2x=self.z * 0)
        for t in r.values():
            t.iloc[5, t.columns.get_loc("band20_2x")] = 1.0
        got = k.read(r, "band20_2x", "fixed20_2x")
        self.assertAlmostEqual(got["without_best_day"], 0.0)
        self.assertAlmostEqual(got["bp_day"], 1e4 / 273)
        self.assertLess(got["t"], 1.1)                               # one day alone never reaches the bar

    def test_three_pairs_are_incomplete(self):
        self.assertEqual(k.decide(tables(3))["T1"], "INCOMPLETE")

    def test_a_hole_in_one_pair_is_incomplete(self):
        t = tables(band20_2x=self.z + 2e-4)
        t["0"].iloc[7, 0] = np.nan
        self.assertEqual(k.decide(t), {"T1": "INCOMPLETE", "T2": "INCOMPLETE"})


class Guard(unittest.TestCase):
    def files(self, last, n=100, first=1782864000000):
        return pd.DataFrame([{"venue": v, "kind": x, "first_t": first, "last_t": last} for v in ("kraken", "gate") for x in ("prices", "funding") for _ in range(n)])

    def test_start_only_when_the_window_is_complete(self):
        self.assertIsNone(k.ready(self.files(k.END_MS - 1)))
        self.assertIn("after", k.ready(self.files(k.END_MS)))
        self.assertIn("incomplete", k.ready(self.files(k.END_MS - 86_400_001)))
        self.assertIsNone(k.ready(self.files(k.END_MS - 86_400_000)))
        self.assertIn("incomplete", k.ready(self.files(k.END_MS - 1, first=1782864000000 + 11 * 86_400_000)))
        self.assertIn("incomplete", k.ready(self.files(k.END_MS - 1, n=79)))

    def test_the_window_is_nine_months(self):
        self.assertEqual(k.END_MS, int(pd.Timestamp("2027-07-01", tz="UTC").value // 10**6))
        self.assertEqual((pd.Timestamp(k.FIRST) - pd.Timestamp(k.FILES_FROM)).days, 92)


class Books(unittest.TestCase):
    def test_slots_costs_and_first_day(self):
        gap = np.full((base.ND, 7), 20.0)                       # every coin pays 20 bp a day from the start
        t, tr = k.pair(base.universe(gap), "A", "B", 35)
        self.assertEqual((t.index[0], t.fixed20_held.iloc[0], t.fixed5_held.iloc[0]), (pd.Timestamp("1970-02-05"), 7, 5))
        self.assertAlmostEqual(t.fixed20_1x.iloc[0] * 1e4, 7 * 20 / 40 - 14 * 7 / 40)
        self.assertAlmostEqual(t.fixed5_3x.iloc[0] * 1e4, 5 * 20 / 10 - 10 * 21 / 10)
        self.assertEqual(set(tr.book), {"fixed20", "fixed5"})    # the fit needs 60 days of gaps: no band trade here

    def test_the_late_book_acts_a_day_after_the_fast_one(self):
        nd, rng = 130, np.random.default_rng(3)
        with mock.patch.object(base, "ND", nd):
            gap = rng.normal(0, 2.0, (nd, 40))
            gap[110:, 0] = 200.0
            tr = k.pair(base.universe(gap), "A", "B", 95)[1]
        day = lambda book: tr[(tr.book == book) & (tr.coin == "C0")].entry_day.max()
        self.assertEqual((day("late20") - day("band20"), day("band20") >= 110), (1, True))


if __name__ == "__main__":
    unittest.main()
