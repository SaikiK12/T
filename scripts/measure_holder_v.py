"""M591: do coins trade more when their holders sit on a large gain or a large loss? No return is looked at (Binance perps, 2020 to 2026-09-30, dead coins included).

An (2016), equations 1 and 2: holders bought at past closes; the weight of day t-n is its turnover times the share not traded since. Gain = weighted (P - P_n)/P where P_n <= P,
Loss the same where P_n > P (shown here as a positive number). Turnover of a day = its volume / its usual volume of the 90 days before / D, at most 1, D = 30 or 90 days: a guess,
fixed before the look. `flat` = the same without the volume (every day 1/D): if it explains as much, the holders' purchase prices are not the reason.

Each Monday, across the 100 most traded coins: log of the next 5 days' volume over the 30 days' before, on Gain, Loss, and past moves (1, 7, 28, 56 days, up and down apart), volatility
(5 and 30 days) and past volume (1 and 5 days over 30). Slopes averaged over the weeks, t with 4 lags.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_weekly_trend import load  # noqa: E402


def overhang(close, turn, back=365):
    """Gain and loss at each close, over the purchase days before it. Arrays of days by coins."""
    gain, loss, k, left = np.zeros_like(close), np.zeros_like(close), np.zeros_like(close), np.ones_like(close)
    for n in range(1, back + 1):
        p, v = np.full_like(close, np.nan), np.full_like(close, 0.0)
        p[n:], v[n:] = close[:-n], np.nan_to_num(turn[:-n])
        w = np.where(np.isfinite(p), v * left, 0.0)
        g = np.nan_to_num((close - p) / close)
        gain += w * np.clip(g, 0, None)
        loss += w * np.clip(-g, 0, None)
        k += w
        left *= 1 - v                                       # what was bought on day t-n-1 must survive day t-n too
    with np.errstate(all="ignore"):
        return gain / k, loss / k


def slopes(Y, X, ok):
    out = []
    for i in range(len(Y)):
        j = ok[i]
        if j.sum() < 40:
            continue
        A = np.column_stack([x[i, j] for x in X])
        A = (A - A.mean(0)) / np.where(A.std(0) > 0, A.std(0), 1)
        out.append(np.linalg.lstsq(np.column_stack([np.ones(j.sum()), A]), Y[i, j], rcond=None)[0][1:])
    return np.array(out)


def nw(x, lags=4):
    e = x - x.mean()
    s = (e @ e + 2 * sum((1 - k / (lags + 1)) * (e[k:] @ e[:-k]) for k in range(1, lags + 1))) / len(x)
    return x.mean() / np.sqrt(s / len(x))


if __name__ == "__main__":
    _, close, val, _ = load()
    day = pd.date_range(close.index[0], close.index[-1])
    close, val = close.reindex(day), val.reindex(index=day, columns=close.columns)
    r = np.log(close).diff()
    m30 = val.rolling(30, min_periods=20).mean()
    move = [np.log(close / close.shift(k)) for k in (1, 7, 28, 56)]
    ctrl = [m.clip(lower=0) for m in move] + [-m.clip(upper=0) for m in move] + [np.log(r.rolling(5).std()), np.log(r.rolling(30).std()), np.log(val / m30), np.log(val.rolling(5).mean() / m30)]
    Y = np.log(val.rolling(5).mean().shift(-5) / m30)
    top = m30.rank(axis=1, ascending=False) <= 100
    monday = day.dayofweek == 0
    for D in (30, 90):
        for name, turn in (("volume weights", (val / val.rolling(90, min_periods=30).mean().shift(1) / D).clip(upper=1)), ("flat", close.notna() / D)):
            g, l = overhang(close.to_numpy(), turn.to_numpy(float))
            X = [g, l] + [c.replace([np.inf, -np.inf], np.nan).to_numpy() for c in ctrl]
            ok = top.to_numpy() & np.isfinite(Y.to_numpy()) & np.all([np.isfinite(x) for x in X], axis=0) & (close.notna().cumsum() >= 120).to_numpy()
            b = slopes(Y.to_numpy()[monday], [x[monday] for x in X], ok[monday])
            b0 = slopes(Y.to_numpy()[monday], [x[monday] for x in X[:2]], ok[monday])
            half = [f"{100 * p[:, k].mean():+.1f}" for k in (0, 1) for p in np.array_split(b, 2)]
            print(f"{D} days, {name:15s} weeks {len(b)}: volume, % per one deviation: gain {100 * b[:, 0].mean():+.1f} (t {nw(b[:, 0]):.1f}), loss {100 * b[:, 1].mean():+.1f} (t {nw(b[:, 1]):.1f}); "
                  f"halves gain {half[0]} {half[1]}, loss {half[2]} {half[3]}; without the controls {100 * b0[:, 0].mean():+.1f}, {100 * b0[:, 1].mean():+.1f}")
