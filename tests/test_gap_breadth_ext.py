import unittest

import numpy as np
import pandas as pd

from scripts import fetch_gap_ext as f
from scripts import run_gap_breadth_ext as r


class Merge(unittest.TestCase):
    def test_held_row_wins_and_end_cuts(self):
        held = pd.DataFrame({"t": [1, 2, 3], "rate": [0.1, 0.2, 0.3]})
        new = pd.DataFrame({"t": [3, 4, 5], "rate": [9.0, 0.4, 0.5]})
        m = f.merge(held, new, end_ms=5)
        self.assertEqual(m.t.tolist(), [1, 2, 3, 4])
        self.assertEqual(m.rate.tolist(), [0.1, 0.2, 0.3, 0.4])

    def test_missing_sides(self):
        new = pd.DataFrame({"t": [2, 1], "rate": [0.2, 0.1]})
        self.assertEqual(f.merge(None, new, end_ms=10).t.tolist(), [1, 2])
        self.assertTrue(f.merge(None, None).empty)

    def test_needed_pairs_other_design(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.csv")
            pd.DataFrame({"key": ["A", "B", "C"], "binance": ["AU", "BU", ""], "gate": ["", "", ""],
                          "hyperliquid": ["", "", "C"], "mexc": ["", "", ""], "kucoin": ["", "", ""],
                          "kraken": ["PF_A", "", ""], "bitfinex": ["", "", "C"], "deribit": ["", "", ""]}).to_csv(p, index=False)
            self.assertEqual(f.needed("binance", p), ["AU"])
            self.assertEqual(f.needed("bitfinex", p), ["C"])


class Decide(unittest.TestCase):
    def test_verdicts(self):
        self.assertEqual(r.verdict({"days": 5}), "UNREADABLE")
        self.assertEqual(r.verdict({"days": 47, "ann_pct": -0.1, "nw_t": -0.2}), "FADED")
        self.assertEqual(r.verdict({"days": 47, "ann_pct": 3.0, "nw_t": 0.9}), "WEAK")
        self.assertEqual(r.verdict({"days": 47, "ann_pct": 3.0, "nw_t": 1.0}), "HOLDS")

    def test_reproduction_gaps_stop_at_last_day(self):
        idx = pd.date_range("2026-09-27", "2026-09-30")
        ref = pd.DataFrame({"a+b": [0.1, 0.2, 0.3, 0.4]}, index=idx)
        s = pd.Series([0.1, 0.2, 0.3, 9.0], index=idx)
        g = r.reproduction_gaps({"a+b": s}, ref)
        self.assertEqual(g["a+b"]["days"], 3)
        self.assertEqual(g["a+b"]["max_gap"], 0.0)

    def test_window_stats(self):
        x = np.full(40, 0.0002) + np.random.default_rng(0).normal(0, 0.0001, 40)
        s = r.window_stats(x)
        self.assertAlmostEqual(s["ann_pct"], x.mean() * 36500)
        self.assertGreater(s["nw_t"], 3)


if __name__ == "__main__":
    unittest.main()
