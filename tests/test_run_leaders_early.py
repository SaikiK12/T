"""R591's wrapper around the frozen rule: clock, price step, words. Made-up prices only."""
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent.parent / "scripts")]
import run_leaders as R  # noqa: E402
import run_leaders_early as E  # noqa: E402

DAY = int((np.datetime64("2018-03-07") - E.START).astype(int))      # winter time: 10:00 New York is 15:00 UTC; from 2018-03-12 it is 14:00


def world(n=60):
    c, v = np.full((n, E.STOP * 24), 1e-4), np.ones((n, E.STOP * 24))
    return c, v * np.arange(n, 0, -1)[:, None]


class Early(unittest.TestCase):
    def test_clock(self):
        k = E.ny_hours()
        at = lambda d: k[int((np.datetime64(d) - E.START).astype(int))]
        self.assertEqual([at(d) for d in ("2018-03-07", "2018-03-12", "2018-03-10", "2018-07-04", "2018-11-05", "2019-12-31", "2019-12-25")], [15, 14, 0, 0, 15, 15, 0])

    def test_gain_of_a_known_day(self):
        c, v = world()
        d = DAY * 24
        c[[3, 4, 5], d + 14:] *= 1.1                       # the last bar before 15:00 UTC
        c[[6, 7, 8], d + 14:] *= .9
        c[[3, 4, 5], d + 23:] *= 1.02                      # the last bar before 24:00
        c[[6, 7, 8], d + 23:] *= .99
        c[:, d + 24:] *= 3                                 # after the close
        r = [x for x in E.books(c, v) if x[0] == DAY][0]
        self.assertAlmostEqual(r[1], .03, 9)
        self.assertEqual((set(r[8]), set(r[9]), r[6]), ({3, 4, 5}, {6, 7, 8}, 50))
        c[[3, 4, 5], d + 15:] *= 1.01                       # one hour later: the same gain from a higher price for the longs
        self.assertAlmostEqual([x for x in E.books(c, v, 1) if x[0] == DAY][0][1], .03, 9)
        self.assertAlmostEqual([x for x in E.books(c, v) if x[0] == DAY][0][1], 1.02 * 1.01 - 1 + .01, 9)

    def test_the_frozen_rule_gets_its_own_settings_back(self):
        E.books(*world())
        self.assertEqual((R.DAY0, R.FIRST, R.END, R.load.__name__, R.ny_hours.__module__), (np.datetime64("2020-01-01"), 366, 2465, "load", "run_leaders"))

    def test_price_step(self):
        c, v = world()
        c[3], c[4] = 4e-6, 6e-6                            # steps of 0.25% and 0.17%
        d = DAY * 24
        c[[3, 4], d + 14:] *= 1.05
        r = [x for x in E.books(c, v, 0, E.FINE) if x[0] == DAY][0]
        self.assertNotIn(3, r[8])
        self.assertIn(4, r[8])
        self.assertIn(3, [x for x in E.books(c, v) if x[0] == DAY][0][8])
        c[4, d + 20:] = 4e-6                                # under the limit after the entry: sold at that price all the same
        self.assertAlmostEqual([x for x in E.books(c, v, 0, E.FINE) if x[0] == DAY][0][10][2], 4 / 6.3 - 1, 9)

    def test_words(self):
        e = np.tile([1., -1.], 300) * 1e-2 + np.repeat([1., -1.], 300) * 1e-3
        se = lambda m: abs(R.nw(e + m)) and (e + m).mean() / R.nw(e + m)
        s = se(1e-9)
        self.assertEqual([E.word(e + a * s) for a in (2.1, 1.9, -1.9, -2.1)], ["HOLDS", "ABSENT", "ABSENT", "REVERSED"])
        big = e * 36e-4 / s                                 # one error is 36 bp
        self.assertEqual([E.word(big + a * 36e-4) for a in (1.9, -.9, -1.1)], ["UNDECIDED", "UNDECIDED", "ABSENT"])

    def test_odds_by_hand(self):
        e = np.random.default_rng(1).normal(0, 1, 500)
        g = e - e.mean() + 1
        g = g / g.mean() * 54e-4
        se = 54 / R.nw(g)
        self.assertAlmostEqual(np.log(E.odds(g)), np.log(np.mean([np.exp((54 ** 2 - (54 - m) ** 2) / 2 / se ** 2) for m in range(36, 73)])), 9)

    def test_chance(self):
        self.assertAlmostEqual(E.chance(1), .45, 12)
        self.assertAlmostEqual(E.chance(11 / 9), .5, 12)

    def test_reads_the_archive_form(self):
        with tempfile.TemporaryDirectory() as d:
            t = int(np.datetime64("2018-01-01T05").astype("datetime64[ms]").astype(int))
            with zipfile.ZipFile(Path(d) / "TUSDBTC-1h-2018-01.zip", "w") as z:
                z.writestr("TUSDBTC-1h-2018-01.csv", f"{t},1,9,0,2,77,{t + 3599999},5,10,3,4,0\n")
            with zipfile.ZipFile(Path(d) / "AAABTC-1h-2018-01.zip", "w") as z:
                z.writestr("AAABTC-1h-2018-01.csv", f"{t},1,9,0,2,77,{t + 3599999},5,10,3,4,0\n{t + 7200000},2,9,0,3,77,{t + 10799999},6,10,3,4,0\n")
            n, c, v = E.build(Path(d))
        h = 365 * 24 + 5
        self.assertEqual((n, c[0, h], v[0, h], c[0, h + 2], v[0, h + 2], int(np.isfinite(c).sum())), (["AAABTC"], 2, 5, 3, 6, 2))


if __name__ == "__main__":
    unittest.main()
