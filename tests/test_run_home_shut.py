"""R1420: which contracts leave, the word, and the single reading of scripts/run_home_shut.py."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent.parent / "scripts")]
import run_home_shut as r  # noqa: E402


def journal(d, n, word):
    """n week-ends from 11 December 2026 after one that does not count. Bought: AAA earns v; sold: BBB v + 4, KORU -100. R1416's number is (v + (v + 4 - 100) / 2) / 2."""
    days = ["2026-12-04"] + [str(x.date()) for x in pd.date_range("2026-12-11", periods=n, freq="7D")]
    vs = [900.] + [30. + k % 2 for k in range(n)]
    rows = [(f, "xyz:" + c, x, s, e) for f, v in zip(days, vs) for c, x, s, e in (("AAA", -100, 1, v), ("BBB", 100, -1, v + 4), ("KORU", 300, -1, -100.))]
    pd.DataFrame(rows, columns=["friday", "coin", "rel_bp", "side", "net_1x"]).to_csv(Path(d, "trades.csv"), index=False)
    net = [(v + (v + 4 - 100) / 2) / 2 for v in vs]
    pd.DataFrame({"friday": days, "status": "ok", "net_1x": net, "net_2x": net}).to_csv(Path(d, "weekends.csv"), index=False)
    Path(d, "results").mkdir(exist_ok=True)
    if word:
        Path(d, "results/word.txt").write_text(word + "\nguard: NONE\n")
    return days


class Lane(unittest.TestCase):
    def setUp(self):
        t, u = tempfile.TemporaryDirectory(), tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.addCleanup(u.cleanup)
        self.d, self.o = t.name, u.name

    def test_kept(self):
        t = pd.DataFrame({"coin": ["xyz:KORU", "xyz:LYTE", "xyz:AAPL", "TSM", "NVDA"]})
        self.assertEqual(list(r.kept(t).coin), ["xyz:AAPL", "NVDA"])
        self.assertEqual((len(r.ASIA), len(r.ASIA | r.LATE)), (10, 12))

    def test_word(self):
        self.assertEqual(r.word([30., 31.] * 5), "NULL")                          # ten week-ends: too few
        self.assertEqual(r.word([30., 31.] * 6), "PASS")
        self.assertEqual(r.word([-30., -31.] * 8), "NULL")
        self.assertEqual(r.word([-22., 40.] * 10), "NULL")                        # mean 9, deviation 31.8, t 1.27
        self.assertEqual(r.word([-20., 46.] * 10), "NULL")                        # mean 13, deviation 33.9, t 1.72, p .051
        self.assertEqual(r.word([-15., 50.] * 10), "PASS")                        # mean 17.5, deviation 33.3, t 2.35, p .015

    def test_waits_for_the_main_word(self):
        journal(self.d, 30, "")
        with self.assertRaises(SystemExit):
            r.look(self.d, self.d, self.o)
        self.assertFalse(Path(self.o, "results").exists())

    def test_reads_once_on_the_main_week_ends(self):
        days = journal(self.d, 25, "word at 20: PASS (passes at 20 traded weekends)")
        text = r.look(self.d, self.d, self.o)
        self.assertEqual(text[0], "word: PASS")
        self.assertIn("all contracts: 20 week-ends, -1.1 bp", text[2])            # by hand: (30.5 + (34.5 - 100) / 2) / 2 = -1.125
        self.assertIn("home market shut: 20 week-ends, +32.5 bp", text[3])        # (30.5 + 34.5) / 2
        self.assertEqual(text[4], "since the public opening: none")
        self.assertEqual(len(text), 5 + 20)
        self.assertNotIn(days[0], "\n".join(text))
        with self.assertRaises(SystemExit):
            r.look(self.d, self.d, self.o)

    def test_since_the_opening(self):
        days = journal(self.d, 30, "word at 30: NULL (p 0.2)")
        pd.DataFrame({"friday": [days[19]], "url": ["u"], "quote": ["q"], "read_on": ["d"]}).to_csv(Path(self.d, "opening.csv"), index=False)
        text = r.look(self.d, self.d, self.o)
        self.assertIn(f"guard: STILL, 12 week-ends since {days[19]}, mean +32.5 bp", text[4])

    def test_refuses_trades_that_do_not_give_back_the_net(self):
        journal(self.d, 30, "word at 30: NULL (p 0.2)")
        w = pd.read_csv(Path(self.d, "weekends.csv"))
        w.loc[5, "net_1x"] += 1
        w.to_csv(Path(self.d, "weekends.csv"), index=False)
        with self.assertRaises(SystemExit):
            r.look(self.d, self.d, self.o)

    def test_account_line(self):
        w = pd.DataFrame({"equal": [10., 20.], "acc_equal": [5., -3.]})
        self.assertEqual(r.line("x", w), "x: 2 week-ends, +15.0 bp of the gross after costs (t +3.00, deviation 7); a small account +1 bp of the capital a week-end (deviation 6, worst -3, best +5)")
        self.assertTrue(np.isfinite(w["equal"].std()))


if __name__ == "__main__":
    unittest.main()
