import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_far_still as lane                                                     # noqa: E402

S = lane.ms("2026-11-14")
END = S + 13 * lane.BAR


def trades(rows):
    """rows: (ms after the start, coin, price, size, the one who waited bought, who waited, who came, fee of each)."""
    out = []
    for t, coin, price, size, buy, waited, came, fee in rows:
        out += [dict(t=S + t, coin=coin, price=price, size=size, buy=buy, taker=False, who=waited, fee=fee), dict(t=S + t, coin=coin, price=price, size=size, buy=not buy, taker=True, who=came, fee=fee)]
    return pd.DataFrame(out).sort_values("t", kind="stable", ignore_index=True)


def quiet(coins="ABCDE", hours=range(52)):
    """Every contract trades at 100 on Friday evening and once an hour."""
    rows = [(-60000, c, 100., 1., True, 90, 91, 0.) for c in coins]
    return rows + [(h * 3600000 + 5, c, 100., 1., True, 90, 91, 0.) for h in hours for c in coins if not (c == "A" and 1 < h < 40)]


class FarStill(unittest.TestCase):
    def test_one_far_purchase(self):
        """Bought at 97 while the others have not moved; back at 100 on Monday: 304.6 bp less the cost."""
        w, a = lane.closure(trades(quiet() + [(7200000 + 9, "A", 97., 10., True, 1, 2, .5)]), S, END)
        self.assertEqual(len(w), 1)
        self.assertAlmostEqual(w.away.iloc[0], 1e4 * np.log(100 / 97), 6)
        m, n = lane.mean(w)
        self.assertEqual(n, 1)
        self.assertAlmostEqual(m, 1e4 * np.log(100 / 97) - 7.85, 6)
        self.assertAlmostEqual(a.won[1], 30. - .5, 6)
        self.assertAlmostEqual(a.won[2], -30. - .5, 6)
        b, up, k = lane.small(a)
        self.assertEqual((k, up), (1, 1.))
        self.assertAlmostEqual(b, 1e4 * 29.5 / 970, 6)

    def test_a_sale_and_its_side(self):
        w, a = lane.closure(trades(quiet() + [(7200000, "A", 104., 10., False, 1, 2, 0.)]), S, END)
        self.assertEqual(len(w), 1)
        self.assertAlmostEqual(w.gain.iloc[0], 1e4 * np.log(1.04), 6)
        self.assertAlmostEqual(a.won[1], 40., 6)
        w, _ = lane.closure(trades(quiet() + [(7200000, "A", 104., 10., True, 1, 2, 0.)]), S, END)   # a purchase above the fair price is not a far wait
        self.assertEqual(len(w), 0)

    def test_the_fair_price_moves_with_the_others(self):
        """All fall by 3%: a purchase at 97 is at the fair price. The fair price is the one of the minute before."""
        rows = quiet(hours=[0]) + [(3600000, c, 97., 1., True, 90, 91, 0.) for c in "BCDE"]
        for later, seen in ((70000, 0), (30000, 1)):                               # the four others were bought below the fair price of the minute before: they count
            w, _ = lane.closure(trades(rows + [(3600000 + later, "A", 97., 10., True, 1, 2, 0.)]), S, END)
            self.assertEqual(sorted(w.coin), ["A"] * seen + list("BCDE"))

    def test_only_the_first_four_hours_reached(self):
        far = [(2 * 3600000, "A", 97., 10., True, 1, 2, 0.), (3 * 3600000, "A", 96., 30., True, 1, 2, 0.), (9 * 3600000, "A", 90., 10., True, 1, 2, 0.)]
        m, n = lane.mean(lane.closure(trades(quiet() + far), S, END)[0])
        self.assertEqual(n, 1)
        want = (970 * 1e4 * np.log(100 / 97) + 2880 * 1e4 * np.log(100 / 96)) / 3850 - 7.85
        self.assertAlmostEqual(m, want, 6)

    def test_nothing_after_sunday_and_not_nearer_than_200(self):
        self.assertEqual(len(lane.closure(trades(quiet() + [(12 * lane.BAR + 5, "A", 90., 10., True, 1, 2, 0.)]), S, END)[0]), 0)
        self.assertEqual(len(lane.closure(trades(quiet() + [(7200000, "A", 98.1, 10., True, 1, 2, 0.)]), S, END)[0]), 0)
        self.assertEqual(len(lane.closure(trades(quiet() + [(7200000, "A", 98., 10., True, 1, 2, 0.)]), S, END)[0]), 1)

    def test_a_contract_silent_before_the_start_is_left_out(self):
        w, a = lane.closure(trades(quiet() + [(7200000, "Z", 50., 10., True, 1, 2, 0.)]), S, END)
        self.assertEqual(len(w), 0)
        self.assertNotIn(1, a.index)

    def test_last_price_middle_contract_and_both_sides(self):
        """The eve is its last trade; the end is the last trade; one contract that jumps does not move the middle; a purchase and a sale of one contract are two fills."""
        rows = quiet() + [(-7200000, "A", 90., 1., True, 90, 91, 0.), (3650000, "B", 150., 1., True, 90, 91, 0.), (51 * 3600000 + 9, "A", 101., 1., True, 90, 91, 0.)]
        w, _ = lane.closure(trades(rows + [(3600000 + 70000, "A", 97., 10., True, 1, 2, 0.), (3600000 + 80000, "A", 104., 10., False, 1, 2, 0.)]), S, END)
        w = w[w.coin == "A"]
        self.assertEqual(len(w), 2)
        self.assertAlmostEqual(w.gain.iloc[0], 1e4 * np.log(101 / 97), 6)
        self.assertAlmostEqual(w.away.iloc[0], 1e4 * np.log(100 / 97), 6)
        self.assertAlmostEqual(w.gain.iloc[1], 1e4 * np.log(104 / 101), 6)
        self.assertEqual(lane.mean(w)[1], 2)
        w, _ = lane.closure(trades(rows + [(3600000 + 70000, "C", 98.1, 10., True, 1, 2, 0.)]), S, END)   # 192 bp under the middle, far more under the mean that B lifts
        self.assertNotIn("C", list(w.coin))

    def test_small_accounts(self):
        a = pd.DataFrame(dict(usd=[1000., 1000., 100., 50000., 10000.], far=[1000., 440., 100., 50000., 5000.], won=[10., 10., 10., 10., -50.]), index=range(5))
        b, up, n = lane.small(a)
        self.assertEqual((b, up, n), (0., .5, 2))

    def test_words(self):
        for three, want in (([200, 100, -1], "STILL PAID"), ([400, -1, -1], "LESS"), ([74, 74, 74], "LESS"), ([75, 75, 75], "STILL PAID"), ([10, 0, -10], "GONE"), ([np.nan, 125, 101], "STILL PAID")):
            self.assertEqual(lane.word(three), want, three)

    def test_the_read(self):
        """The whole read on made-up week-ends: once, and not with an hour missing."""
        def made(folder, skip=()):
            for s in lane.CLOSURES:
                x = trades([r for r in quiet() if not (r[0] > 0 and r[0] // 3600000 in skip)] + [(7200000 + 9, "A", 97., 10., True, 1, 2, .5)])
                x["t"] += lane.ms(s) - S
                x["how"], x["trade"] = "", 0
                for k in range(-1, 3):
                    d = pd.Timestamp(s) + pd.Timedelta(days=k)
                    x[(x.t >= lane.ms(d)) & (x.t < lane.ms(d) + 86400000)].to_parquet(folder / f"{d:%Y-%m-%d}.parquet")
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "results").mkdir()
            (t / "PREREG.md").write_text("page")
            import hashlib
            (t / "PREREG.sha256").write_text(hashlib.sha256(b"page").hexdigest())
            made(t, skip=(20,))
            with self.assertRaises(SystemExit):
                lane.read(t, t)
            self.assertFalse((t / "results/read.txt").exists())
            made(t)
            with mock.patch("builtins.print"):
                lane.read(t, t)
            text = (t / "results/read.txt").read_text()
            self.assertIn("word: STILL PAID", text)
            self.assertIn("three closures: +297 bp a fill after costs, 3 of 3 above zero, 3 fills", text)
            with self.assertRaises(SystemExit):
                lane.read(t, t)
            (t / "results/read.txt").unlink()
            (t / "PREREG.md").write_text("other")
            with self.assertRaises(SystemExit):
                lane.read(t, t)


if __name__ == "__main__":
    unittest.main()
