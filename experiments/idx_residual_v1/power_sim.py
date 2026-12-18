"""R564 power and false alarms, through the runner's own fit_rows(), signals(), trades() and decide().

Synthetic RTH days (225 weekdays from 2026-01-05, 09:30-16:00 ET) on a 1-minute path, so the runner's entry one
minute after T is simulated, not assumed:
- ES, ZN and the NQ residual move every minute with Student-t(4) innovations scaled to unit variance, an intraday
  U-shaped volatility (1.8x at the open and the close against midday, normalised to an RMS of 1) and one volatility
  multiplier a week (lognormal, sd 0.35);
- NQ = 1.3 ES - 0.08 ZN + residual; `sd` is the RMS 5-minute residual;
- a fraction `rev` of each 5-minute residual innovation reverses over the next 5 minutes, spread by a profile over
  minutes T+1..T+5: uniform (the entry at T+1 keeps 4/5 of it) or front-loaded (0.6 in the first minute: it keeps 0.4);
- observed closes carry a bid-ask bounce of half the spread, with a random sign (NQ 0.13, ES 0.18, ZN 0.7 bp);
- "monthly shocks" draws rev per month from N(rev, 0.15): dependence one level above the week clustering of the
  decision (CLAUDE.md step 4, L118).
Costs are the runner's micro costs.

usage: python power_sim.py [--sims 120] [--jobs 4] > power_sim.txt
       python power_sim.py --fa [--sims 150] >> power_sim.txt   (the week-only gross rule on the monthly-shock null)
"""
import argparse
from collections import Counter
from multiprocessing import Pool

import numpy as np
import pandas as pd

import run as r

UNIFORM = np.full(5, 0.2)
FRONT = np.array([0.6, 0.1, 0.1, 0.1, 0.1])
# name, residual sd (bp, 5 min), mean rev, sd of the monthly rev shock, profile
SCEN = [("null, sd 2.7", 2.7, 0.0, 0.0, UNIFORM),
        ("null with monthly rev shocks sd 0.15, sd 2.7", 2.7, 0.0, 0.15, UNIFORM),
        ("rev 0.15 uniform, sd 2.7", 2.7, 0.15, 0.0, UNIFORM),
        ("rev 0.25 uniform, sd 2.7", 2.7, 0.25, 0.0, UNIFORM),
        ("rev 0.35 uniform, sd 2.7", 2.7, 0.35, 0.0, UNIFORM),
        ("rev 0.50 uniform, sd 2.7", 2.7, 0.50, 0.0, UNIFORM),
        ("rev 0.35 front-loaded, sd 2.7", 2.7, 0.35, 0.0, FRONT),
        ("null, sd 5.5", 5.5, 0.0, 0.0, UNIFORM),
        ("rev 0.25 uniform, sd 5.5", 5.5, 0.25, 0.0, UNIFORM)]
DAYS = pd.bdate_range("2026-01-05", periods=225)
NMIN = 390                                     # one-minute returns a day, 09:30-16:00
HALF = {"NQ": 0.13, "ES": 0.18, "ZN": 0.7}     # half spreads, bp


def calendar():
    """Every minute 09:30-16:00 ET of every day (391 a day) in UTC, and the week and month of each day."""
    t = [pd.date_range(d + pd.Timedelta("09:30:00"), d + pd.Timedelta("16:00:00"), freq="1min") for d in DAYS]
    idx = pd.DatetimeIndex(np.concatenate([x.values for x in t])).tz_localize(r.TZ).tz_convert("UTC")
    week = pd.Index(DAYS.to_period("W").astype(str))
    month = pd.Index(DAYS.to_period("M").astype(str))
    return idx, week, month


def ushape():
    x = np.linspace(-1, 1, NMIN)
    u = np.sqrt(1 + 2.24 * x ** 2)            # variance 3.24x (1.8x in sd) at the ends against midday
    return u / np.sqrt(np.mean(u ** 2))


def tnoise(rng, shape):
    return rng.standard_t(4, shape) / np.sqrt(2.0)


def one(args):
    seed, sd, rev, shock, prof = args
    rng = np.random.default_rng(seed)
    idx, week, month = CAL
    D = len(DAYS)
    wk = pd.Series(np.exp(rng.normal(0, 0.35, week.nunique())), index=week.unique())[week].values
    rv = pd.Series(rev + shock * rng.normal(0, 1, month.nunique()), index=month.unique())[month].values
    scale = wk[:, None] * U[None, :]                                   # (D, 390)
    es = 12 / np.sqrt(5) * tnoise(rng, (D, NMIN)) * scale
    zn = 2 / np.sqrt(5) * tnoise(rng, (D, NMIN)) * scale
    u = sd / np.sqrt(5) * tnoise(rng, (D, NMIN)) * scale
    e5 = u.reshape(D, 78, 5).sum(-1)                                   # 5-minute residual innovations
    add = np.zeros((D, 78, 5))
    add[:, 1:, :] = -rv[:, None, None] * e5[:, :-1, None] * prof[None, None, :]
    res = u + add.reshape(D, NMIN)
    nq = 1.3 * es - 0.08 * zn + res
    out = {}
    for leg, x, p0 in (("NQ", nq, 25000.0), ("ES", es, 6900.0), ("ZN", zn, 112.0)):
        path = np.concatenate([np.zeros((D, 1)), np.cumsum(x, axis=1)], axis=1).ravel()   # 391 points a day
        path += np.repeat(np.r_[0.0, np.cumsum(x.sum(axis=1))[:-1]], NMIN + 1)            # days chained, no gap
        bounce = HALF[leg] * rng.choice([-1.0, 1.0], path.size)
        out[f"{leg}_close"] = p0 * np.exp((path + bounce) / r.BP)
        out[f"{leg}_iid"] = 1.0
    P = pd.DataFrame(out, index=idx)
    marks = P[P.index.minute % 5 == 0]                                 # 09:30, 09:35, ..., 16:00 each day
    R = pd.DataFrame({leg: r.five_min_returns(pd.DataFrame({"close": marks[f"{leg}_close"],
                                                           "iid": marks[f"{leg}_iid"]}))
                      for leg in ("NQ", "ES", "ZN")})
    S = r.signals(r.fit_rows(R))
    T = r.trades(S, P, lag=1, hold=5, tier="micro", rth=True)
    return r.decide(T), T.gross.mean(), T.net1.mean(), len(T), r.cluster_t(T.gross, T.week)[1]


def week_only(seed):
    """The monthly-shock null: the week-clustered gross t and the month sign-flip p of the primary trades."""
    seen = {}
    orig = r.decide

    def capture(T, **kw):
        seen["t"], seen["p"] = r.cluster_t(T.gross, T.week)[2], r.month_flip_p(T.gross, T.month)
        return orig(T, **kw)
    r.decide = capture
    try:
        one((seed, 2.7, 0.0, 0.15, UNIFORM))
    finally:
        r.decide = orig
    return seen["t"], seen["p"]


def init():
    global CAL, U
    CAL = calendar()
    U = ushape()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sims", type=int, default=120)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--fa", action="store_true")
    a = ap.parse_args()
    init()
    if a.fa:
        with Pool(a.jobs, initializer=init) as pool:
            res = np.array(pool.map(week_only, [1000 * i + 7 for i in range(a.sims)]))
        big = np.abs(res[:, 0]) >= 2
        print(f"monthly-shock null, sd 2.7, {a.sims} draws: gross |t| >= 2 (week clusters) {big.mean():.3f}; "
              f"with the month sign-flip p <= 0.05 as well {(big & (res[:, 1] <= 0.05)).mean():.3f}")
        return
    print(f"R564 power: {a.sims} draws a row; {len(DAYS)} days on a 1-minute path; entry T+1; t(4) innovations, "
          f"U-shaped intraday volatility, weekly volatility multiplier (lognormal sd 0.35), bid-ask bounce; runner's "
          f"micro costs; t clustered by week")
    print("| scenario | mean gross (bp) | week SE of gross | mean net 1x (bp) | trades | P(PASS) | P(FRAGILE) | P(LEAN) "
          "| P(COST-DEAD) | P(CONTINUATION) | P(NULL) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    with Pool(a.jobs, initializer=init) as pool:
        for name, sd, rev, shock, prof in SCEN:
            res = pool.map(one, [(1000 * i + 7, sd, rev, shock, prof) for i in range(a.sims)])
            c = Counter(v for v, *_ in res)
            g, n1, k, se = (np.mean([x[j] for x in res]) for j in (1, 2, 3, 4))
            f = lambda v: c[v] / a.sims
            print(f"| {name} | {g:+.2f} | {se:.2f} | {n1:+.2f} | {k:.0f} | {f('PASS'):.3f} | {f('FRAGILE'):.3f} | "
                  f"{f('LEAN'):.3f} | {f('COST-DEAD'):.3f} | {f('CONTINUATION'):.3f} | {f('NULL'):.3f} |", flush=True)


if __name__ == "__main__":
    main()
