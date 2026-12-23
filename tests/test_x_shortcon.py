"""Known-answer tests for x_shortcon_v1 (R895, SHORTCON): treatment coding, units, MDE, winsorizing, DiD."""
import math
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_shortcon as s  # noqa: E402


class TestShortcon(unittest.TestCase):
    def test_canon_kraken_codes(self):
        self.assertEqual(s.canon("XBT"), "BTC")
        self.assertEqual(s.canon("xdg"), "DOGE")
        self.assertEqual(s.canon("ETH"), "ETH")
        # PF_ symbols: strip "PF_" and the "USD" quote
        self.assertEqual(s.canon("PF_XBTUSD"[3:-3]), "BTC")
        self.assertEqual(s.canon("PF_WUSD"[3:-3]), "W")

    def test_days_and_months(self):
        # 2026-01-15 00:00 UTC = 1768435200 s = day 20468
        self.assertEqual(s.mid_day("2026-01"), 20468)
        self.assertEqual(s.day_of("2026-02-09"), 20493)
        self.assertEqual(s.month_of(20468), "2026-01")
        self.assertEqual(list(s.month_of(np.array([20454, 20482]))), ["2026-01", "2026-01"])
        self.assertEqual(s.CUT_DAY, 20727)                      # 2026-10-01

    def test_daily_funding_units(self):
        # 24 hourly rates of 0.0001 (1 bp an hour) paid by longs sum to 24 bp/day of notional
        self.assertAlmostEqual(1e4 * sum([0.0001] * 24), 24.0)

    def test_mde_known_answer(self):
        # z = 1.959964 + 0.841621 = 2.801585; sd_y 6, sd_x 0.3, n 100 -> 2.801585 * 6 / (0.3 * 10) = 5.60317
        self.assertAlmostEqual(s.mde(6.0, 0.3, 100), 5.60317, places=4)

    def test_wins_bounds(self):
        d = pd.DataFrame({"month": ["2026-01"] * 101 + ["2025-12"], "D_raw": list(range(101)) + [1e6]})
        lo, hi = s.wins_bounds(d)                               # December row excluded from the quantiles
        self.assertAlmostEqual(lo, 1.0)
        self.assertAlmostEqual(hi, 99.0)

    def test_margin_snapshots(self):
        tmp = Path(self.id().replace(".", "_") + ".csv")
        rows = [{"source": "wayback:20251113042623", "wsname": f"C{i}/USD", "leverage_sell": "2" if i < 3 else ""}
                for i in range(600)]
        rows += [{"source": "wayback:20260506150319", "wsname": "Z/USD", "leverage_sell": "2"}]        # partial
        rows += [{"source": "live", "wsname": f"C{i}/USD", "leverage_sell": "2" if i < 4 else ""} for i in range(600)]
        rows += [{"source": "live", "wsname": "XDG/USD", "leverage_sell": "2;3"}]
        pd.DataFrame(rows).to_csv(tmp, index=False)
        try:
            snaps, live = s.margin_snapshots(tmp)
        finally:
            tmp.unlink()
        self.assertEqual(list(snaps), [s.day_of("2025-11-13")])  # the 1-row capture is not a snapshot
        self.assertEqual(snaps[s.day_of("2025-11-13")], {"C0", "C1", "C2"})
        self.assertIn("DOGE", live)
        self.assertEqual(len(live), 5)

    def test_did_known_answer(self):
        # treated coin A: D = 0 for 60 days then 10; controls B..F: 0 then 2 -> DiD = 10 - 2 = 8
        days = range(1000, 1120)
        w = pd.DataFrame({c: [0.0] * 60 + [v] * 60 for c, v in
                          [("A", 10.0), ("B", 2.0), ("C", 2.0), ("D", 2.0), ("E", 2.0), ("F", 2.0), ("G", 50.0)]},
                         index=list(days))
        vol = pd.DataFrame({"A": 10.0, "B": 10.1, "C": 9.9, "D": 10.2, "E": 9.8, "F": 10.3, "G": 20.0},
                           index=list(days))
        x, near = s.did(w, vol, "A", 1060, set())
        self.assertAlmostEqual(x, 8.0)
        self.assertNotIn("G", near)                             # farthest by volume is not matched
        x2, near2 = s.did(w, vol, "A", 1060, {"B"})            # excluded control (treatment change in window)
        self.assertNotIn("B", near2)
        self.assertIn("G", near2)
        self.assertAlmostEqual(x2, 10.0 - (2 * 4 + 50) / 5)


if __name__ == "__main__":
    unittest.main()
