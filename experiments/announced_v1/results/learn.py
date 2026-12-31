"""The rule on the days that chose it, 1 October 2025 to 30 June 2026, played by the lane's own program at the opening price of Binance's minutes (Lighter's own prices for a random sample: +24 bp an order against +28).
Then: what each choice is worth, the chance to see what is left, and one order by hand. usage: python experiments/announced_v1/results/learn.py"""
import pathlib
import sys

import numpy as np
import pandas as pd

R = pathlib.Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_announced_orders as ann  # noqa: E402

A, B = "2025-10-01", "2026-06-30"
o, daily, ids, cost = ann.load(); x = pd.read_parquet(ann.DATA / "binance_minutes.parquet"); PX = {s: (g.t.to_numpy("int64"), g.o.to_numpy(float)) for s, g in x.sort_values("t").groupby("sym")}


def minutes(z):
    t, p = PX.get(z.sym, (np.array([], "int64"), None)); i, j = np.searchsorted(t, [z.n, z.e + 60 * ann.M]); return {int(k): (v, 1.) for k, v in zip(t[i:j], p[i:j])} if p is not None else {}


def line(name, p, **k):
    r, m = ann.play(p, minutes, cost | k); g = ann.daily_gain(r, A, B); y = g.groupby(g.index.str[:7]).mean()
    print(f"{name:42s} {len(r):5d} orders {r.bp.mean():+6.1f} bp {g.mean():+6.2f} $ a day t {ann.t(g):+.1f} worst day {g.min():+.0f}; by month " + " ".join(f"{v:+.0f}" for v in y)); return r, g


p = ann.pick(o, daily, ids, A, B); r, g = line("THE RULE", p); print(f"  {(r.bp > 0).mean():.0%} of the orders above zero, held {r.held.mean():.0f} min, days above zero {(g > 0).mean():.0%}, best day {g.max():+.0f}, skew {g.skew():+.1f}, without its ten best days {g.sort_values().iloc[:-10].sum() / len(g):+.2f} $ a day")
for name, v in (("size from 1%", dict(SIZE=.01)), ("from 5%", dict(SIZE=.05)), ("from 10%", dict(SIZE=.1)), ("30 minutes at least", dict(SHORT=30)), ("up to a day", dict(LONG=1440)), ("one at once", dict(OPEN=1)), ("eight at once", dict(OPEN=8))):
    old = {a: getattr(ann, a) for a in v}; [setattr(ann, a, b) for a, b in v.items()]; line("  " + name, ann.pick(o, daily, ids, A, B)); [setattr(ann, a, b) for a, b in old.items()]
line("  the other side", p.assign(buy=~p.buy)); late = p.assign(n=p.n + 5 * ann.M); line("  entry five minutes later", late[late.e > late.n]); day = 1440 * ann.M; line("  the same hours the day before", p.assign(n=p.n - day, e=p.e - day))
w = r.assign(m=r.day.str[:7]).groupby("who").bp.agg(["mean", "size"]); w = w[w["size"] >= 5]; print(f"accounts with five orders or more: {len(w)}, {(w['mean'] > 0).mean():.0%} above zero, middle one {w['mean'].median():+.1f} bp; the largest sends {r.who.value_counts(normalize=True).iloc[0]:.0%} of the orders; without it {r[r.who != r.who.value_counts().index[0]].bp.mean():+.1f} bp")
rng = np.random.default_rng(1445); c = g.to_numpy() - g.mean(); n = len(ann.pick(o, daily, ids)) / 92 / (len(p) / 273); print(f"orders a day in the read against these days: x{n:.2f}")
for keep in (1., .5, .25, .1, 0.):                                               # weeks drawn whole; the swing grows with the square root of the number of orders
    W = []; 
    for _ in range(4000):
        i = np.concatenate([np.arange(k, k + 7) % len(c) for k in rng.integers(0, len(c), 14)])[:92]; W.append(ann.word(pd.Series(c[i] * n ** .5 + keep * g.mean() * n)))
    print(f"  {keep:.0%} of the learning gain kept ({keep * g.mean() * n:+.1f} $ a day): " + ", ".join(f"{k} {W.count(k) / 4000:.0%}" for k in ("PAYS", "UNDECIDED", "GONE", "LOSES")))
z = next(z for z in p.itertuples() if z.n in minutes(z) and z.e in minutes(z)); m = minutes(z); print("one order by hand:", z.coin, pd.Timestamp(z.start, unit="ms"), "buy" if z.buy else "sale", f"{z.minutes} min planned, {(z.e - z.n) / ann.M:.0f} held; prices {m[z.n][0]:.6g} then {m[z.e][0]:.6g}; {(1 if z.buy else -1) * 1e4 * (m[z.e][0] / m[z.n][0] - 1):+.1f} bp before cost")
