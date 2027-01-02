"""After the read (R1436, spent): what do the orders people take still keep on average, month by month, and what are the losing days made of? python experiments/people_only_v1/results/after.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_people_only as r  # noqa: E402

d, b, m = r.load("2026-09-01", "2026-12-27", tail="2026-12-28"); n = len(m); x = d[d.s < len(b)].copy(); x["day"] = pd.Timestamp("2026-09-01") + pd.to_timedelta(x.s // 86_400, unit="D"); x["w"] = x.usd.clip(upper=500); s = x.side.map(r.SIDES).to_numpy(); i = (x.s // 60).astype(int).to_numpy(); x["gap"] = s * (r.fair(np.floor(x.s).astype(int).to_numpy(), b, m) / x.price - 1) * 1e4
for k in (1, 5, 30): j = np.minimum(i + k + 1, n - 1); x[f"kept{k}"] = s * (m[j] / x.price - 1) * 1e4
x["month"] = x.day.dt.strftime("%m"); o = []
for (kind, mo), y in x[x.kind != "LIQUIDATION"].groupby(["kind", "month"]):
    z = y.assign(v=y.kept5 * y.w).groupby("day")[["v", "w"]].sum(); a = z.v.sum() / z.w.sum(); o.append((kind, mo, len(y) / y.day.nunique(), y.usd.sum() / y.day.nunique() / 1e6, *(np.average(y[f"kept{k}"], weights=y.w) for k in (1, 5, 30)), (((z.v - a * z.w) ** 2).sum()) ** .5 / z.w.sum(), 100 * y.w[y.gap > 15].sum() / y.w.sum()))
print("BTC, what the resting order keeps (bp, 500 $ at most a trade)"); print(pd.DataFrame(o, columns="kind month trades_a_day M$_a_day kept1 kept5 kept30 error5 %_beyond_15bp".split()).round(2).to_string(index=False))
book = {k: r.lots(d, b, m, k) for k in r.ASKS}; q, w = r.follow(book, "2026-09-01", *r.WINDOW); q["gain"] = q.usd * q.net / 1e4; g = q.groupby("day").agg(k=("k", "first"), lots=("gain", "size"), usd=("usd", "sum"), gain=("gain", "sum"), minutes=("free", "median")); print("the six worst and the six best days"); print(pd.concat([g.sort_values("gain").head(6), g.sort_values("gain").tail(6)]).drop(columns="minutes").round(0).to_string())
move = 1e4 * (b[np.minimum((q.free).astype(int).to_numpy(), len(b) - 1)] / b[q.s.astype(int).to_numpy()] - 1) * q.side.map(r.SIDES).to_numpy(); print(f"part of the gain that is Binance's own move between the fill and the end of the sale: {(q.usd * move / 1e4).sum():+.0f} $ of {q.gain.sum():+.0f}; minutes to sell, median {((q.free - q.s) / 60).median():.1f}, slowest tenth {((q.free - q.s) / 60).quantile(.9):.1f}"); print("lots by how long the sale took:"); q["slow"] = pd.cut((q.free - q.s) / 60, [0, 1, 5, 15, 31], labels=["under 1 min", "1 to 5", "5 to 15", "15 to 30"]); print(q.groupby("slow", observed=True).agg(lots=("gain", "size"), usd=("usd", "sum"), gain=("gain", "sum")).round(0).to_string())
print("all fixed distances, dollars by month"); print(pd.DataFrame({k: (lambda z: (z.usd * z.net / 1e4).groupby((pd.Timestamp("2026-09-01") + pd.to_timedelta(z.s, unit="s")).dt.strftime("%m")).sum())(v[v.s < len(b)]) for k, v in book.items()}).round(0).to_string())
