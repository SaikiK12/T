"""scripts/check_resting_served.py: dollars strictly beyond the order, in its own bar, on its own side; which closures count."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_resting_served as chk  # noqa: E402


class Served(unittest.TestCase):
    def test_dollars_beyond(self):
        t = {("A", 60): [("A", 99., 2., "x", 2.), ("A", 100., 50., "x", 1.), ("B", 98., 9., "x", 1.)], ("A", 299): [("A", 98., 1., "y", 1.)], ("A", 300): [("A", 97., 9., "y", 1.)], ("A", 59): [("A", 97., 9., "y", 1.)]}
        self.assertEqual(chk.beyond(t, "A", 1, 100., 1), 99 * 2 + 98)            # not at the price itself, not the buyers, not the hour before, not the next bar
        self.assertEqual(chk.beyond(t, "A", 1, 100., 2), 97 * 9)
        self.assertEqual(chk.beyond(t, "A", -1, 97., 1), 98 * 9)                 # our sale is reached by buyers above it
        self.assertEqual(chk.beyond(t, "B", 1, 100., 1), 0)
        for px in np.random.default_rng(1).uniform(1, 900, 400).round(2):        # a price rebuilt from its logarithm is not beyond itself
            same = {("A", 60): [("A", px, 1., "x", 1.), ("B", px, 1., "x", 1.)]}
            back = 77.7 * np.exp(1e4 * np.log(px / 77.7) / 1e4)
            self.assertEqual((chk.beyond(same, "A", 1, back, 1), chk.beyond(same, "A", -1, back, 1)), (0, 0))

    def test_heard(self):
        self.assertTrue(chk.heard(set(range(60, 288)), 1))
        self.assertFalse(chk.heard(set(range(60, 287)), 1))
        self.assertFalse(chk.heard(set(range(60, 300)), 2))

    def test_the_price_of_an_order(self):
        start, H = pd.Timestamp("2027-01-09"), chk.rest.BAR
        s = int(start.value // 10 ** 6)
        rows = []
        for j, n in enumerate("ABCDE"):
            for k in range(-200, 14):
                c = 100. * (1 + .001 * ((k + j) % 3))                            # small steps so that every contract has a usual one
                if n == "A" and k == 1:
                    c *= .985                                                    # it comes near, so it is the one chosen
                lo = 90. if n == "A" and k == 2 else c
                rows.append((n, s + k * H, c, c, lo, c, 1000., 5))
        p = pd.DataFrame(rows, columns="coin t o h l c v n".split())
        got = [x for x in chk.orders(p, start, 12) if x[0] == "A" and x[1] == 1]
        self.assertEqual([x[2] for x in got], [3])                               # bar k=3 is the third of the closure: t = s + 2 bars
        c = {n: dict(zip(p[p.coin == n].t, p[p.coin == n].c)) for n in "ABCDE"}
        move = np.median([np.log(c[n][s + H] / c[n][s - H]) for n in "ABCDE"])
        self.assertAlmostEqual(got[0][4], c["A"][s - H] * np.exp(move - .02), places=6)

    def test_a_closure_counts_only_if_heard(self):
        days = [(pd.Timestamp("2027-01-09") + pd.Timedelta(days=7 * i), 12) for i in range(16)]
        fills = [("A", 1, 1, 100., 50.), ("B", -1, 2, -20., 50.)]
        heard = set(range(0, 4000))
        trades = {("A", 100): [("A", 49., 20., "x", 1.)], ("B", 400): [("B", 51., 1., "x", 1.)]}
        known = {d: .3 * (100 - 7.85 - 20 - 7.85) for d, _ in days}
        with mock.patch.object(chk, "orders", return_value=fills), mock.patch.object(chk.rec, "load", return_value=(trades, heard)):
            text = chk.report(None, "x", days, known)
            self.assertIn("16 closures heard; 16 of 32 orders served (50%)", text)
            self.assertIn("account   +19, served   +28", text)                    # .30 x (100 - 7.85 - 20 - 7.85), .30 x (100 - 7.85)
            with self.assertRaises(SystemExit):
                chk.report(None, "x", days, {**known, days[3][0]: 19.})          # R1425's orders not found again
        with mock.patch.object(chk, "orders", return_value=fills), mock.patch.object(chk.rec, "load", return_value=(trades, set(range(0, 400)))):
            self.assertEqual(chk.report(None, "x", days, known), "none, 0 closures heard")
        with mock.patch.object(chk, "orders", return_value=[]), tempfile.TemporaryDirectory() as empty:
            self.assertIn("16 closures heard; 0 of 0", chk.report(None, empty, days, dict.fromkeys(known, 0.)))    # a closure without a fill gives 0, as in R1425


if __name__ == "__main__":
    unittest.main()
