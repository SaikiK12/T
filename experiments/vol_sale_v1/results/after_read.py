"""After the read of R592: is the gain an error, one coin, one stretch, or a price nobody got? Descriptive; no new trial."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT)]
import run_vol_sale as M

H, none = M.HOUR, np.array([])
R = pd.read_csv(ROOT / "experiments/vol_sale_v1/results/weeks.csv")
t = M.options()


def gain(coin, te, E, K, iv, step=1, late=0, S=None):
    """Bp of the coin before costs; hedge every `step` hours, on prices `late` hours old when they are used."""
    P, F_t, F_r = S or M.prices(coin)
    a, b = (te - M.T0) // H, (E - M.T0) // H
    x, n = P[a:b + 1], b - a
    c, p, _ = M.V.bs(x[0], K, n / 8760, iv / 100)
    d = np.array([2 * M.V.ncdf(M.V.bs(x[i], K, (n - i) / 8760, iv / 100)[2]) - 1 for i in range(n)])
    d = d[np.arange(n) // step * step]
    if late:
        d = np.r_[[0.] * late, d[:-late]]
    ok = (F_t > te) & (F_t <= E)
    pay = sum(d[min((f - te) // H - 1, n - 1)] * x[(f - te) // H] * r for f, r in zip(F_t[ok], F_r[ok]))
    return 1e4 * (c + p - abs(x[-1] - K) + d @ np.diff(x) - pay) / x[0]


def line(label, g):
    g = np.asarray(g)
    print(f"{label:74s} {len(g):4d} weeks {g.mean():+7.1f} (t {M.nw(g):+.2f})")


rng = np.random.default_rng(592)
sim = []
for iv in rng.choice(R.iv[R.coin.isin(M.MAIN)], 3000):
    S = 100 * np.exp(np.r_[0, np.cumsum(rng.normal(-(iv / 100) ** 2 / 2 / 8760, iv / 100 / 8760 ** .5, 167))])
    sim.append(gain("x", M.T0, M.T0 + 167 * H, 100 * np.exp(rng.uniform(-.03, .03)), iv, S=(S, none, none)))
print(f"made-up weeks that move exactly as the volatility sold: {np.mean(sim):+.1f} bp (error {np.std(sim) / len(sim) ** .5:.1f}); must be 0")
n, N = 167, 40_000                                                # the same on 40,000 weeks at once
iv, K = rng.choice([.45, .7, 1.], N), 100 * np.exp(rng.uniform(-.03, .03, N))
s = (iv / 8760 ** .5)[:, None]
x = 100 * np.exp(np.c_[np.zeros(N), np.cumsum(rng.normal(-s ** 2 / 2, s, (N, n)), 1)])
z = np.linspace(-8, 8, 40_001)
Z = np.array([M.V.ncdf(a) for a in z])
v = iv[:, None] * ((n - np.arange(n)) / 8760) ** .5
d1 = np.log(x[:, :-1] / K[:, None]) / v + v / 2
g = 100 * (2 * (100 * np.interp(d1[:, 0], z, Z) - K * np.interp(d1[:, 0] - v[:, 0], z, Z)) - 100 + K - abs(x[:, -1] - K) + ((2 * np.interp(d1, z, Z) - 1) * np.diff(x, axis=1)).sum(1))
print(f"the same on {N:,} weeks: {g.mean():+.2f} bp (error {g.std() / N ** .5:.2f})")
del x, d1
for c in M.MAIN:
    P = M.prices(c)
    r = R[R.coin == c]
    e = [(int(pd.Timestamp(f).value // 10 ** 6) + h * H, int(pd.Timestamp(f).value // 10 ** 6) + 176 * H, k, v) for f, h, k, v in zip(r.friday, r.hour, r.strike, r.iv)]
    line(f"{c}: before costs, written a second time", [gain(c, *x, S=P) for x in e])
    line("  hedged on prices one hour old", [gain(c, *x, late=1, S=P) for x in e])
    line("  hedged every 4 hours", [gain(c, *x, step=4, S=P) for x in e])
    line("  hedged every 24 hours", [gain(c, *x, step=24, S=P) for x in e])
    line("  sold 2 points of volatility lower", [gain(c, a, b, k, v - 2, S=P) for a, b, k, v in e])
    x = t[(t.coin == c) & (t.direction == "sell")]
    real, size, n = [], [], []
    for (te, E, K, v), f in zip(e, r.friday):
        d = int(pd.Timestamp(f).value // 10 ** 6)
        y = x[(x.E == E) & (x.timestamp >= d + 8 * H) & (x.timestamp < d + 12 * H) & ((x.K / x.index_price - 1).abs() <= .05)]
        z = [M.implied(p, i, k, (E - s) / H / 8760, q) for p, i, k, s, q in zip(y.price, y.index_price, y.K, y.timestamp, y.cp)]
        z = np.array([a for a in z if np.isfinite(a)])
        if len(z):
            real.append(gain(c, d + 12 * H, E, y.K.iloc[-1], np.median(z), S=P) - 7.5)
            size.append(y.amount.sum() * y.index_price.iloc[-1])
            n.append(np.median(z) - v)
    line("  at the middle price real sellers got, 08:00 to 12:00, sold at 12:00, fees off", real)
    print(f"  real sellers' volatility minus the one used: middle {np.median(n):+.2f} points, mean {np.mean(n):+.2f}; sold near the money in those 4 hours: middle {np.median(size):,.0f} dollars of coin, 10% {np.percentile(size, 10):,.0f}")
    print(f"  volatility sold {r.iv.mean():.1f}, realised {r.realised.mean():.1f}, middle of each {r.iv.median():.1f} and {r.realised.median():.1f}; weeks realised above sold {np.mean(r.realised > r.iv):.0%}; smallest trade {x.amount.min():g} coins")
    g = r.gross - r.cost
    q = r.friday.str[:7].str.replace("-0[1-3]$", " Q1", regex=True).str.replace("-0[4-6]$", " Q2", regex=True).str.replace("-0[7-9]$", " Q3", regex=True).str.replace("-1[0-2]$", " Q4", regex=True)
    print("  after costs, by quarter: " + ", ".join(f"{a} {b:+.0f}" for a, b in g.groupby(q).mean().items()))

print("\nOne account only: the hedge on Deribit's own perpetual, at 5 bp a side (its list says 3.5), option costs 19.5 bp; the hour of the hedge is that of the sale")
book = {}
for step in (1, 8, 24):
    for c in M.MAIN:
        P = M.prices(c)
        S, g, q = P[0], [], []
        r = R[R.coin == c]
        for f, h, K, iv in zip(r.friday, r.hour, r.strike, r.iv):
            d = int(pd.Timestamp(f).value // 10 ** 6)
            a, n = (d + h * H - M.T0) // H, 176 - h
            x = [2 * M.V.ncdf(M.V.bs(S[a + i], K, (n - i) / 8760, iv / 100)[2]) - 1 for i in range(0, n, step)]
            q.append(abs(x[0]) + np.abs(np.diff(x)).sum() + abs(x[-1]))
            g.append(gain(c, d + h * H, d + 176 * H, K, iv, step=step, S=P) - 19.5 - 5 * q[-1])
        book[c] = pd.Series(g, r.friday)
        line(f"  {c}, hedged every {step} h, {np.mean(q):.1f} coins traded a week", g)
    z = pd.concat(book.values(), axis=1).mean(axis=1)
    line(f"  half each, hedged every {step} h", z)
    line(f"    of which from April 2026 (worst week of all: {z.min():+.0f})", z[z.index >= "2026-04"])
