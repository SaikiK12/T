"""Convex sizing on daily trend signals (lane x_convex_v1, R881): Turtle pyramiding, the Goldman-Sosin-Gatto lookback
straddle (Fung-Hsieh's price of trend) and the owner's risk profile. Pure functions; experiments/x_convex_v1/PREREG.md.

Conventions follow lab/e_tsmom.py: a decision at close t fills at close t+1, and `lab.e_tsmom.book` holds a weight
decided at close t over day t+2. Prices are 1-D float arrays on consecutive UTC days (NaN where missing).
"""
import math

import numpy as np
import pandas as pd


def turtle_n(high, low, close, window: int = 20) -> np.ndarray:
    """Turtle N: TR_t = max(H-L, |H-C_{t-1}|, |L-C_{t-1}|); N = mean of the first `window` TRs, then
    ((window - 1) N_{t-1} + TR_t) / window. Any day without H, L, C or C_{t-1} restarts the count (N is NaN)."""
    h, lo, c = (np.asarray(x, float) for x in (high, low, close))
    prev = np.concatenate([[np.nan], c[:-1]])
    valid = np.isfinite(h) & np.isfinite(lo) & np.isfinite(c) & np.isfinite(prev)
    out = np.full(len(c), np.nan)
    buf, n = [], math.nan
    for t in range(len(c)):
        if not valid[t]:
            buf, n = [], math.nan
            continue
        tr = max(h[t] - lo[t], abs(h[t] - prev[t]), abs(lo[t] - prev[t]))
        if math.isnan(n):
            buf.append(tr)
            if len(buf) == window:
                n = float(np.mean(buf))
                out[t] = n
        else:
            n = ((window - 1) * n + tr) / window
            out[t] = n
    return out


def pyramid_units(close, sig, ntr, ok, max_units: int = 4, add_step: float = 0.5, stop_mult: float = 2.0) -> np.ndarray:
    """Units held after the decisions at each close (PREREG 'Pyramid state machine').

    close C_t, sig s_t (sign of the trailing return), ntr N_t, ok (decision-eligible at close t).
    1. a unit decided at close t-1 fills at C_t (last fill e = C_t);
    2. flat: enter one unit if s_t > 0 and (s_{t-1} <= 0 or t-1 not eligible); n0 = N_t;
    3. in a trade: exit all if s_t <= 0 or C_t <= e - stop_mult n0; else add one if k < max_units and C_t >= e + add_step n0;
    4. a non-eligible day resets to flat.
    """
    c_, s_, n_, ok_ = (np.asarray(close, float), np.asarray(sig, float), np.asarray(ntr, float),
                       np.asarray(ok, bool))
    out = np.zeros(len(c_), dtype=int)
    k, e, n0, pend = 0, math.nan, math.nan, False
    prev_ok, prev_s = False, math.nan
    for t in range(len(c_)):
        good = ok_[t] and np.isfinite(c_[t]) and np.isfinite(s_[t]) and np.isfinite(n_[t])
        if not good:
            k, e, n0, pend = 0, math.nan, math.nan, False
            prev_ok, prev_s = False, math.nan
            continue
        c, s = c_[t], s_[t]
        if pend:
            e, pend = c, False
        if k == 0:
            if s > 0 and (not prev_ok or prev_s <= 0):
                k, n0, pend = 1, n_[t], True
        elif s <= 0 or c <= e - stop_mult * n0:
            k, e, n0, pend = 0, math.nan, math.nan, False
        elif k < max_units and c >= e + add_step * n0:
            k, pend = k + 1, True
        out[t] = k
        prev_ok, prev_s = True, s
    return out


def exposure_scale(w_target: pd.DataFrame, w_other: pd.DataFrame, held: pd.DataFrame, delay: int, mask) -> pd.Series:
    """Per coin c = mean(target weight) / mean(other weight) over the holding days in `mask` where the coin is held,
    with the weight decided `delay` days before the holding day (positions only, no return)."""
    a = w_target.shift(delay).where(held).loc[mask]
    b = w_other.shift(delay).where(held).loc[mask]
    ma, mb = a.mean(), b.mean()
    return (ma / mb.where(mb > 0)).fillna(0.0)


# Goldman-Sosin-Gatto floating-strike lookback options (Hull's notation; r != q). Same formulas as
# scripts/atlas_traders_checks.py (ATLAS-T's KAT), kept here so the lab code does not import a script.
def _ncdf(x):
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def lookback_call(s0, smin, r, q, sigma, t):
    """Pays S_T - S_min."""
    sq = sigma * math.sqrt(t)
    k = sigma * sigma / (2.0 * (r - q))
    a1 = (math.log(s0 / smin) + (r - q + sigma * sigma / 2.0) * t) / sq
    a2 = a1 - sq
    a3 = (math.log(s0 / smin) + (-r + q + sigma * sigma / 2.0) * t) / sq
    y1 = -2.0 * (r - q - sigma * sigma / 2.0) * math.log(s0 / smin) / (sigma * sigma)
    return (s0 * math.exp(-q * t) * _ncdf(a1) - s0 * math.exp(-q * t) * k * _ncdf(-a1)
            - smin * math.exp(-r * t) * (_ncdf(a2) - k * math.exp(y1) * _ncdf(-a3)))


def lookback_put(s0, smax, r, q, sigma, t):
    """Pays S_max - S_T."""
    sq = sigma * math.sqrt(t)
    k = sigma * sigma / (2.0 * (r - q))
    b1 = (math.log(smax / s0) + (-r + q + sigma * sigma / 2.0) * t) / sq
    b2 = b1 - sq
    b3 = (math.log(smax / s0) + (r - q - sigma * sigma / 2.0) * t) / sq
    y2 = 2.0 * (r - q - sigma * sigma / 2.0) * math.log(smax / s0) / (sigma * sigma)
    return (smax * math.exp(-r * t) * (_ncdf(b1) - k * math.exp(y2) * _ncdf(-b3))
            + s0 * math.exp(-q * t) * k * _ncdf(-b2) - s0 * math.exp(-q * t) * _ncdf(b2))


def lookback_straddle(sigma, t, r=0.04, q=0.0, s0=1.0):
    """Fung-Hsieh PTFS price at inception (S_min = S_max = S0): pays S_max - S_min."""
    return lookback_call(s0, s0, r, q, sigma, t) + lookback_put(s0, s0, r, q, sigma, t)


def month_returns(daily: pd.Series) -> pd.Series:
    """Compounded calendar-month returns of a daily return series (DatetimeIndex)."""
    d = daily.dropna()
    return (1.0 + d).groupby(d.index.to_period("M")).prod() - 1.0


def max_drawdown(x) -> float:
    nav = np.cumprod(1.0 + np.asarray(x, float))
    peak = np.maximum.accumulate(np.concatenate([[1.0], nav]))[1:]
    return float((1.0 - nav / peak).max()) if len(nav) else float("nan")


def one_year_loss(x, q=0.01, block=30, horizon=365, paths=20000, seed=20261223) -> float:
    """Minus the q-quantile of the `horizon`-day compounded return, circular block bootstrap of daily returns."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < block:
        return float("nan")
    rng = np.random.default_rng(seed)
    nb = -(-horizon // block)
    starts = rng.integers(0, len(x), size=(paths, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % len(x)
    path = np.log1p(x[idx.reshape(paths, nb * block)[:, :horizon]]).sum(axis=1)
    return float(-np.expm1(np.quantile(path, q)))


def profile(daily: pd.Series, **boot) -> dict:
    """The owner's profile of a daily net return series: mean, month skew, best-10%-of-months share, worst month,
    max drawdown and the 99% one-year loss."""
    d = daily.dropna()
    m = month_returns(d)
    top = int(math.ceil(0.1 * len(m)))
    total = float(m.sum())
    best = float(m.sort_values(ascending=False).iloc[:top].sum()) if len(m) else float("nan")
    return {"days": int(len(d)), "months": int(len(m)), "mean_bp": 1e4 * float(d.mean()),
            "month_skew": float(m.skew()) if len(m) > 2 else float("nan"),
            "up_months": float((m > 0).mean()) if len(m) else float("nan"),
            "best10_share": best / total if total > 0 else float("nan"), "best10_months": top,
            "worst_month": float(m.min()) if len(m) else float("nan"),
            "best_month": float(m.max()) if len(m) else float("nan"),
            "maxdd": max_drawdown(d.values), "loss99_1y": one_year_loss(d.values, **boot)}


def ols_cluster(y, x, groups):
    """OLS y = a + b x with CR1 cluster-robust SE by `groups`. Returns dict(a, b, se_b, t_b, n, g)."""
    y, x = np.asarray(y, float), np.asarray(x, float)
    g = np.asarray(groups)
    X = np.column_stack([np.ones_like(x), x])
    xtx = np.linalg.inv(X.T @ X)
    beta = xtx @ X.T @ y
    u = y - X @ beta
    meat = np.zeros((2, 2))
    labels = pd.unique(g)
    for lab_ in labels:
        s = (X[g == lab_] * u[g == lab_, None]).sum(axis=0)
        meat += np.outer(s, s)
    n, k, G = len(y), 2, len(labels)
    V = (G / (G - 1.0)) * ((n - 1.0) / (n - k)) * xtx @ meat @ xtx
    se = float(np.sqrt(V[1, 1]))
    return {"a": float(beta[0]), "b": float(beta[1]), "se_b": se, "t_b": float(beta[1] / se), "n": int(n), "g": int(G)}
