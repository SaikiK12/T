"""passive_hl_touch_fwd (R892): the passive-entry saving at Hyperliquid's touch, every hour, on the carry's 39 coins,
both sides, decided on daily means with a skew-calibrated bar.

Paper only: it reads Hyperliquid's public `l2Book` and `candleSnapshot` and writes only
experiments/passive_hl_touch_fwd/journal/. No key, no order.

It reuses R882 (`scripts/forward_passive_hl.py`, frozen, imported and not edited): the `l2Book` reader with its pause
(`book`), the `candleSnapshot` parser (`candles`), the fill rule and the taker fallback (`evaluate_one`), and the fees
(maker 1.5 bp, taker 4.5 bp, 21 bp without a $1,000 walk). R514's journal writer (`_append`, `_rows`) is reused too.

Each run (`.github/workflows/kiro-hl-touch.yml`, hourly at minute 41 and on dispatch):
1. **Snapshot.** For each coin of `universe.csv` without a snapshot in the current UTC hour: the best bid and ask, the
   mid, and the $1,000 walk on each side, one row per side, in `journal/snapshots/<UTC date>.csv`.
2. **Evaluate.** Each snapshot side at least H + 5 min old and at most 3 days old, not yet evaluated, for H = 1 h and
   6 h, with R882's rule: filled when a 5-minute trade candle with volume > 0, opening at or after t and closing by
   t + H, trades strictly through the touch; otherwise a taker order at t + H. saving = walk + 4.5 bp - passive cost.
   A window without a print is a miss. A coin whose candle request returns nothing writes nothing and is retried. Rows go to `journal/evaluations/<date>.csv`
   (the snapshot's date).

**The read** (`--read`): the series is each scored day's mean saving at H = 1 h (a scored day is a UTC date with
snapshots in at least 6 distinct hours, final 4 days after it starts); on each scored day d = 30..90 in order, PASS at the first d whose mean is
above 0 with a Newey-West t (lag 5) of at least 3.55, FAIL at the first d whose mean is at or below 0; FAIL at 90
without a PASS; RUNNING before. H = 6 h is reported.

usage: python scripts/forward_passive_hl_touch.py [--no-eval] [--read]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import kraken  # noqa: E402
from scripts import forward_passive_hl as r882  # noqa: E402  (frozen: reused, never edited)
from scripts import forward_passive_kraken as r514  # noqa: E402  (frozen: reused, never edited)

LANE = ROOT / "experiments" / "passive_hl_touch_fwd"
UNIVERSE = LANE / "universe.csv"
HORIZONS_H = (1, 6)
DECIDE_H = 1
H_MS, M5_MS, DAY_MS = r882.H_MS, r882.M5_MS, 86_400_000
CANDLE_PAUSE_S = 1.0                       # on top of R882's 0.5 s: candleSnapshot weighs 20 of 1,200 a minute
MAX_AGE_MS = 3 * DAY_MS                    # inside the ~3.5 days of 1-minute candles Hyperliquid keeps
MIN_HOURS = 6                              # distinct snapshot hours for a scored day
FINAL_DAYS = 4                             # a date is final, and can be scored, 4 days after it starts
FIRST_DAY, LAST_DAY, NW_LAG, BAR = 30, 90, 5, 3.55
SNAP_COLS = ["snap_ms", "coin", "symbol", "side", "bid", "ask", "mid", "walk_1000_bp"]
EVAL_COLS = ["snap_ms", "coin", "symbol", "side", "h", "filled", "passive_bp", "taker_bp", "saving_bp", "px_src",
             "eval_utc"]


def day_of(ms):
    return time.strftime("%Y-%m-%d", time.gmtime(int(ms) // 1000))


def universe(path=UNIVERSE):
    return list(pd.read_csv(path)[["key", "hyperliquid"]].itertuples(index=False, name=None))


def _journal(lane, kind, days=None):
    folder = Path(lane) / "journal" / kind
    files = sorted(folder.glob("*.csv")) if folder.exists() else []
    return [r for f in files if days is None or f.stem in days for r in r514._rows(f)]


def snapshot(uni=None, books=r882.book, now_ms=None, lane=LANE):
    """One snapshot per coin and UTC hour, both sides. Returns the number of rows written."""
    now0 = now_ms or int(time.time() * 1000)
    hour = now0 // H_MS
    have = {r["coin"] for r in _journal(lane, "snapshots", {day_of(now0)}) if int(r["snap_ms"]) // H_MS == hour}
    out = []
    for coin, sym in uni if uni is not None else universe():
        if coin in have:
            continue
        try:
            bids, asks = books(sym)
        except Exception as e:                 # noqa: BLE001 - a failed book is skipped; the next hour retries
            print(f"book {sym} failed: {e}")
            continue
        if not bids or not asks:
            print(f"book {sym}: empty")
            continue
        now = now_ms or int(time.time() * 1000)
        for side in ("buy", "sell"):
            mid, _, walk = kraken.side_fill(bids, asks, side, 1000)
            out.append({"snap_ms": now, "coin": coin, "symbol": sym, "side": side, "bid": bids[0][0],
                        "ask": asks[0][0], "mid": mid, "walk_1000_bp": "" if walk is None else f"{walk:.4f}"})
    if out:
        r514._append(f"snapshots/{day_of(out[0]['snap_ms'])}.csv", SNAP_COLS, out, lane)
    return len(out)


def evaluate(now_ms=None, lane=LANE, fetch=r882.candles):
    """Evaluate every due snapshot side with R882's rule, one 5-minute and one 1-minute request per coin."""
    now = now_ms or int(time.time() * 1000)
    days = {day_of(now - k * DAY_MS) for k in range(MAX_AGE_MS // DAY_MS + 2)}
    done = {(r["snap_ms"], r["coin"], r["side"], r["h"]) for r in _journal(lane, "evaluations", days)}
    todo = {}
    for s in _journal(lane, "snapshots", days):
        t0 = int(s["snap_ms"])
        if t0 < now - MAX_AGE_MS:
            continue
        for h in HORIZONS_H:
            if t0 + h * H_MS + M5_MS <= now and (s["snap_ms"], s["coin"], s["side"], str(h)) not in done:
                todo.setdefault(s["symbol"], []).append((s, h))
    n = 0
    for sym, items in todo.items():
        start = min(int(s["snap_ms"]) for s, _ in items)
        end = max(int(s["snap_ms"]) + h * H_MS for s, h in items)
        try:
            m5 = fetch(sym, "5m", start, end)
            time.sleep(CANDLE_PAUSE_S)
            m1 = fetch(sym, "1m", start, end)
            time.sleep(CANDLE_PAUSE_S)
        except Exception as e:                 # noqa: BLE001 - retried next run
            print(f"candles {sym} failed: {e}")
            continue
        if m5.empty:                           # no candle at all is not a zero saving: retried, never written
            print(f"candles {sym}: none for {start}..{end}")
            continue
        out = {}
        for s, h in items:                     # a window without a print is a miss, priced by R882's fallback
            t0 = int(s["snap_ms"])
            filled, passive, taker, src = r882.evaluate_one(s, m5, m1, h)
            out.setdefault(day_of(t0), []).append(
                {"snap_ms": t0, "coin": s["coin"], "symbol": sym, "side": s["side"], "h": h,
                 "filled": str(filled).lower(), "passive_bp": f"{passive:.4f}", "taker_bp": f"{taker:.4f}",
                 "saving_bp": f"{taker - passive:.4f}", "px_src": src,
                 "eval_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        for d, recs in out.items():
            r514._append(f"evaluations/{d}.csv", EVAL_COLS, recs, lane)
            n += len(recs)
    return n


def daily(lane=LANE, h=DECIDE_H, now_ms=None):
    """Per UTC date of the snapshot: mean saving, fill rate, leg-sides, distinct hours, and whether it is scored: at
    least 6 distinct snapshot hours, and final (no evaluation is written after 3 days, so a date is final 4 days on)."""
    today = pd.Timestamp(day_of(now_ms or int(time.time() * 1000)))
    ev = pd.DataFrame(_journal(lane, "evaluations"), columns=EVAL_COLS)
    ev = ev[ev.h.astype(int) == h]
    if ev.empty:
        return pd.DataFrame(columns=["day", "mean_saving_bp", "fill_rate", "leg_sides", "hours", "scored"])
    ms = ev.snap_ms.astype("int64")
    ev = ev.assign(day=[day_of(x) for x in ms], hour=ms // H_MS, s=ev.saving_bp.astype(float),
                   f=ev.filled.eq("true"))
    g = ev.groupby("day").agg(mean_saving_bp=("s", "mean"), fill_rate=("f", "mean"), leg_sides=("s", "size"),
                              hours=("hour", "nunique")).reset_index()
    final = pd.to_datetime(g.day) + pd.Timedelta(days=FINAL_DAYS) <= today
    return g.assign(scored=(g.hours >= MIN_HOURS) & final)


def decision(x, first=FIRST_DAY, last=LAST_DAY, bar=BAR, lag=NW_LAG):
    """The sequential rule on the scored days' means in order: (verdict, day of the decision or None, mean, t)."""
    from lab.stats import newey_west_t
    for d in range(first, min(len(x), last) + 1):
        _, mu, t = newey_west_t(x[:d], lag)
        if mu > 0 and t >= bar:
            return "PASS", d, mu, t
        if mu <= 0:
            return "FAIL", d, mu, t
    if len(x) >= last:
        _, mu, t = newey_west_t(x[:last], lag)
        return "FAIL", last, mu, t
    return "RUNNING", None, None, None


def read(lane=LANE, h=DECIDE_H, now_ms=None):
    from lab.stats import newey_west_t
    g = daily(lane, h, now_ms)
    s = g[g.scored].sort_values("day") if len(g) else g
    x = s.mean_saving_bp.to_numpy(float) if len(s) else []
    verdict, day, mu, t = decision(x)
    rep = {"scored_days": int(len(s)), "days_with_rows": int(len(g)), "leg_sides": int(g.leg_sides.sum()) if len(g)
           else 0, "fill_rate": float((s.fill_rate * s.leg_sides).sum() / s.leg_sides.sum()) if len(s) else None,
           "verdict": verdict, "decision_day": day}
    if len(x) >= 3:
        _, m, tt = newey_west_t(x[:LAST_DAY], NW_LAG)
        rep.update({"mean_saving_bp": float(m), "nw_t": float(tt)})
    if mu is not None:
        rep.update({"decision_mean_bp": float(mu), "decision_t": float(t)})
    return rep


def main():
    from lab.prereg import verify
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-eval", action="store_true")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args()
    if a.read:
        print(json.dumps({"H1": read(h=1), "H6 (reported)": read(h=6)}, indent=1))
        return
    verify(LANE / "PREREG.md")
    print("snapshots", snapshot())
    if not a.no_eval:
        print("evaluations", evaluate())


if __name__ == "__main__":
    main()
