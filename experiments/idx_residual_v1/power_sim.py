"""R564 power and false alarms, through the runner's own signals(), trades() and decide().

Synthetic RTH days (225 weekdays from 2026-01-05, 09:30-16:00 ET, 78 five-minute returns a day): ES and ZN returns
are Gaussian, NQ = 1.3 ES - 0.08 ZN + e_t - rev x e_(t-1), so a fraction `rev` of each residual reverses in the next
5 minutes. Every week draws one volatility multiplier (lognormal, sd 0.35), dependence one level above the day
clustering the decision uses (L118). Prices move only at the 5-minute marks, so the entry one minute after T fills at
T's price (the runner's lag-1 cell without the asynchronous-close effect). Costs are the runner's micro costs.

usage: python power_sim.py [--sims 150] > power_sim.txt
"""
import argparse
from collections import Counter

import numpy as np
import pandas as pd

import run as r

SCEN = [("null, residual sd 2.7 bp", 2.7, 0.0), ("rev 0.15, sd 2.7", 2.7, 0.15), ("rev 0.25, sd 2.7", 2.7, 0.25),
        ("rev 0.35, sd 2.7", 2.7, 0.35), ("rev 0.50, sd 2.7", 2.7, 0.50), ("null, residual sd 5.5 bp", 5.5, 0.0),
        ("rev 0.25, sd 5.5", 5.5, 0.25)]
DAYS = pd.bdate_range("2026-01-05", periods=225)


def marks():
    """The 5-minute marks of every day (79 a day, 09:30 to 16:00 ET) in UTC."""
    t = [pd.date_range(d + pd.Timedelta("09:30:00"), d + pd.Timedelta("16:00:00"), freq="5min") for d in DAYS]
    return pd.DatetimeIndex(np.concatenate([x.values for x in t])).tz_localize(r.TZ).tz_convert("UTC")


def one(seed, s_e, rev, M):
    rng = np.random.default_rng(seed)
    n = len(M)
    week = pd.DatetimeIndex(M).tz_convert(r.TZ).tz_localize(None).to_period("W").astype(str)
    mult = pd.Series(np.exp(rng.normal(0, 0.35, len(set(week)))), index=sorted(set(week)))[week].values
    es = rng.normal(0, 14, n) * mult
    zn = rng.normal(0, 2, n) * mult
    e = rng.normal(0, s_e, n) * mult
    nq = 1.3 * es - 0.08 * zn + e
    nq[1:] -= rev * e[:-1]
    first = np.r_[True, np.diff(M.asi8) > 5 * 60 * 10**9]      # the day's first mark has no 5-minute return
    for a in (es, zn, nq):
        a[first] = 0.0
    R = pd.DataFrame({"NQ": nq, "ES": es, "ZN": zn}, index=M)
    R[first] = np.nan
    S = r.signals(R)
    pn = 25000 * np.exp(np.cumsum(nq) / r.BP)
    pe = 6900 * np.exp(np.cumsum(es) / r.BP)
    grid = pd.DatetimeIndex(np.concatenate([(M + pd.Timedelta(minutes=k)).asi8 for k in range(5)])).tz_localize("UTC")
    src = pd.DataFrame({"NQ_close": np.tile(pn, 5), "ES_close": np.tile(pe, 5)}, index=grid)
    P = src[~src.index.duplicated()].sort_index()
    P["NQ_iid"], P["ES_iid"] = 1.0, 1.0
    T = r.trades(S, P, lag=1, hold=5, tier="micro", rth=True)
    return r.decide(T), T.gross.mean(), T.net1.mean(), len(T)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sims", type=int, default=150)
    a = ap.parse_args()
    M = marks()
    print(f"R564 power: {a.sims} draws a row; {len(DAYS)} days, {len(M)} marks; runner's micro costs; weekly vol "
          f"multiplier lognormal sd 0.35")
    print("| scenario | mean gross (bp) | mean net 1x (bp) | trades | P(PASS) | P(FRAGILE) | P(LEAN) | P(COST-DEAD) | "
          "P(CONTINUATION) | P(NULL) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, s_e, rev in SCEN:
        res = [one(1000 * i + 7, s_e, rev, M) for i in range(a.sims)]
        c = Counter(v for v, *_ in res)
        g = np.mean([x[1] for x in res])
        n1 = np.mean([x[2] for x in res])
        k = np.mean([x[3] for x in res])
        f = lambda v: c[v] / a.sims
        print(f"| {name} | {g:+.2f} | {n1:+.2f} | {k:.0f} | {f('PASS'):.3f} | {f('FRAGILE'):.3f} | {f('LEAN'):.3f} | "
              f"{f('COST-DEAD'):.3f} | {f('CONTINUATION'):.3f} | {f('NULL'):.3f} |", flush=True)


if __name__ == "__main__":
    main()
