"""SLOT2 (docs/reviews/open_questions.md): the largest leverage of a two-venue carry book with no liquidation, by number of slots
and by the days between two margin transfers.

An account holds up to K legs of notional 1/K at entry (units fixed), and equity 1/L after a transfer. At hour h of day j after it, no
liquidation means 1/L + sum of the daily results before j + open result at the hour's worst price >= m x notional at that price, so
L = 1 / max(m N - results). The worst price is the hour's low for a long leg and its high for a short one, every leg at once
(pessimistic); prices are Binance's (a venue's own spike is not seen). Seen days only, to 2026-09-30.

usage: python scripts/measure_slot_margin.py [K ...]"""
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import xfund_v2 as v2  # noqa: E402
from scripts import run_carry_band as rb  # noqa: E402

HOUR, DAYS = 3_600_000, (1, 3, 7)
MAINT = {"kraken": 0.05, "binance": 0.05, "hyperliquid": 1 / 6}
PAIRS = (("kraken", "hyperliquid"), ("binance", "hyperliquid"))


def account(legs, prices, nd, k):
    """(daily result, open result by hour, notional by hour) of one account, per unit of its full notional.
    legs: (coin, side +1 long or -1 short, entry day, exit day); prices[coin]: close, high, low by hour, hour i opening i hours after day 0."""
    day, ext, size = np.zeros(nd), np.zeros((nd, 24)), np.zeros((nd, 24))
    for coin, side, e, x in legs:
        close, high, low = prices[coin]
        at = lambda d: close[24 * d - 1]                          # day d's close is the last hour before it ends
        unit = 1.0 / at(e) / k
        for d in range(e, x):
            h = slice(24 * d, 24 * d + 24)
            worst = (low if side > 0 else high)[h]
            day[d] += side * unit * (at(d + 1) - at(d))
            ext[d] += side * unit * (worst - at(d))
            size[d] += unit * worst
    return day, ext, size


def safe(day, ext, size, m, gap):
    """Largest leverage without liquidation when margin moves every `gap` days, whatever day it starts, and the day that sets it."""
    need = np.array([(m * size[d] - ext[d]).max() for d in range(len(day))])        # equity needed on day d, before earlier results
    worst, when = 0.0, -1
    for j in range(gap):                                                            # j days after the transfer
        before = np.array([day[d - j: d].sum() for d in range(j, len(day))])
        x = need[j:] - before
        i = int(x.argmax())
        if x[i] > worst:
            worst, when = float(x[i]), i + j
    return 1.0 / worst if worst > 0 else np.inf, when


def filled(a):
    """Hourly column with holes filled by the last value."""
    return pd.Series(a).ffill().bfill().to_numpy()


def hourly(coins, sym, t0, nd):
    out, grid = {}, t0 + HOUR * np.arange(24 * nd)
    for c in coins:
        x = pd.read_parquet(ROOT / "data/klines_1h" / f"{sym[c]}.parquet", columns=["t", "close", "high", "low"])
        x = x[x.t < 1_790_812_800_000].drop_duplicates("t").set_index("t").reindex(grid)      # 2026-10-01
        cl = filled(x.close)
        out[c] = (cl, x.high.fillna(pd.Series(cl, index=grid)).to_numpy(), x.low.fillna(pd.Series(cl, index=grid)).to_numpy())
    return out


def main(argv):
    spec = tomllib.loads(rb.SPEC.read_text()) | {"symbols": rb.SYMBOLS}
    s = pd.read_csv(ROOT / rb.SYMBOLS, dtype=str).fillna("")
    sym = dict(zip(s.key, s.binance))
    for a, b in PAIRS:
        u = rb.loader.load(spec, v2, {a, b})
        vset = [u.names.index(a), u.names.index(b)]
        for k in [int(x) for x in argv] or (20, 10, 5, 3):
            rows, tr = v2.replay(u, v2.Book(vset, 14, 0.05, k), v2.window_start(u, vset, 14))
            net = np.asarray(v2.net(rows, k, rb.COSTS[1])).mean() * 1e4
            tr = [t for t in tr if sym.get(t["coin"])]
            px = hourly({t["coin"] for t in tr}, sym, u.t0, u.nd)
            first = int(rows.day.min())
            for v in (a, b):
                legs = [(t["coin"], 1 if t["long"] == v else -1, t["entry_day"], t["exit_day"]) for t in tr]
                d, e, n = account(legs, px, u.nd, k)
                d, e, n = d[first:-1], e[first:-1], n[first:-1]
                got = [safe(d, e, n, MAINT[v], g) for g in DAYS]
                long = np.mean([sum(1 for t in legs if t[1] > 0 and t[2] <= q < t[3]) / max(sum(1 for t in legs if t[2] <= q < t[3]), 1)
                                for q in range(first, u.nd - 1)])
                print(f"{a}+{b} K{k:<2} {v:11s} net {net:5.2f} bp/day at 1x, long share {long:.2f}, safe leverage by days between transfers: "
                      + ", ".join(f"{g}d {x:.2f} ({pd.Timestamp(u.t0 + (first + w) * 24 * HOUR, unit='ms'):%Y-%m-%d})" for g, (x, w) in zip(DAYS, got)), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
