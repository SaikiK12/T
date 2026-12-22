"""M589: on which horizon can following a move pay? Half of RV x (VR - 1) is what a book earns when it holds the move so far (docs/methods/same_day_trend.md).

For steps of s hours and a horizon of N steps: VR = mean(X_N^2) / mean(sum of r^2), all hours used as starts (overlapping). A step's cost is c on |change of position|, so the
ratio must exceed 1 + 1.6 c (1 + 1/sqrt(N)) / (sd of a step), for Gaussian steps. Drift is removed (a market that only rises is not a trend to follow).
Net of the linear book in bp a day for a position worth the capital when the move so far is one horizon's sd. t: blocks of ten horizons.

usage: python scripts/measure_variance_ratio.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
COST = 7e-4                                                    # one fill at Binance, taker and half a spread, as in R571
GRID = [(1, 4), (1, 8), (1, 24), (4, 6), (4, 18), (8, 21), (24, 7), (24, 20), (24, 60), (120, 12)]
PERIODS = [("2020-01-01", "2023-01-01"), ("2023-01-01", "2025-01-01"), ("2025-01-01", "2026-10-01")]


def close(path, a, b):
    d = pd.read_parquet(path, columns=["t", "close", "quote_volume"])
    d.index = pd.to_datetime(d.t, unit="ms")
    d = d[(d.index >= a) & (d.index < b)]
    return np.log(d.close.asfreq("h").ffill()), d.quote_volume          # a hole in the file is hours without a move, not one step


def line(p, s, n):
    """VR, the same in units of past volatility, the ratio needed, the linear book's gross and net in bp a day, and the t of its gross."""
    x = p.iloc[::1].to_numpy()
    h = s * n
    if len(x) < 12 * h:
        return None
    r = x[s:] - x[:-s]
    r = r - r.mean()
    q = np.stack([r[k * s:len(r) - (n - 1 - k) * s] for k in range(n)])
    big, rv = q.sum(0) ** 2, (q * q).sum(0)
    vr = big.mean() / rv.mean()
    past = p.diff().rolling(24 * 14).std().to_numpy()[:len(big)] ** 2        # hourly variance of the 14 days before the start: calm and wild days weigh the same
    ok = past > 0
    vrs = (big[ok] / past[ok]).mean() / (rv[ok] / past[ok]).mean()
    sd = r.std()
    scale = 1 / (sd * np.sqrt(n)) / (h / 24) * 1e4              # position = move so far / one horizon's sd; per day
    pnl = (big - rv) / 2 * scale
    cost = COST * (np.abs(q[:-1]).sum(0) + np.abs(q[:-1].sum(0))) * scale
    blocks = pd.Series(pnl).groupby(np.arange(len(pnl)) // (10 * h)).mean()
    t = blocks.mean() / blocks.std() * np.sqrt(len(blocks)) if len(blocks) > 2 else np.nan
    return vr, vrs, 1 + 1.6 * COST * (1 + n ** -0.5) / sd, pnl.mean(), (pnl - cost).mean(), t


def main():
    files = {p.stem: p for d in ("klines_1h_fresh", "klines_1h") for p in (ROOT / "data" / d).glob("*USDT.parquet")}
    for a, b in PERIODS:
        rows = {}
        coins = []
        for s, p in files.items():
            c, v = close(p, a, b)
            if len(c) > 24 * 300 and v.mean() * 24 > 2e7 and s not in ("BTCUSDT", "ETHUSDT"):
                coins.append(c)
        sets = {"BTC": [close(files["BTCUSDT"], a, b)[0]], "ETH": [close(files["ETHUSDT"], a, b)[0]], f"{len(coins)} coins": coins}
        for name, cs in sets.items():
            for s, n in GRID:
                z = [v for v in (line(c, s, n) for c in cs) if v]
                rows[(name, f"{s}h x {n}")] = np.nanmean(z, axis=0)
        t = pd.DataFrame(rows, index=["VR", "VR scaled", "needed", "gross bp/day", "net bp/day", "t gross"]).T
        print(a[:4], "to", b[:7])
        print(t.round(3).unstack(0).swaplevel(axis=1).sort_index(axis=1, level=0, sort_remaining=False).round(2).reindex([f"{s}h x {n}" for s, n in GRID]).to_string())


if __name__ == "__main__":
    main()
