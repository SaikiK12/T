"""Sizing rules for the two-direction Kraken/Hyperliquid carry book (SIZING, experiments/x_sizing_v1, R871-R874).
Pure functions: no network, no file, no order, no key. lab/sizing.py is the older M476 sizer (hashed by a_levbook_v1).

Units. r is the book's daily return at 1x (both accounts hold equity equal to their gross notional, lab.xfund.net).
At leverage l (leg notional / account equity) the day returns l r. Total capital C = 2 account equities, so one leg's
notional is l C / 2 and changing l by dl trades |dl| C / 2 of notional on each leg: at `cost_per_notional` (25.6 bp for
both legs together, scripts/tail_evt_run.py COST) the change costs cost_per_notional / 2 |dl| of NAV.

- CPPI (Black-Jones 1987, Perold-Sharpe 1988; ATLAS-T M930): exposure E = min(m (NAV - F), L_max NAV), F = floor share
  x running NAV peak (ratchet). The floor holds while no day loses more than 1/m of exposure (gap risk).
- Exact Kelly (Thorp; ATLAS-T M938): f* = argmax E log(1 + f X - J(f)), J the liquidation jumps at leverage f.
- Mixed-account band replay with an extra trigger (T2): REBALANCE's band rule (lab.rebalance) for two accounts that
  each hold longs and shorts, plus a re-centre transfer on trigger days.
"""
from __future__ import annotations

import math

import numpy as np

from .rebalance import centre_split, distance, transfer_cost

COST_PER_NOTIONAL = 18.0e-4 + 7.6e-4     # Kraken 18 bp + HL 7.6 bp per unit of notional traded (CASCADE / TAILEVT)


def book_return(gross, legs, lev=1.0, cost=7e-4, slots=20):
    """lab.xfund.net scaled by leverage: lev (gross - cost legs) / (2 slots)."""
    return lev * (np.asarray(gross, float) - cost * np.asarray(legs, float)) / (2.0 * slots)


def switch_cost(dl, cost_per_notional=COST_PER_NOTIONAL):
    """Cost, as a fraction of NAV, of changing the leverage by dl (both legs re-sized)."""
    return 0.5 * cost_per_notional * abs(dl)


def run_policy(r, lev_fn, cost_per_notional=COST_PER_NOTIONAL, transfer_bp=None, floor_frac=0.9):
    """Replay a daily leverage rule on returns r (at 1x). lev_fn(nav, floor) -> leverage held over the next day.
    transfer_bp(l) -> bp/day of NAV charged for margin transfers at leverage l. The entry from 0 pays its cost.
    Returns daily log returns, the leverage path, the NAV path and floor-breach days (NAV below the floor that held
    when the day's exposure was set)."""
    r = np.asarray(r, float)
    nav, peak, prev = 1.0, 1.0, 0.0
    logs, levs, navs, breaches = [], [], [], []
    for t, x in enumerate(r):
        floor = floor_frac * peak
        lv = float(lev_fn(nav, floor))
        g = 1.0 - switch_cost(lv - prev, cost_per_notional)
        g *= 1.0 + lv * x - (transfer_bp(lv) * 1e-4 if transfer_bp else 0.0)
        g = max(g, 1e-12)
        nav_new = nav * g
        if nav_new < floor:
            breaches.append(t)
        logs.append(math.log(g))
        levs.append(lv)
        nav, prev = nav_new, lv
        peak = max(peak, nav)
        navs.append(nav)
    return {"log": np.array(logs), "lev": np.array(levs), "nav": np.array(navs), "breaches": breaches}


def cppi_lev(m, l_max=3.0):
    """CPPI leverage: min(m (NAV - F), L_max NAV) / NAV, 0 at or below the floor."""
    return lambda nav, floor: min(max(m * (nav - floor), 0.0), l_max * nav) / nav


def const_lev(L):
    return lambda nav, floor: L


def path_stats(logret, months=None):
    """E log growth (bp/day), skew of daily simple returns, max drawdown, worst calendar month (simple return)."""
    lr = np.asarray(logret, float)
    s = np.expm1(lr)
    nav = np.exp(np.cumsum(lr))
    dd = 1.0 - nav / np.maximum.accumulate(np.concatenate([[1.0], nav]))[1:]
    sd = s.std()
    skew = float(((s - s.mean()) ** 3).mean() / sd ** 3) if sd > 0 else 0.0
    out = {"elog_bp_day": 1e4 * float(lr.mean()), "mean_bp_day": 1e4 * float(s.mean()), "skew": skew,
           "max_dd": float(dd.max()) if len(dd) else 0.0}
    if months is not None:
        months = np.asarray(months)
        wm = min(float(np.expm1(lr[months == k].sum())) for k in np.unique(months))
        out["worst_month"] = wm
    return out


def block_bootstrap_years(x, rng, n_years, days=365, block=13):
    """(n_years, days) circular block-bootstrap draws of the daily series x."""
    x = np.asarray(x, float)
    T = len(x)
    k = int(math.ceil(days / block))
    idx = ((rng.integers(0, T, (n_years, k))[:, :, None] + np.arange(block)) % T).reshape(n_years, -1)[:, :days]
    return x[idx]


def kelly_curve(x, f_grid, weights=None, jumps=None):
    """E log(1 + f X - J(f)) for each f in f_grid. x: outcomes (draws, or support points with `weights`).
    jumps(f) -> array like x of jump losses at leverage f (None: no jump). Values at or below -1 give -inf."""
    x = np.asarray(x, float)
    w = np.full(len(x), 1.0 / len(x)) if weights is None else np.asarray(weights, float) / np.sum(weights)
    out = []
    for f in f_grid:
        g = 1.0 + f * x - (jumps(f) if jumps is not None else 0.0)
        out.append(-math.inf if np.any(g <= 0) else float(np.sum(w * np.log(g))))
    return np.array(out)


def kelly_exact(x, f_grid, weights=None, jumps=None):
    """argmax over f_grid of kelly_curve; returns (f*, growth at f*)."""
    c = kelly_curve(x, f_grid, weights, jumps)
    i = int(np.argmax(c))
    return float(f_grid[i]), float(c[i])


def mu_over_var(x):
    x = np.asarray(x, float)
    return float(x.mean() / x.var())


def liq_loss(f, mm, d, extra=0.00175, venue_share=0.5):
    """Loss of capital when one account is liquidated at leverage f (lab.allocator.book_returns): the account's
    maintenance at the moved price plus the re-entry cost, on its share of the capital."""
    return venue_share * f * (mm * (1.0 + d) + extra)


def replay_mixed(R_k, X_k, R_h, X_h, lev, mm_k, mm_h, s=0.6, fixed=0.0, trigger=None, off_centre=0.01, near=0.8,
                 side_k=-1, side_h=-1, liq_extra=0.00175):
    """Two accounts, each with gross notional N = lev total / 2, daily bars. R_*: the account's P&L over the day per
    unit of its gross notional (signed); X_*: its adverse excursion within the day (>= 0, per unit of notional).
    Distances by lab.rebalance.distance with side_* (-1, the short-side formula, is the smaller and is used for mixed
    accounts). Each day: liquidation if X >= distance (the account loses what it holds at that point, re-opened for
    liq_extra N, re-split at once); then REBALANCE's band rule (re-centre when either distance < s x the centre
    distance). trigger[t] True: before day t's move, re-centre if Kraken's equity is more than off_centre x total from
    the centre split (pre-positioning). Returns counts per path."""
    total = 1.0
    N = lev * total / 2.0
    e_k, e_h = centre_split(total, N, mm_k, mm_h)
    out = {"transfers": 0, "pre": 0, "liq": 0, "near": 0, "cost": 0.0, "loss_liq": 0.0, "closest": 0.0, "days": 0}

    def recentre():
        nonlocal e_k, e_h
        c = transfer_cost(1.0, fixed, 0.0)
        e_k, e_h = centre_split(e_k + e_h - c, N, mm_k, mm_h)
        out["transfers"] += 1
        out["cost"] += c

    for t in range(len(R_k)):
        if trigger is not None and trigger[t]:
            ck, _ = centre_split(e_k + e_h, N, mm_k, mm_h)
            if abs(e_k - ck) > off_centre * (e_k + e_h):
                recentre()
                out["pre"] += 1
        dk, dh = distance(e_k, N, mm_k, side_k), distance(e_h, N, mm_h, side_h)
        ratio = max(X_k[t] / dk if dk > 0 else math.inf, X_h[t] / dh if dh > 0 else math.inf)
        out["closest"] = max(out["closest"], ratio)
        out["near"] += int(ratio >= near)
        lk, lh = X_k[t] >= dk, X_h[t] >= dh
        if lk or lh:
            counter = e_k + N * R_k[t] + e_h + N * R_h[t]
            e_k = 0.0 if lk else e_k + N * R_k[t]
            e_h = 0.0 if lh else e_h + N * R_h[t]
            re = N * liq_extra * (int(lk) + int(lh))
            out["loss_liq"] += counter - (e_k + e_h - re)
            out["liq"] += int(lk) + int(lh)
            tot = e_k + e_h - re
            if tot <= 0:
                break
            N = lev * tot / 2.0
            e_k, e_h = centre_split(tot, N, mm_k, mm_h)
            out["transfers"] += 1
        else:
            e_k += N * R_k[t]
            e_h += N * R_h[t]
        out["days"] += 1
        ck, _ = centre_split(e_k + e_h, N, mm_k, mm_h)
        dc = distance(ck, N, mm_k, side_k)
        if min(distance(e_k, N, mm_k, side_k), distance(e_h, N, mm_h, side_h)) < s * dc:
            recentre()
    out["total_end"] = e_k + e_h
    return out
