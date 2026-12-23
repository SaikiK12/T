"""Kraken PF_ hourly funding rebuilt from charts v1 1h candles of the mark price and the real-time index (KRAKENHIST,
R920, experiments/x_krakenhist_v1).

Kraken's linear-perpetual specification (support.kraken.com article 4844359082772 and its EEA twin; captures in
data/kraken_hist_20261223/docs, sha256 in its fetch_log.jsonl):
- Premium values are recorded each minute (60 observations an hour) from the perp's impact mid against the real-time
  index ("Real Time Platform Ticker"); the Average Premium is the mean of the middle 30 of the 60 values.
- Funding Rate = Average Premium x 1/n, a relative rate per hour, set at the end of the hour for the next hour; a
  positive rate is paid by longs.
- n and the permissible range changed: every capture from 2023-12-10 to 2025-05-23 reads n = 24 ("0.36% -> 0.015%,
  realised over 24 hours") and [-0.25%, +0.25%] per hour; the live page (2026-12-23) reads n = 8 ("0.36% ->
  0.045%") and [-0.5%, +0.5%]. The lab dates the cap change to 2026-06-02 from the published rates
  (docs/archive/kraken_funding_check_20261208.md:27); the n change is taken to be the same day (one text revision).

The candles carry no impact mid: the mark is the proxy (INDEXGAP's second-source check found it off on thin coins,
experiments/x_indexgap_v1/PREREG.md:42). The calibration on the 2025-12-17..2026-09-30 overlap measures how far off.
Engineering only: no data, no decision.
"""
import json
import math

import numpy as np
import pandas as pd

H = 3_600_000
DAY = 86_400_000
CHANGE_MS = int(pd.Timestamp("2026-06-02", tz="UTC").timestamp() * 1000)   # n 24 -> 8, cap 0.25% -> 0.5% an hour


def regime(t_ms):
    """(n, cap per hour) of the formula in force for a rate applying from t_ms (array or scalar)."""
    t = np.asarray(t_ms, np.int64)
    new = t >= CHANGE_MS
    return np.where(new, 8.0, 24.0), np.where(new, 0.005, 0.0025)


def load_candles(path, lo_ms=None, hi_ms=None):
    """One charts v1 file (time ms, open, high, low, close as strings) -> DataFrame t, o, h, l, c (float), sorted."""
    d = json.loads(open(path).read())["candles"]
    t = np.array([int(c["time"]) for c in d], np.int64)
    out = pd.DataFrame({"t": t, **{k[0]: np.array([float(c[k]) for c in d]) for k in ("open", "high", "low", "close")}})
    if lo_ms is not None:
        out = out[out.t >= lo_ms]
    if hi_ms is not None:
        out = out[out.t < hi_ms]
    return out.drop_duplicates("t").sort_values("t").reset_index(drop=True)


def premium(mark, spot, kind="ohlc4"):
    """Hourly premium proxy of the mark over the index, by candle start t: 'close' = ln(mark close / index close),
    'ohlc4' = ln(mean of the mark's OHLC / mean of the index's OHLC). Rows need both candles and positive prices."""
    j = mark.merge(spot, on="t", suffixes=("_m", "_s"))
    if kind == "close":
        a, b = j.c_m.to_numpy(), j.c_s.to_numpy()
    elif kind == "ohlc4":
        a = (j.o_m + j.h_m + j.l_m + j.c_m).to_numpy() / 4.0
        b = (j.o_s + j.h_s + j.l_s + j.c_s).to_numpy() / 4.0
    else:
        raise ValueError(kind)
    ok = (a > 0) & (b > 0) & np.isfinite(a) & np.isfinite(b)
    return pd.DataFrame({"t": j.t.to_numpy()[ok], "p": np.log(a[ok] / b[ok])})


def rate(prem, lag_h=0, scale=1.0):
    """Reconstructed relative rate per hour. The premium of the candle starting at t sets the rate that applies from
    t + (1 + lag_h) h (Kraken: set at the end of the hour, for the next hour). Returns DataFrame t (start of the hour
    the rate applies to, the API's `timestamp`), rate = clamp(scale * p / n, +-cap) with (n, cap) of that hour."""
    t = prem.t.to_numpy(np.int64) + (1 + lag_h) * H
    n, cap = regime(t)
    r = np.clip(scale * prem.p.to_numpy() / n, -cap, cap)
    return pd.DataFrame({"t": t, "rate": r})


def bp_day(rate_per_hour):
    """Relative rate per hour -> bp per day (24 settlements)."""
    return np.asarray(rate_per_hour, float) * 24.0 * 1e4


def daily_mean_bp(t_ms, r, min_rows=20):
    """bp/day per UTC day of the hourly rates (mean x 24 x 1e4), days with >= min_rows rows; index = day (ms)."""
    d = pd.DataFrame({"day": (np.asarray(t_ms, np.int64) // DAY) * DAY, "r": np.asarray(r, float)})
    g = d.groupby("day").r.agg(["mean", "size"])
    g = g[g["size"] >= min_rows]
    return pd.Series(bp_day(g["mean"].to_numpy()), index=g.index)


def metrics(rec, pub):
    """Agreement of two aligned series (reconstructed, published): n, corr, mean error and MAE (rec - pub)."""
    rec, pub = np.asarray(rec, float), np.asarray(pub, float)
    ok = np.isfinite(rec) & np.isfinite(pub)
    rec, pub = rec[ok], pub[ok]
    n = int(len(rec))
    if n < 3 or np.std(rec) == 0 or np.std(pub) == 0:
        return {"n": n, "corr": None, "me": float(np.mean(rec - pub)) if n else None,
                "mae": float(np.mean(np.abs(rec - pub))) if n else None}
    return {"n": n, "corr": float(np.corrcoef(rec, pub)[0, 1]), "me": float(np.mean(rec - pub)),
            "mae": float(np.mean(np.abs(rec - pub)))}


def sign_agree(a, b):
    """Share of finite pairs with the same sign (zeros count as their own sign)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    return float(np.mean(np.sign(a[ok]) == np.sign(b[ok]))) if ok.any() else None


def half_life_months(monthly, min_pos=0.0):
    """Log-linear half-life (months) of a positive monthly series: OLS of ln(y) on month index; (hl, slope, se)."""
    y = np.asarray(monthly, float)
    x = np.arange(len(y), dtype=float)
    ok = np.isfinite(y) & (y > min_pos)
    x, ly = x[ok], np.log(y[ok])
    if len(x) < 3:
        return None, None, None
    X = np.c_[np.ones_like(x), x]
    beta, *_ = np.linalg.lstsq(X, ly, rcond=None)
    res = ly - X @ beta
    s2 = res @ res / (len(x) - 2)
    se = math.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    b = float(beta[1])
    return (math.log(2) / -b if b < 0 else math.inf), b, se
