"""R1439: hand-worked days for the hedged and patient order."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "scripts")]
import run_people_patient as g  # noqa: E402

B = np.full(86_400, 100.0); M = np.full(1440, 100.0)


def tape(*rows):
    """second, side of the person who takes, price, dollars, kind"""
    x = pd.DataFrame(rows, columns="s side price usd kind".split()); return x.assign(q=x.usd / x.price, t=(x.s * 1000).astype("int64"), id=[f"{i:03}" for i in range(len(x))]).sort_values(["s", "id"], kind="stable")


class Play(unittest.TestCase):
    def test_open_at_20_close_at_2(self):
        x = tape((1000.5, "SELL", 99.70, 5000, "RPI"), (1100.5, "BUY", 100.05, 9000, "RPI")); f = g.play(x, B, M)
        self.assertEqual(f.s.tolist(), [1.0, -1.0]); np.testing.assert_allclose(f.q, [99.8, 100.02]); np.testing.assert_allclose(f.usd, [2000, 2000 / 99.8 * 100.02]); np.testing.assert_allclose(f.h, [100, 100])
        c = 2000 / 99.8; self.assertAlmostEqual(g.money(f, B, M)[0], c * .22 - c * (99.8 + 100.02) * 1.5 / 1e4, 9); self.assertAlmostEqual(g.money(f, B, M)[1], 0, 6)

    def test_strictly_beyond_and_only_people(self):
        self.assertEqual(len(g.play(tape((1000.5, "SELL", 99.80, 5000, "RPI"), (1200.5, "SELL", 99.5, 5000, "FILL"), (1300.5, "BUY", 100.05, 5000, "RPI"), (599.0, "SELL", 99.0, 5000, "RPI"), (84_000.0, "SELL", 99.0, 5000, "RPI")), B, M)), 0)

    def test_dollars_within_a_second_never_over_the_lot(self):
        x = tape((1000.5, "SELL", 99.70, 300, "RPI"), (1000.9, "SELL", 99.79, 400, "RPI"), (1001.0, "SELL", 99.81, 900, "RPI"), (1001.2, "BUY", 101.0, 80, "RPI"), (1001.6, "SELL", 99.70, 900, "RPI"), (1003.0, "SELL", 99.0, 9000, "RPI"), (1005.0, "SELL", 99.0, 9000, "RPI")); f = g.play(x, B, M)
        np.testing.assert_allclose(f.usd, [700, 900, 2000 - 1600 / .998]); np.testing.assert_allclose(f.t, [1000.5, 1001.6, 1003.0])

    def test_closing_takes_what_is_held(self):
        f = g.play(tape((1000.5, "SELL", 99.70, 600, "RPI"), (1010.0, "BUY", 100.03, 250, "RPI"), (1020.0, "BUY", 100.5, 9000, "RPI"), (1030.0, "BUY", 100.1, 9000, "RPI"), (1040.0, "BUY", 100.3, 9000, "RPI")), B, M)
        np.testing.assert_allclose(f.usd, [600, 250, 600 / 99.8 * 100.02 - 250, 2000]); np.testing.assert_allclose(f.q, [99.8, 100.02, 100.02, 100.2])

    def test_one_print_serves_once_and_only_its_side(self):
        f = g.play(tape((1000.5, "SELL", 99.70, 300, "RPI"), (1000.7, "BUY", 99.0, 800, "RPI"), (1001.5, "SELL", 99.70, 400, "RPI"), (1001.6, "SELL", 99.70, 50, "RPI")), B, M); np.testing.assert_allclose(f.usd, [700, 50])

    def test_small_dust_does_nothing(self):
        f = g.play(tape((1000.5, "SELL", 99.70, 1960, "RPI"), (1010.0, "SELL", 99.0, 500, "RPI")), B, M); self.assertEqual(f.usd.tolist(), [1960])
        f = g.play(tape((1000.5, "SELL", 99.70, 600, "RPI"), (1010.0, "BUY", 100.05, 560, "RPI"), (1020.0, "BUY", 100.1, 900, "RPI"), (1030.0, "BUY", 100.3, 900, "RPI")), B, M); np.testing.assert_allclose(f.usd, [600, 560, 900]); np.testing.assert_allclose(f.q, [99.8, 100.02, 100.2])

    def test_ages_of_the_prices(self):
        b = B.copy(); b[999] = 200; b[1002] = 201; b[998] = 150; f = g.play(tape((1000.5, "SELL", 199.0, 5000, "RPI")), b, M * 1.0)
        self.assertAlmostEqual(f.q[0], 200 * .998); self.assertEqual(f.h[0], 201.0)

    def test_hedge_carries_the_move(self):
        b = B.copy(); b[1002:] = 90; m = M.copy(); m[17:] = 90; m[-60:] = 91; f = g.play(tape((1000.5, "SELL", 99.70, 5000, "RPI")), b, m); gain, tail = g.money(f, b, m)
        c = 2000 / 99.8; self.assertAlmostEqual(tail, c * 91); self.assertAlmostEqual(gain, c * (90 - 99.8) + c * (91 - 90) - c * 91 * 15 / 1e4 - (2000 + c * 91) * 1.5 / 1e4)
        f = g.play(tape((1000.5, "BUY", 100.30, 5000, "RPI")), B, M); gain, tail = g.money(f, B, M); c = 2000 / 100.2; self.assertAlmostEqual(gain, c * .2 - c * 100 * 15 / 1e4 - (2000 + c * 100) * 1.5 / 1e4)


class Words(unittest.TestCase):
    def q(self, gain, quick, services=5): return pd.DataFrame(dict(coin="ETH", day=[f"d{i:03}" for i in range(len(gain))], gain=gain, quick=quick, services=services))
    def test_words(self):
        up = np.tile([1.0, 4.0], 50); bad = np.r_[np.full(5, -40.0), np.zeros(95)]
        self.assertEqual(g.word(self.q(up, bad)), ("PAYS", "CUT")); self.assertEqual(g.word(self.q(up / 5, bad))[0], "TOO SMALL"); self.assertEqual(g.word(self.q(-up, bad))[0], "LOSES"); self.assertEqual(g.word(self.q(up, bad, 0))[0], "TOO FEW")
        self.assertEqual(g.word(self.q(np.r_[up, -200.0], np.r_[bad, 0.0]))[0], "LOSES"); self.assertEqual(g.word(self.q(np.tile([-9.0, 10.0], 50), bad)), ("UNDECIDED", "CUT")); self.assertEqual(g.word(self.q(np.r_[np.full(5, 60.0), np.full(95, -.1)], bad))[0], "UNDECIDED")
        self.assertEqual([g.word(self.q(up, bad), self.q(up * k, bad))[0] for k in (1, -1)], ["PAYS", "UNDECIDED"]); self.assertEqual(g.word(self.q(-up, bad))[1], "NOT CUT"); self.assertEqual(g.word(self.q(np.full(100, .01), np.full(100, .02)))[1], "NOT CUT"); self.assertEqual(g.word(self.q(up, bad, 0))[1], "NOT CUT")
        self.assertEqual(g.word(self.q(np.r_[np.full(5, -20.0), np.full(95, .5)], bad))[1], "CUT"); self.assertEqual(g.word(self.q(np.r_[np.full(5, -20.1), np.full(95, .5)], bad))[1], "NOT CUT")
    def test_days(self):
        self.assertEqual((len(g.WINTER), len(g.SPRING), len(g.FALL), len(g.FRESH)), (121, 153, 88, 121 * 2)); seen = {(c, d) for v in g.SEEN.values() for c, d, _ in v}; self.assertFalse(seen & {(c, d) for c, d, _ in g.FRESH + g.ETHER}); self.assertEqual(len(set(g.FRESH + g.ETHER)), 242 + 241)


if __name__ == "__main__": unittest.main()
