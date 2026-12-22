"""M584 (MB1): after a calm week, more than half of the market breaks its one-week low on one day. Does a short with a stop of one
daily deviation and a target of four pay? The crypto rule of the chart lane, carried to US shares without a change of number:
one week = 5 trading days, 30 days = 21 trading days, 14 days at most = 10 trading days. Entry at the next day's close.

usage: python scripts/measure_market_break.py 49_Industry_Portfolios_Daily.csv
"""
import sys

import numpy as np
import pandas as pd


def load(path):
    rows, on = [], False
    for line in open(path):
        if line.startswith("  Average Value Weighted Returns -- Daily"):
            on = True
        elif on and line.startswith(","):
            names = [x.strip() for x in line.strip().split(",")[1:]]
        elif on and line[:8].isdigit():
            rows.append([float(x) for x in line.split(",")])
        elif on and rows:
            break
    a = np.array(rows)
    r = pd.DataFrame(a[:, 1:], columns=names, index=pd.to_datetime(a[:, 0].astype(int).astype(str)))
    r = r.where(r > -99) / 100
    return r[r.index < "2026-10-01"]


def signals(r):
    ix = (1 + r.fillna(0)).cumprod().where(r.notna())
    low = ix.shift(1).rolling(5).min()
    share = (ix < low).sum(axis=1) / (ix.notna() & low.notna()).sum(axis=1)
    m = r.mean(axis=1)
    calm = (m.rolling(5).std().shift(1) / m.rolling(21).std().shift(6)) < 0.8
    hit = (share > 0.5) & (share.shift(1) <= 0.5)
    return m, calm, hit, m.rolling(21).std().shift(1)


def trade(m, sd, i, stop=1.0, target=4.0, cap=10, delay=1):
    """Short the basket at the close of day i + delay, watched at closes. Gain in simple return, how it ended."""
    lvl = 1.0
    v = sd[i]
    for k in range(i + delay + 1, i + delay + 1 + cap):
        lvl *= 1 + m[k]
        x = -np.log(lvl)
        if x <= -stop * v:
            return 1 - lvl, 0
        if x >= target * v:
            return 1 - lvl, 1
    return 1 - lvl, 2


def book(m, sd, days):
    out, last = [], -10
    for i in days:
        if i - last >= 5 and i > 40 and i + 12 < len(m):
            out.append((i, *trade(m, sd, i)))
            last = i
    return pd.DataFrame(out, columns=["i", "gain", "end"])


def show(tag, b, idx):
    y = b.gain - 4e-4
    z = b[b.end < 2]
    print(f"{tag:34s} n {len(b):5d} net {1e4 * y.mean():6.1f} bp t {y.mean() / y.std() * np.sqrt(len(y)):5.2f} | up {np.mean(y > 0):.2f} target first {np.mean(z.end == 1):.3f}"
          f" | skew {y.skew():4.1f} | three best {y.nlargest(3).sum() * 1e4:6.0f} of {y.sum() * 1e4:7.0f} bp")


def main():
    r = load(sys.argv[1])
    m, calm, hit, sd = signals(r)
    idx, M, S = r.index, m.to_numpy(), sd.to_numpy()
    print(f"{idx[0]:%Y-%m-%d} to {idx[-1]:%Y-%m-%d}, {len(idx)} days")
    pick = lambda c: np.flatnonzero(c.fillna(False).to_numpy())
    main_ = book(M, S, pick(hit & calm))
    show("break after a calm week", main_, idx)
    for a, b in (("1926", "1962"), ("1963", "1989"), ("1990", "2009"), ("2010", "2026")):
        w = (idx[main_.i] >= a) & (idx[main_.i] <= b + "-12-31")
        show(f"  {a} to {b}", main_[w], idx)
    show("break without calm", book(M, S, pick(hit & ~calm)), idx)
    show("calm week, no break", book(M, S, pick(~hit & calm)), idx)
    g = np.random.default_rng(0)
    pool = np.flatnonzero(np.isfinite(S))[60:-20]
    sims = [book(M, S, np.sort(g.choice(pool, len(main_), replace=False))).gain.mean() * 1e4 - 4 for _ in range(300)]
    print(f"same trade on random days: mean {np.mean(sims):.1f} bp, sd {np.std(sims):.1f}; share of draws at or above the rule {np.mean(np.array(sims) >= 1e4 * main_.gain.mean() - 4):.3f}")


if __name__ == "__main__":
    main()
