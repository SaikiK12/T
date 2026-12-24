"""R590: strongest against weakest names after the New York open, on arrays made by hand."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_leaders as R  # noqa: E402


def cache(d, c, v, f):
    for k, x in zip(("close", "volume", "funding"), (c, v, f)):
        np.save(Path(d) / f"dyn_{k}.npy", x.astype("float32"))


def world(days=375, n=80):
    """n coins at 100, ranked by volume; Monday 2021-01-04 is day 369: 10:00 New York is 15:00 UTC."""
    c, v, f = np.full((n, days * 24), 100.), np.repeat(1e6 * (n - np.arange(n, dtype=float))[:, None], days * 24, 1), np.zeros((n, days * 24))
    return c, v, f


class Leaders(unittest.TestCase):
    def go(self, c, v, f, groups=("1-50",), fill=0, end=375):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(R, "END", end), mock.patch.dict(R.GROUPS, {"51-100": (50, 80)}):
            cache(d, c, v, f)
            return R.books(Path(d), list(groups), fill)

    def test_calendar(self):
        k = R.ny_hours()
        day = lambda s: int((np.datetime64(s) - R.DAY0).astype(int))
        self.assertEqual([k[day(s)] for s in ("2021-01-04", "2021-07-06", "2021-07-05", "2021-01-02", "2024-03-08", "2024-03-11")], [15, 14, 0, 0, 15, 14])

    def test_one_day_by_hand(self):
        c, v, f = world()
        d = 369 * 24
        for i, m in ((3, .10), (7, .08), (11, .06), (20, -.10), (21, -.08), (22, -.06)):
            c[i, d:] = 100 * (1 + m)                        # moved in the first hour, still there at 15:00
        c[3, d + 15:] = 110 * 1.03                          # bars opened from 15:00 on are after the decision
        c[20, d + 20:] = 90 * .98
        f[7, d + 15] = .001                                 # paid by longs at the end of the hour that opens at 15:00
        f[7, d + 14] = .5                                   # before the decision: not ours
        f[21, d + 23] = .002                                # received by shorts at 24:00
        c[60, d:] = 300                                     # outside the first 50
        c[7, d + 24:] = c[21, d + 24:] = 500                # after 24:00: too late
        r = [x for x in self.go(c, v, f)["1-50"] if x[0] == 369][0]
        self.assertEqual((set(r[8]), set(r[9]), r[6]), ({3, 7, 11}, {20, 21, 22}, 50))
        self.assertAlmostEqual(r[3], (.03 - .001) / 3, 6)
        self.assertAlmostEqual(r[4], (.02 + .002) / 3, 6)
        self.assertAlmostEqual(r[1], r[3] + r[4], 9)
        self.assertAlmostEqual(r[7], .16, 5)
        k = R.cost_of(v[:, 0] * 24)
        self.assertAlmostEqual(r[2], 2 * (k[[3, 7, 11]].mean() + k[[20, 21, 22]].mean()), 7)

    def test_groups_and_late_fill(self):
        c, v, f = world()
        d = 369 * 24
        c[60, d:], c[61, d:] = 120, 80
        c[60, d + 15] = 121
        c[60, d + 16:] = 126
        r = {k: [x for x in self.go(c, v, f, ("1-50", "51-100"), k)["51-100"] if x[0] == 369][0] for k in (0, 1)}
        self.assertIn(60, r[0][8])
        self.assertAlmostEqual(r[0][3], .05 / 3, 6)
        self.assertAlmostEqual(r[1][3], (126 / 121 - 1) / 3, 6)
        self.assertEqual(r[0][6], 30)

    def test_a_coin_that_stops_trading(self):
        c, v, f = world()
        d = 369 * 24
        c[3, d:], c[3, d + 17:], v[3, d + 18:] = 110, 121, 0
        c[3, d + 18:] = 500                                 # no volume: not a price
        v[4, d - 1] = 0                                     # did not trade before 00:00: not eligible
        r = [x for x in self.go(c, v, f)["1-50"] if x[0] == 369][0]
        self.assertAlmostEqual(r[3], .1 / 3, 6)
        self.assertEqual(r[6], 49)

    def test_a_coin_silent_before_the_decision(self):
        c, v, f = world()
        d = 369 * 24
        c[3, d:], v[3, d + 14] = 110, 0                     # the bar that ends at 15:00 has no trade
        r = [x for x in self.go(c, v, f)["1-50"] if x[0] == 369][0]
        self.assertNotIn(3, r[8])
        self.assertEqual(r[6], 50)                          # the 51st name takes its place

    def test_cost_line(self):
        import csv
        x, y = np.log([[float(a["volume_usd"]), float(a["mean_bp"])] for a in csv.DictReader(R.COSTS.read_text().splitlines()) if a["volume_usd"]]).T
        s = ((x - x.mean()) * (y - y.mean())).mean() / x.var()
        e = y - y.mean() - s * (x - x.mean())
        want = np.exp(y.mean() + s * (np.log(3e7) - x.mean()) + (e ** 2).mean() / 2)
        self.assertAlmostEqual(R.cost_of(3e7) * 1e4, want, 9)
        self.assertTrue(4 < want < 8)

    def test_too_few_names(self):
        c, v, f = world(n=29)
        self.assertEqual(self.go(c, v, f)["1-50"], [])

    def test_words(self):
        g = np.random.default_rng(3).normal(0, .05, 1400)
        g -= g.mean()
        se = 1 / (R.nw(g + 1e-9) / 1e-9)
        z = np.zeros(1400)
        self.assertEqual(R.word(g + 3.2 * se + R.CASH, z), "PAYS")
        self.assertEqual(R.word(g + 3.2 * se, z + 1 * se), "REAL")
        self.assertEqual(R.word(g + 2.9 * se, z), "REAL" if R.CASH > .1 * se * .99 else "PAYS")
        small = g * R.CASH / se                             # here cash is one error wide: 3.5 errors gross are 2.5 above it
        self.assertEqual([R.word(small + a * R.CASH, z) for a in (3.5, 4.)], ["REAL", "PAYS"])
        self.assertEqual(R.word(g + 2.6 * se, z), "UNDECIDED")
        self.assertEqual([R.word(g - a * se, z) for a in (2.7, 2.9)], ["ABSENT", "REVERSED"])
        self.assertEqual(R.word(g + 36e-4 - 1.9 * se, z), "UNDECIDED")
        self.assertEqual(R.word(g + 36e-4 - 2.1 * se, z), "ABSENT")

    def test_words_twice_the_cost(self):
        g = np.random.default_rng(3).normal(0, .001, 1400)
        self.assertEqual(R.word(g + .01, g * 0 + .004), "PAYS")
        self.assertEqual(R.word(g + .01, g * 0 + .006), "REAL")

    def test_big_ones(self):
        import contextlib
        import io
        row = lambda d, x: (d, 0, 0, 0, 0, 0, 50, .1, (1, 2, 3), (4, 5, 6), x)
        b = {"51-100": [row(1, (.6, .06, 0, 0, 0, -.12)), row(2, (0,) * 6)], "101-150": [row(1, (0,) * 6), row(2, (0, 0, .03, 0, 0, 0))]}
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            R.big_ones(b)
        self.assertIn("positions: 24, of which 1 moved by half or more and make +500.0 bp a day; without them -25.0;", s.getvalue())
        self.assertIn("number 1 +500.0, number 6 -100.0", s.getvalue())

    def test_halves(self):
        a = [(1, .01, .002, .01, 0, 0, 50, .1), (2, .03, .002, .03, 0, 0, 50, .3)]
        b = [(2, .01, .004, .0, .01, 0, 40, .1), (3, .05, .004, .05, 0, 0, 40, .1)]
        r = R.together(a, b)
        self.assertEqual([x[0] for x in r], [1, 2, 3])
        np.testing.assert_allclose([x[1] for x in r], [.01, .02, .05])
        np.testing.assert_allclose([x[2] for x in r], [.002, .003, .004])
        self.assertEqual(r[1][6], 90)
        self.assertAlmostEqual(r[1][7], .2)

    def test_thirds_use_the_days_before(self):
        rows = [(i, 0, 0, 0, 0, 0, 50, s) for i, s in enumerate(np.r_[np.linspace(0, 1, 250), .1, .5, .9])]
        rows[252] = rows[252][:7] + (.6672,)                # just above the upper third of the 250 days before, not of a window that holds the day itself
        t = R.thirds(rows)
        self.assertEqual([[x[0] for x in t[k]] for k in ("small", "middle", "large")], [[250], [251], [252]])


if __name__ == "__main__":
    unittest.main()
