"""Fixed forecast-level portfolio construction for already-tested signals.

Sources: research/intake/futures_reading_20261203.md.
- Carver: forecast scaling/capping, fixed-weight combination, forecast diversification multiplier,
  position-level volatility targeting and trade-to-edge buffering.
- DeMiguel, Garlappi & Uppal: fixed 1/N weights are a robust default when means are estimated.

This module has no data access, no fitting, no signal selection and no orders. It is infrastructure for a
future frozen PREREG, not an alpha result. In particular:

- ``causal_forecast_scalar`` uses only observations strictly before each row. It never backfills. Carver's
  reference implementation defaults to ``backfill=True``, which would leak future information in a backtest.
- ``combine_forecasts`` gives no diversification credit unless the caller supplies a correlation matrix.
  With a matrix, the multiplier is min(1 / sqrt(w' H w), cap), with off-diagonal correlations floored at 0
  by default. When w' H w is zero (or at most 1e-12) the multiplier is the cap. A matrix whose floored H is
  not positive semidefinite is rejected with ValueError. Weights must be nonnegative and sum to one.
- ``volatility_target_position`` returns unrounded contracts. It does not round, check margin, or decide
  whether the account can afford the position; that is a separate capacity gate.
- ``buffer_position`` trades to the nearest buffer edge when the current position is outside the band, and
  holds otherwise. It does not trade all the way back to the target.
"""
import numpy as np


def _finite_1d(values, name):
    try:
        a = np.asarray(values, dtype=float)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite one-dimensional array") from exc
    if a.ndim != 1 or a.size == 0 or not np.isfinite(a).all():
        raise ValueError(f"{name} must be a finite nonempty one-dimensional array")
    return a


def _weights(weights, n, name="weights"):
    w = _finite_1d(weights, name)
    if w.size != n:
        raise ValueError(f"{name} must have one entry per forecast")
    if (w < 0).any() or not np.isclose(w.sum(), 1.0, rtol=0, atol=1e-12):
        raise ValueError(f"{name} must be nonnegative and sum to one")
    return w


def forecast_scalar(history, target_abs=10.0):
    """Scalar that makes the mean absolute nonzero forecast in `history` equal `target_abs`.

    The caller is responsible for passing only observations available at the decision time. Returns 0.0
    when there is no usable history or the mean absolute forecast is zero, which keeps the caller flat.
    """
    if not np.isfinite(target_abs) or target_abs <= 0:
        raise ValueError("target_abs must be positive and finite")
    h = _finite_1d(history, "history")
    h = h[h != 0]
    if h.size == 0:
        return 0.0
    mean_abs = float(np.mean(np.abs(h)))
    return float(target_abs / mean_abs) if mean_abs > 0 else 0.0


def causal_forecast_scalar(values, target_abs=10.0, window=252, min_periods=20):
    """Causal scalar series: row t uses only nonzero observations in [t-window, t).

    No backfill and no current-row information. Rows with fewer than `min_periods` usable prior
    observations get scalar 0.0, so their scaled forecast is flat. `window=None` uses all prior rows.
    `window` and `min_periods` must be integers (bool is rejected), and `min_periods` may not exceed
    `window`, since that would make every row flat.
    """
    x = _finite_1d(values, "values")
    if isinstance(min_periods, bool) or not isinstance(min_periods, int) or min_periods < 1:
        raise ValueError("min_periods must be a positive integer")
    if window is not None and (isinstance(window, bool) or not isinstance(window, int) or window < 1):
        raise ValueError("window must be None or a positive integer")
    if window is not None and min_periods > window:
        raise ValueError("min_periods must not exceed window")
    if not np.isfinite(target_abs) or target_abs <= 0:
        raise ValueError("target_abs must be positive and finite")
    valid = x != 0
    absval = np.where(valid, np.abs(x), 0.0)
    count = np.concatenate(([0], np.cumsum(valid, dtype=np.int64)))
    total = np.concatenate(([0.0], np.cumsum(absval)))
    t = np.arange(len(x))
    lo = np.zeros(len(x), dtype=np.int64) if window is None else np.maximum(0, t - window)
    n = count[t] - count[lo]
    s = total[t] - total[lo]
    out = np.zeros(len(x), dtype=float)
    ok = (n >= min_periods) & (s > 0)
    out[ok] = target_abs * n[ok] / s[ok]
    return out


def scale_forecast(raw, scalar, cap=20.0):
    """Scale raw forecasts and clip to +/-`cap`. Scalars may be scalar or broadcastable."""
    if not np.isfinite(cap) or cap <= 0:
        raise ValueError("cap must be positive and finite")
    r, s = np.broadcast_arrays(np.asarray(raw, dtype=float), np.asarray(scalar, dtype=float))
    if not np.isfinite(r).all() or not np.isfinite(s).all():
        raise ValueError("raw forecasts and scalars must be finite")
    return np.clip(r * s, -cap, cap)


def diversification_multiplier(weights, corr, cap=2.5, floor=0.0):
    """Forecast diversification multiplier min(1/sqrt(w' H w), cap).

    H is the correlation matrix with off-diagonal entries floored at `floor` (0 by default) and diagonal
    set to one (`floor=None` skips the flooring). This is the Carver/pysystemtrade construction. It is a
    risk-budgeting device, not a guarantee of future diversification.

    When w' H w is zero or at most 1e-12 (for example two equal weights with correlation -1 and
    `floor=-1`), 1/sqrt diverges and the result is `cap`, not 1.0. Raises ValueError when the floored H is
    not positive semidefinite (smallest `eigvalsh` eigenvalue below -1e-10) or when w' H w < -1e-12.
    """
    w = _weights(weights, len(weights))
    if not np.isfinite(cap) or cap <= 0:
        raise ValueError("cap must be positive and finite")
    H = np.asarray(corr, dtype=float)
    n = w.size
    if H.shape != (n, n) or not np.isfinite(H).all():
        raise ValueError("corr must be a finite square matrix matching weights")
    if not np.allclose(H, H.T, rtol=0, atol=1e-12):
        raise ValueError("corr must be symmetric")
    if (np.abs(H) > 1 + 1e-12).any():
        raise ValueError("correlations must lie in [-1, 1]")
    H = H.copy()
    if floor is not None:
        if not np.isfinite(floor) or floor < -1 or floor > 1:
            raise ValueError("floor must be in [-1, 1]")
        off = ~np.eye(n, dtype=bool)
        H[off] = np.maximum(H[off], floor)
    np.fill_diagonal(H, 1.0)
    if np.linalg.eigvalsh(H).min() < -1e-10:
        raise ValueError("corr is not positive semidefinite after flooring")
    variance = float(w @ H @ w)
    if variance < -1e-12:
        raise ValueError("w' H w is negative: corr is not positive semidefinite")
    if variance <= 1e-12:
        return float(cap)
    return float(min(1.0 / np.sqrt(variance), cap))


def combine_forecasts(forecasts, weights, corr=None, cap=20.0, fdm_cap=2.5, corr_floor=0.0):
    """Fixed-weight forecast combination, optionally scaled by a diversification multiplier.

    `forecasts` is [time, strategy] (a 1-D input is one strategy). Weights must sum to one. With
    `corr=None`, no diversification credit is taken (multiplier 1.0). The result is clipped to +/-`cap`.
    """
    F = np.asarray(forecasts, dtype=float)
    if F.ndim == 1:
        F = F[:, None]
    if F.ndim != 2 or F.shape[0] == 0 or F.shape[1] == 0 or not np.isfinite(F).all():
        raise ValueError("forecasts must be a finite nonempty [time, strategy] array")
    w = _weights(weights, F.shape[1])
    if not np.isfinite(cap) or cap <= 0:
        raise ValueError("cap must be positive and finite")
    fdm = 1.0 if corr is None else diversification_multiplier(w, corr, fdm_cap, corr_floor)
    return np.clip((F @ w) * fdm, -cap, cap)


def volatility_target_position(forecast, capital, daily_vol, price, point_value, annual_vol_target,
                               weight=1.0, idm=1.0, trading_days=252, avg_abs_forecast=10.0):
    """Unrounded contract position from Carver's position-level volatility target.

    daily_cash_vol_target = capital * annual_vol_target / sqrt(trading_days)
    instrument_value_vol  = price * point_value * daily_vol
    position = (forecast / avg_abs_forecast) * (daily_cash_vol_target / instrument_value_vol)
               * weight * idm

    `daily_vol` is a fraction (0.02 means 2% daily volatility), not 2.0. No rounding, margin check,
    liquidation buffer or capacity decision is applied.
    """
    f, v, p, pv, w, m = np.broadcast_arrays(
        np.asarray(forecast, dtype=float), np.asarray(daily_vol, dtype=float),
        np.asarray(price, dtype=float), np.asarray(point_value, dtype=float),
        np.asarray(weight, dtype=float), np.asarray(idm, dtype=float))
    if not all(np.isfinite(a).all() for a in (f, v, p, pv, w, m)):
        raise ValueError("inputs must be finite")
    try:
        capital = float(capital)
        annual_vol_target = float(annual_vol_target)
        avg_abs_forecast = float(avg_abs_forecast)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("capital, annual_vol_target and avg_abs_forecast must be scalars") from exc
    if not np.isfinite(capital) or capital <= 0:
        raise ValueError("capital must be positive and finite")
    if (v <= 0).any() or (p <= 0).any() or (pv <= 0).any():
        raise ValueError("daily_vol, price and point_value must be positive")
    if (w < 0).any() or (m < 0).any():
        raise ValueError("weight and idm must be nonnegative")
    if not np.isfinite(annual_vol_target) or annual_vol_target <= 0:
        raise ValueError("annual_vol_target must be positive and finite")
    if not isinstance(trading_days, int) or trading_days < 1:
        raise ValueError("trading_days must be a positive integer")
    if not np.isfinite(avg_abs_forecast) or avg_abs_forecast <= 0:
        raise ValueError("avg_abs_forecast must be positive and finite")
    daily_cash_vol_target = capital * annual_vol_target / np.sqrt(trading_days)
    instrument_value_vol = p * pv * v
    return (f / avg_abs_forecast) * (daily_cash_vol_target / instrument_value_vol) * w * m


def position_buffer(average_position, fraction=0.1):
    """Buffer width as a fraction of the average position at the average absolute forecast.

    `average_position` must be finite; the caller computes it (for example with
    `volatility_target_position` at `forecast=avg_abs_forecast`).
    """
    if not np.isfinite(fraction) or fraction < 0:
        raise ValueError("fraction must be nonnegative and finite")
    a = np.asarray(average_position, dtype=float)
    if not np.isfinite(a).all():
        raise ValueError("average_position must be finite")
    return np.abs(a) * fraction


def buffer_position(current, target, buffer):
    """Trade to the nearest buffer edge when outside the band; otherwise hold the current position.

    If current > target + buffer, the new position is target + buffer. If current < target - buffer,
    the new position is target - buffer. Otherwise it is unchanged. This is Carver's trade-to-edge rule.
    """
    c, t, b = np.broadcast_arrays(np.asarray(current, dtype=float), np.asarray(target, dtype=float),
                                  np.asarray(buffer, dtype=float))
    if not all(np.isfinite(a).all() for a in (c, t, b)):
        raise ValueError("inputs must be finite")
    if (b < 0).any():
        raise ValueError("buffer must be nonnegative")
    return np.where(c > t + b, t + b, np.where(c < t - b, t - b, c))


def cost_speed_limit(forecast_turnover, rolls_per_year, cost_per_trade, max_annual_sr=0.13):
    """Annual cost in Sharpe units and whether it is within the speed limit.

    annual_cost_sr = (forecast_turnover + rolls_per_year) * cost_per_trade. This is a budget check,
    not a forecast of net performance.
    """
    vals = [forecast_turnover, rolls_per_year, cost_per_trade, max_annual_sr]
    if any(not np.isfinite(v) or v < 0 for v in vals):
        raise ValueError("inputs must be nonnegative and finite")
    annual = (float(forecast_turnover) + float(rolls_per_year)) * float(cost_per_trade)
    return {"annual_cost_sr": annual, "within_limit": bool(annual <= max_annual_sr)}
