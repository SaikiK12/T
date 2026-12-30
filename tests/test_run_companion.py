"""R1442's program: the companion is chosen on the known months only, and the numbers are what a hand would find."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "scripts")]
import run_companion as c


def world(n=96, k=12, seed=0, opposed=True):
    r = np.random.default_rng(seed); x = r.normal(.3, 1, (n, k))
    if opposed: x[:, 1] = -.8 * (x[:, 0] - .3) + .3 + r.normal(0, .3, n)      # strategy 1 gains when 0 loses, and still pays
    return x


class Companion(unittest.TestCase):
    def test_the_later_months_choose_nothing(self):
        x = world(k=30); y = x.copy(); y[60:] = np.random.default_rng(9).normal(0, 1, y[60:].shape); a, b = c.cell(x), c.cell(y)
        self.assertTrue(np.allclose(a.loc["link before"].dropna(), b.loc["link before"].dropna())); self.assertFalse(np.isclose(a.loc["sharpe", "one"], b.loc["sharpe", "one"]))

    def test_an_opposite_that_lasts_helps_and_one_that_is_luck_does_not(self):
        real = np.mean([c.cell(world(seed=s, k=30)).loc["sharpe", "opposite"] - c.cell(world(seed=s, k=30)).loc["sharpe", "random"] for s in range(8)])
        luck = np.mean([c.cell(world(seed=s, k=30, opposed=False)).loc["sharpe", "opposite"] - c.cell(world(seed=s, k=30, opposed=False)).loc["sharpe", "random"] for s in range(8)])
        self.assertGreater(real, luck + .1)

    def test_by_hand(self):
        x = world(k=30); p, f = x[:60], x[60:]; s = p.std(0, ddof=1); m = p.mean(0) / s; good = np.flatnonzero(m * 12 ** .5 > .3); r = c.cell(x)
        self.assertEqual(r.loc["sharpe"].n, len(good)); self.assertAlmostEqual(r.loc["sharpe", "one"], np.mean([f[:, i].mean() / f[:, i].std(ddof=1) * 12 ** .5 for i in good]))
        z = f[:, good] / s[good]; self.assertAlmostEqual(r.loc["sharpe", "all"], z.sum(1).mean() / z.sum(1).std(ddof=1) * 12 ** .5)
        q = np.corrcoef(p[:, good].T); np.fill_diagonal(q, 9); j = q.argmin(1); a = p[:, good] / s[good]
        self.assertAlmostEqual(r.loc["link before", "opposite"], q.min(1).mean()); self.assertAlmostEqual(r.loc["sharpe", "opposite"], np.mean([(z[:, i] + z[:, k]).mean() / (z[:, i] + z[:, k]).std(ddof=1) * 12 ** .5 for i, k in enumerate(j)]))
        q = np.corrcoef(p[:, good].T); mg = m[good]; mix = (mg[:, None] + mg) / np.sqrt(2 + 2 * q); np.fill_diagonal(mix, -9); self.assertAlmostEqual(r.loc["link before", "together"], np.mean([q[i, k] for i, k in enumerate(mix.argmax(1))]))
        bad = [z[:, i] <= np.quantile(z[:, i], .1) for i in range(len(good))]; self.assertAlmostEqual(r.loc["bad months", "one"], np.mean([z[b, i].mean() for i, b in enumerate(bad)])); self.assertAlmostEqual(r.loc["bad months", "opposite"], np.mean([(z[b, i].mean() + z[b, j[i]].mean()) / 2 for i, b in enumerate(bad)])); self.assertAlmostEqual(r.loc["bad months", "all"], np.mean([z[b].mean() for b in bad]))
        self.assertAlmostEqual(r.loc["link after", "opposite"], np.mean([np.corrcoef(z[:, i], z[:, k])[0, 1] for i, k in enumerate(j)]))
        cover = np.array([[a[a[:, i] <= np.quantile(a[:, i], .1), k].mean() if k != i else -9 for k in range(len(good))] for i in range(len(good))]).argmax(1); self.assertAlmostEqual(r.loc["link before", "covers"], np.mean([q[i, k] for i, k in enumerate(cover)]))
        best = [max((k for k in range(len(good)) if k != i), key=lambda k: mg[k]) for i in range(len(good))]; self.assertAlmostEqual(r.loc["link before", "alone best"], np.mean([q[i, k] for i, k in enumerate(best)]))

    def test_years_and_words(self):
        t = {"a": pd.DataFrame(world(n=200, k=40), index=range(2000 * 12, 2000 * 12 + 200)), "b": pd.DataFrame(world(n=200, k=40, seed=1), index=range(2000 * 12, 2000 * 12 + 200))}
        self.assertEqual(sorted(c.cells(t, range(1999, 2020, 3))), [("a", 2002), ("a", 2005), ("a", 2008), ("b", 2002), ("b", 2005), ("b", 2008)])
        t["a"].iloc[24 + 96, 0] = np.nan                                             # the month after the window: it changes nothing for the start of 2002
        self.assertTrue(np.allclose(c.cells(t, [2002])["a", 2002], c.cell(t["a"].iloc[24:120].to_numpy()), equal_nan=True))
        g = {(p, y): pd.DataFrame({"opposite": [1 + .01 * y], "covers": 1., "together": [3.], "alone best": [1. + .1 * (y % 3)], "random": [.5], "one": 1., "all": [3.0 + .1 * (y % 2)]}, index=["sharpe"]).assign(n=9) for p in "ab" for y in range(6)}
        self.assertEqual(c.judge(g)[1], {"A": "GOOD FIRST", "B": "OPPOSITE BEATS CHANCE", "C": "UNDECIDED", "D": "THE LINK HELPS"})
        d = np.array([3 - (1 + .1 * (y % 3)) for y in range(6)]); self.assertIn(f"D: together less alone best: {d.mean():+.2f} of yearly Sharpe (t {d.mean() / (d.std(ddof=1) / 6 ** .5):+.2f}, 6 starts, 6 above zero)", c.judge(g)[0])
        for k in g: g[k] = g[k].rename(columns={"together": "opposite", "opposite": "together", "all": "random", "random": "all"})
        self.assertEqual(c.judge(g)[1], {"A": "OPPOSITE FIRST", "B": "UNDECIDED", "C": "HOLD THE PAIR", "D": "UNDECIDED"})


if __name__ == "__main__":
    unittest.main()
