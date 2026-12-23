"""Known-answer tests for scripts/run_x_shortsel.py (R877 x_shortsel_v1): slot scaling, week-clustered t, the net
formula, the volume match, T2's decision rule, and the forward read end to end on a synthetic root."""
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_shortsel as s  # noqa: E402

DAY, H = s.DAY, s.H


class TestPure(unittest.TestCase):
    def test_k_slots(self):
        # R275's density 20 per 111 coins, rounded half up, at least one slot
        self.assertEqual([s.k_slots(n) for n in (111, 106, 81, 25, 11, 3, 1)], [20, 19, 15, 5, 2, 1, 1])

    def test_week_t_by_hand(self):
        # Mon 2026-01-05 .. Mon 2026-01-12: week 1 holds 1..7, week 2 holds 8; mean 4.5
        # week sums of deviations -3.5 and +3.5 -> 24.5 x G/(G-1) = 49 -> sqrt 7 / n 8 = 0.875; t = 4.5 / 0.875
        d = pd.date_range("2026-01-05", periods=8, freq="D")
        m, se, t, g = s.week_t(np.arange(1, 9), d)
        self.assertAlmostEqual(m, 4.5)
        self.assertAlmostEqual(se, 0.875)
        self.assertAlmostEqual(t, 4.5 / 0.875)
        self.assertEqual(g, 2)

    def test_net_formula_units_and_sign(self):
        # gross +10 bp of one leg's notional, one pair entered (2 legs) at 7 bp, K = 1: (10 - 14) / 2 = -2 bp/day
        rows = pd.DataFrame({"gross": [0.001], "legs": [2.0], "held": [1]})
        self.assertAlmostEqual(float(s.net_bp(rows, 1, 7e-4).iloc[0]), -2.0)
        self.assertAlmostEqual(s.per_position_bp(rows, 7e-4), -2.0)
        # K = 4 slots, the same pair: the capital is 8 legs, so -0.5 bp/day of book capital
        self.assertAlmostEqual(float(s.net_bp(rows, 4, 7e-4).iloc[0]), -0.5)

    def test_t2_rule(self):
        self.assertEqual(s.t2_decide(1.0, 2.0, 0.1), "PASS")
        self.assertEqual(s.t2_decide(1.0, 1.99, 0.1), "FAIL")
        self.assertEqual(s.t2_decide(1.0, 3.0, -0.1), "FAIL")
        self.assertEqual(s.t2_decide(-1.0, 3.0, 1.0), "FAIL")

    def test_match_without_replacement(self):
        lv = {"a": 1.0, "b": 3.0, "x": 1.1, "y": 2.9, "z": 5.0, "w": float("nan")}
        self.assertEqual(s.match_controls(["a", "b"], ["x", "y", "z", "w"], lv), {"a": "x", "b": "y"})
        self.assertEqual(s.match_controls(["a", "b"], ["x"], lv), {"a": "x"})


def _write(path, df):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)


class TestForwardRead(unittest.TestCase):
    """Three coins, identical prices on both venues (the price part is 0), constant funding: Kraken pays 2e-5/h on A,
    1e-5/h on B, 0 on C; Hyperliquid 0. The only_k set is {A}; K = n for the test.
    Days 2026-10-01..2026-10-30 (30 intervals), 14 bp per leg, entry legs on day 1 and closing legs on the last day.
    - only_k (K 1): (30 x 4.8 bp - 14 x 4) / 2 / 30 = 1.46667 bp/day
    - all (K 3): A and B enter (C's spread is 0 < 5%/yr): (30 x 7.2 - 14 x 8) / 6 / 30 = 0.57778 bp/day
    - difference 0.88889 bp/day"""

    def test_known_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            arch, fwd, out = Path(tmp) / "arch", Path(tmp) / "fwd", Path(tmp) / "out"
            cut, warm, last = s.ms("2026-10-01"), s.ms("2026-08-15"), "2026-10-31"
            end = s.ms(last)
            days = np.arange(warm, end, DAY)
            rng = np.random.default_rng(1)
            table = pd.DataFrame({"key": ["A", "B", "C"], "kraken": ["PF_AUSD", "PF_BUSD", "PF_CUSD"],
                                  "hyperliquid": ["A", "B", "C"]})
            rates = {"A": 2e-5, "B": 1e-5, "C": 0.0}
            hours = np.arange(warm, end + H, H)
            for _, r in table.iterrows():
                close = 10 * np.exp(np.cumsum(rng.normal(0, 0.02, len(days))))
                bars = pd.DataFrame({"t": days, "close": close, "volume": 1.0})
                for v, sym, rate in (("kraken", r["kraken"], rates[r["key"]]), ("hyperliquid", r["hyperliquid"], 0.0)):
                    f = pd.DataFrame({"t": hours, "rate": rate})
                    _write(arch / v / "bars" / f"{sym}.parquet", bars[bars["t"] < cut])
                    _write(arch / v / "funding" / f"{sym}.parquet", f[f["t"] < cut])
                    _write(fwd / v / "prices" / f"{sym}.parquet", bars[bars["t"] >= cut])
                    _write(fwd / v / "funding" / f"{sym}.parquet", f[f["t"] >= cut])
            with self.assertRaises(SystemExit):        # refuses before the read date
                s.forward(fwd, now_ms=end, arch=arch, out_dir=out, table=table, only_k=["PF_AUSD"],
                          k_fn=lambda n: n, last_day=last, warm=warm, check_prereg=False)
            res = s.forward(fwd, now_ms=end + H, arch=arch, out_dir=out / "2", table=table, only_k=["PF_AUSD"],
                            k_fn=lambda n: n, last_day=last, warm=warm, check_prereg=False)
            self.assertEqual(res["days"], 30)
            self.assertEqual((res["first_day"], res["last_day"]), ("2026-10-01", "2026-10-30"))
            c = res["cells"]["2x"]
            self.assertAlmostEqual(c["only_k"][0], (30 * 4.8 - 14 * 4) / 2 / 30, places=9)
            self.assertAlmostEqual(c["all"][0], (30 * 7.2 - 14 * 8) / 6 / 30, places=9)
            self.assertAlmostEqual(c["diff"][0], (30 * 4.8 - 56) / 60 - (30 * 7.2 - 112) / 180, places=9)
            self.assertIn(res["T2"], ("PASS", "FAIL"))
            # T2b: |D| is 4.8 (A, only_k), 2.4 (B), 0 (C) bp/day in October: b = 4.8 - (2.4 + 0) / 2 = 3.6
            self.assertAlmostEqual(res["T2b_absD"]["b"], 3.6, places=9)
            self.assertEqual(res["T2b_absD"]["n"], 3)
            with self.assertRaises(SystemExit):        # read once
                s.forward(fwd, now_ms=end + H, arch=arch, out_dir=out / "2", table=table, only_k=["PF_AUSD"],
                          k_fn=lambda n: n, last_day=last, warm=warm, check_prereg=False)


if __name__ == "__main__":
    unittest.main()
