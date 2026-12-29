"""Paradex, September 2026, the far orders of near.py: sold back as a person (taker, fee 0) into the later real trades of the same side, 5 or 60 seconds after, three times the size, 30 minutes at most (else the worst of them; none: 5% lost).
Distinct moments, coins, days; the venue's own trades against the fair price before and after. far.py [held] [lag]"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; D, S = R / "data/paradex_sept", R / "data/binance_1s_sept"; HELD = float(sys.argv[1]) if len(sys.argv) > 1 else 500.0; LAG = int(sys.argv[2]) if len(sys.argv) > 2 else 2; o = []
for c in ("BTC", "ETH", "SOL", "BNB", "ZEC", "DOGE"):
    b = np.concatenate([np.load(S / f"{c}_2026-09-{d:02d}.npy") for d in range(1, 31)]); T0 = int(pd.Timestamp("2026-09-01", tz="UTC").timestamp()); n = len(b)
    m = pd.read_parquet(D / f"{c}-USD-PERP.marks.parquet").set_index("minute").mark; m = m.reindex(range(T0 // 60, T0 // 60 + n // 60)).ffill().to_numpy(); r10 = pd.Series(m / b[np.maximum(np.arange(n // 60) * 60 - 1, 0)]).rolling(10, min_periods=3).mean().to_numpy()
    a = pd.read_parquet(D / f"{c}-USD-PERP.trades.parquet"); a = a[a.trade_type.isin(["RPI", "FILL", "LIQUIDATION"])]; a = a.assign(t=a.created_at.astype("int64") / 1000 - T0, p=a.price.astype(float), u=a.price.astype(float) * a["size"].astype(float)).sort_values("t", kind="stable")
    sec = np.floor(a.t.to_numpy()).astype(int); a["fair"] = b[np.maximum(sec - LAG, 0)] * r10[sec // 60]
    for side, s in (("SELL", 1.0), ("BUY", -1.0)):
        x = a[(a.side == side) & a.fair.notna()]; t, p, u, f = (x[k].to_numpy() for k in ("t", "p", "u", "fair")); rpi = (x.trade_type == "RPI").to_numpy(); cu, cp = np.r_[0, u.cumsum()], np.r_[0, (u * p).cumsum()]
        for k in (6, 10, 15, 20, 30, 50):
            q = f * (1 - s * k / 1e4); free = -1.0
            for i in np.where(rpi & (s * (q - p) > 0))[0]:
                if t[i] <= free: continue
                e0 = np.searchsorted(t, t[i] + 1, "right"); same = np.arange(i, e0); same = same[rpi[same] & (s * (q[i] - p[same]) > 0)]; size = min(HELD, u[same].sum()); r = []
                for w in (5, 60):
                    a0, hi = np.searchsorted(t, t[i] + w), np.searchsorted(t, t[i] + 1800); e = np.searchsorted(cu, cu[a0] + 3 * size - 1e-9); end = t[i] + 1800
                    if a0 < e <= hi: px = (cp[e] - cp[a0]) / (cu[e] - cu[a0]); end = t[e - 1]
                    elif hi > a0: px = p[a0:hi].min() if s > 0 else p[a0:hi].max()
                    else: px = q[i] * (1 - s * .05)
                    r.append(1e4 * s * (px / q[i] - 1) - .5)
                    if w == 5: free = end
                l = min(int(t[i]) + 300, n - 1); o.append((c, side, k, t[i], size, u[same].sum(), *r, 1e4 * s * (b[l] * r10[l // 60] / q[i] - 1) - .5, 1e4 * s * (1 - p[same[-1]] / f[i])))
z = pd.DataFrame(o, columns=["coin", "side", "k", "t", "size", "swept", "net5", "net60", "fair5m", "deepest"]); z["day"] = (z.t // 86400).astype(int); z.to_parquet(D / "_far.parquet")


def show(by, z=z):
    g = z.groupby(by); t = pd.DataFrame({"lots a day": g.size() / 30, "$ a lot": g["size"].mean(), "swept, median $": g.swept.median(), "deepest bp": g.deepest.median()})
    for w in ("net5", "net60", "fair5m"):
        v = z["size"] * z[w] / 1e4; y = v.groupby([z[x] for x in by] + [z.day]).sum().unstack(fill_value=0).reindex(columns=range(30), fill_value=0); t[f"{w} $ a day"] = y.mean(axis=1); t[f"{w} t"] = y.mean(axis=1) / y.std(axis=1) * 30 ** .5
        if w == "net5": t["net5 median"] = g[w].median(); t["net5 bp a $"] = v.groupby([z[x] for x in by]).sum() / g["size"].sum() * 1e4; t["worst day"] = y.min(axis=1); t["without 3 best days"] = (y.sum(axis=1) - np.sort(y.to_numpy(), axis=1)[:, -3:].sum(axis=1)) / 30
    return t.round(2).to_string()


print(f"held {HELD:.0f}, fair price {LAG} s old"); print(show(["k"])); print(show(["k", "coin"], z[z.k.isin([10, 20])]))
