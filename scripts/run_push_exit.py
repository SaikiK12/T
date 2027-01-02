"""R1450: what it really costs R1449's robot to get out. Every order it would have been served from 15 December 2025 to 20 December 2026 is closed against the order book photographed at that minute
(Hydromancer's free copy, CC BY 4.0), not at the last trade. No price is printed.

usage: python scripts/run_push_exit.py books PART PARTS     into data/push_exit/DAY.parquet (git-ignored)
       python scripts/run_push_exit.py read"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_catch_push as r                                                      # noqa: E402

SRC, OUT = (ROOT / "data/catch_push_seen", ROOT / "data/catch_push"), ROOT / "data/push_exit"
FROM, FRESH, HOUR, WAIT = pd.Timestamp("2025-12-15"), r.FRESH, 3600000, 120000
MAKER, TAKER, LEVEL, HOLD = 1.5, 4.5, 800, 4
COLS = ["coin", "dex", "block_time_ms"] + [f"{s}.list.element.{x}" for s in ("bids", "asks") for x in ("px", "sz")]


def served(src):
    """R1449's served orders with the price of the way in and the last trade it was closed at; its own gain must come back to the hundredth."""
    p, close = r.load(src)
    o = r.orders(p, close, cost=0.)
    h, j = (o.out // HOUR - 1 - HOLD - close.index[0]).to_numpy(), o.coin.map({c: i for i, c in enumerate(close.columns)}).to_numpy()
    o["entry"] = close.to_numpy()[h - 1, j] * (1 - o.side.to_numpy() * LEVEL / 1e4)
    o["last"] = close.ffill(limit=6).to_numpy()[h + HOLD, j]
    if not np.allclose(o.side * 1e4 * (o["last"] / o.entry - 1), o.gain, atol=.01):
        raise SystemExit("not R1449's orders")
    return o, (int(close.index[0] // 24), int(close.index[-1] // 24))


def photo(f, want):
    """want: coins to close by hour of the way out (ms). The first photograph of each coin's book in the two minutes after that hour."""
    q, coins, rows = pq.ParquetFile(f), sorted(set(want.coin)), []
    for g in range(q.metadata.num_row_groups):
        s = q.metadata.row_group(g).column(0).statistics
        if s and not any(s.min <= c <= s.max for c in coins):
            continue
        t = q.read_row_group(g, columns=COLS)
        ms = t["block_time_ms"]
        keep = pc.and_(pc.and_(pc.equal(t["dex"], "hyperliquid"), pc.is_in(t["coin"], pa.array(coins))), pc.less(pc.subtract(ms, pc.multiply(pc.divide(ms, HOUR), HOUR)), WAIT))
        rows.append(t.filter(keep).to_pandas())
    x = pd.concat(rows, ignore_index=True).rename(columns={"block_time_ms": "t"})
    x["out"] = x.t // HOUR * HOUR
    x = x.merge(want.drop_duplicates(), on=["coin", "out"]).sort_values("t").drop_duplicates(["coin", "out"])
    for s in ("bids", "asks"):
        x[s] = [[[float(e["px"]), float(e["sz"])] for e in b] for b in x[s]]
    return x[["coin", "out", "t", "bids", "asks"]]


def books(part, parts):
    import fetch_xyz_fills as f
    OUT.mkdir(parents=True, exist_ok=True)
    o = pd.concat([served(s)[0] for s in SRC])
    o = o[o.out >= FROM.value // 1000000]
    days = o.groupby(o.out // 86400000)
    for d in sorted(days.groups)[part::parts]:
        name = f"{pd.Timestamp(d, unit='D'):%Y-%m-%d}"
        if (OUT / f"{name}.parquet").exists():
            continue
        w = days.get_group(d)[["coin", "out"]]
        try:
            x = photo(f.Far(f"orderbooks_perps/orderbooks_perps_{name}.parquet"), w)
        except OSError as e:
            print(name, "not read:", type(e).__name__, flush=True)
            continue
        x.to_parquet(OUT / f"{name}.parquet", compression="zstd")
        print(name, f"{len(x)} books of {len(w.drop_duplicates())}, wait at most {(x.t - x.out).max()} ms", flush=True)


def walk(levels, dollars_in, entry):
    """A market order for the coins bought with dollars_in at entry: mean price, and whether the levels shown were enough (else the rest goes at the last one)."""
    want = left = dollars_in / entry
    paid = 0.
    for px, sz in levels:
        q = min(left, sz)
        paid, left = paid + q * px, left - q
        if left <= 0:
            return paid / want, True
    return (paid + left * levels[-1][0]) / want, False


def close_out(o, b, line):
    """Adds: exit (price in the book), net (bp after fees), cost (bp between the last trade and what is kept, fees in), deep."""
    x = o.merge(b, on=["coin", "out"], how="left")
    ok = [isinstance(v, (list, np.ndarray)) and len(v) > 0 and isinstance(w, (list, np.ndarray)) and len(w) > 0 for v, w in zip(x.bids, x.asks)]
    got = [walk(bids if s == 1 else asks, line, e) if k else (np.nan, False) for bids, asks, s, e, k in zip(x.bids, x.asks, x.side, x.entry, ok)]
    x["exit"], x["deep"] = [g[0] for g in got], [g[1] for g in got]
    x["net"] = x.side * 1e4 * (x.exit / x.entry - 1) - MAKER - TAKER * x.exit / x.entry
    x["cost"] = x.gain - x.net
    x["net"] = x.net.fillna(x.gain - 12.)                                       # no photograph: R1449's own count stays
    return x


def word(cost):
    return "AS COUNTED" if cost <= 12 else "DEARER" if cost <= 36 else "TOO DEAR"


def read():
    b, every = pd.concat([pd.read_parquet(f) for f in sorted(OUT.glob("*.parquet"))], ignore_index=True), []
    for s, name in zip(SRC, ("period that chose the rule, from 15 December 2025", "82 days never opened before R1449")):
        o, days = served(s)
        o, days = o[o.out >= FROM.value // 1000000].reset_index(drop=True), (max(days[0], FROM.value // 86400000000000), days[1])
        print(f"\n{name}: {len(o)} orders")
        for line, most in ((50., 40), (200., 10), (1000., 2)):
            x = close_out(o, b, line)
            if line == 50.:
                every.append(x)
            c = x.cost.dropna()
            print(f"  line of {line:.0f}: priced {x.cost.notna().mean():.3f}, book deep enough {x.deep.mean():.3f}; cost in and out, mean {c.mean():.1f} bp, median {c.median():.1f}, dearest tenth from {c.quantile(.9):.0f}, purchases {c[x.side == 1].mean():.1f}, sales {c[x.side == -1].mean():.1f}")
            for what, k in (("at the last trade, 12 bp", x.gain - 12.), ("at the book", x.net)):
                d, n = r.account(x.assign(gain=k), days, line, most)
                print("   ", r.line(what, d, x.assign(gain=k), n))
        d, n = r.account(every[-1].assign(gain=every[-1].net), days)
        q = pd.to_datetime(d.index, unit="D").to_period("Q")
        print("   by quarter, at the book, euros a day:", {str(k): round(v.mean(), 2) for k, v in d.groupby(q)})
    x = pd.concat(every, ignore_index=True)
    if x.cost.notna().mean() < .95:
        raise SystemExit(f"\nonly {x.cost.notna().mean():.3f} of the orders have a book: no word")
    spread = pd.Series([1e4 * (a[0][0] / k[0][0] - 1) for k, a in zip(x.bids.dropna(), x.asks.dropna())])
    print(f"\nspread at the way out: median {spread.median():.1f} bp, mean {spread.mean():.1f}, dearest tenth from {spread.quantile(.9):.0f}")
    print(f"ONE WORD: {word(x.cost.mean())} ({x.cost.mean():.1f} bp in and out, {len(x)} orders; counted 12)")


if __name__ == "__main__":
    books(int(sys.argv[2]), int(sys.argv[3])) if sys.argv[1] == "books" else read()
