"""Tests for scripts/run_xyz_div_premium.py (R537): atom detection, the trading-day calendar, the window mean and the
verdict thresholds. Synthetic data only."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from scripts import run_xyz_div_premium as X  # noqa: E402

H = X.H


def ms(s):
    return int(pd.Timestamp(s, tz="UTC").value // 1_000_000)


class Atoms(unittest.TestCase):
    def test_second_row_within_a_minute_and_negative(self):
        fr = pd.DataFrame({"t": [ms("2026-05-20 23:00"), ms("2026-05-21 00:00"), ms("2026-05-21 00:00") + 6,
                                 ms("2026-05-21 01:00")], "rate": [0.0, 0.0, -0.002179, 0.0]})
        self.assertEqual(X.atoms(fr), [(ms("2026-05-21 00:00") + 6, -0.002179)])

    def test_cap_switch_rows_are_not_atoms(self):
        fr = pd.DataFrame({"t": [ms("2026-05-21 00:00"), ms("2026-05-21 01:00")], "rate": [-0.004, -0.004]})
        self.assertEqual(X.atoms(fr), [])


class Calendar(unittest.TestCase):
    def test_monday_ex_uses_friday(self):
        self.assertEqual(X.prev_trading_day("2026-08-10").strftime("%Y-%m-%d"), "2026-08-07")

    def test_juneteenth_is_skipped(self):
        self.assertEqual(X.prev_trading_day("2026-06-22").strftime("%Y-%m-%d"), "2026-06-18")

    def test_labor_day_is_not_a_trading_day(self):
        self.assertFalse(X.is_trading_day("2026-09-07"))


class Window(unittest.TestCase):
    def test_day_mean_needs_all_four_hours_and_tolerates_jitter(self):
        day = "2026-06-03"
        t = [ms(f"{day} {h:02d}:00") + 71 for h in X.W_HOURS]
        by_hour = X.hour_index(pd.DataFrame({"t": t, "premium": [-1e-3, -2e-3, -3e-3, -4e-3]}))
        self.assertAlmostEqual(X.day_mean(by_hour, day), -2.5e-3)
        by_hour = X.hour_index(pd.DataFrame({"t": t[:3], "premium": [-1e-3, -2e-3, -3e-3]}))
        self.assertTrue(np.isnan(X.day_mean(by_hour, day)))

    def test_priced_event_reads_near_one(self):
        ex = "2026-06-04"
        rows = []
        for d in pd.date_range("2026-04-20", "2026-06-03", freq="D"):
            p = -0.001 if d.strftime("%Y-%m-%d") == "2026-06-03" else 0.0
            rows += [(ms(f"{d:%Y-%m-%d} {h:02d}:00"), p) for h in X.W_HOURS]
        by_hour = X.hour_index(pd.DataFrame(rows, columns=["t", "premium"]))
        r = X.event_row("NVDA", ms(f"{ex} 00:00"), -0.001, by_hour)
        self.assertTrue(r["usable"])
        self.assertAlmostEqual(r["r"], 1.0)


class Verdict(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(X.verdict([0.6] * 8)[0], "PRICED")
        self.assertEqual(X.verdict([0.1] * 8)[0], "NOT_PRICED")
        self.assertEqual(X.verdict([0.4] * 8)[0], "INCONCLUSIVE")
        self.assertEqual(X.verdict([0.9] * 7)[0], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
