"""Known-answer tests for passive_hl_fwd (R882) on mocked Hyperliquid responses: sides, `late`, the $1,000 walk, fill
and no-fill, the taker fallback's price, and signs. No network."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from lab import kraken
from scripts import forward_passive_hl as fp

H, M5, M1 = fp.H_MS, fp.M5_MS, fp.M1_MS
RUN = "2026-12-24T01:17:00Z"
T_RUN = kraken.iso_ms(RUN)
T0 = T_RUN + 60_000                                   # the snapshot, one minute after the ticket's run


def source(root, tickets):
    lane = root / "lane"
    (lane / "journal").mkdir(parents=True)
    pd.DataFrame([{"run": t["run"], "day": t["run"][:10], "book": "A", "kind": "ontime", "exits": 0, "entries": 1,
                   "held": 1, "ready": "{}"} for t in tickets]).drop_duplicates().to_csv(
        lane / "journal" / "decisions.csv", index=False)
    pd.DataFrame([{"run": t["run"], "day": t["run"][:10], "book": "A", "action": t["action"], "coin": t["coin"],
                   "long": t["long"], "short": t["short"], "spread_ann": "1", "forced": "false", "kind": "ontime",
                   "close_long": "1", "close_short": "1", "fill_long": "", "fill_short": ""} for t in tickets]).to_csv(
        lane / "journal" / "tickets.csv", index=False)
    sym = root / "symbols.csv"
    pd.DataFrame({"key": ["X", "Y", "Z", "W"], "kraken": ["PF_XUSD", "PF_YUSD", "PF_ZUSD", "PF_WUSD"],
                  "hyperliquid": ["kX", "Y", "Z", "W"]}).to_csv(sym, index=False)
    return {"R509": (lane, sym)}


def level(px, sz):
    return {"px": str(px), "sz": str(sz), "n": 1}


BOOKS = {"kX": {"coin": "kX", "levels": [[level(99.9, 50)], [level(100.1, 5), level(100.3, 100)]]},
         "Y": {"coin": "Y", "levels": [[level(99.9, 1e6)], [level(100.1, 1e6)]]},
         "Z": {"coin": "Z", "levels": [[level(99.9, 1e6)], [level(100.1, 1e6)]]}}


def candle(t, interval, o, h, lo, c, v):
    return {"t": t, "T": t + (M5 if interval == "5m" else M1) - 1, "s": "c", "i": interval, "o": str(o),
            "c": str(c), "h": str(h), "l": str(lo), "v": str(v), "n": 3}


def hl_candles(coin, interval, start, end):
    """kX trades through its bid 99.9 at 15 min; Y never trades above its ask 100.1 in the first hour (a candle that
    starts before the snapshot, and one with no volume, do), is at 99.0 at 1 h, and trades through 100.1 at 3 h."""
    out = []
    if interval == "5m":
        out.append(candle(start - 60_000, "5m", 100, 101, 99, 100, 9))           # starts before t: never counted
        for i in range(73):
            t = start + 30_000 + i * M5
            lo, hi, c, v = 99.95, 100.05, 100.0, 4.0
            if coin == "kX" and i == 3:
                lo = 99.85                                                       # strictly through 99.9
            if coin == "Y":
                lo, hi, c = 98.9, 100.1, 99.0                                    # touches 100.1, not through
                if i == 5:
                    hi, v = 100.5, 0.0                                           # through, but no volume
                if i == 36:
                    hi = 100.2                                                   # through, at 3 h
            out.append(candle(t, "5m", c, hi, lo, c, v))
    else:
        for k in range(361):
            out.append(candle(start + k * M1, "1m", 99.0 if coin == "Y" and k >= 30 else 100.0, 100, 99, 100, 1))
    return [x for x in out if start - M5 <= x["t"] <= end]


def fake_json(url, body=None, tries=5):
    assert url == kraken.HL
    if body["type"] == "l2Book":
        return BOOKS[body["coin"]]
    assert body["type"] == "candleSnapshot"
    r = body["req"]
    assert isinstance(r["startTime"], int) and isinstance(r["endTime"], int)
    return hl_candles(r["coin"], r["interval"], r["startTime"], r["endTime"])


class Snapshot(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(fp, "PAUSE_S", 0.0)
        p.start()
        self.addCleanup(p.stop)

    def test_sides_late_walk_fill_and_signs(self):
        late_run = "2026-12-24T00:45:00Z"                                        # 33 min before the snapshot
        tickets = [
            {"run": RUN, "action": "exit", "coin": "X", "long": "kraken", "short": "hyperliquid"},   # HL buys back
            {"run": RUN, "action": "enter", "coin": "Y", "long": "kraken", "short": "hyperliquid"},  # HL sells
            {"run": RUN, "action": "drop", "coin": "Y", "long": "kraken", "short": "hyperliquid"},
            {"run": RUN, "action": "enter", "coin": "W", "long": "kraken", "short": "aster"},        # no HL leg
            {"run": late_run, "action": "inherit", "coin": "Z", "long": "hyperliquid", "short": "kraken"},
            {"run": "2026-12-22T01:17:00Z", "action": "enter", "coin": "Z", "long": "hyperliquid",
             "short": "kraken"}]                                                 # before the lane's start
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(kraken, "_json", fake_json):
            root = Path(tmp)
            out = root / "out"
            src = source(root, tickets)
            self.assertEqual(fp.snapshot(src, now_ms=T0, lane=out), 3)
            self.assertEqual(fp.snapshot(src, now_ms=T0 + 60_000, lane=out), 0)  # once only
            snaps = {r["coin"]: r for r in fp.r514._rows(out / "journal" / "snapshots.csv")}
            self.assertEqual(set(snaps), {"X", "Y", "Z"})
            self.assertEqual((snaps["X"]["side"], snaps["X"]["symbol"]), ("buy", "kX"))
            self.assertEqual(snaps["Y"]["side"], "sell")
            self.assertEqual(snaps["Z"]["side"], "buy")                          # an inherited HL long buys
            self.assertEqual((snaps["X"]["late"], snaps["Z"]["late"]), ("false", "true"))
            self.assertAlmostEqual(float(snaps["X"]["mid"]), 100.0)
            # the walk: $500.5 at 100.1, then $499.5 at 100.3, against the mid 100
            avg = 1000 / (5 + 499.5 / 100.3)
            self.assertAlmostEqual(float(snaps["X"]["walk_1000_bp"]), (avg / 100 - 1) * 1e4, places=3)
            self.assertAlmostEqual(float(snaps["X"]["walk_1000_bp"]), 19.98, places=2)
            self.assertAlmostEqual(float(snaps["Y"]["walk_1000_bp"]), 10.0, places=3)

            self.assertEqual(fp.evaluate(now_ms=T0 + 6 * H, lane=out, fetch=fp.candles), 0)   # not 6 h 5 min yet
            self.assertEqual(fp.evaluate(now_ms=T0 + 7 * H, lane=out, fetch=fp.candles), 6)
            self.assertEqual(fp.evaluate(now_ms=T0 + 8 * H, lane=out, fetch=fp.candles), 0)   # once only
            ev = {(r["coin"], r["h"]): r for r in fp.r514._rows(out / "journal" / "evaluations.csv")}
            x = ev[("X", "1")]
            self.assertEqual((x["filled"], x["px_src"]), ("true", "fill"))
            self.assertAlmostEqual(float(x["passive_bp"]), -10.0 + 1.5, places=3)   # half-spread back, maker fee
            self.assertAlmostEqual(float(x["taker_bp"]), 19.98 + 4.5, places=2)
            self.assertAlmostEqual(float(x["saving_bp"]), 19.98 + 4.5 + 8.5, places=2)
            y1 = ev[("Y", "1")]
            self.assertEqual((y1["filled"], y1["px_src"]), ("false", "1m"))
            self.assertAlmostEqual(float(y1["passive_bp"]), 100.0 + 10.0 + 4.5, places=3)  # sold 1% lower, taker
            self.assertAlmostEqual(float(y1["saving_bp"]), -100.0, places=3)
            y6 = ev[("Y", "6")]
            self.assertEqual(y6["filled"], "true")
            self.assertAlmostEqual(float(y6["saving_bp"]), 14.5 + 8.5, places=3)
            self.assertEqual(fp.read(out, 1)["verdict"], "RUNNING")
            self.assertEqual(fp.read(out, 1)["leg_sides"], 2)                   # Z is late: not decided on

    def test_fallback_prices(self):
        s = {"snap_ms": str(T0), "mid": "100", "side": "sell", "bid": "99.9", "ask": "100.1", "walk_1000_bp": "10"}
        five = pd.DataFrame({"t": [T0 + i * M5 for i in range(12)], "open": 99.5, "high": 100.0, "low": 99.0,
                             "close": 99.5, "volume": 1.0})
        empty = five.iloc[:0]
        filled, passive, taker, src = fp.evaluate_one(s, five, empty, 1)
        self.assertEqual((filled, src), (False, "5m"))
        self.assertAlmostEqual(passive, 50.0 + 10.0 + 4.5)                     # -1 x (99.5 / 100 - 1)
        filled, passive, taker, src = fp.evaluate_one(s, five.assign(volume=0.0, high=101.0), empty, 1)
        self.assertEqual((filled, src), (False, "5m"))                          # no volume: no fill
        s["walk_1000_bp"] = ""
        self.assertEqual(fp.evaluate_one(s, five, empty, 1)[2], fp.NO_WALK_TAKER_BP)

    def test_no_candles_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            fp.r514._append("snapshots.csv", fp.SNAP_COLS, [{"lane": "R509", "run": RUN, "day": "d", "book": "A",
                                                             "action": "enter", "coin": "Y", "symbol": "Y",
                                                             "side": "sell", "ticket_ms": T_RUN, "snap_ms": T0,
                                                             "late": "false", "bid": 99.9, "ask": 100.1,
                                                             "mid": 100.0, "walk_1000_bp": "10"}], out)
            none = lambda coin, interval, start, end: pd.DataFrame(columns=["t", "open", "high", "low", "close",
                                                                            "volume"])
            self.assertEqual(fp.evaluate(now_ms=T0 + 7 * H, lane=out, fetch=none), 0)

    def test_fees_and_reuse(self):
        self.assertEqual((fp.MAKER_BP, fp.TAKER_BP), (1.5, 4.5))                # 0.015% and 0.045%, tier 0
        self.assertEqual((fp.HORIZONS_H, fp.LATE_MIN), ((1, 6), 30))
        self.assertIs(fp.SOURCES, fp.r514.SOURCES)


if __name__ == "__main__":
    unittest.main()
