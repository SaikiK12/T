"""Yield triangle (YIELDTRI, R884): a staker's LST held long against a perp short, per day and per unit of capital.

Units: bp of notional per day unless a name says "cap" (bp of total capital per day). Funding f is the rate received
by shorts (the panel's rate_per_hour: positive = longs pay shorts). All formulas are small and pure so that each has a
known-answer test (tests/test_x_yieldtri.py).

S1: LST in a wallet + perp short on venue v with margin N/L in USDC: capital K = N (1 + 1/L), so the notional share of
capital is n = 1 / (1 + 1/L). Quantities stay fixed between rebalances, so the notional share drifts with the price:
n_t = n (1 + x_t), x_t the price move since the last reset. A band rule resets to n when |x| >= band * x_liq.
S2: an LST posted as collateral at LTV a with a same-size short on the same venue: K = N, liquidation only on a rally of
(a - mm) / (1 - a + mm).
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np

BP = 1e4
DAYS = 365.0


def daily_funding_bp(rates_per_hour: Sequence[float], min_hours: int = 20) -> float:
    """Funding received by a short over one UTC day, bp of notional: 24 x the mean hourly rate (NaN if too few)."""
    r = np.asarray(rates_per_hour, float)
    r = r[np.isfinite(r)]
    if r.size < min_hours:
        return float("nan")
    return float(r.mean() * 24.0 * BP)


def log_change_bp(p0: float, p1: float) -> float:
    """log(p1 / p0) in bp."""
    return math.log(p1 / p0) * BP


def s1_notional_pnl_bp(lst0, lst1, spot0, spot1, perp0, perp1, funding_bp):
    """Per-notional P&L of LST long + perp short over one day (log approximation, bp):
    staking/depeg leg d log(LST/spot) + basis leg [d log spot - d log perp] + funding to the short."""
    stake = log_change_bp(lst0 / spot0, lst1 / spot1)
    basis = log_change_bp(spot0, spot1) - log_change_bp(perp0, perp1)
    return stake, basis, funding_bp


def notional_share(leverage: float) -> float:
    """S1: notional per unit of capital when the short holds margin N / L beside an LST worth N."""
    return 1.0 / (1.0 + 1.0 / leverage)


def short_liq_move(leverage: float, mm: float) -> float:
    """Rally x that liquidates a short with margin N / L and maintenance mm x notional: N/L - N x = mm N (1 + x)."""
    return (1.0 / leverage - mm) / (1.0 + mm)


def collateral_liq_move(ltv: float, mm: float) -> float:
    """S2: rally x that liquidates a short of notional N backed by an LST worth N counted at LTV a:
    a N (1 + x) - N x = mm N (1 + x)  ->  x = (a - mm) / (1 - a + mm)."""
    return (ltv - mm) / (1.0 - ltv + mm)


def hazard_bp_day(rate_per_year: float, severity: float, share: float = 1.0) -> float:
    """Expected loss charge, bp of capital per day: annual event rate x mean loss given the event x capital share."""
    return rate_per_year * severity * share / DAYS * BP


def jeffreys_rate(events: float, exposure_years: float) -> float:
    """Posterior mean of a Poisson rate under the Jeffreys prior: (k + 1/2) / T."""
    return (events + 0.5) / exposure_years


def switch_gain_bp(f14_new: float, f14_old: float, horizon_days: float = 14.0) -> float:
    """Expected gain of moving the short, bp of notional: horizon x the trailing-mean funding difference."""
    return horizon_days * (f14_new - f14_old)


def choose_venue(f14: dict, current, switch_cost_bp: dict, horizon_days: float = 14.0):
    """R275-style choice: the venue with the highest trailing 14-day funding to shorts; move only when the expected gain
    over the horizon exceeds the switch cost (bp of notional). f14: venue -> trailing mean bp/day (NaN = unavailable).
    switch_cost_bp: venue -> cost of moving from `current` to that venue. Returns (venue, switched)."""
    ok = {v: x for v, x in f14.items() if x is not None and np.isfinite(x)}
    if not ok:
        return current, False
    best = max(sorted(ok), key=lambda v: ok[v])
    if current not in ok:
        return best, current is not None and best != current
    if best == current:
        return current, False
    if switch_gain_bp(ok[best], ok[current], horizon_days) > switch_cost_bp[best]:
        return best, True
    return current, False


def cluster_stats(x: Sequence[float], groups: Sequence) -> dict:
    """Mean, cluster-robust SE (CR1: G/(G-1) correction on the sum of squared group sums) and t, clustered by group."""
    x = np.asarray(x, float)
    g = np.asarray(groups)
    ok = np.isfinite(x)
    x, g = x[ok], g[ok]
    n = x.size
    if n < 2:
        return {"mean": float("nan"), "se": float("nan"), "t": float("nan"), "n": int(n), "clusters": 0}
    m = x.mean()
    keys, inv = np.unique(g, return_inverse=True)
    G = keys.size
    s = np.bincount(inv, weights=x - m)
    var = (G / (G - 1)) * float((s ** 2).sum()) / n ** 2 if G > 1 else float("nan")
    se = math.sqrt(var) if var == var else float("nan")
    return {"mean": float(m), "se": se, "t": float(m / se) if se and se == se else float("nan"), "n": int(n),
            "clusters": int(G)}


def mde80(se: float, z_alpha: float = 1.96, z_beta: float = 0.8416) -> float:
    """Minimum detectable effect at 80% power for a one-sided 2.5% test: (z_a + z_b) x SE."""
    return (z_alpha + z_beta) * se


def pretax_hurdle_bp(after_tax_bar_bp: float, tax: float) -> float:
    """Gross bp/day a taxed return needs to match a tax-free bar: bar / (1 - tax)."""
    return after_tax_bar_bp / (1.0 - tax)


def band_replay(x_close: Sequence[float], x_high: Sequence[float], x_liq: float, band: float):
    """Daily band rule on the short leg. x_close/x_high: the price move of the day's close / high relative to the
    previous day's close (fractions). Tracks x = price / reset price - 1. Returns per-day arrays:
    x_start (move since reset at the day's start), rebalance moved fraction (|x| at the close, 0 if none) and liquidation
    flag (the high crossed x_liq before any reset). After a liquidation or a rebalance x resets to 0 at the close."""
    xs, moved, liq = [], [], []
    x = 0.0
    for c, h in zip(x_close, x_high):
        xs.append(x)
        hi = (1.0 + x) * (1.0 + h) - 1.0
        cl = (1.0 + x) * (1.0 + c) - 1.0
        if hi >= x_liq:
            liq.append(True)
            moved.append(0.0)
            x = 0.0
            continue
        liq.append(False)
        if abs(cl) >= band * x_liq:
            moved.append(abs(cl))
            x = 0.0
        else:
            moved.append(0.0)
            x = cl
    return np.array(xs), np.array(moved), np.array(liq, bool)
