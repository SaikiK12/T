"""passive_hl_fwd (R882): R514's passive-entry measure, forward, on the Hyperliquid legs R509 and R512 actually trade.

Paper only: it reads R509's and R512's ticket journals (tickets and decisions, never their PnL files), Hyperliquid's
public `l2Book` and `candleSnapshot`, and writes only experiments/passive_hl_fwd/journal/. No key, no order.

It reuses R514 (`scripts/forward_passive_kraken.py`, frozen, imported and not edited): the ticket reader, the journal
writer, the rule and the read. What differs is the venue:
- **Book.** Hyperliquid's live `l2Book` (`lab.kraken.hl_book`) for the coin's Hyperliquid name (`kNEIRO` for NEIRO).
- **Candles.** Hyperliquid's 5-minute and 1-minute trade candles (`candleSnapshot`). Hyperliquid has no mark-price
  candles, so the taker fallback is priced at the open of the last 1-minute trade candle starting at or before t + H
  (R514: the last 1-minute mark candle). Without one, the close of the last 5-minute candle closing by t + H, then the
  snapshot's mid. `px_src` records which.
- **Fees.** Hyperliquid perps base tier (tier 0): maker 0.015%, taker 0.045%.
- **Start.** Tickets whose run is before 2026-12-23 00:00 UTC are not snapshotted: they would all be `late`.

Each run, after the carry lanes' tick (`.github/workflows/kiro-hl-passive.yml`):
1. **Snapshot.** For every new completed ticket of R509 or R512 with a Hyperliquid leg (enter, inherit or exit; not
   drop): the best bid and ask, the mid, the side the Hyperliquid leg trades, the $1,000 walk on that side, the time.
   A snapshot more than 30 minutes after the ticket's run is kept but marked `late`.
2. **Evaluate.** For each snapshot at least 6 h 5 min old and not yet evaluated, for H = 1 h and 6 h:
   - **The passive order** rests at the best bid (buy) or best ask (sell) from the snapshot.
   - **Filled** when a 5-minute candle with volume > 0, lying in [t, t + H], trades strictly through it. Cost: the
     signed gap between the limit and the mid, plus the 1.5 bp maker fee.
   - **Otherwise a taker order at t + H.** Cost: side x (price_{t+H} / mid_t - 1) + the $1,000 walk + 4.5 bp.
   - **saving** = (walk + 4.5 bp) - passive cost, in bp per leg-side.

**The read** (`--read`) is R514's `read`: each snapshot day's mean saving at H = 1 h over on-time snapshots; PASS at
30 or more days if the mean is above 0 with Newey-West t (lag 5) >= 2.0; FAIL at 30 days if the mean is <= 0, or at
60 days without a PASS; RUNNING otherwise. H = 6 h is reported.

usage: python scripts/forward_passive_hl.py [--no-eval] [--read]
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
from scripts import forward_passive_kraken as r514  # noqa: E402  (frozen: reused, never edited)

LANE = ROOT / "experiments" / "passive_hl_fwd"
SOURCES = r514.SOURCES                     # R509 and R512: (forward folder, symbols table with a `hyperliquid` column)
VENUE = "hyperliquid"
MAKER_BP, TAKER_BP = 1.5, 4.5              # perps base tier (tier 0), checked 2026-12-23 (fees_page.json)
NO_WALK_TAKER_BP = 21.0                    # R509's charge for a leg-side with no book record, as R514
HORIZONS_H = r514.HORIZONS_H               # (1, 6)
LATE_MIN = r514.LATE_MIN                   # 30
START_MS = kraken.iso_ms("2026-12-23T00:00:00Z")
H_MS, M5_MS, M1_MS = r514.H_MS, r514.M5_MS, r514.M1_MS
PAUSE_S = 0.5                              # at most 2 requests a second to api.hyperliquid.xyz
SNAP_COLS = r514.SNAP_COLS
EVAL_COLS = r514.EVAL_COLS + ["px_src"]


def hl_side(t):
    """The side the Hyperliquid leg trades, or None if the ticket has no Hyperliquid leg or is a drop."""
    if t["action"] == "drop" or VENUE not in (t["long"], t["short"]):
        return None
    return kraken.sides(t["action"], t["long"], t["short"])[VENUE]


def book(coin):
    out = kraken.hl_book(coin)
    time.sleep(PAUSE_S)
    return out


def snapshot(sources=SOURCES, books=book, now_ms=None, lane=LANE):
    done = {(r["lane"], r["run"], r["book"], r["action"], r["coin"]) for r in r514._rows(Path(lane) / "journal" /
                                                                                         "snapshots.csv")}
    out = []
    for name, (folder, symbols) in sources.items():
        table = pd.read_csv(symbols).set_index("key")
        for t in r514.completed_tickets(folder):
            side = hl_side(t)
            key = (name, t["run"], t["book"], t["action"], t["coin"])
            tms = kraken.iso_ms(t["run"])
            if side is None or key in done or tms < START_MS:
                continue
            sym = table.loc[t["coin"], VENUE]
            try:
                bids, asks = books(sym)
            except Exception as e:             # noqa: BLE001 - a failed book is skipped and retried next run
                print(f"book {sym} failed: {e}")
                continue
            if not bids or not asks:
                continue
            now = now_ms or int(time.time() * 1000)
            mid, _, walk = kraken.side_fill(bids, asks, side, 1000)
            out.append({"lane": name, "run": t["run"], "day": t["day"], "book": t["book"], "action": t["action"],
                        "coin": t["coin"], "symbol": sym, "side": side, "ticket_ms": tms, "snap_ms": now,
                        "late": str(now - tms > LATE_MIN * 60_000).lower(), "bid": bids[0][0], "ask": asks[0][0],
                        "mid": mid, "walk_1000_bp": "" if walk is None else f"{walk:.4f}"})
            done.add(key)
    r514._append("snapshots.csv", SNAP_COLS, out, lane)
    return len(out)


def candles(coin, interval, start, end):
    """Hyperliquid trade candles with open time in [start, end]: t, open, high, low, close, volume."""
    rows = kraken._json(kraken.HL, {"type": "candleSnapshot",
                                    "req": {"coin": coin, "interval": interval, "startTime": int(start),
                                            "endTime": int(end)}}) or []
    time.sleep(PAUSE_S)
    return pd.DataFrame({"t": [int(x["t"]) for x in rows], "open": [float(x["o"]) for x in rows],
                         "high": [float(x["h"]) for x in rows], "low": [float(x["l"]) for x in rows],
                         "close": [float(x["c"]) for x in rows], "volume": [float(x["v"]) for x in rows]},
                        columns=["t", "open", "high", "low", "close", "volume"])


def evaluate_one(s, m5, m1, h):
    """One snapshot row and its candles: (filled, passive_bp, taker_bp, px_src)."""
    t0, mid = int(s["snap_ms"]), float(s["mid"])
    sgn = 1 if s["side"] == "buy" else -1
    limit = float(s["bid"]) if sgn == 1 else float(s["ask"])
    taker = float(s["walk_1000_bp"]) + TAKER_BP if s["walk_1000_bp"] not in ("", None) else NO_WALK_TAKER_BP
    end = t0 + h * H_MS
    tr = m5[(m5.volume > 0) & (m5.t >= t0) & (m5.t + M5_MS <= end)]
    filled = bool((tr.low < limit).any()) if sgn == 1 else bool((tr.high > limit).any())
    if filled:
        return True, sgn * (limit / mid - 1) * 1e4 + MAKER_BP, taker, "fill"
    one = m1[m1.t <= end]
    five = m5[(m5.t >= t0) & (m5.t + M5_MS <= end)]
    if len(one):
        px, src = float(one.sort_values("t").open.iloc[-1]), "1m"
    elif len(five):
        px, src = float(five.sort_values("t").close.iloc[-1]), "5m"
    else:
        px, src = mid, "mid"
    return False, sgn * (px / mid - 1) * 1e4 + taker, taker, src


def evaluate(now_ms=None, lane=LANE, fetch=candles):
    now = now_ms or int(time.time() * 1000)
    done = {(r["lane"], r["run"], r["action"], r["coin"], r["h"]) for r in r514._rows(Path(lane) / "journal" /
                                                                                      "evaluations.csv")}
    out = []
    for s in r514._rows(Path(lane) / "journal" / "snapshots.csv"):
        t0 = int(s["snap_ms"])
        if t0 + max(HORIZONS_H) * H_MS + M5_MS > now:
            continue
        todo = [h for h in HORIZONS_H if (s["lane"], s["run"], s["action"], s["coin"], str(h)) not in done]
        if not todo:
            continue
        try:
            m5 = fetch(s["symbol"], "5m", t0, t0 + max(HORIZONS_H) * H_MS)
            m1 = fetch(s["symbol"], "1m", t0, t0 + max(HORIZONS_H) * H_MS)
        except Exception as e:                 # noqa: BLE001 - retried next run
            print(f"candles {s['symbol']} failed: {e}")
            continue
        if m5.empty:                           # no candle is not a zero saving: retried next run, never written
            print(f"candles {s['symbol']}: none for {t0}")
            continue
        for h in todo:
            filled, passive, taker, src = evaluate_one(s, m5, m1, h)
            out.append({"lane": s["lane"], "run": s["run"], "day": s["day"], "action": s["action"], "coin": s["coin"],
                        "symbol": s["symbol"], "side": s["side"], "late": s["late"], "snap_ms": t0, "h": h,
                        "filled": str(filled).lower(), "passive_bp": f"{passive:.4f}", "taker_bp": f"{taker:.4f}",
                        "saving_bp": f"{taker - passive:.4f}",
                        "eval_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "px_src": src})
    r514._append("evaluations.csv", EVAL_COLS, out, lane)
    return len(out)


def read(lane=LANE, h=1):
    return r514.read(lane, h)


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
