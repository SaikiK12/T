"""Known-answer tests for lab/revhl.py (Hyperliquid leaderboard captures, window pnl, window rules). Hand-computed."""
import unittest

import numpy as np
import pandas as pd

from lab import revhl


def _row(addr, av, pnl, vlm, month_pnl=0.0):
    return {"ethAddress": addr, "accountValue": str(av), "displayName": None, "prize": 0,
            "windowPerformances": [["day", {"pnl": "0.0", "roi": "0.0", "vlm": "0.0"}],
                                   ["month", {"pnl": str(month_pnl), "roi": "0.0", "vlm": "0.0"}],
                                   ["allTime", {"pnl": str(pnl), "roi": "0.5", "vlm": str(vlm)}]]}


class TestRevHL(unittest.TestCase):
    def test_capture_rows_units_and_case(self):
        obj = {"leaderboardRows": [_row("0xABCdef", "1234.5", "-100.25", "1e6", 7.5)]}
        df = revhl.capture_rows(obj)
        self.assertEqual(df.address[0], "0xabcdef")
        self.assertAlmostEqual(df.account_value[0], 1234.5)
        self.assertAlmostEqual(df.allTime_pnl[0], -100.25)
        self.assertAlmostEqual(df.allTime_vlm[0], 1_000_000.0)
        self.assertAlmostEqual(df.month_pnl[0], 7.5)
        self.assertNotIn("week_pnl", df.columns)          # a window absent from every row is dropped
        self.assertNotIn("perpAllTime_pnl", df.columns)
        self.assertAlmostEqual(df.pnl_cum[0], -100.25)    # no perp fields: the cumulative basis is allTime

    def test_cumulative_basis_uses_perp_alltime_when_present(self):
        # 2025-01-26 layout: allTime = perp + spot (pnl 900, vlm 5000), perpAllTime = perp only (pnl 600, vlm 3000)
        r = _row("0xa", 1000, 900, 5000)
        r["windowPerformances"].append(["perpAllTime", {"pnl": "600", "roi": "0.1", "vlm": "3000"}])
        df = revhl.capture_rows({"leaderboardRows": [r, _row("0xb", 10, 7, 1)]})
        self.assertAlmostEqual(df.pnl_cum[0], 600.0)
        self.assertAlmostEqual(df.vlm_cum[0], 3000.0)
        self.assertAlmostEqual(df.pnl_cum[1], 7.0)          # a row without perp fields falls back to allTime

    def test_window_pnl_sign_and_missing(self):
        # A: allTime pnl 100 -> 250 gives +150; B: 50 -> -30 gives -80; C absent at the start: missing, not zero
        a = revhl.capture_rows({"leaderboardRows": [_row("0xa", 1000, 100, 10), _row("0xb", 500, 50, 20)]})
        b = revhl.capture_rows({"leaderboardRows": [_row("0xa", 1300, 250, 40), _row("0xb", 400, -30, 20),
                                                    _row("0xc", 10, 5, 1)]})
        a.insert(1, "ts", "20250101000000")
        b.insert(1, "ts", "20250111000000")
        long = pd.concat([a, b], ignore_index=True)
        wt = revhl.window_table(long, "20250101000000", "20250111000000", ["20250101000000", "20250111000000"])
        wt = wt.set_index("address")
        self.assertAlmostEqual(wt.loc["0xa", "window_pnl"], 150.0)
        self.assertAlmostEqual(wt.loc["0xb", "window_pnl"], -80.0)
        self.assertTrue(np.isnan(wt.loc["0xc", "window_pnl"]))
        self.assertAlmostEqual(wt.loc["0xa", "window_vlm"], 30.0)
        self.assertAlmostEqual(wt.loc["0xa", "v_end"], 1300.0)
        self.assertEqual(int(wt.loc["0xc", "nodes_present"]), 1)
        sub = revhl.subperiods(long, ["20250101000000", "20250111000000"]).set_index("address")
        self.assertAlmostEqual(sub.loc["0xa", "pnl"], 150.0)
        self.assertAlmostEqual(sub.loc["0xa", "days"], 10.0)
        self.assertFalse(bool(sub.loc["0xc", "present_a"]))
        self.assertTrue(np.isnan(sub.loc["0xc", "pnl"]))

    def test_nodes_keep_last_of_each_cluster(self):
        ts = ["20260702134311", "20260702134635", "20260702134636", "20260703095529",   # chained gaps < 24 h
              "20260914015043", "20260914031920", "20260627082610"]
        self.assertEqual(revhl.nodes(ts), ["20260627082610", "20260703095529", "20260914031920"])
        # exactly 24 h apart: two clusters
        self.assertEqual(revhl.nodes(["20250101000000", "20250102000000"]), ["20250101000000", "20250102000000"])

    def test_midpoint_capture(self):
        # span 2025-01-01 .. 2025-01-31, midpoint 2025-01-16 00:00: 01-14 is 2 days away, 01-19 is 3 days away
        ts = ["20250101000000", "20250114000000", "20250119000000", "20250131000000"]
        self.assertEqual(revhl.midpoint_capture(ts), "20250114000000")
        self.assertEqual(revhl.ts_epoch("20261001000000"), 1790812800)


if __name__ == "__main__":
    unittest.main()
