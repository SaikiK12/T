import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "scripts")]
import run_bases as B  # noqa: E402


def world(seed=0, true=0.0, places=3, n=40, first=1980 * 12, months=480):
    r = np.random.default_rng(seed); mu = np.linspace(0, true, n)
    return {f"P{k}": pd.DataFrame(r.normal(mu, 1, (months, n)), index=range(first, first + months), columns=[f"s{i}" for i in range(n)]) for k in range(places)}


class Published(unittest.TestCase):
    def test_a_cell_by_hand(self):
        t = world(1); y = 1990 * 12; c = B.cell("P0", t, y); x = t["P0"].s3
        p, f, b = x[(x.index >= y) & (x.index < y + 60)], x[(x.index >= y + 60) & (x.index < y + 96)], x[x.index < y]
        away = sum((z := t[k].s3[p.index]) / z.std() for k in ("P1", "P2")) / 2
        want = [v.mean() / v.std() * len(v) ** .5 for v in (p, b, away)]
        self.assertTrue(np.allclose(c.loc["s3", ["own", "before", "elsewhere"]].astype(float), want)); self.assertAlmostEqual(c.several["s3"], sum(want) / 3 ** .5)
        self.assertAlmostEqual(c.after["s3"], f.mean() / f.std() * 12 ** .5); self.assertEqual(c.bases["s3"], sum(w >= 2 for w in want)); self.assertEqual(c.win["s3"], f.mean() > 0)

    def test_a_missing_base_leaves_the_sum_and_the_root(self):
        t = world(2); t["P0"] = t["P0"].loc[1990 * 12 - 10:]; c = B.cell("P0", t, 1990 * 12)
        self.assertTrue(c.before.isna().all()); self.assertTrue(np.allclose(c.several, (c.own + c.elsewhere) / 2 ** .5))
        self.assertIsNone(B.cell("P0", t, 2016 * 12 + 60))

    def test_the_words(self):
        good, w = B.published(world(3, .25), range(1985, 2016, 3)); self.assertEqual(w, "SEVERAL BEAT ONE", good)
        self.assertEqual(B.published(world(4, 0), range(1985, 2016, 3))[1], "UNDECIDED")


class Ours(unittest.TestCase):
    def folder(self, tells, outside, seed=5):
        r = np.random.default_rng(seed); d = Path(tempfile.mkdtemp()); n = 110; a = pd.DataFrame(r.integers(0, 2, (n, 7)), columns=B.OUTSIDE + B.INSIDE); a.insert(0, "page", [f"R{i}" for i in range(n)])
        pd.concat([a, a[:15]]).to_csv(d / "answers.csv", index=False); s = a[B.OUTSIDE].sum(axis=1) * outside + a[B.INSIDE].sum(axis=1) * tells
        pd.DataFrame({"page": a.page, "t": s + r.normal(0, 1, n), "group": [f"g{i // 3}" for i in range(n)]})[:100].to_csv(d / "outcomes.csv", index=False); return d

    def test_the_words(self):
        self.assertEqual(B.ours(self.folder(1, 1), 200)[1], {"B": "THE COUNT TELLS", "C": "OUTSIDE BASES ADD"}); w = B.ours(self.folder(1, 0), 200)[1]; self.assertEqual((w["B"], w["C"]), ("THE COUNT TELLS", "UNDECIDED"))
        self.assertEqual(B.ours(self.folder(-1, -1), 200)[1]["B"], "THE COUNT MISLEADS"); self.assertGreaterEqual(sum(B.ours(self.folder(0, 0, k), 200)[1]["B"] == "UNDECIDED" for k in range(6)), 4)     # one chance in ten of a word without any link, by design

    def test_live_pages_get_a_chance_that_rises_with_the_count(self):
        live = B.ours(self.folder(1, 1), 200)[2].sort_values("count"); self.assertEqual(len(live), 10); self.assertTrue((live.chance.diff().dropna() >= 0).all()); self.assertTrue(live.chance.between(0, 1).all())

    def test_two_readers_count_for_their_mean(self):
        d = Path(tempfile.mkdtemp()); pd.DataFrame([["R1"] + [1] * 7, ["R1"] + [0] * 7, ["R2"] + [1] * 7], columns=["page"] + B.OUTSIDE + B.INSIDE).to_csv(d / "answers.csv", index=False)
        self.assertEqual(B.pages(d)["count"].to_dict(), {"R1": 3.5, "R2": 7.0})

    def test_a_partial_link(self):
        x = pd.Series(range(50)); self.assertAlmostEqual(B.link(x, x ** 3), 1); r = np.random.default_rng(1); g = pd.Series(r.normal(size=4000)); self.assertLess(abs(B.link(g + r.normal(size=4000), g + r.normal(size=4000), g)), .05)


if __name__ == "__main__":
    unittest.main()
