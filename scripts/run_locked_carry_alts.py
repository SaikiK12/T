"""R536 locked_carry_alts_v1: R335's locked cash-and-carry rule, unchanged, on the eight altcoin COIN-M quarterlies held in
data/coinm_1h (BNB, XRP, SOL, ADA, LINK, LTC, DOT, BCH).

Every function that prices a lock is imported from `scripts/run_locked_carry.py` (R335) and is not changed. What differs:
- the coins;
- spot comes from data/spot_1h (Binance spot klines, the same archive; R335's data/binance_spot copy is not in this
  container, and R335's six BTC/ETH rules reproduce exactly from data/spot_1h, PREREG "Reproduction");
- each coin's grid starts at its first hour with a quarterly bar of at least MIN_TRADES trades (a count of trades, no
  price), so a coin listed late is judged on its own years;
- the decision is per coin (PREREG "Decision"); no Coinbase robustness (no Coinbase altcoin files are held).

usage: python scripts/run_locked_carry_alts.py --run      (only after the PREREG is frozen)
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lab import prereg  # noqa: E402
from scripts import run_locked_carry as L  # noqa: E402

LANE = ROOT / "experiments" / "locked_carry_alts_v1"
COINS = ("BNB", "XRP", "SOL", "ADA", "LINK", "LTC", "DOT", "BCH")
LISTED = ("BNB", "XRP", "SOL")   # list quarterlies through the 2026-12-25 expiry (file names only)
PRIMARY_H = 0.03
TRIALS = 24                      # 8 coins x 3 hurdles
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def contract_paths(coin, root=ROOT):
    return [p for p in sorted((root / "data" / "coinm_1h").glob(f"{coin}USD_2[1-6]*.parquet"))
            if L.expiry_ms(p.stem) > L.T0]


def coin_start(coin, root=ROOT):
    """First hour in the window at which any of the coin's quarterlies has a bar with >= MIN_TRADES trades.

    Reads only the t and count columns: no price enters the choice of the grid.
    """
    first = []
    for p in contract_paths(coin, root):
        k = pd.read_parquet(p, columns=["t", "count"], filters=[("t", ">=", L.T0), ("t", "<", L.T1)])
        k = k[k["count"] >= L.MIN_TRADES]
        if len(k):
            first.append(int(k.t.min()))
    return min(first) if first else None


def load_coin(coin, t0, root=ROOT):
    grid = np.arange(t0, L.T1, L.H, dtype=np.int64)
    fut = {}
    for p in contract_paths(coin, root):
        exp = L.expiry_ms(p.stem)
        if exp <= t0:
            continue
        fut[p.stem] = (exp, L.load_close(p, t0=t0))
    spot = L.load_close(root / "data" / "spot_1h" / f"{coin}USDT.parquet", t0=t0)
    return grid, fut, spot


def coin_verdict(row, n_years):
    """R335's two checks on one coin's own window: excess >= 1%/yr at 2x, and ahead at 2x in at least half its years."""
    need = math.ceil(n_years / 2)
    ok = row["excess_2x"] >= 1.0 and row["years_pos_2x"] >= need
    return ("USEFUL" if ok else "NOT_USEFUL"), need


def lane_verdict(per_coin):
    """DATA_PASS when at least one coin that still lists quarterlies is USEFUL at the 3% hurdle; NULL otherwise."""
    return "DATA_PASS" if any(per_coin.get(c) == "USEFUL" for c in LISTED) else "NULL"


def entry_trades(coin, locks, grid, root=ROOT):
    """Trade count of the futures bar each lock was entered on (a thin bar's close may not have been executable)."""
    out = []
    for b in locks:
        k = pd.read_parquet(root / "data" / "coinm_1h" / f"{b['contract']}.parquet", columns=["t", "count"])
        hit = k[k.t == grid[b["i"]]]
        out.append(int(hit["count"].iloc[0]) if len(hit) else -1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if not a.run:
        ap.error("use --run (the PREREG must be frozen first)")
    from scripts.run_clockflow import check_inputs
    prereg.verify(LANE / "PREREG.md")
    shas = check_inputs(LANE / "PREREG.md")
    log(f"PREREG verified; {len(shas)} inputs match")
    tb = pd.read_parquet(ROOT / "data" / "macro" / "ust_3m.parquet")
    tb = tb[(tb.t >= L.T0 - 60 * L.DAY) & (tb.t < L.T1) & tb.value.notna()]
    res = LANE / "results"
    res.mkdir(exist_ok=True)
    cals, rows, lock_rows, per_coin = [], [], [], {}
    for coin in COINS:
        t0 = coin_start(coin)
        if t0 is None:
            log(coin, "no quarterly bar with enough trades in the window")
            continue
        grid, fut, spot = load_coin(coin, t0)
        r = L.tbill_asof(grid, tb.t.values, tb.value.values)
        n_years = len(set(pd.to_datetime(grid, unit="ms").year))
        log(coin, "start", pd.to_datetime(t0, unit="ms"), "contracts", len(fut), "spot hours",
            int(np.isfinite(spot).sum()), "years", n_years)
        cal, rules = L.summarize(coin, "binance_spot_1h", grid, fut, spot, r)
        cals += cal
        for row, locks in rules:
            row["start_utc"] = str(pd.to_datetime(t0, unit="ms"))
            row["n_years"] = n_years
            row["listed_2026"] = coin in LISTED
            v, need = coin_verdict(row, n_years)
            row["check"] = v
            row["years_needed_2x"] = need
            trades = entry_trades(coin, locks, grid)
            row["entry_trades_median"] = int(np.median(trades)) if trades else None
            row["entries_under_50_trades"] = int(sum(0 <= x < 50 for x in trades))
            if row["hurdle"] == PRIMARY_H:
                per_coin[coin] = v
            log(json.dumps({k: v for k, v in row.items() if not k.startswith("by_year")}))
            rows.append(row)
            for b, n_tr in zip(locks, trades):
                lock_rows.append(dict(coin=coin, hurdle=row["hurdle"], contract=b["contract"],
                                      entry_utc=str(pd.to_datetime(grid[b["i"]] + L.H, unit="ms")),
                                      tau=round(b["tau"], 2), gross=round(b["gross"] * 100, 3),
                                      tbill=round(b["tbill"] * 100, 2), excess_ann=round(b["excess"] * 100, 2),
                                      entry_trades=n_tr, slots=b["slots"], in_window=b["in_window"]))
    v = lane_verdict(per_coin)
    summary = dict(lane="locked_carry_alts_v1", registry="R536", verdict=v, per_coin_3pct=per_coin, trials=TRIALS,
                   cost_1x=L.COST, rules=rows, calendar=cals, inputs=shas)
    (res / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    pd.DataFrame(lock_rows).to_csv(res / "locks.csv", index=False)
    pd.DataFrame(cals).to_csv(res / "calendar.csv", index=False)
    log("verdict", v, json.dumps(per_coin))


if __name__ == "__main__":
    main()
