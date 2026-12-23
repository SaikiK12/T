import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from scripts import measure_euro_shares as eu
from scripts import measure_skill_pay as sk
from scripts import run_newest_free as nf


class Contests(unittest.TestCase):
    def test_pool_by_squares(self):
        got = sk.shares([30, 40, -5, 1], 1000)                       # 900 / 2500 and 1600 / 2500; 1 / 2501 of 1000 is under 50
        self.assertTrue(np.allclose(got, [360, 640, 0, 0]))
        self.assertEqual(sk.shares([-1, -2], 1000), [0, 0])
        self.assertEqual(sum(s > 0 for s in sk.shares([30, 20, 9, 8, 7, 6, 5, 4], 1000)), 3)     # 64 / 1445 of 1000 is 44: it and the rest drop out

    def test_one_more_dilutes(self):
        row = lambda s, site=False, out=False: dict(s=s, site=site, out=out)
        rows = [row(30), row(40), row(500, site=True), row(500, out=True)]
        self.assertAlmostEqual(sk.one_more(rows, 50, 1000), 1000 * 2500 / 5000)       # the site's robot and the excluded one take nothing
        self.assertEqual(sk.one_more(rows, -3, 1000), 0)


class NewestFree(unittest.TestCase):
    def test_newest_version_only(self):
        s = {"v42_example_preds": {700: ("2023-11-01", .01), 760: ("2024-02-01", .5)},
             "v43_lgbm_cyrus20": {700: ("2023-11-01", .9), 760: ("2024-02-01", .02)},
             "v43_lgbm_teager20": {760: ("2024-02-01", .04)}}
        got = nf.newest(s)
        self.assertEqual([(n, v, a, k) for n, v, a, _, k in got], [(700, "Rain", 3, 1), (760, "Midnight", 18, 2)])
        self.assertTrue(np.allclose([r[3] for r in got], [.01, .03]))
        self.assertEqual(nf.newest(s, 1), [(760, "Teager", 63, None, 0)])         # the version before: no score here, and it says so

    def test_before_the_first_day_nothing(self):
        self.assertEqual(nf.newest({"v42_example_preds": {600: ("2023-10-20", .01)}}), [])

    def test_error_by_blocks(self):
        self.assertAlmostEqual(nf.error(np.repeat([1., 3., 1., 3.], 40)), np.std([1, 3, 1, 3], ddof=1) / 2)

    def test_words(self):
        self.assertEqual(nf.word(.004, .001), "EARLY PAYS")
        self.assertEqual(nf.word(-.002, .001), "NOT WORTH COPYING")
        self.assertEqual(nf.word(.002, .001), "OPEN")

    def test_score_as_paid(self):
        row = lambda n, sub="x": dict(roundNumber=n, roundOpenTime="2026-01-01T00:00:00Z", submissionId=sub,
                                      submissionScores=[dict(displayName="mmc", value=.1), dict(displayName="mmc60", value=.2)])
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "newest_free.json").write_text(json.dumps({"m": [row(1342), row(1343), row(1344, None), row(1363)]}))
            self.assertEqual(nf.load(Path(d)), {"m": {1342: ("2026-01-01", .1), 1343: ("2026-01-01", .2)}})


class EuroShares(unittest.TestCase):
    def test_tax_on_gains_only(self):
        self.assertTrue(np.allclose(eu.after_tax(np.array([1.5, 0.8, 1.0]), 0.186), [1.407, 0.8, 1.0]))

    def test_costs_by_day(self):
        v = eu.after_costs(pd.Series(np.ones(367)), 0.0365)
        self.assertAlmostEqual(v.iloc[366], np.exp(-0.0365 * 366 / 365.25))

    def test_fall(self):
        v = pd.Series([1, 2, 1, 1.5, 2.1], pd.date_range("2020-01-01", periods=5))
        deep, top, low, back = eu.fall(v)
        self.assertEqual((deep, top.day, low.day, back.day), (0.5, 2, 3, 5))

    def test_windows(self):
        days = pd.date_range("2020-01-31", "2022-03-31")
        v = pd.Series(np.linspace(1, 2, len(days)), days)
        g, l = eu.windows(v, pd.Series(1.0, days), 1, 0.0)
        self.assertEqual(len(g), 15)                                  # starts from January 2020 to March 2021
        self.assertAlmostEqual(g[0], v["2021-01-31"] / v["2020-01-31"])


if __name__ == "__main__":
    unittest.main()
