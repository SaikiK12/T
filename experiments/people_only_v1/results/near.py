"""Paradex, September 2026: a robot that serves only people. Every second it knows the fair price = Binance's last price LAG seconds before x the ratio Paradex mark / Binance of the ten minutes before; it waits k bp away on both sides (RPI orders), is served at its own price
by RPI trades that printed strictly beyond it, pays 0.5 bp, holds HELD dollars at most either way in each coin. Value five minutes later at the fair price; whole cash count with midnight's stock closed at the day's median distance. near.py [held]"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; D, S = R / "data/paradex_sept", R / "data/binance_1s_sept"; HELD = float(sys.argv[1]) if len(sys.argv) > 1 else 500.0; KS = (0.5, 1, 1.5, 2, 3, 4, 6, 10, 20); o = []; kept = []
for c in ("BTC", "ETH", "SOL", "BNB", "ZEC", "DOGE"):
    f = [S / f"{c}_2026-09-{d:02d}.npy" for d in range(1, 31)]
    if not all(x.exists() for x in f): continue
    b = np.concatenate([np.load(x) for x in f]); T0 = int(pd.Timestamp("2026-09-01", tz="UTC").timestamp()); n = len(b)
    m = pd.read_parquet(D / f"{c}-USD-PERP.marks.parquet").set_index("minute").mark; m = m.reindex(range(T0 // 60, T0 // 60 + n // 60)).ffill().to_numpy()
    at = np.arange(n // 60) * 60; ratio = m / b[np.maximum(at - 1, 0)]; r10 = pd.Series(ratio).rolling(10, min_periods=3).mean().to_numpy()   # the mark at a minute's open, against Binance one second before
    d = pd.read_parquet(D / f"{c}-USD-PERP.trades.parquet"); d = d[d.trade_type == "RPI"]; d = d.assign(t=d.created_at.astype("int64"), p=d.price.astype(float), q=d["size"].astype(float)).sort_values("t")
    t = d.t.to_numpy() / 1000 - T0; p, u = d.p.to_numpy(), (d.p * d.q).to_numpy(); s = np.where(d.side == "SELL", 1.0, -1.0); day = (t // 86400).astype(int); sec = np.floor(t).astype(int)
    basis = r10[np.maximum(sec // 60, 0)]; later = np.minimum(sec + 300, n - 1); f5 = b[later] * r10[np.minimum(later // 60, len(r10) - 1)]
    now = b[np.maximum(sec - 1, 0)] * basis; w = np.minimum(u, 500); ok = np.isfinite(now) & np.isfinite(f5); h, k5 = 1e4 * s * (now / p - 1), 1e4 * s * (f5 / p - 1)
    kept.append((c, np.average(h[ok], weights=w[ok]), np.average(k5[ok], weights=w[ok]), w.sum() / 30, np.median(h[ok])))
    for lag in (1, 2, 5, 15):
        ref = b[np.maximum(sec - lag, 0)] * basis        # the close of the second that ended at least lag - 1 seconds before
        for k in KS:
            q = ref * (1 - s * k / 1e4); pos = cash = 0.0; g = np.zeros(30); v = np.zeros(30); turn = np.zeros(30); cnt = np.zeros(30); half = max(np.median(h[ok]), .5); dd = 0
            hit = np.where(ok & (s * (q - p) > 0))[0]; last = 0
            for i in hit:
                if day[i] != dd: e = pos * b[(dd + 1) * 86400 - 1] * r10[(dd + 1) * 1440 - 1]; g[dd] += cash + e - abs(e) * half / 1e4; pos = cash = 0.0; dd = day[i]
                y = min(HELD - s[i] * pos * ref[i], u[i])
                if y <= 1: continue
                pos += s[i] * y / q[i]; cash -= s[i] * y + y * .5e-4; turn[dd] += y; cnt[dd] += 1; v[dd] += y * (s[i] * (f5[i] / q[i] - 1) - .5e-4)
            e = pos * b[(dd + 1) * 86400 - 1] * r10[(dd + 1) * 1440 - 1]; g[dd] += cash + e - abs(e) * half / 1e4
            o += [(c, lag, k, x, g[x], v[x], turn[x], cnt[x]) for x in range(30)]
print("what the RPI makers of the day kept (weights 500 dollars at most):"); print(pd.DataFrame(kept, columns=["coin", "distance at the trade", "kept 5 minutes later", "capped $ a day", "median distance"]).round(2).to_string(index=False))
z = pd.DataFrame(o, columns=["coin", "lag", "k", "day", "cash", "v5", "turn", "n"])
for name, x in (("all six", z), ("BTC", z[z.coin == "BTC"]), ("ETH", z[z.coin == "ETH"]), ("the four others", z[~z.coin.isin(["BTC", "ETH"])])):
    y = x.groupby(["lag", "k", "day"])[["cash", "v5", "turn", "n"]].sum(); a = y.groupby(["lag", "k"]); t = pd.DataFrame({"$ a day, cash": a.cash.mean(), "t": a.cash.mean() / a.cash.std() * 30 ** .5, "worst day": a.cash.min(), "$ a day at 5 min": a.v5.mean(), "t5": a.v5.mean() / a.v5.std() * 30 ** .5, "bp a dollar": a.v5.sum() / a.turn.sum() * 1e4, "$ served": a.turn.mean(), "fills": a.n.mean()})
    print(f"{name}, held {HELD:.0f}"); print((t.loc[[1, 5]] if name != "all six" else t).round(2).to_string())
