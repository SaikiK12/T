import unittest

import numpy as np
import pandas as pd

from scripts import check_gap_ext_post as c


class Post(unittest.TestCase):
    def test_day_sets_flag_missing_and_nan(self):
        idx = pd.date_range("2026-09-25", "2026-09-30")
        ref = pd.DataFrame({"a+b": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6], "c+d": [np.nan, 0.1, 0.1, 0.1, 0.1, 0.1]}, index=idx)
        run = ref.copy()
        self.assertTrue(all(v == {"only_r525": 0, "only_run": 0, "nan_on_r525_days": 0}
                            for v in c.day_set_gaps(run, ref).values()))
        run.loc["2026-09-27", "a+b"] = np.nan
        run.loc["2026-09-25", "c+d"] = 0.2
        g = c.day_set_gaps(run, ref)
        self.assertEqual(g["a+b"]["only_r525"], 1)
        self.assertEqual(g["a+b"]["nan_on_r525_days"], 1)
        self.assertEqual(g["c+d"]["only_run"], 1)

    def test_ten_pair_drops_seen_pairs(self):
        idx = pd.date_range("2026-10-01", "2026-11-16")
        n = len(idx)
        run = pd.DataFrame({"kraken+hyperliquid": np.full(n, 0.01), "deribit+hyperliquid": np.full(n, 0.01),
                            "kraken+gate": np.full(n, -0.001) + np.linspace(0, 1e-5, n)}, index=idx)
        t = c.ten_pair(run)
        self.assertEqual(t["pairs"], ["kraken+gate"])
        self.assertLess(t["ann_pct"], 0)
        self.assertEqual(t["verdict_if_decided"], "FADED")


if __name__ == "__main__":
    unittest.main()
