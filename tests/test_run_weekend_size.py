"""R1415: amounts, week-ends, words and the guard of scripts/run_weekend_size.py."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent.parent / "scripts")]
import run_weekend_size as r  # noqa: E402


def trades(rows):
    return pd.DataFrame(rows, columns=["friday", "rel_bp", "side", "net"])


class Rule(unittest.TestCase):
    def test_amounts_follow_size_and_stop_at_the_cap(self):
        np.testing.assert_allclose(r.amounts(np.array([100., 300.]), .2, .15), [.05, .15])
        np.testing.assert_allclose(r.amounts(np.array([100., 100., 200.]), .2, .15), [.05, .05, .1])
        np.testing.assert_allclose(r.amounts(np.array([50., 100., 850.]), .3, .15), [.05, .1, .15])
        np.testing.assert_allclose(r.amounts(np.array([60., 900.]), .3, .15), [.15, .15])

    def test_one_week_end_by_hand(self):
        w = r.weekends(trades([("a", -100, 1, 10), ("a", -300, 1, 50), ("a", 200, -1, 20)]))
        self.assertAlmostEqual(w["equal"].iloc[0], (30 + 20) / 2)
        self.assertAlmostEqual(w["size"].iloc[0], (40 + 20) / 2)     # (100 x 10 + 300 x 50) / 400 = 40
        # one contract sold: 0.15 of the capital on each side; bought 0.0375 and 0.1125
        self.assertAlmostEqual(w["acc_equal"].iloc[0], .15 * 30 + .15 * 20)
        self.assertAlmostEqual(w["acc_size"].iloc[0], .0375 * 10 + .1125 * 50 + .15 * 20)

    def test_a_week_end_with_one_side_is_left_out(self):
        self.assertEqual(len(r.weekends(trades([("a", -100, 1, 10), ("b", -100, 1, 1), ("b", 60, -1, 1)]))), 1)

    def test_the_whole_book_is_bounded(self):
        w = r.weekends(trades([("a", -100, 1, 1.)] * 20 + [("a", 100, -1, 1.)] * 20))
        self.assertAlmostEqual(w["acc_equal"].iloc[0], 2.9)

    def test_words(self):
        self.assertAlmostEqual(r.tstat(np.array([1., 2, 3])), 2 * 3 ** .5)
        self.assertEqual(r.word(np.array([-1., 0, .5])), "EQUAL")
        self.assertEqual(r.word(np.array([9., 10, 11, 10] * 5)), "SIZE")
        x = np.array([-10., 14] * 10)                                # mean 2, deviation 12.3, t 0.73
        self.assertEqual(r.word(x), "UNDECIDED")
        y = np.array([-3., 9] * 10)                                  # t 2.18 for 20 numbers, bar 1.73
        self.assertEqual(r.word(y), "SIZE")
        z = np.array([-5., 9] * 10)                                  # t 1.25
        self.assertEqual(r.word(z), "UNDECIDED")


class Look(unittest.TestCase):
    def journal(self, d, state, reason, n=32):
        days = [str(x.date()) for x in pd.date_range("2030-01-04", periods=n, freq="7D")]
        Path(d, "status.json").write_text(json.dumps({"state": state, "reason": reason, "traded_weekends": n}))
        net = [((40 + i % 3) / 2 + i + 5) / 2 for i in range(n)]
        pd.DataFrame({"friday": days + ["2029-12-28"], "status": ["ok"] * n + ["one_sided"], "net_1x": net + [None]}).to_csv(Path(d, "weekends.csv"), index=False)
        rows = [("2029-12-28", -100, 1, 999.)]
        for i, f in enumerate(days):
            rows += [(f, -100, 1, 0. + i), (f, -300, 1, 40. + i % 3 + i), (f, 100, -1, 5.)]
        pd.DataFrame(rows, columns=["friday", "rel_bp", "side", "net_1x"]).to_csv(Path(d, "trades.csv"), index=False)

    def test_waits_reads_once_and_stops_at_the_look(self):
        for reason, n in (("passes at 20 traded weekends", 20), ("passes at 30 traded weekends", 30), ("no pass by 30 traded weekends", 30), ("futility: mean of the first 15 traded weekends <= 0", 15)):
            with tempfile.TemporaryDirectory() as d:
                self.journal(d, "PENDING", "")
                with self.assertRaises(SystemExit):
                    r.look(d, Path(d, "out"))
                self.journal(d, "PASS" if "passes" in reason else "NULL", reason)
                self.assertEqual(r.look(d, Path(d, "out")), "word: SIZE")
                text = Path(d, "out", "read.txt").read_text()
                self.assertIn(f"{n} week-ends: equal", text)
                self.assertNotIn("2029-12-28", text)
                self.assertIn("2030-01-04 equal", text)
                with self.assertRaises(SystemExit):
                    r.look(d, Path(d, "out"))

    def test_a_missing_week_end_stops_the_read(self):
        with tempfile.TemporaryDirectory() as d:
            self.journal(d, "PASS", "passes at 20 traded weekends")
            t = pd.read_csv(Path(d, "trades.csv"))
            for lost in (t.friday == "2030-01-11", (t.friday == "2030-01-11") & (t.rel_bp == -300)):       # a whole week-end, then one of its trades
                t[~lost].to_csv(Path(d, "trades.csv"), index=False)
                with self.assertRaises(SystemExit):
                    r.look(d, Path(d, "out"))
            self.assertFalse(Path(d, "out").exists())


if __name__ == "__main__":
    unittest.main()
