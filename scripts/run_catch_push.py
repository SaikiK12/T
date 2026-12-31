"""Catch a push (M669): when a coin has moved 3% from the last price of the hour before, a small robot leaves one order further away; served or not on every real trade of Hyperliquid (experiments/catch_push_v1/PREREG.md).

usage: python scripts/run_catch_push.py week K OUT      week K (0 is 19 November 2025, 45 starts 30 September 2026): OUT/push_K.parquet, one line a coin, hour and side pushed; OUT/close_K.parquet, each coin's last price of each hour
Built on scripts/scan_tape.py (frozen, R1448): same files, same hours. No price is printed."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import scan_tape as s  # noqa: E402

START, LEVELS, DELAYS = 300, (500, 800, 1200), (0, 1, 3, 10)                    # bp of move that wakes the robot; bp where the order is left; seconds before it stands in the book
END = pd.Timestamp("2026-12-20")                                                # last day of the copy


def pushes(y, close, first, ix):
    """y: one day's taker trades in order (coin, t, px, q). Returns one line a coin, hour and side in which a trade went START beyond the last price of the hour before.
    side 1: the price fell, the order is a purchase. t0: ms of the hour at which the robot wakes. For each level and delay: u…, dollars that takers traded strictly beyond the level after the order stood there (0 if the price was already beyond it at that moment: the order would be refused); w…, ms of the first of these trades."""
    c, h = y.coin.map(ix).to_numpy(), (y.t // 3600000 - first).to_numpy()
    k = np.lexsort((np.arange(len(y)), h, c))
    c, h, t, px, q = c[k], h[k], y.t.to_numpy()[k], y.px.to_numpy()[k], y.q.to_numpy()[k]
    cut = np.flatnonzero(np.r_[True, (c[1:] != c[:-1]) | (h[1:] != h[:-1]), True])
    close[h[cut[1:] - 1], c[cut[1:] - 1]] = px[cut[1:] - 1]
    low, high, out = np.minimum.reduceat(px, cut[:-1]), np.maximum.reduceat(px, cut[:-1]), []
    for i, (a, b) in enumerate(zip(cut[:-1], cut[1:])):
        old = close[h[a] - 1, c[a]] if h[a] > 0 else np.nan
        for side in (1, -1):
            wake = old * (1 - side * START / 1e4)
            if not (low[i] < wake if side == 1 else high[i] > wake):
                continue
            p, tt, usd = px[a:b], t[a:b] - (h[a] + first) * 3600000, np.where(np.sign(q[a:b]) == -side, px[a:b] * np.abs(q[a:b]), 0.)
            j = int(np.argmax(side * p < side * wake))
            row = {"hour": h[a] + first, "coin": c[a], "side": side, "t0": tt[j], "usd": (p * np.abs(q[a:b])).sum()}
            for lv in LEVELS:
                order = old * (1 - side * lv / 1e4)
                there = (side * p < side * order) & (usd > 0)
                for d in DELAYS:
                    z = int(np.searchsorted(tt, tt[j] + 1000 * d, side="right"))         # trades known when the order arrives
                    late = side * p[z - 1] <= side * order
                    m = np.flatnonzero(there[z:]) + z if not late else np.array([], int)
                    row[f"u{lv}_{d}"], row[f"w{lv}_{d}"] = usd[m].sum(), tt[m[0]] if len(m) else -1
            out.append(row)
    return pd.DataFrame(out)


def one_week(k, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    first, ix, days = (s.FIRST + pd.Timedelta(days=7 * k)).value // 3_600_000_000_000, {}, []
    close = np.full((168, 1000), np.nan)
    for i in range(7):
        d = s.FIRST + pd.Timedelta(days=7 * k + i)
        if d > END:
            break
        x = s.day_fills(s.get(s.BASE.format(f"{d:%Y-%m-%d}")))
        x = x[~x.maker & ~x.coin.isin(s.LEFT) & (x.t // 86400000 == d.value // 86_400_000_000_000)]
        for c in x.coin.unique():
            ix.setdefault(c, len(ix))
        days.append(pushes(x, close, first, ix))
        print(f"{d:%Y-%m-%d}: {len(x)} trades, {len(days[-1])} pushes", flush=True)
    names = {v: c for c, v in ix.items()}
    p = pd.concat(days, ignore_index=True)
    p["coin"] = p.coin.map(names)
    p.to_parquet(out / f"push_{k:02d}.parquet", compression="zstd")
    e = pd.DataFrame(close[:, :len(ix)], columns=[names[i] for i in range(len(ix))], index=first + np.arange(168)).stack().rename("close").rename_axis(["hour", "coin"]).reset_index()
    e.to_parquet(out / f"close_{k:02d}.parquet", compression="zstd")


if __name__ == "__main__":
    one_week(int(sys.argv[2]), sys.argv[3])
