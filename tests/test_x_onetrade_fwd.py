"""Known-answer tests for x_onetrade_fwd_v1 (R922): units and signs, the design rates, the frozen T1 rule, the fetch and
read guards, and the read end to end on a synthetic window (the pattern of tests/test_x_shortsel.py)."""
import json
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
import onetrade_fwd_fetch as F  # noqa: E402
import run_x_onetrade_fwd as R  # noqa: E402

DAY, H = R.DAY, R.H


class Units(unittest.TestCase):
    def test_design_rates_by_hand(self):
        # One Trading: r = 1.04^(1/2190) - 1 per 4 h (2190 = 365 x 1440 / 240), six a day -> 1.07455 bp/day
        self.assertAlmostEqual(R.R_PERIOD, 1.04 ** (1 / 2190) - 1, places=15)
        self.assertAlmostEqual(6 * R.R_PERIOD * 1e4, 1.0745497, places=6)
        # Hyperliquid: 0.01% per 8 h = 1.25e-5 per hour, 24 a day -> 3.0 bp/day; the design gap -1.92545 bp/day
        self.assertAlmostEqual(24 * R.HL_FLOOR_H * 1e4, 3.0, places=12)
        self.assertAlmostEqual(R.DESIGN_GAP_BP, 1.0745497 - 3.0, places=6)

    def test_costs_per_leg_side(self):
        # tier-0 taker 20 bp on One Trading and 4.5 bp on Hyperliquid: 12.25 bp per leg-side at 1x
        self.assertEqual(R.COSTS_BP, {"1x": 12.25, "2x": 24.5, "3x": 36.75})

    def test_daily_funding_and_gap_sign(self):
        # six 4-h One Trading settlements of r on day 1 and 24 HL floor settlements (stamps 50 ms after the hour)
        t_ot = [4 * h * H for h in range(1, 7)]
        f, n = R.daily_bp(t_ot, [R.R_PERIOD] * 6, 0, 3)
        self.assertAlmostEqual(f[1], 6 * R.R_PERIOD * 1e4, places=12)
        self.assertEqual(int(n[1]), 6)
        t_hl = [h * H + 50 for h in range(1, 25)]
        g, m = R.daily_bp(t_hl, [R.HL_FLOOR_H] * 24, 0, 3)
        self.assertAlmostEqual(g[1], 3.0, places=12)
        d = R.gap([f[1], f[1]], [6, 5], [3.0, 3.0], [24, 24])
        self.assertAlmostEqual(d[0], R.DESIGN_GAP_BP, places=9)  # One Trading below HL: long OT / short HL earns
        self.assertTrue(math.isnan(d[1]))                          # 5 of 6 settlements: not a full day

    def test_net_formula(self):
        # gross +10 bp of one leg's notional, a pair entered (2 legs) at 24.5 bp, K 3: (10 - 49) / 6 = -6.5 bp/day
        rows = pd.DataFrame({"gross": [0.001], "legs": [2.0]})
        self.assertAlmostEqual(float(R.net_bp(rows, 3, 24.5).iloc[0]), -6.5)

    def test_week_t_by_hand(self):
        # 8 days Mon 2026-01-05..Mon 01-12: week sums of deviations -3.5, +3.5 -> SE sqrt(24.5 x 2) / 8 = 0.875
        m, se, t, g = R.week_t(np.arange(1, 9), pd.date_range("2026-01-05", periods=8, freq="D"))
        self.assertAlmostEqual(m, 4.5)
        self.assertAlmostEqual(se, 0.875)
        self.assertEqual(g, 2)

    def test_share(self):
        self.assertAlmostEqual(R.share(1.0, 4.0), 0.25)
        self.assertTrue(math.isnan(R.share(1.0, -2.0)))


class Decision(unittest.TestCase):
    def test_t1_rule(self):
        self.assertEqual(R.decide_t1(0.5, 2.1, 2.0, 150, 8), "PASS")
        self.assertEqual(R.decide_t1(0.5, 2.1, 1.99, 150, 8), "FAIL")     # both t values must reach 2
        self.assertEqual(R.decide_t1(0.5, 1.9, 3.0, 150, 8), "FAIL")
        self.assertEqual(R.decide_t1(-0.1, 3.0, 3.0, 150, 8), "FAIL")
        self.assertEqual(R.decide_t1(0.5, 3.0, 3.0, 119, 8), "INCONCLUSIVE")
        self.assertEqual(R.decide_t1(0.5, 3.0, 3.0, 150, 4), "INCONCLUSIVE")


class Guards(unittest.TestCase):
    def test_window_constants(self):
        self.assertEqual(R.START_MS, 1798070400000)                 # 2026-12-24 00:00 UTC, the day after the freeze
        self.assertEqual((R.END_MS - R.START_MS) // DAY, 188)       # intervals 2026-12-24 .. 2027-06-29
        self.assertEqual(R.READ_FROM_MS, R.END_MS + H)              # 2027-06-30T01:00Z
        b = R.bounds()
        self.assertEqual(b["ot"], (R.START_MS + 1000, R.END_MS))
        self.assertEqual(b["hl_candles"][1], R.END_MS - DAY)        # the last candle opens 06-29 and closes 06-30

    def test_fetch_refuses_before_date_and_after_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                F.guard(now_ms=R.READ_FROM_MS - 1, res=Path(tmp))
            self.assertEqual(F.guard(now_ms=R.READ_FROM_MS, res=Path(tmp)), R.READ_FROM_MS)
            (Path(tmp) / ".read_started").write_text("1\n")
            with self.assertRaises(SystemExit):
                F.guard(now_ms=R.READ_FROM_MS, res=Path(tmp))
        with self.assertRaises(SystemExit):                         # this host's clock is in 2026
            F.guard()

    def test_page_bounds(self):
        lo, hi = R.bounds()["ot"]
        inside = json.dumps({"funding_rates": [{"time": str(lo)}, {"time": str(hi)}], "cursor": "x"}).encode()
        self.assertEqual(F.ot_page_ok(inside, lo, hi), (True, 2, "x"))
        before = json.dumps({"funding_rates": [{"time": str(lo - 1000)}], "cursor": None}).encode()
        self.assertFalse(F.ot_page_ok(before, lo, hi)[0])
        iso = json.dumps({"funding_rates": [{"timestamp": "2027-06-30T04:00:00Z"}], "cursor": None}).encode()
        self.assertFalse(F.ot_page_ok(iso, lo, hi)[0])
        rows, dropped = F.keep_inside([{"time": lo - 1}, {"time": lo}, {"time": hi + 1}], "time", lo, hi)
        self.assertEqual((len(rows), dropped), (1, 2))


def _path(nd, seed=7):
    """P[d], the close of day d on both venues (a random walk; P[0] unused: neither venue closes at t0)."""
    rng = np.random.default_rng(seed)
    return 100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.02, nd)))


def _write_window(root, t0, nd, ot_rate, hl_rate, coins):
    """A synthetic fetched window: the same closes on both venues (the price part is 0), constant funding.
    One Trading's mark at each settlement of day d is P[d]; Hyperliquid's candle opened on day i closes at P[i + 1]."""
    raw, P = Path(root) / "raw", _path(nd)
    for c in coins:
        ot = [{"instrument_code": f"{c}_USD_P", "funding_rate": repr(ot_rate[c]),
               "mark_price": repr(float(P[-(-i // 6)])), "time": str(t0 + 4 * H * i), "timestamp": ""}
              for i in range(1, 6 * (nd - 1) + 1)]
        (raw / "ot_frh").mkdir(parents=True, exist_ok=True)
        (raw / "ot_frh" / f"{c}_USD_P_p000.json").write_text(json.dumps({"funding_rates": ot, "cursor": None}))
        hf = [{"coin": c, "fundingRate": repr(hl_rate[c]), "premium": "0", "time": t0 + H * i + 37}
              for i in range(1, 24 * (nd - 1) + 1)]
        (raw / "hl_funding").mkdir(parents=True, exist_ok=True)
        (raw / "hl_funding" / f"{c}.json").write_text(json.dumps(hf))
        cand = [{"t": t0 + DAY * i, "T": t0 + DAY * (i + 1) - 1, "s": c, "i": "1d", "o": repr(float(P[i + 1])),
                 "c": repr(float(P[i + 1])), "h": repr(float(P[i + 1])), "l": repr(float(P[i + 1])), "v": "1000",
                 "n": 10} for i in range(0, nd - 1)]
        (raw / "hl_candles").mkdir(parents=True, exist_ok=True)
        (raw / "hl_candles" / f"{c}.json").write_text(json.dumps(cand))
    (Path(root) / "fetch_done.json").write_text("{}\n")
    return P


class ForwardRead(unittest.TestCase):
    """Synthetic window of nd - 1 = 40 intervals from t0 = 2026-12-24, three coins, the same closes P[d] on both venues.
    One Trading pays exactly the design rate r on A and B, and 0 on C; Hyperliquid pays its floor on A and C and
    twice the floor on B. Daily gaps: A -1.92545, B -4.92545, C -3.0 bp/day.
    The book (K 1 for the test): candidates need 14 days of funding and 20 fresh return pairs; HL's first fresh close
    is day 1 (its first candle opens at t0), One Trading's day 0 (the settlement at t0 + 4 h ... t0 + 24 h belongs to
    day 1, so its first fresh close is day 1 too): returns pair from day 2, the 20th pair is day 21 -> w0 = 21.
    All three spreads pass 5%/yr (A 7.03, C 10.95, B 17.98%/yr); with K 1 the widest, B, is held long OT / short HL
    from day 21 to the end: intervals 21..39 = 19 days, 4 leg-sides (entry + closing legs on the last row). The price
    part is 0 (same closes); lab.xfund_v3 weights day d's settled funding by P[d] / P[21] (the legs' value against the
    entry notional), so the funding is W x 4.92545 bp with W = sum_{d=21..39} P[d] / P[21].
    Net per capital at cost c: (W x 4.92545 - 4 c) / 2 / 19 bp/day. Design part: W x 1.92545 bp, share 0.39092."""

    def test_known_answer(self):
        t0, nd = R.START_MS, 41
        end = t0 + (nd - 1) * DAY
        coins = ["A", "B", "C"]
        ot = {"A": R.R_PERIOD, "B": R.R_PERIOD, "C": 0.0}
        hl = {"A": R.HL_FLOOR_H, "B": 2 * R.HL_FLOOR_H, "C": R.HL_FLOOR_H}
        with tempfile.TemporaryDirectory() as tmp:
            data, out = Path(tmp) / "data", Path(tmp) / "res"
            P = _write_window(data, t0, nd, ot, hl, coins)
            W = float(sum(P[d] / P[21] for d in range(21, 40)))
            kw = dict(data=data, out=out, coins=coins, k=1, t0=t0, end=end, read_from=end + H, min_days=10,
                      min_coins=2, check_prereg=False)
            with self.assertRaises(SystemExit):                  # refuses before the read date
                R.read(now_ms=end + H - 1, **kw)
            self.assertFalse((out / ".read_started").exists())
            res = R.read(now_ms=end + H, **kw)
            gB = 6 * R.R_PERIOD * 1e4 - 48 * R.HL_FLOOR_H * 1e4
            self.assertAlmostEqual(res["gap"]["per_coin_mean_bp"]["A"], R.DESIGN_GAP_BP, places=9)
            self.assertAlmostEqual(res["gap"]["per_coin_mean_bp"]["B"], gB, places=9)
            self.assertAlmostEqual(res["gap"]["per_coin_mean_bp"]["C"], -3.0, places=9)
            self.assertAlmostEqual(res["gap"]["G_bp_day"], (R.DESIGN_GAP_BP + gB - 3.0) / 3, places=9)
            self.assertEqual(res["gap"]["days"], 40)
            self.assertEqual(res["book"]["w0"], "2027-01-14")
            self.assertEqual(res["book"]["scored_days"], 19)
            self.assertEqual(res["book"]["trades"], 1)
            for name, c in R.COSTS_BP.items():
                want = (W * -gB - 4 * c) / 2 / 19
                self.assertAlmostEqual(res["book"]["cells"][name]["net_bp_day"], want, places=9)
            self.assertAlmostEqual(res["T1"]["excess_2x_bp_day"], (W * -gB - 4 * 24.5) / 38 - 1.13, places=9)
            self.assertAlmostEqual(res["T2"]["design_share"], -R.DESIGN_GAP_BP / -gB, places=9)
            self.assertAlmostEqual(res["T2"]["design_funding_bp_capital_day"], W * -R.DESIGN_GAP_BP / 2 / 19, places=9)
            self.assertAlmostEqual(res["T2"]["design_share"], 0.390919, places=6)
            self.assertIn(res["T1"]["verdict"], ("PASS", "FAIL"))
            self.assertTrue((out / "read.json").exists() and (out / ".read_started").exists())
            with self.assertRaises(SystemExit):                  # read once
                R.read(now_ms=end + H, **kw)

    def test_row_outside_window_is_refused(self):
        t0, nd = R.START_MS, 41
        end = t0 + (nd - 1) * DAY
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            _write_window(data, t0, nd, {"A": 0.0}, {"A": 0.0}, ["A"])
            p = data / "raw" / "ot_frh" / "A_USD_P_p000.json"
            d = json.loads(p.read_text())
            d["funding_rates"].append(dict(d["funding_rates"][0], time=str(t0)))   # the settlement at t0
            p.write_text(json.dumps(d))
            with self.assertRaises(RuntimeError):
                R.read(data=data, out=Path(tmp) / "res", now_ms=end + H, coins=["A"], k=1, t0=t0, end=end,
                       read_from=end + H, min_days=10, min_coins=1, check_prereg=False)


if __name__ == "__main__":
    unittest.main()
