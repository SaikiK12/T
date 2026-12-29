"""How likely is it that real trades met a waiting order, when only a four-hour candle is known? 29 December 2026, descriptive, on closures already read.
Kraken gives every trade: for each bar of R1427's 33 week-ends, after_depth.py put orders at five depths and counted the dollars that crossed towards them and more than 5 bp past.
    P(700 dollars or more went past the order) = 1 / (1 + exp(-(b0 + b1 ln V + b2 ln z + b3 ln V ln z)))
V = dollars traded in the bar; z = how far past the order the candle went, as a part of the bar's whole range. Then the same law on trade.xyz's past fills, each counted for its chance."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT)]
import run_resting_fwd as fwd      # noqa: E402
import run_resting_holiday as hol  # noqa: E402

NEED, H = 700., 3600_000
k = pd.read_csv(ROOT / "data/kraken_weekend/after_depth.csv")


def shape(V, z):
    return np.column_stack([np.log(V), np.log(z), np.log(V) * np.log(z)])


def fit(d, need):
    X, y = shape(d.V.to_numpy(), d.depth.to_numpy()), (d.mine >= need).to_numpy(float)
    mu, sd = X.mean(0), X.std(0)
    A, b = np.column_stack([np.ones(len(X)), (X - mu) / sd]), np.zeros(4)
    for _ in range(50):
        p = 1 / (1 + np.exp(-A @ b))
        b += np.linalg.solve(A.T @ (A * (p * (1 - p))[:, None]) + 1e-6 * np.eye(4), A.T @ (y - p))
    return lambda V, z: 1 / (1 + np.exp(-np.column_stack([np.ones(len(V)), (shape(V, z) - mu) / sd]) @ b))


early = k.friday < "2026-08-01"
law, p = fit(k, NEED), fit(k[early], NEED)
t = k[~early]
said, seen = p(t.V.to_numpy(), t.depth.to_numpy()), (t.mine >= NEED).to_numpy()
print("fitted on Kraken's week-ends before August, asked on those since, by fifths, said / seen:", "  ".join(f"{said[i].mean():.0%}/{seen[i].mean():.0%}" for i in np.array_split(np.argsort(said), 5)))
big = t.V.to_numpy() >= 20000
print(f"  bars of 20,000 dollars or more: said {said[big].mean():.0%}, seen {seen[big].mean():.0%} on {big.sum()} orders")

x = pd.concat([pd.read_parquet(ROOT / f"data/xyz_4h/{n}.parquet") for n in ("winter", "seen", "autumn")]).drop_duplicates(["coin", "t"])
days = fwd.closures("2025-12-05", "2026-11-06")
a, q = fwd.account(x, days)
print(f"R1425's rule on its past: {len(a)} closures, {len(q)} fills, {a.mean():+.1f} bp a closure, {a.mean() * 2000 / 1e4 * 45 / 365:+.2f} on this page's 45 closures a year")
z, V, bars = [], [], dict(days)
for r in q.itertuples():
    names, c, h, lo, m = hol.panel(x, r.friday, bars[r.friday])
    i, s = names.index(r.coin), r.side
    gap = max(s * (c[i, r.bar - 1] - m[r.bar - 1]) + fwd.AWAY, 0.)
    at = c[i, r.bar - 1] - s * gap
    z.append(s * (at - (lo if s > 0 else h)[i, r.bar]) / (h[i, r.bar] - lo[i, r.bar]))
    V.append(fwd.dollars(x, r.friday, names, r.bar)[i, r.bar])
q["z"], q["V"] = z, V
q["p"] = law(q.V.to_numpy(), q.z.clip(upper=1).to_numpy())
print(f"  dollars of the bar, 10/25/50%: {q.V.quantile([.1, .25, .5]).round().astype(int).tolist()}; part of the bar's range past the order: {q.z.quantile([.1, .25, .5]).round(2).tolist()}")
print(f"  chance that {NEED:.0f} dollars went past, Kraken's law: {q.p.mean():.0%} on average, under one half for {(q.p < .5).mean():.0%} of the fills")
w = (fwd.SHARE * (q.bare - fwd.COST) * q.p).groupby(q.friday).sum().reindex(a.index, fill_value=0.)
sure = (fwd.SHARE * (q.bare - fwd.COST))[q.p >= .5].groupby(q.friday).sum().reindex(a.index, fill_value=0.)
print(f"  bp a fill: all {q.bare.mean():+.0f}; the likely ones (one half or more) {q.bare[q.p >= .5].mean():+.0f}; the others {q.bare[q.p < .5].mean():+.0f}")
for n, v in (("every fill counted", a), ("each fill counted for its chance", w), ("only the likely ones", sure)):
    print(f"  {n}: {v.mean():+.1f} bp a closure (t {v.mean() / (v.std(ddof=1) / len(v) ** .5):.2f}), {4.82 * v.mean() / 195.6:.2f} euros a day on 2,000 (the card's 4.82 in proportion)")
