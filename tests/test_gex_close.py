"""Tests for scripts/run_gex_close.py (R539): the previous-day GEX alignment, the day table, the Newey-West slope and
the decision rules. Synthetic data only."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import run_gex_close as G  # noqa: E402


class Align(unittest.TestCase):
    def test_previous_day_gex(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "g.csv"
            pd.DataFrame({"date": ["2022-01-03", "2022-01-04", "2022-01-05"], "price": [1, 2, 3], "dix": [0.4] * 3,
                          "gex": [-1e9, 2e9, 3e9]}).to_csv(p, index=False)
            gp = G.gex_prev(p)
        self.assertTrue(np.isnan(gp.iloc[0]))
        self.assertEqual(gp[pd.Timestamp("2022-01-04")], -1e9)   # day d uses d-1's GEX
        self.assertEqual(gp[pd.Timestamp("2022-01-05")], 2e9)

    def test_days_table(self):
        idx = ["2022-01-03", "2022-01-04", "2022-01-05"]
        wide = pd.DataFrame({"close10": [100.0, 101, 99], "close15": [100.0, 102, 98], "close16": [100.0, 103, 97],
                             "inst10": [1] * 3, "inst15": [1] * 3, "inst16": [1] * 3},
                            index=pd.Index(pd.to_datetime(idx).date))
        gp = pd.Series([np.nan, -1.0, 1.0], index=pd.to_datetime(idx))
        d = G.days(wide, gp)
        self.assertEqual(len(d), 2)
        r = d.loc[pd.Timestamp("2022-01-04")]
        self.assertAlmostEqual(r.x, np.log(102 / 100) * 100)
        self.assertAlmostEqual(r.y, np.log(103 / 102) * 1e4)
        self.assertTrue(r.neg)
        self.assertAlmostEqual(r.net1, r.y - 1.0)                # s = +1, 1 bp cost
        self.assertFalse(d.loc[pd.Timestamp("2022-01-05")].neg)


class Stats(unittest.TestCase):
    def test_slope(self):
        rng = np.random.default_rng(0)
        x = rng.normal(0, 1, 3000)
        y = 5 * x + rng.normal(0, 30, 3000)
        r = G.nw_ols(y, x)
        self.assertAlmostEqual(r["slope"], 5, delta=1.5)
        self.assertGreater(r["t"], 3)
        self.assertLess(r["corr_lo"], r["corr"])

    def test_rules(self):
        neg = {"t": 2.5, "slope": 5.0, "corr": 0.2, "corr_lo": 0.05, "corr_hi": 0.35}
        pos = {"slope": 1.0}
        mon = {"net1": {"nw_t": 3.0}, "net2": {"mean_bp": 1.0}, "halves_1bp": [1.0, 2.0]}
        v = G.decide(neg, pos, {"corr": 0.15}, mon)
        self.assertEqual(v, {"T1": "CONFIRMED", "T2": "PASS", "T1m": "UNDECIDED"})
        v = G.decide({**neg, "t": 1.0, "corr_hi": 0.05}, pos, {"corr": 0.2}, {**mon, "halves_1bp": [1.0, -1.0]})
        self.assertEqual(v, {"T1": "NULL", "T2": "FAIL", "T1m": "DECAYED"})
        v = G.decide({**neg, "t": -2.5}, pos, {"corr": -0.1}, mon)
        self.assertEqual(v["T1"], "REVERSED")
        self.assertEqual(v["T1m"], "NO_BASELINE")


if __name__ == "__main__":
    unittest.main()
