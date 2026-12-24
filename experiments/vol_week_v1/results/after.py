"""After the read of R595, described only: where the gain comes from, what real trades say, and how far the index runs inside the two days. No other rule is proposed.

usage: python experiments/vol_week_v1/results/after.py      (needs data/vol_perps, trades included)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_vol_week as W  # noqa: E402

P, H9 = 4 * W.SIDE, pd.Timedelta(hours=9)
for name in ("BVIV", "EVIV"):
    f = W.DATA / f"{name}_trades.parquet"
    if not f.exists():                                             # every trade, to the last moment of 2026-09-30; public, no key
        import requests
        rows, start = [], 1712016000000
        while True:
            x = requests.get(f"https://api-pub.bitfinex.com/v2/trades/t{name}F0:USTF0/hist", params=dict(start=start, end=1790812799999, limit=10000, sort=1), timeout=60)
            x.raise_for_status()
            rows += x.json()
            if len(x.json()) < 10000:
                break
            start = x.json()[-1][1]
        pd.DataFrame(rows, columns=["id", "t", "amount", "price"]).drop_duplicates("id").to_parquet(f, index=False)
d = {n: W.load(n) for n in ("BVIV", "EVIV")}
g = W.pair([W.weeks(x) for x in d.values()])
n = g - P
t = lambda x, k=2: W.M.nw(x.to_numpy(), k)
print("first day of the rule, before costs, bp a week: " + ", ".join(f"{(W.FIRST + k * W.D).day_name()} {1e4 * v:+.0f}" for k in range(7) for v in [(lambda s: W.pair([s(x) for x in d.values()]).mean())(lambda x, k=k: W.weeks(x.set_axis(x.index - k * W.D)))]))
print("one unit short all week: " + ", ".join(f"{k} {1e4 * np.nanmean(1 - W.at(x, q + 7 * W.D).mid.to_numpy() / W.at(x, q).mid.to_numpy()):+.0f}" for k, x in d.items() for q in [pd.date_range(W.FIRST, W.LAST - 7 * W.D, freq="7D") + H9]) + " bp before payments")
s = n.sort_values(ascending=False)
print(f"after costs: the 5 best weeks make {s[:5].sum() / n.sum():.0%} of the total; without the 13 best {1e4 * s[13:].mean():+.0f} bp a week; by year " + ", ".join(f"{y} {1e4 * v.mean():+.0f} (t {t(v):+.2f})" for y, v in n.groupby(n.index.year)))
m = n.groupby(n.index.to_period("M")).sum()
print(f"by months, after costs: t {m.mean() / m.std() * len(m) ** .5:+.2f}; before {(lambda q: q.mean() / q.std() * len(q) ** .5)(g.groupby(g.index.to_period('M')).sum()):+.2f}; the cost a side that leaves nothing: {1e4 * g.mean() / 4:.0f} bp; largest fall of the sum after costs {1e4 * (n.cumsum().cummax() - n.cumsum()).max():.0f} bp")
for name, x in d.items():
    q = pd.date_range(W.FIRST, W.LAST, freq="7D") + H9
    rise = pd.Series([x["index"][a:a + 2 * W.D].max() / x["index"][a - pd.Timedelta(minutes=2):a + W.WAIT].iloc[-1] - 1 for a in q], index=q).sort_values(ascending=False)
    own, idx = W.weeks(x).sum(axis=1, min_count=2), W.weeks(x, "index", pay=None).sum(axis=1, min_count=2)
    gap = (own - idx).dropna()
    print(f"{name}: largest rises of the index inside the short days, minute by minute: " + ", ".join(f"{k:%Y-%m-%d} {v:+.0%}" for k, v in rise[:4].items()) + f"; contract less index {1e4 * gap.mean():+.0f} bp a week (t {t(gap):+.2f})")
    k = pd.read_parquet(W.DATA / f"{name}_trades.parquet").sort_values("t")
    k.index = pd.to_datetime(k.t, unit="ms")
    out = {}
    for lab, late in (("6 hours", 6), ("24 hours", 24)):
        r = []
        for a in q:
            v = [k.price.iloc[i] if i < len(k) and k.index[i] - b <= pd.Timedelta(hours=late) else np.nan for b in (a, a + 2 * W.D, a + 4 * W.D) for i in [k.index.searchsorted(b)]]
            r.append(1 - v[1] / v[0] + v[2] / v[1] - 1)
        r = pd.Series(r).dropna()
        out[lab] = f"{len(r)} weeks {1e4 * r.mean():+.0f} (t {t(r):+.2f})"
    big = k[(k.amount.abs() * k.price >= 500) & (k.index >= "2026-01-01")]
    far = (np.sign(big.amount) * (big.price / x.mid.to_numpy()[x.index.searchsorted(big.index) - 1] - 1))
    print(f"  first real trade after each hour, at most late by: {out}; trades of 500 dollars or more in 2026: {len(big)}, middle distance to the middle price {1e4 * far.median():.0f} bp; dollars traded a day, middle day {(k.amount.abs() * k.price).groupby(k.index.date).sum().reindex(pd.date_range('2024-04-04', '2026-09-30').date, fill_value=0).median():.0f}")
W.FIRST = pd.Timestamp("2021-04-01")
y = W.pair([W.weeks(W.deribit(c), pay=None) for c in ("BTC", "ETH")])
print(f"Deribit's index since April 2021: {1e4 * y.mean():+.0f} bp a week (t {t(y):+.2f}); " + ", ".join(f"{k} {1e4 * v:+.0f}" for k, v in y.groupby(y.index.year).mean().items()))
