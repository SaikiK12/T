"""Known-answer tests for passive_hl_touch_fwd (R892) on mocked Hyperliquid responses: one snapshot per coin and hour on
both sides, the $1,000 walk, fill and no-fill, signs, the evaluation timing, the daily mean and the sequential
decision. No network."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from lab import kraken
from lab.stats import newey_west_t
from scripts import forward_passive_hl_touch as ft

H, M5, M1 = ft.H_MS, ft.M5_MS, 60_000
T0 = kraken.iso_ms("2026-12-24T01:41:30Z")
UNI = [("X", "kX"), ("Y", "Y"), ("E", "E")]


def level(px, sz):
    return {"px": str(px), "sz": str(sz), "n": 1}


BOOKS = {"kX": {"coin": "kX", "levels": [[level(99.9, 50)], [level(100.1, 5), level(100.3, 100)]]},
         "Y": {"coin": "Y", "levels": [[level(99.9, 1e6)], [level(100.1, 1e6)]]},
         "E": {"coin": "E", "levels": [[], []]}}


def candle(t, interval, o, h, lo, c, v):
    return {"t": t, "T": t + (M5 if interval == "5m" else M1) - 1, "s": "c", "i": interval, "o": str(o),
            "c": str(c), "h": str(h), "l": str(lo), "v": str(v), "n": 3}


def hl_candles(coin, interval, start, end):
    """kX trades through its bid 99.9 at 15 min and is at 99.0 from 30 min (its ask 100.1 never trades through).
    Y stays at 100.0 inside 99.95-100.05 (a candle opening before the snapshot, and one with no volume, would fill but
    never count) and trades through its bid 99.9 at 3 h."""
    out = []
    if interval == "5m":
        out.append(candle(T0 - 60_000, "5m", 100, 101, 98, 100, 9))              # opens before t: never counted
        for i in range(80):
            t = T0 + 30_000 + i * M5
            lo, hi, c, v = 99.95, 100.05, 100.0, 4.0
            if coin == "kX":
                if i == 3:
                    lo = 99.85                                                   # strictly through 99.9
                if i >= 6:
                    lo, hi, c = 98.9, 99.1, 99.0
            if coin == "Y":
                if i == 5:
                    hi, lo, v = 100.5, 99.5, 0.0                                 # through both, but no volume
                if i == 36:
                    lo = 99.8                                                    # through the bid, at 3 h
            out.append(candle(t, "5m", c, hi, lo, c, v))
    else:
        for k in range(400):
            out.append(candle(T0 + 30_000 + k * M1, "1m", 99.0 if coin == "kX" and k >= 30 else 100.0, 100, 99,
                              100, 1))
    return [x for x in out if start - M5 <= x["t"] <= end]


def fake_json(url, body=None, tries=5):
    assert url == kraken.HL
    if body["type"] == "l2Book":
        if body["coin"] == "BAD":
            raise RuntimeError("down")
        return BOOKS[body["coin"]]
    assert body["type"] == "candleSnapshot"
    r = body["req"]
    assert isinstance(r["startTime"], int) and isinstance(r["endTime"], int)
    return [] if r["coin"] == "NOC" else hl_candles(r["coin"], r["interval"], r["startTime"], r["endTime"])


class Recorder(unittest.TestCase):
    def setUp(self):
        for obj, name in ((ft.r882, "PAUSE_S"), (ft, "CANDLE_PAUSE_S")):
            p = mock.patch.object(obj, name, 0.0)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(kraken, "_json", fake_json)
        p.start()
        self.addCleanup(p.stop)

    def test_snapshot_walk_and_once_per_hour(self):
        with tempfile.TemporaryDirectory() as tmp:
            lane = Path(tmp)
            self.assertEqual(ft.snapshot(UNI + [("B", "BAD")], now_ms=T0, lane=lane), 4)   # E empty, B failed
            self.assertEqual(ft.snapshot(UNI, now_ms=T0 + 60_000, lane=lane), 0)           # same UTC hour
            self.assertEqual(ft.snapshot(UNI, now_ms=T0 + H, lane=lane), 4)                # next hour
            f = lane / "journal" / "snapshots" / "2026-12-24.csv"
            rows = ft.r514._rows(f)
            self.assertEqual(len(rows), 8)
            s = {(r["coin"], r["side"]): r for r in rows if int(r["snap_ms"]) == T0}
            self.assertEqual(set(s), {("X", "buy"), ("X", "sell"), ("Y", "buy"), ("Y", "sell")})
            self.assertEqual(s[("X", "buy")]["symbol"], "kX")
            self.assertAlmostEqual(float(s[("X", "buy")]["mid"]), 100.0)
            # buy walk: $500.5 at 100.1 (5 units), then $499.5 at 100.3: average 100.1998, 19.98 bp above the mid
            avg = 1000 / (5 + 499.5 / 100.3)
            self.assertAlmostEqual(float(s[("X", "buy")]["walk_1000_bp"]), (avg / 100 - 1) * 1e4, places=3)
            self.assertAlmostEqual(float(s[("X", "buy")]["walk_1000_bp"]), 19.98, places=2)
            self.assertAlmostEqual(float(s[("X", "sell")]["walk_1000_bp"]), 10.0, places=3)  # all at 99.9
            self.assertEqual((s[("X", "sell")]["bid"], s[("X", "sell")]["ask"]), ("99.9", "100.1"))

    def test_fill_no_fill_signs_and_timing(self):
        with tempfile.TemporaryDirectory() as tmp:
            lane = Path(tmp)
            ft.snapshot(UNI, now_ms=T0, lane=lane)
            self.assertEqual(ft.evaluate(now_ms=T0 + H + 4 * 60_000, lane=lane), 0)      # not H + 5 min yet
            self.assertEqual(ft.evaluate(now_ms=T0 + H + M5, lane=lane), 4)              # H = 1 h, 4 sides
            self.assertEqual(ft.evaluate(now_ms=T0 + 2 * H, lane=lane), 0)               # once only
            self.assertEqual(ft.evaluate(now_ms=T0 + 6 * H + M5, lane=lane), 4)          # H = 6 h
            ev = {(r["coin"], r["side"], r["h"]): r for r in
                  ft.r514._rows(lane / "journal" / "evaluations" / "2026-12-24.csv")}
            xb = ev[("X", "buy", "1")]
            self.assertEqual((xb["filled"], xb["px_src"]), ("true", "fill"))
            self.assertAlmostEqual(float(xb["passive_bp"]), -10.0 + 1.5, places=3)       # half-spread back + maker
            self.assertAlmostEqual(float(xb["taker_bp"]), 19.98 + 4.5, places=2)
            self.assertAlmostEqual(float(xb["saving_bp"]), 19.98 + 4.5 + 8.5, places=2)
            xs = ev[("X", "sell", "1")]
            self.assertEqual((xs["filled"], xs["px_src"]), ("false", "1m"))
            self.assertAlmostEqual(float(xs["passive_bp"]), 100.0 + 10.0 + 4.5, places=3)  # sold 1% lower, taker
            self.assertAlmostEqual(float(xs["saving_bp"]), -100.0, places=3)
            for side in ("buy", "sell"):                                                  # no print through: 0
                self.assertEqual(ev[("Y", side, "1")]["filled"], "false")
                self.assertAlmostEqual(float(ev[("Y", side, "1")]["saving_bp"]), 0.0, places=6)
            self.assertEqual(ev[("Y", "buy", "6")]["filled"], "true")                     # through at 3 h
            self.assertAlmostEqual(float(ev[("Y", "buy", "6")]["saving_bp"]), 10.0 + 4.5 + 8.5, places=3)
            self.assertEqual(ev[("Y", "sell", "6")]["filled"], "false")
            g = ft.daily(lane, 1, now_ms=T0 + 5 * 86_400_000).set_index("day")
            self.assertAlmostEqual(g.loc["2026-12-24", "mean_saving_bp"], (32.98 - 100.0) / 4, places=2)
            self.assertAlmostEqual(g.loc["2026-12-24", "fill_rate"], 0.25)
            self.assertEqual((g.loc["2026-12-24", "leg_sides"], g.loc["2026-12-24", "hours"]), (4, 1))
            self.assertFalse(g.loc["2026-12-24", "scored"])                               # 1 hour < 6

    def test_no_candles_and_age_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            lane = Path(tmp)
            ft.snapshot([("N", "NOC")], books=lambda s: ([[99.9, 1e6]], [[100.1, 1e6]]), now_ms=T0, lane=lane)
            self.assertEqual(ft.evaluate(now_ms=T0 + 7 * H, lane=lane), 0)               # nothing returned
            self.assertFalse((lane / "journal" / "evaluations").exists())
            ft.snapshot(UNI, now_ms=T0, lane=lane)
            self.assertEqual(ft.evaluate(now_ms=T0 + ft.MAX_AGE_MS + 1, lane=lane), 0)   # older than 3 days


class Read(unittest.TestCase):
    def test_daily_mean_hours_and_final(self):
        with tempfile.TemporaryDirectory() as tmp:
            lane = Path(tmp)
            recs = []
            for k in range(6):                                                           # 6 hours on 12-24
                for side, sv, fl in (("buy", 4.0 + k, "true"), ("sell", -2.0, "false")):
                    recs.append({"snap_ms": T0 + k * H, "coin": "X", "symbol": "kX", "side": side, "h": 1,
                                 "filled": fl, "passive_bp": "0", "taker_bp": "0", "saving_bp": f"{sv:.4f}",
                                 "px_src": "fill", "eval_utc": "x"})
            recs.append(dict(recs[0], h=6, saving_bp="99"))                              # H = 6 h: not in H = 1
            ft.r514._append("evaluations/2026-12-24.csv", ft.EVAL_COLS, recs, lane)
            g = ft.daily(lane, 1, now_ms=T0 + 4 * 86_400_000).set_index("day")
            # buy savings 4..9 (mean 6.5), sell -2: day mean (6 x 6.5 - 12) / 12 = 2.25
            self.assertAlmostEqual(g.loc["2026-12-24", "mean_saving_bp"], 2.25)
            self.assertAlmostEqual(g.loc["2026-12-24", "fill_rate"], 0.5)
            self.assertEqual((g.loc["2026-12-24", "leg_sides"], g.loc["2026-12-24", "hours"]), (12, 6))
            self.assertTrue(g.loc["2026-12-24", "scored"])
            early = ft.daily(lane, 1, now_ms=T0 + 2 * 86_400_000).set_index("day")
            self.assertFalse(early.loc["2026-12-24", "scored"])                          # not final yet
            rep = ft.read(lane, 1, now_ms=T0 + 4 * 86_400_000)
            self.assertEqual((rep["scored_days"], rep["verdict"], rep["fill_rate"]), (1, "RUNNING", 0.5))

    def test_sequential_decision(self):
        self.assertEqual(ft.decision(np.full(29, 5.0))[0], "RUNNING")
        up = 5.0 + np.tile([1.0, -1.0, 0.5, -0.5], 10)[:30]
        verdict, day, mu, t = ft.decision(up)
        self.assertEqual((verdict, day), ("PASS", 30))
        self.assertAlmostEqual(mu, up.mean())
        self.assertAlmostEqual(t, newey_west_t(up, 5)[2])
        self.assertGreaterEqual(t, ft.BAR)
        zero = np.tile([1.0, -1.0], 15)                                                   # mean exactly 0
        self.assertEqual(ft.decision(zero)[:2], ("FAIL", 30))
        # 7 days at +11 then 7 at -9: every prefix mean > 0 but NW t < 3.55, so FAIL at 90 and not before
        wave = np.tile(np.r_[np.full(7, 11.0), np.full(7, -9.0)], 7)[:95]
        for d in range(30, 91):
            _, m, tt = newey_west_t(wave[:d], 5)
            self.assertTrue(m > 0 and tt < ft.BAR)
        self.assertEqual(ft.decision(wave[:89])[0], "RUNNING")
        self.assertEqual(ft.decision(wave)[:2], ("FAIL", 90))
        late = np.r_[wave[:40], np.full(50, 30.0)]                                         # passes after day 30
        verdict, day, _, _ = ft.decision(late)
        self.assertEqual(verdict, "PASS")
        self.assertGreater(day, 30)

    def test_constants_match_the_power_run_and_reuse(self):
        power = json.loads((ft.LANE / "power.json").read_text())
        self.assertEqual(ft.BAR, power["bar"])
        self.assertEqual((ft.FIRST_DAY, ft.LAST_DAY, ft.NW_LAG, ft.MIN_HOURS), (30, 90, 5, 6))
        self.assertEqual(ft.HORIZONS_H, (1, 6))
        self.assertEqual((ft.r882.MAKER_BP, ft.r882.TAKER_BP), (1.5, 4.5))                # tier 0, R882's record
        self.assertEqual(len(ft.universe()), 39)
        self.assertEqual(pd.read_csv(ft.UNIVERSE).set_index("key").loc["NEIRO", "hyperliquid"], "kNEIRO")


if __name__ == "__main__":
    unittest.main()
