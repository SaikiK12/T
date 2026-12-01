"""Daily monitor of the locked cash-and-carry offer on Binance COIN-M quarterlies (R335 rule, R536 coins).

Binance's live API refuses this container (HTTP 451), but its public archive (data.binance.vision) publishes each
day's hourly klines the next day. Episodes of rich offers last weeks (R536: 66-86% of hours in 2021 and 2024), so a
one-day lag still catches them. Read-only: it places no order and decides nothing.

For each coin, each dated quarterly with 14 <= tau <= 200 days, and each hour of the day:
  g = F/S - 1 (futures close over spot USDT close), n = g - 0.0025 (1x round trip), y = n * 365 / tau,
  excess = y - T-bill (FRED 3-month, the latest observation dated at least 2 days earlier; data/macro/ust_3m.parquet).
A futures bar counts only with at least 10 trades (R335). One row per coin and day goes to
data/offer_monitor/offers.csv (gitignored): the best hour's excess, its contract, and the hours at or above 3%.

usage: python scripts/offer_monitor.py [--day 2026-11-30] [--coins BNB,XRP,SOL,BTC,ETH]
"""
import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import data  # noqa: E402
from scripts import run_locked_carry as L  # noqa: E402  (expiry_ms, tbill_asof, COST, MIN_TRADES)

CM_DAILY = "data/futures/cm/daily/klines/"
SPOT_DAILY = "data/spot/daily/klines/"
TAU = (14.0, 200.0)
ALERT = 0.03
OUT = ROOT / "data" / "offer_monitor" / "offers.csv"


def contracts(coin, listing):
    """Dated quarterlies of a coin from an archive listing of symbol names (perpetuals excluded)."""
    out = []
    for name in listing:
        if name.startswith(f"{coin}USD_") and name.split("_")[1].isdigit():
            out.append(name)
    return sorted(out)


def offers(fut, spot, expiry, tbill, cost=L.COST):
    """Hourly 1x locked excess for one contract: fut and spot frames with t (open, ms) and close; fut has count."""
    m = fut.merge(spot[["t", "close"]], on="t", suffixes=("_f", "_s"))
    close_ms = m.t.values + L.H
    tau = (expiry - close_ms) / L.DAY
    g = m.close_f.values / m.close_s.values - 1.0
    y = (g - cost) * 365.0 / tau
    ok = (tau >= TAU[0]) & (tau <= TAU[1]) & (m["count"].values >= L.MIN_TRADES)
    ex = np.where(ok, y - tbill, np.nan)
    return pd.DataFrame({"t": m.t.values, "tau": tau, "gross": g, "excess": ex})


def day_row(coin, day, per_contract):
    """Best hour across contracts and the count of hours (any contract) at or above the alert."""
    best = (np.nan, "", np.nan)
    hours = set()
    for name, df in per_contract.items():
        if not len(df):
            continue
        i = int(np.nanargmax(df.excess.values)) if np.isfinite(df.excess.values).any() else None
        if i is not None and not (df.excess.values[i] <= best[0]):
            best = (float(df.excess.values[i]), name, float(df.tau.values[i]))
        hours |= set(df.t.values[df.excess.values >= ALERT].tolist())
    return {"day": day, "coin": coin, "best_excess_1x": best[0], "contract": best[1], "tau_days": best[2],
            "hours_ge_3pct": len(hours), "contracts_seen": len(per_contract)}


def load(key):
    p = data.fetch(key)
    return None if p is None else data.parse(p, "klines")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=(datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d"))
    ap.add_argument("--coins", default="BNB,XRP,SOL,BTC,ETH")
    a = ap.parse_args()
    _, prefixes = data._list(CM_DAILY)
    listing = [p.rstrip("/").rsplit("/", 1)[1] for p in prefixes]
    tb = pd.read_parquet(ROOT / "data" / "macro" / "ust_3m.parquet")
    t_day = int(pd.Timestamp(a.day, tz="UTC").value // 1_000_000)
    tbill = float(L.tbill_asof(np.array([t_day + 23 * L.H]), tb.t.values, tb.value.values)[0])
    rows = []
    for coin in a.coins.split(","):
        spot = load(f"{SPOT_DAILY}{coin}USDT/1h/{coin}USDT-1h-{a.day}.zip")
        per = {}
        for name in contracts(coin, listing):
            exp = L.expiry_ms(name)
            if exp < t_day:
                continue
            fut = load(f"{CM_DAILY}{name}/1h/{name}-1h-{a.day}.zip")
            if fut is None or spot is None:
                continue
            per[name] = offers(fut, spot, exp, tbill)
        r = day_row(coin, a.day, per)
        r["tbill"] = tbill
        rows.append(r)
    out = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(OUT) if OUT.exists() else pd.DataFrame()
    allr = pd.concat([old, out]).drop_duplicates(["day", "coin"], keep="last").sort_values(["day", "coin"])
    allr.to_csv(OUT, index=False)
    print(out.to_string(index=False))
    hits = out[out.hours_ge_3pct > 0]
    print("ALERT: " + ", ".join(f"{r.coin} {r.contract} {r.best_excess_1x:.2%}" for r in hits.itertuples())
          if len(hits) else "no offer at or above 3%/yr over the T-bill at 1x")


if __name__ == "__main__":
    main()
