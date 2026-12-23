"""Thin-coin Kraken PF_ funding proxies from charts v1 1h candles (THINHIST, R925, experiments/x_thinhist_v1).

Kraken's rate is the hourly average premium of the perp's impact mid over the real-time index, divided by n (n = 24,
cap 0.25%/h before 2026-06-02; lab.krakenhist). On thin books the mark is not the impact mid (KRAKENHIST, R920 T0), so
this module adds premiums built from the ``trade`` candles (last trades) against the index candles, and a volume-gated
blend of trade and mark premiums. lab.krakenhist is used read-only; nothing here is appended to a shared module.

A premium row is keyed by the start t of the candle; the rate it sets applies from t + 1 h (lag 0, as R920 chose).
Engineering only: no data, no decision.
"""
import json

import numpy as np
import pandas as pd

from lab import krakenhist as kh

H, DAY = kh.H, kh.DAY
KINDS = ("mark", "tclose", "ttyp", "thl2", "gated")


def load_candles_v(path, lo_ms=None, hi_ms=None):
    """One charts v1 file -> DataFrame t, o, h, l, c, v (float), sorted, rows with lo_ms <= t < hi_ms."""
    d = json.loads(open(path).read())["candles"]
    t = np.array([int(c["time"]) for c in d], np.int64)
    cols = {k[0]: np.array([float(c[k]) for c in d]) for k in ("open", "high", "low", "close")}
    cols["v"] = np.array([float(c.get("volume") or 0.0) for c in d])
    out = pd.DataFrame({"t": t, **cols})
    if lo_ms is not None:
        out = out[out.t >= lo_ms]
    if hi_ms is not None:
        out = out[out.t < hi_ms]
    return out.drop_duplicates("t").sort_values("t").reset_index(drop=True)


def _lp(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = (a > 0) & (b > 0) & np.isfinite(a) & np.isfinite(b)
    out = np.full(len(a), np.nan)
    out[ok] = np.log(a[ok] / b[ok])
    return out


def premiums(mark, spot, trade):
    """Hourly premium candidates by candle start t (inner join of the three files on t):
    mark  = ln(OHLC4 mark / OHLC4 index)              (R920's proxy)
    tclose = ln(trade close / index close)
    ttyp  = ln(HLC3 trade / HLC3 index)               (typical price)
    thl2  = ln(HL2 trade / HL2 index)                 (high-low midpoint)
    gated = ttyp in hours with trade volume > 0, else mark
    plus v (contracts traded in the hour) and g = 1[v > 0]."""
    j = mark.merge(spot, on="t", suffixes=("_m", "_s")).merge(
        trade.rename(columns={k: f"{k}_t" for k in ("o", "h", "l", "c", "v")}), on="t")
    m4 = (j.o_m + j.h_m + j.l_m + j.c_m) / 4.0
    s4 = (j.o_s + j.h_s + j.l_s + j.c_s) / 4.0
    out = pd.DataFrame({"t": j.t.to_numpy(), "mark": _lp(m4, s4), "tclose": _lp(j.c_t, j.c_s),
                        "ttyp": _lp((j.h_t + j.l_t + j.c_t) / 3.0, (j.h_s + j.l_s + j.c_s) / 3.0),
                        "thl2": _lp((j.h_t + j.l_t) / 2.0, (j.h_s + j.l_s) / 2.0),
                        "v": j.v_t.to_numpy(float)})
    out["g"] = (out.v > 0).astype(float)
    out["gated"] = np.where(out.g > 0, out.ttyp, out.mark)
    return out


def design(frame, spec):
    """Regressors of a spec on a premium frame: ('one', kind) -> [kind]; ('two',) -> [mark, ttyp*g, g]."""
    if spec[0] == "one":
        return frame[[spec[1]]].to_numpy(float)
    return np.c_[frame.mark.to_numpy(float), (frame.ttyp * frame.g).fillna(0.0).to_numpy(float),
                 frame.g.to_numpy(float)]


def rate(frame, spec, coef, n=24.0, cap=0.0025):
    """Rate per hour from a premium frame: clamp((a + X b) / n, +-cap); coef = (a, b1, ...)."""
    X = design(frame, spec)
    r = (coef[0] + X @ np.asarray(coef[1:], float)) / n
    return np.clip(r, -cap, cap)


def ols(X, y):
    """OLS with an intercept on finite rows: (a, b1, ...)."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    if X.ndim == 1:
        X = X[:, None]
    ok = np.isfinite(y) & np.isfinite(X).all(axis=1)
    A = np.c_[np.ones(ok.sum()), X[ok]]
    b, *_ = np.linalg.lstsq(A, y[ok], rcond=None)
    return tuple(float(x) for x in b)


def tercile_of(v, q1, q2):
    """Liquidity tercile within thin coin-days from the trailing volume v and fixed cut points: 1 (thinnest)..3."""
    v = np.asarray(v, float)
    return np.where(v < q1, 1, np.where(v < q2, 2, 3))


def stake_notional_per_leg(stake_eur, slots=20, eur_usd=1.0):
    """Per-coin, per-leg notional of R275's book: capital = 2 legs x K slots x notional (lab.xfund.net)."""
    return stake_eur * eur_usd / (2.0 * slots)
