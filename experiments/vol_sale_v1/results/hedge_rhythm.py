# After R592's read, on weeks already read (BTC and ETH from R409's rows, SOL and XRP from R592's, December 2024 to September 2026): how often should the hedge be remade, and at which hour of the day?
# every p hours, all p starting hours; or only when the hedge is off by more than a band. Costs: options as in R409 and R592, hedge at 5 bp a side on one account, or at the measured cost of a venue without fees. Funding left out (it takes about 2 bp a week).
import csv
import sys
sys.path[:0] = ["scripts", "."]
import numpy as np
import pandas as pd
import run_vol_sale as M

OPT = {"BTC": 17.33, "ETH": 19.4, "SOL": 19.5, "XRP": 19.5}
z = np.linspace(-9, 9, 36001)
Z = np.array([M.V.ncdf(a) for a in z])
F = lambda x: np.interp(x, z, Z)
W = [(r["coin"], r["entry_utc"][:10], int(r["entry_utc"][11:13]), float(r["K"]), float(r["iv_mid"])) for r in csv.DictReader(open("experiments/vrpsell_v2/results/weeks.csv")) if r["entry_utc"] >= "2024-12"]
W += [(r["coin"], r["friday"], int(r["hour"]), float(r["strike"]), float(r["iv"])) for r in csv.DictReader(open("experiments/vol_sale_v1/results/weeks.csv")) if r["coin"] in M.MAIN]
P = {c: M.prices(c)[0] for c in OPT}
n = 167
X = np.full((len(W), n + 1), np.nan)
for i, (c, f, h, *_) in enumerate(W):
    a = (int(pd.Timestamp(f).value // 10 ** 6) + h * M.HOUR - M.T0) // M.HOUR
    m = 176 - h                                                    # hours to the end, 167 for a sale at 09:00; a later sale sits at the right of its row
    X[i, n - m:] = P[c][a:a + m + 1]
s0 = np.array([176 - w[2] for w in W])
S0 = X[np.arange(len(W)), n - s0]
X = X / S0[:, None]
K, IV = np.array([w[3] for w in W]) / S0, np.array([w[4] for w in W]) / 100
C, D = np.array([w[0] for w in W]), np.array([w[1] for w in W])
OC, SIDE = np.array([OPT[c] for c in C]), np.array([M.SIDE[c] for c in C])
tau = (n - np.arange(n)) / 8760
v = IV[:, None] * tau ** .5
tgt = 2 * F(np.log(X[:, :-1] / K[:, None]) / v + v / 2) - 1
v0 = IV * (s0 / 8760) ** .5
d0 = -np.log(K) / v0 + v0 / 2
PR = 2 * (F(d0) - K * F(d0 - v0)) - (1 - K)
assert np.isfinite(X[:, -1]).all() and (np.isnan(X).sum(1) == n - s0).all()


def play(p=None, off=0, band=None):
    h, cash, q = (np.zeros(len(W)) for _ in range(3))
    for i in range(n):
        on, first = i >= n - s0, i == n - s0
        new = np.where(first, tgt[:, i], h)
        if band is None:
            new = np.where(on & ((i - (n - 167) - off) % p == 0), tgt[:, i], new)
        else:
            new = np.where(on & ~first, np.clip(h, tgt[:, i] - band, tgt[:, i] + band), new)
        x = np.where(on, X[:, i], 0.)
        q += np.where(on, abs(new - h) * x, 0)
        h = np.where(on, new, 0.)
        cash += np.where(on, h * (X[:, i + 1] - x), 0)
    return 1e4 * (PR - abs(X[:, -1] - K) + cash), q + abs(h) * X[:, -1]


def book(g, coins):
    k = np.isin(C, coins)
    return pd.Series(g[k]).groupby(D[k]).mean().to_numpy()


SETS = (("four coins", tuple(OPT)), ("SOL and XRP", M.MAIN), ("XRP", ("XRP",)), ("SOL", ("SOL",)))
for lab, side in (("one account, 5 bp a side", 5.), ("a venue without fees, measured cost", SIDE)):
    print(f"{lab}: bp of the coins a week after costs")
    for name, c in SETS:
        for p in (1, 4, 8, 24):
            r = [book(g - OC - side * q, c) for g, q in (play(p, o) for o in range(p))]
            m = [x.mean() for x in r]
            i = int(np.argsort(m)[len(m) // 2])
            print(f"  {name:12s} every {p:2d} h: middle of the {p:2d} starting hours {np.median(m):+6.1f} (from {min(m):+.1f} to {max(m):+.1f}); t of the middle one {M.nw(r[i]):+.2f}, deviation {r[i].std():.0f}, worst week {np.median([x.min() for x in r]):.0f}")
        for b in (.05, .1, .2):
            g, q = play(band=b)
            x = book(g - OC - side * q, c)
            print(f"  {name:12s} when off by {b:.2f} coin: {x.mean():+6.1f}; t {M.nw(x):+.2f}, deviation {x.std():.0f}, worst week {x.min():.0f}; coins traded {book(q, c).mean():.1f}")
