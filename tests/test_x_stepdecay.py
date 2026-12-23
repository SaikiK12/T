"""Known-answer tests for lab/stepdecay.py and scripts/run_x_stepdecay.py (R923 x_stepdecay_v1): Newey-West by hand,
the break model on a known step, the fall decomposition, the STEP rule, the placebo rank, the decay share, T2's rule,
the monthly half-life, and the forward read end to end on a synthetic root with hand-computed nets."""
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
from lab import stepdecay as sd  # noqa: E402
import run_x_stepdecay as r  # noqa: E402

DAY, H = r.DAY, r.H


def _step_series(n=200, e=120, a=10.0, b=-0.01, c=-3.0, d=0.0):
    day = np.arange(n)
    noise = 0.1 * np.where(day % 2 == 0, 1.0, -1.0)          # deterministic, mean zero over pairs of days
    p = (day >= e).astype(float)
    return a + b * day + c * p + d * (day - e) * p + noise, day


class TestPure(unittest.TestCase):
    def test_newey_west_by_hand(self):
        # mean of 1..4 = 2.5; residuals -1.5 -0.5 0.5 1.5; sum u^2 = 5; (X'X)^-1 = 1/4
        # lag 0: V = 5 / 16; lag 1 adds (1 - 1/2) x 2 x (0.75 - 0.25 + 0.75) = 1.25 -> V = 6.25 / 16
        y, X = np.array([1.0, 2.0, 3.0, 4.0]), np.ones((4, 1))
        b, V0 = sd.nw_ols(y, X, 0)
        self.assertAlmostEqual(float(b[0]), 2.5)
        self.assertAlmostEqual(float(V0[0, 0]), 5 / 16)
        _, V1 = sd.nw_ols(y, X, 1)
        self.assertAlmostEqual(float(V1[0, 0]), 6.25 / 16)

    def test_its_recovers_a_known_step(self):
        y, day = _step_series()
        f = sd.its_fit(y, day, 120, lag=5)
        self.assertAlmostEqual(f["c"], -3.0, places=1)           # the +-0.1 noise is not exactly orthogonal
        self.assertAlmostEqual(f["b"], -0.01, places=3)
        self.assertAlmostEqual(f["d"], 0.0, places=3)
        self.assertLess(f["t_c"], -2.0)
        self.assertEqual((f["n_pre"], f["n_post"]), (120, 80))
        g = sd.its_fit(y, day, 120, lag=5, donut=13)              # the donut drops days 120..132
        self.assertEqual(g["n"], 187)
        self.assertAlmostEqual(g["c"], -3.0, places=1)

    def test_fall_parts_and_classify(self):
        fit = {"b": -0.01, "c": -3.0, "d": 0.002, "t_c": -5.0, "t_d": 0.5, "t_b": -3.0}
        f = sd.fall_parts(fit, 0, 243, 140)
        self.assertAlmostEqual(f["pre_trend"], 2.43)
        self.assertAlmostEqual(f["level_shift"], 3.0)
        self.assertAlmostEqual(f["slope_change"], -0.002 * 103)
        self.assertAlmostEqual(f["fitted_fall"], 2.43 + 3.0 - 0.206)
        self.assertEqual(sd.classify(fit, 0.05, f), "STEP")
        self.assertEqual(sd.classify(fit, 0.20, f), "SMOOTH")       # placebo fails, the pre-trend is negative
        big_trend = dict(fit, b=-0.02)                              # trend extrapolated 4.86 > the 3.0 step
        self.assertEqual(sd.classify(big_trend, 0.05, sd.fall_parts(big_trend, 0, 243, 140)), "SMOOTH")
        steeper = dict(fit, t_d=-2.5)
        self.assertEqual(sd.classify(steeper, 0.05, f), "SMOOTH")
        up = {"b": 0.0, "c": 2.0, "d": 0.0, "t_c": 3.0, "t_d": 0.0, "t_b": 0.0}
        self.assertEqual(sd.classify(up, 0.9, sd.fall_parts(up, 0, 243, 140)), "STEP_UP")
        # calibrated SEs: c / 2.0 = -1.5 > -2 -> not a step any more; the pre-trend t -0.01 / 0.004 = -2.5 -> SMOOTH
        cal = {"b": 0.004, "c": 2.0, "d": 0.01}
        self.assertEqual(sd.calibrated_t(fit, cal), {"b": -2.5, "c": -1.5, "d": 0.2})
        self.assertEqual(sd.classify(fit, 0.05, f, se_cal=cal), "SMOOTH")
        self.assertEqual(sd.classify(fit, 0.05, f, se_cal=dict(cal, c=1.0)), "STEP")
        self.assertEqual(sd.t1_verdict("STEP", "STEP", "NONE"), "STEP_FORMULA")
        self.assertEqual(sd.t1_verdict("STEP", "STEP", "STEP"), "STEP_MARKET")
        self.assertEqual(sd.t1_verdict("STEP", "SMOOTH", "NONE"), "STEP_GAP_ONLY")
        self.assertEqual(sd.t1_verdict("SMOOTH", "STEP", "NONE"), "NOT_STEP")

    def test_placebo_ranks_a_real_step_first(self):
        y, day = _step_series(n=240, e=120, b=0.0, c=-3.0)
        p = sd.placebo(y, day, 120, lag=5, min_gap=30, min_side=30)
        # placebo dates 30..90 and 150..210 (|E' - E| >= 30, >= 30 days a side): 61 + 61 = 122; the event ranks first
        self.assertEqual(p["n_placebo"], 122)
        self.assertEqual(p["rank_most_negative"], 1)
        self.assertAlmostEqual(p["p_one_sided"], 1 / 123)

    def test_decay_share_by_hand(self):
        self.assertAlmostEqual(sd.decay_share([0], [10], 10), 0.5)
        # half-life 1 day: post mean (1 + 0.5) / 2 = 0.75, forward mean (0.25 + 0.125) / 2 = 0.1875 -> 0.25
        self.assertAlmostEqual(sd.decay_share([0, 1], [2, 3], 1), 0.25)
        s, n_post, n_fwd = r.frozen_decay_share()
        self.assertEqual((n_post, n_fwd), (120, 272))
        self.assertTrue(0.45 < s < 0.55)

    def test_t2_rule(self):
        self.assertAlmostEqual(sd.t2_threshold(0.5), 0.75)
        self.assertEqual(sd.t2_decide(3.75, 5.0, 0.5), "PASS")
        self.assertEqual(sd.t2_decide(3.74, 5.0, 0.5), "FAIL")
        self.assertEqual(sd.t2_decide(9.0, 0.0, 0.5), "UNDECIDABLE")

    def test_monthly_half_life(self):
        h = sd.monthly_half_life([8.0, 4.0, 2.0, 1.0])
        self.assertAlmostEqual(h["lambda"], math.log(2.0))
        self.assertAlmostEqual(h["half_life_months"], 1.0)
        h2 = sd.monthly_half_life([8.0, -1.0, 2.0, 1.0])          # month 1 left out: points (0,8) (2,2) (3,1)
        self.assertEqual(h2["nonpositive"], 1)
        self.assertAlmostEqual(h2["lambda"], math.log(2.0))


def _write(path, df):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)


class TestForwardRead(unittest.TestCase):
    """Three pairs, identical prices on both venues (the price part is 0), constant funding: Kraken pays 2e-5/h on A,
    1e-5/h on B, 0 on C; Hyperliquid 0. K = 3. Days 2026-10-01..2026-10-30 (30 intervals): A and B enter on day 1
    (C's spread 0 < 5%/yr) and close on the last day: 8 leg-sides. Gross 30 x (4.8 + 2.4) = 216 bp.
    - 14 bp: (216 - 14 x 8) / (2 x 3) / 30 = 0.57778 bp/day; 7 bp: (216 - 56) / 180 = 0.88889; 21 bp: 0.26667
    - N_post 0.6, s_decay 0.5: threshold 0.75 x 0.6 = 0.45 <= 0.5778 -> PASS; N_post 1.0: 0.75 > 0.5778 -> FAIL"""

    def _root(self, tmp):
        arch, fwd = Path(tmp) / "arch", Path(tmp) / "fwd"
        cut, warm, end = r.ms("2026-10-01"), r.ms("2026-08-15"), r.ms("2026-10-31")
        days = np.arange(warm, end, DAY)
        rng = np.random.default_rng(1)
        table = pd.DataFrame({"key": ["A", "B", "C"], "kraken": ["PF_AUSD", "PF_BUSD", "PF_CUSD"],
                              "hyperliquid": ["A", "B", "C"]})
        rates = {"A": 2e-5, "B": 1e-5, "C": 0.0}
        hours = np.arange(warm, end + H, H)
        for _, row in table.iterrows():
            close = 10 * np.exp(np.cumsum(rng.normal(0, 0.02, len(days))))
            bars = pd.DataFrame({"t": days, "close": close, "volume": 1.0})
            for v, sym, rate in (("kraken", row["kraken"], rates[row["key"]]), ("hyperliquid", row["hyperliquid"], 0.0)):
                f = pd.DataFrame({"t": hours, "rate": rate})
                _write(arch / v / "bars" / f"{sym}.parquet", bars[bars["t"] < cut])
                _write(arch / v / "funding" / f"{sym}.parquet", f[f["t"] < cut])
                _write(fwd / v / "prices" / f"{sym}.parquet", bars[bars["t"] >= cut])
                _write(fwd / v / "funding" / f"{sym}.parquet", f[f["t"] >= cut])
        return arch, fwd, table, end, warm

    def test_known_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            arch, fwd, table, end, warm = self._root(tmp)
            out = Path(tmp) / "out"
            kw = dict(arch=arch, table=table, k=3, last_day="2026-10-31", warm=warm, s_decay=0.5, check_prereg=False)
            with self.assertRaises(SystemExit):                    # refuses before the read date
                r.forward(fwd, now_ms=end, out_dir=out / "1", n_post=0.6, **kw)
            res = r.forward(fwd, now_ms=end + H, out_dir=out / "2", n_post=0.6, **kw)
            self.assertEqual(res["days"], 30)
            self.assertEqual((res["first_day"], res["last_day"]), ("2026-10-01", "2026-10-30"))
            self.assertAlmostEqual(res["cells"]["2x"]["mean"], (216 - 112) / 180, places=9)
            self.assertAlmostEqual(res["cells"]["1x"]["mean"], (216 - 56) / 180, places=9)
            self.assertAlmostEqual(res["cells"]["3x"]["mean"], (216 - 168) / 180, places=9)
            self.assertAlmostEqual(res["threshold_bp_day"], 0.45, places=12)
            self.assertEqual(res["T2"], "PASS")
            self.assertFalse(res["label_full_hold"])
            with self.assertRaises(SystemExit):                    # read once
                r.forward(fwd, now_ms=end + H, out_dir=out / "2", n_post=0.6, **kw)
            res2 = r.forward(fwd, now_ms=end + H, out_dir=out / "3", n_post=1.0, **kw)
            self.assertEqual(res2["T2"], "FAIL")
            self.assertAlmostEqual(res2["share_realised"], (216 - 112) / 180, places=9)


if __name__ == "__main__":
    unittest.main()
