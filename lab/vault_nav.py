"""House-vault and LP-token return arithmetic (VAULTS unit, 2026-12-22): pure functions with known-answer tests in
tests/test_vault_nav.py.

- A vault with a share price (Lighter LLP, JLP, GM, gDAI, MLP): the return between two stamps is p1 / p0 - 1.
- A vault without one (Hyperliquid HLP): the portfolio history gives account value A and cumulative pnl P at each point.
  The simple step return is dP / A0 (R446's rule). Deposits and withdrawals inside a step are the residual
  F = dA - dP; the modified-Dietz return dP / (A0 + F / 2) assumes they arrive mid-step. Both are reported.
- Money is per unit of capital. bp a day = 1e4 x the mean daily return. The T-bill leg uses lab.tbill
  (DTB3 is a bank-discount rate).
"""
import math

import numpy as np
import pandas as pd

from lab.tbill import daily_from_discount


def share_price_returns(price):
    """Step returns p_t / p_{t-1} - 1 of a share-price series (index kept; first step dropped)."""
    p = pd.Series(price, dtype=float)
    return (p / p.shift(1) - 1.0).iloc[1:]


def pnl_step_returns(account_value, pnl):
    """Per step: simple return dP / A0, net flow F = dA - dP, and modified-Dietz dP / (A0 + F / 2).

    Inputs are aligned Series (same index, time order). Steps with A0 <= 0 are NaN."""
    a = pd.Series(account_value, dtype=float)
    p = pd.Series(pnl, dtype=float)
    a0 = a.shift(1)
    dp = p.diff()
    flow = a.diff() - dp
    simple = dp / a0.where(a0 > 0)
    denom = a0 + flow / 2.0
    dietz = dp / denom.where(denom > 0)
    return pd.DataFrame({"a0": a0, "dpnl": dp, "flow": flow, "simple": simple, "dietz": dietz}).iloc[1:]


def per_day(total_return, days):
    """Mean simple return per day over `days` (the lab's bp/day convention: total / days)."""
    return total_return / days


def compound_per_day(step_returns, days):
    """Geometric daily rate of a chain of step returns spanning `days` days."""
    g = float(np.prod(1.0 + np.asarray(step_returns, dtype=float)))
    return g ** (1.0 / days) - 1.0


def drawdown_stats(nav):
    """Maximum drawdown and time under water of a NAV index (Series with a DatetimeIndex, any spacing).

    Returns dict: max_dd (fraction, <= 0), peak, trough, recovered (date or None), longest_underwater_days (peak to
    the first point back at or above that peak, or to the last point if never recovered), underwater_at_end (bool)."""
    v = pd.Series(nav, dtype=float).dropna()
    run_max = v.cummax()
    dd = v / run_max - 1.0
    trough = dd.idxmin()
    peak = v.loc[:trough].idxmax()
    after = v.loc[trough:]
    rec = after[after >= v.loc[peak]]
    recovered = rec.index[0] if len(rec) else None
    longest, start, prev_t = 0.0, None, dd.index[0]
    for t, x in dd.items():
        if x < 0 and start is None:
            start = prev_t
        if x >= 0 and start is not None:
            longest = max(longest, (t - start).total_seconds() / 86400)
            start = None
        prev_t = t
    end_under = start is not None
    if end_under:
        longest = max(longest, (v.index[-1] - start).total_seconds() / 86400)
    return {"max_dd": float(dd.min()), "peak": peak, "trough": trough, "recovered": recovered,
            "longest_underwater_days": float(longest), "underwater_at_end": bool(end_under)}


def tbill_daily_series(dtb3, days, lag_days=1):
    """Daily bill return (fraction) for each calendar day in `days`: the latest DTB3 quote dated at least `lag_days`
    earlier, converted with lab.tbill.daily_from_discount. `dtb3` is a Series of percent quotes on a DatetimeIndex."""
    q = pd.Series(dtb3, dtype=float).dropna().sort_index()
    q.index = q.index + pd.Timedelta(days=lag_days)
    idx = pd.DatetimeIndex(days)
    rate = q.reindex(q.index.union(idx)).ffill().reindex(idx)
    return rate.map(lambda d: daily_from_discount(d) if pd.notna(d) else np.nan)


def expected_haircut(hazard_per_year, loss_given_event):
    """Expected loss per year (fraction of the deposit) from a Poisson event rate and a mean loss given the event."""
    return hazard_per_year * loss_given_event


def annual_loss_quantile(hazard_per_year, losses, q=0.95):
    """Loss level exceeded with probability 1 - q in a year (q = 0.95: the 1-in-20-year loss) when events arrive as a
    Poisson process at `hazard_per_year` and each takes a loss drawn uniformly from the list `losses` (fractions of the
    deposit; a second event takes its share of what is left). Exact over 0, 1 and 2 events; 3 or more are counted as
    three events of the largest loss, 1 - (1 - max)^3 (conservative)."""
    lam = hazard_per_year
    p0, p1 = math.exp(-lam), lam * math.exp(-lam)
    p2 = lam * lam / 2 * math.exp(-lam)
    p3 = max(0.0, 1.0 - p0 - p1 - p2)
    losses = sorted(float(x) for x in losses)
    dist = [(0.0, p0)]
    dist += [(x, p1 / len(losses)) for x in losses]
    dist += [(1 - (1 - x) * (1 - y), p2 / len(losses) ** 2) for x in losses for y in losses]
    dist += [(1 - (1 - max(losses)) ** 3, p3)]
    dist.sort()
    cum = 0.0
    for loss, p in dist:
        cum += p
        if cum >= q - 1e-12:
            return loss
    return dist[-1][0]
