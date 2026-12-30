"""Who gains when our own leads lose, on days already read: P the people-only order (lots of 1,000, 300 ms), W the week-end orders (R1425, 5x).
Contraries of the textbook, untuned, 2,000 dollars each: the break of the day (one past swing from the open, held to the close, 4 bp), a one-day
straddle on bitcoin and ether at 1.05 x 0.8 x the 30-day implied volatility (assumed price), a short; and the lab's books (carry, volatility
bought at week-ends, slow trend, option sale). usage: python -W ignore experiments/companion_v1/results/contrary.py"""
import contextlib, io, sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts"), str(R / "experiments/vol_week_v1/results")]


def textbook():
    C = {}
    for c in ("BTC", "ETH"):
        h = pd.read_parquet(R / f"data/klines_1h/{c}USDT.parquet"); h.index = pd.to_datetime(h.t, unit="ms"); h = h["2024-01-01":]; g = h.groupby(h.index.normalize()); o = g.open.first(); r = g.close.last() / o - 1; sd = r.rolling(30).std().shift(1)
        m = h.close.values.reshape(-1, 24) / o.values[:, None] - 1; b = []
        for i, s in enumerate(sd):
            j = np.flatnonzero(np.abs(m[i, :23]) > s) if s > 0 else []
            b.append(np.sign(m[i, j[0]]) * ((1 + m[i, -1]) / (1 + m[i, j[0]]) - 1) - 4e-4 if len(j) else 0.0)
        v = pd.read_parquet(R / f"data/vol_index/{c}_1h.parquet"); v.index = pd.to_datetime(v.t, unit="ms"); v = v.close[v.index.hour == 0]; v.index = v.index.normalize()
        C["break", c], C["straddle", c], C["short", c] = pd.Series(b, o.index), r.abs() - 1.05 * .8 * v.reindex(o.index) / 100 / 365 ** .5, -r
    C = pd.DataFrame(C); return pd.DataFrame({k: C[k].mean(axis=1) for k in ("break", "straddle", "short")}) * 2000


if __name__ == "__main__":
    G = pd.read_csv(Path(__file__).with_name("desk_days.csv"), parse_dates=["day"]).set_index("day"); P, W = G.P.dropna()[:"2026-11-09"], G.W5.dropna()      # written by desk.py
    with contextlib.redirect_stdout(io.StringIO()):
        import mix_carry as M
    X = M.X.rename(columns={"vol": "volatility bought", "sale": "option sale"}) * 2000; D = textbook().join(X, how="inner")["2025-12-08":"2026-09-26"]
    A = D.join(P.rename("P"), how="inner"); low, high = A.P.nsmallest(15).index, A.P.nlargest(15).index
    print(f"P, {len(A)} days: {A.P.mean():+.2f} $ a day; 15 worst {A.P[low].mean():+.1f}, 15 best {A.P[high].mean():+.1f}")
    for c in D: print(f"  {c:18s} own {A[c].mean():+6.2f} $ a day (t {A[c].mean() / A[c].std() * len(A) ** .5:+.1f}); link {A[c].corr(A.P):+.2f}; on P's 15 worst {A.loc[low, c].mean():+6.1f}, on its 15 best {A.loc[high, c].mean():+6.1f}")
    sat = [d - pd.Timedelta(days=2) for d in W.index if "2025-12-08" <= str(d)[:10] <= "2026-09-28"]; E = pd.DataFrame({c: [D[c].reindex(pd.date_range(s, s + pd.Timedelta(days=2))).sum() for s in sat] for c in D}).assign(W=[W[s + pd.Timedelta(days=2)] for s in sat]); low = E.W.nsmallest(8).index
    print(f"W, {len(E)} week-ends, Saturday to Monday: {E.W.mean():+.1f} $; 8 worst {E.W[low].mean():+.1f}")
    for c in D: print(f"  {c:18s} own {E[c].mean():+6.1f} $ a week-end (t {E[c].mean() / E[c].std() * len(E) ** .5:+.1f}); link {E[c].corr(E.W):+.2f}; on W's 8 worst {E.loc[low, c].mean():+6.1f}")
