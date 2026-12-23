"""Investor attention from Wikipedia pageviews (lane x_attention_v1, R863; method M937).

Pure functions on pandas objects. Conventions:
  - a week is Monday..Sunday UTC and is labelled by its Sunday s;
  - V[s] = views summed over the 7 days of week s (days without data count 0);
  - abnormal growth A[s] = ln V[s] - ln(mean(V[s-8w], ..., V[s-1w])), defined only when each of the 9 weeks has at
    least `min_views` views;
  - z[s] standardises A in real time: (A[s] - mean(A up to s)) / sd(A up to s), expanding over the coin's own past
    (s included), NaN until `min_hist` values exist, then clipped to +-`clip`;
  - one publication day: the position or forecast made on week s starts at the close of Monday s+1d; the 1-week
    target is ln(C[s+8d] / C[s+1d]) and the 4-8 week target is ln(C[s+57d] / C[s+22d]) (weeks 4..8 after the start).
"""
import numpy as np
import pandas as pd

K_TRAIL = 8
MIN_VIEWS = 100
MIN_HIST = 26
CLIP = 4.0
LAG_DAYS = 1


def weekly_views(daily: pd.Series) -> pd.Series:
    """daily: views indexed by UTC day (DatetimeIndex, gaps allowed). Returns weekly sums labelled by Sunday."""
    d = daily.astype(float)
    full = d.reindex(pd.date_range(d.index.min(), d.index.max(), freq="D"), fill_value=0.0)
    w = full.resample("W-SUN").sum()
    n = full.resample("W-SUN").count()
    return w[n == 7]  # drop partial first/last weeks


def abnormal(weekly: pd.Series, k: int = K_TRAIL, min_views: float = MIN_VIEWS) -> pd.Series:
    v = weekly.astype(float)
    trail = v.shift(1).rolling(k, min_periods=k).mean()
    lo = v.rolling(k + 1, min_periods=k + 1).min()
    a = np.log(v.where(v > 0)) - np.log(trail.where(trail > 0))
    return a.where(lo >= min_views)


def realtime_z(a: pd.Series, min_hist: int = MIN_HIST, clip: float = CLIP) -> pd.Series:
    x = a.astype(float)
    m = x.expanding(min_periods=min_hist).mean()
    s = x.expanding(min_periods=min_hist).std(ddof=1)
    z = (x - m) / s
    return z.where(x.notna()).clip(-clip, clip)


def targets(close: pd.Series, week_ends: pd.DatetimeIndex, lag: int = LAG_DAYS) -> pd.DataFrame:
    """close: daily closes (NaN where not loaded). Returns r1 (1-week) and rrev (weeks 4..8) log returns per week."""
    c = close.astype(float)

    def at(days):
        return c.reindex(week_ends + pd.Timedelta(days=days)).to_numpy()

    start = lag
    r1 = np.log(at(start + 7) / at(start))
    rrev = np.log(at(start + 56) / at(start + 21))
    return pd.DataFrame({"r1": r1, "rrev": rrev}, index=week_ends)


def ols_nw(y, x, lag: int):
    """OLS y = a + b x with Newey-West (Bartlett) SE. Returns dict(a, b, se_b, t_b, n)."""
    y, x = np.asarray(y, float), np.asarray(x, float)
    X = np.column_stack([np.ones_like(x), x])
    xtx = np.linalg.inv(X.T @ X)
    beta = xtx @ X.T @ y
    g = X * (y - X @ beta)[:, None]
    S = g.T @ g
    for l in range(1, min(lag, len(y) - 1) + 1):
        G = g[l:].T @ g[:-l]
        S += (1.0 - l / (lag + 1.0)) * (G + G.T)
    V = xtx @ S @ xtx
    se = float(np.sqrt(V[1, 1]))
    return {"a": float(beta[0]), "b": float(beta[1]), "se_b": se, "t_b": float(beta[1] / se), "n": int(len(y))}


def ols_dk(y, x, week, lag: int):
    """Pooled OLS y = a + b x with Driscoll-Kraay SE: scores summed by week, Bartlett NW over weeks up to `lag`.
    lag 0 is the week-clustered sandwich without small-sample factor. `week` must sort in calendar order."""
    y, x = np.asarray(y, float), np.asarray(x, float)
    wk = np.asarray(week)
    X = np.column_stack([np.ones_like(x), x])
    xtx = np.linalg.inv(X.T @ X)
    beta = xtx @ X.T @ y
    g = X * (y - X @ beta)[:, None]
    labels, inv = np.unique(wk, return_inverse=True)
    h = np.zeros((len(labels), 2))
    np.add.at(h, inv, g)
    S = h.T @ h
    for l in range(1, min(lag, len(labels) - 1) + 1):
        G = h[l:].T @ h[:-l]
        S += (1.0 - l / (lag + 1.0)) * (G + G.T)
    V = xtx @ S @ xtx
    se = float(np.sqrt(V[1, 1]))
    return {"a": float(beta[0]), "b": float(beta[1]), "se_b": se, "t_b": float(beta[1] / se), "n": int(len(y)),
            "g": int(len(labels))}


def daily_target_weight(signal: pd.Series, days: pd.DatetimeIndex, lag: int = LAG_DAYS) -> pd.Series:
    """Long (1) or flat (0) on each day d in (s+lag, s+lag+7] by the sign of the week-s signal; NaN without signal.
    The day-d weight earns day d's close-to-close return (close d-1 to close d)."""
    w = pd.Series(np.nan, index=days)
    for s, z in signal.items():
        if np.isnan(z):
            continue
        span = pd.date_range(s + pd.Timedelta(days=lag + 1), s + pd.Timedelta(days=lag + 7), freq="D")
        w.loc[w.index.intersection(span)] = 1.0 if z > 0 else 0.0
    return w


def gain_profile(monthly: pd.Series, top: float = 0.10) -> dict:
    """Skew of monthly returns, share of the sum of positive months earned in the best `top` of months, and the total
    without those months (the owner's 'big gains, small losses' view)."""
    m = monthly.dropna().sort_values(ascending=False)
    k = max(1, int(round(top * len(m))))
    pos = m[m > 0].sum()
    return {"months": int(len(m)), "skew": float(m.skew()), "best_share_of_gains": float(m.iloc[:k].sum() / pos)
            if pos > 0 else float("nan"), "total": float(m.sum()), "total_without_best": float(m.iloc[k:].sum()),
            "worst_month": float(m.min()), "best_month": float(m.max()), "share_up": float((m > 0).mean())}
