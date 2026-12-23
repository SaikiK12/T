"""Known-answer tests for x_euperps_v1 (R878): units, signs, masks, persistence and the frozen T2 verdict."""
import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import euperps_fetch as F  # noqa: E402
import run_x_euperps as R  # noqa: E402

DAY = 86_400_000


class Units(unittest.TestCase):
    def test_bitstamp_three_settlements_to_bp_per_day(self):
        # three 8-hour settlements of 0.000092 (0.92 bp each) settled in (day 1 - 1, day 1] -> 2.76 bp/day on day 1
        t0 = 0
        t = [8 * 3_600_000, 16 * 3_600_000, 24 * 3_600_000]
        f, n = R.daily_bp(t, [0.000092] * 3, t0, 3)
        self.assertAlmostEqual(f[1], 2.76, places=9)
        self.assertEqual(int(n[1]), 3)
        self.assertEqual(int(n[2]), 0)

    def test_hyperliquid_floor_is_three_bp_per_day(self):
        # Hyperliquid's interest floor 0.01%/8h = 0.0000125 per hour; 24 settlements -> 3.0 bp/day
        t = [h * 3_600_000 + 17 for h in range(1, 25)]       # ms jitter as in the pool
        f, n = R.daily_bp(t, [0.0000125] * 24, 0, 3)
        self.assertAlmostEqual(f[1], 3.0, places=9)
        self.assertEqual(int(n[1]), 24)

    def test_gap_sign_and_full_day_mask(self):
        # venue 2.76, HL 3.00 -> D = -0.24 (venue below HL: long the venue, short HL earns +0.24 bp/day)
        d = R.gap([2.76, 2.76], [3, 2], [3.0, 3.0], [24, 24], 3, 24)
        self.assertAlmostEqual(d[0], -0.24, places=12)
        self.assertTrue(math.isnan(d[1]))                    # Bitstamp settled 2 of 3: not a full day

    def test_k_slots(self):
        self.assertEqual(R.k_slots(14), 3)                   # 20 x 14 / 111 = 2.52 -> floor of 3
        self.assertEqual(R.k_slots(111), 20)
        self.assertEqual(R.k_slots(50), 9)                   # 9.009


class Persistence(unittest.TestCase):
    def test_sign_runs(self):
        x = [1, 2, -1, -3, -2, np.nan, 4, 0, 5, 6]
        self.assertEqual(R.sign_runs(x), [2, 3, 1, 2])

    def test_ar1(self):
        x = np.array([1.0, -1.0] * 20)
        self.assertAlmostEqual(R.ar1(x), -1.0, places=12)
        self.assertTrue(math.isnan(R.ar1([1.0, 2.0, 3.0])))

    def test_day_mean_series(self):
        p = np.array([[1.0, np.nan, 3.0], [3.0, np.nan, np.nan]])
        m = R.day_mean_series(p)
        self.assertEqual(m[0], 2.0)
        self.assertTrue(math.isnan(m[1]))
        self.assertEqual(m[2], 3.0)


class Decision(unittest.TestCase):
    def test_confirmed(self):
        self.assertEqual(R.decide_t2(-1.5, -4.0, -1, 2.0, 3.0, 4.0), "CONFIRMED")

    def test_wrong_sign_is_not_a_gap(self):
        self.assertEqual(R.decide_t2(1.5, 4.0, -1, 0.5, 1.0, 2.0), "NULL")

    def test_partial_gap_with_positive_book(self):
        self.assertEqual(R.decide_t2(-1.2, -3.0, -1, 0.4, 1.1, 2.0), "PARTIAL")

    def test_small_gap_book_passes_partial(self):
        self.assertEqual(R.decide_t2(-0.6, -3.0, -1, 2.0, 2.6, 3.0), "PARTIAL")

    def test_inconclusive_when_venue_stops_serving(self):
        self.assertEqual(R.decide_t2(-1.5, -4.0, -1, 2.0, 3.0, 4.0, n_days=179), "INCONCLUSIVE")
        self.assertEqual(R.decide_t2(-1.5, -4.0, -1, 2.0, 3.0, 4.0, n_days=180), "CONFIRMED")

    def test_null_when_one_x_loses(self):
        self.assertEqual(R.decide_t2(-1.5, -4.0, -1, 2.0, 3.0, -0.1), "NULL")


class FetchGuard(unittest.TestCase):
    def test_row_at_cut_blocks_storage(self):
        ok, info = F._stamps_before_cut(json.dumps({"funding_rate_history": [
            {"timestamp": str(F.CUT_S - 1)}, {"timestamp": str(F.CUT_S)}]}).encode(), "funding_rate_history",
            "timestamp", 1.0)
        self.assertFalse(ok)
        ok, info = F._stamps_before_cut(json.dumps({"funding_rate_history": [
            {"timestamp": str(F.CUT_S - 1)}]}).encode(), "funding_rate_history", "timestamp", 1.0)
        self.assertTrue(ok)
        self.assertEqual(info["max_ts"], F.CUT_S - 1)

    def test_onetrading_ms_stamps(self):
        ok, _ = F._ot_check(json.dumps({"funding_rates": [{"time": str(F.CUT_S * 1000)}], "cursor": None}).encode())
        self.assertFalse(ok)
        ok, _ = F._ot_check(json.dumps({"funding_rates": [{"time": str(F.CUT_S * 1000 - 1)}]}).encode())
        self.assertTrue(ok)

    def test_read_refuses_before_date(self):
        self.assertGreater(R.READ_FROM.timestamp(), 1798000000)   # 2027-07-01 is after this host's 2026-12-23
        self.assertEqual(R.FWD_END - R.FWD_T0, 273 * DAY)


if __name__ == "__main__":
    unittest.main()
