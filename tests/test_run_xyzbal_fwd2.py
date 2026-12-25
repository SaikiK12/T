"""R1416: which week-ends count, the words, the guard and the single reading of scripts/run_xyzbal_fwd2.py."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent.parent / "scripts")]
import run_xyzbal_fwd2 as r  # noqa: E402


def journal(d, nets):
    """One bought and two sold contracts a week-end, whose number is `net`; the first two week-ends come before the change."""
    days = ["2026-11-27", "2026-12-04"] + [str(x.date()) for x in pd.date_range("2026-12-11", periods=len(nets) - 2, freq="7D")]
    pd.DataFrame({"friday": days + ["2026-12-12"], "status": ["ok"] * len(nets) + ["one_sided"], "net_1x": list(nets) + [None], "net_2x": [v - 8 for v in nets] + [None]}).to_csv(Path(d, "weekends.csv"), index=False)
    rows = [(f, c, x, s, v + e) for f, v in zip(days, nets) for c, x, s, e in (("xyz:AAA", -100, 1, 0.), ("xyz:BBB", 100, -1, 4.), ("xyz:SOXL", 300, -1, -4.))]
    pd.DataFrame(rows, columns=["friday", "coin", "rel_bp", "side", "net_1x"]).to_csv(Path(d, "trades.csv"), index=False)
    return days


class Lane(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = t.name

    def test_guard_words(self):
        self.assertEqual(r.guard([50.] * 6 + [51.]), "UNSURE")                    # seven week-ends: too few
        self.assertEqual(r.guard([50.] * 7 + [51.]), "STILL")
        self.assertEqual(r.guard([-1., 1.] * 5), "GONE")                          # mean zero
        self.assertEqual(r.guard([-7., 21.] * 5), "STILL")                        # mean 7, deviation 14.8, t 1.50 against 1.38 for ten
        self.assertEqual(r.guard([-8., 21.] * 5), "UNSURE")                       # mean 6.5, deviation 15.3, t 1.35

    def test_waits_and_leaves_the_week_ends_before_the_change(self):
        journal(self.d, [999.] * 2 + [30.] * 14)
        with self.assertRaises(SystemExit):
            r.look(self.d, self.d)
        self.assertFalse(Path(self.d, "results").exists())

    def test_continue_then_pass_then_closed(self):
        journal(self.d, [-9999.] * 2 + [30., 31.] * 8)
        self.assertEqual(r.look(self.d, self.d), ["word at 15: CONTINUE"])
        with self.assertRaises(SystemExit):
            r.look(self.d, self.d)
        days = journal(self.d, [-9999.] * 2 + [30., 31.] * 11)
        text = r.look(self.d, self.d)
        self.assertEqual(text[0], "word at 20: PASS (passes at 20 traded weekends)")
        self.assertEqual(text[1], "guard: NONE, no public opening written down")
        self.assertIn("20 week-ends: equal +30.5", text[3])                       # by size the sold side weighs SOXL three times: (4 - 12) / 4 = -2, half of it -1
        self.assertIn("by size +29.5", text[3])
        self.assertTrue(text[2].startswith("amounts by size, word: EQUAL"))
        self.assertIn("equal +32.5 bp on 20 week-ends", text[-2])                 # without SOXL the sold side earns 4 more, half of it 2
        self.assertNotIn(days[1], text[-1])
        with self.assertRaises(SystemExit):
            r.look(self.d, self.d)

    def test_futility(self):
        journal(self.d, [500.] * 2 + [-1.] * 15 + [90.] * 3)
        self.assertTrue(r.look(self.d, self.d)[0].startswith("word at 15: NULL"))

    def test_guard_counts_from_the_opening_and_is_read_again_once(self):
        days = journal(self.d, [0.] * 2 + [60.] * 13 + [-5., 5.] * 4)              # 21 week-ends; 20 decide
        Path(self.d, "opening.csv").write_text(f"friday,url,quote,read_on\n{days[2 + 14]},u,q,2027-01-09\n")
        text = r.look(self.d, self.d)
        self.assertTrue(text[0].startswith("word at 20: PASS"))
        self.assertTrue(text[1].startswith(f"guard: UNSURE, 6 week-ends since {days[16]}"), text[1])
        with self.assertRaises(SystemExit):
            r.second_guard(self.d, self.d)                                        # 21 week-ends of 30
        journal(self.d, [0.] * 2 + [60.] * 13 + [-5., 5.] * 4 + [20., 22.] * 6)
        self.assertTrue(r.second_guard(self.d, self.d).startswith(f"guard: STILL, 16 week-ends since {days[16]}"))
        with self.assertRaises(SystemExit):
            r.second_guard(self.d, self.d)

    def test_no_second_guard_after_a_clear_word(self):
        days = journal(self.d, [0.] * 2 + [30., 31.] * 16)
        Path(self.d, "opening.csv").write_text(f"friday,url,quote,read_on\n{days[5]},u,q,2027-01-09\n")
        with self.assertRaises(SystemExit):
            r.second_guard(self.d, self.d)                                        # nothing read yet
        self.assertIn("guard: STILL", r.look(self.d, self.d)[1])
        with self.assertRaises(SystemExit):
            r.second_guard(self.d, self.d)

    def test_no_second_guard_after_a_null(self):
        days = journal(self.d, [0.] * 2 + [-2.] * 14 + [-1.] * 16)
        Path(self.d, "opening.csv").write_text(f"friday,url,quote,read_on\n{days[12]},u,q,2027-01-09\n")
        self.assertIn("guard: UNSURE, 5 week-ends", r.look(self.d, self.d)[1])
        with self.assertRaises(SystemExit):
            r.second_guard(self.d, self.d)

    def test_a_missing_trade_stops_the_read(self):
        journal(self.d, [0.] * 2 + [30., 31.] * 11)
        t = pd.read_csv(Path(self.d, "trades.csv"))
        t.drop(index=20).to_csv(Path(self.d, "trades.csv"), index=False)
        with self.assertRaises(SystemExit):
            r.look(self.d, self.d)

    def test_a_missing_week_end_stops_the_read(self):
        journal(self.d, [0.] * 2 + [30., 31.] * 11)
        w = pd.read_csv(Path(self.d, "weekends.csv"))
        w[w.friday != "2027-01-08"].to_csv(Path(self.d, "weekends.csv"), index=False)
        with self.assertRaisesRegex(SystemExit, "2027-01-08"):
            r.look(self.d, self.d)

    def test_since(self):
        w = pd.DataFrame({"friday": ["2027-01-08", "2027-01-15"], "net_1x": ["1", "2"]})
        np.testing.assert_array_equal(r.since(w, "2027-01-15"), [2.])


if __name__ == "__main__":
    unittest.main()
