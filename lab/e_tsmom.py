"""Vol-targeted time-series momentum book on daily bars (lane e_tsmom_long, R800).

Pure functions on wide daily frames (index: consecutive UTC days, columns: coins). Money conventions:
  - r[d] is the close-to-close simple return of day d (close d-1 to close d);
  - the target weight held over day d is set from closes up to d-2 (one full day of delay);
  - turnover into day d is sum |W[d] - W~[d-1]|, W~ the weights after day d-1's drift; one-way cost = c * turnover;
  - funding f[d] is the fraction of notional a long pays over day d (positive = longs pay), so a weight W pays W * f;
  - cash earns zero.
"""
import numpy as np
import pandas as pd

HORIZONS = (20, 60, 120)
VOL_TARGET = 0.40
VOL_WINDOW = 60
DELAY = 2  # weight from closes up to d-2 is held over day d


def coin_inputs(close: pd.DataFrame):
    """Returns (r, signals {L: sign of trailing L-day return}, v vol scale). NaN wherever history is missing."""
    close = close.where(close > 0)
    r = close / close.shift(1) - 1.0
    lr = np.log(close / close.shift(1))
    sig = {L: np.sign(close / close.shift(L) - 1.0) for L in HORIZONS}
    vol = lr.rolling(VOL_WINDOW, min_periods=VOL_WINDOW).std(ddof=1) * np.sqrt(365.0)
    v = np.minimum(1.0, VOL_TARGET / vol)
    return r, sig, v


def raw_weights(sig: dict, v: pd.DataFrame, cell: str) -> pd.DataFrame:
    """cell: '<H>_<side>', H in BLEND/L20/L60/L120 or VTBH/EWH, side LF (long/flat) or LS (long/short)."""
    h, _, side = cell.partition("_")
    if h == "VTBH":
        return v.copy()
    if h == "EWH":
        return v * 0.0 + 1.0
    if h == "BLEND":
        parts = [sig[L] for L in HORIZONS]
    else:
        parts = [sig[int(h[1:])]]
    if side == "LF":
        parts = [p.clip(lower=0.0) for p in parts]
    s = sum(parts) / len(parts)
    return v * s


def eligible(r: pd.DataFrame, sig: dict, v: pd.DataFrame) -> pd.DataFrame:
    """Coin i is held on day d when its delayed signals and vol exist and day d's return exists."""
    ok = v.notna()
    for L in HORIZONS:
        ok &= sig[L].notna()
    return ok.shift(DELAY, fill_value=False) & r.notna()


def book(r: pd.DataFrame, w_raw: pd.DataFrame, elig: pd.DataFrame, cost: float, funding: pd.DataFrame = None):
    """Daily book. Returns a DataFrame with gross, cost, funding, net, turnover, exposure, n (coins held)."""
    n = elig.sum(axis=1)
    W = (w_raw.shift(DELAY).where(elig, 0.0).fillna(0.0)).div(n.where(n > 0), axis=0).fillna(0.0)
    rr = r.where(elig, 0.0).fillna(0.0)
    gross = (W * rr).sum(axis=1)
    drift = W * (1.0 + rr)
    drift = drift.div(1.0 + gross, axis=0)
    prev = drift.shift(1, fill_value=0.0)
    turnover = (W - prev).abs().sum(axis=1)
    c = cost * turnover
    f = (W * funding.reindex_like(W).fillna(0.0)).sum(axis=1) if funding is not None else gross * 0.0
    net = gross - c - f
    return pd.DataFrame({"gross": gross, "cost": c, "funding": f, "net": net, "turnover": turnover,
                         "exposure": W.abs().sum(axis=1), "n": n})


def nw_ols_alpha(y, x, lag: int = 10):
    """OLS y = a + b x with Newey-West (Bartlett) standard errors. Returns (a, t_a, b)."""
    y, x = np.asarray(y, float), np.asarray(x, float)
    X = np.column_stack([np.ones_like(x), x])
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    u = y - X @ beta
    g = X * u[:, None]
    S = g.T @ g
    for l in range(1, min(lag, len(y) - 1) + 1):
        G = g[l:].T @ g[:-l]
        S += (1.0 - l / (lag + 1.0)) * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    return float(beta[0]), float(beta[0] / np.sqrt(V[0, 0])), float(beta[1])


def max_drawdown(x) -> float:
    nav = np.cumprod(1.0 + np.asarray(x, float))
    peak = np.maximum.accumulate(np.concatenate([[1.0], nav]))[1:]
    return float((1.0 - nav / peak).max()) if len(nav) else float("nan")
