"""Entry and exit thresholds of a carry pair from its costs and the dynamics of its spread, instead of fixed rates.

The problem: holding one unit of a pair earns the spread s_t (bp of one leg's notional a day) less a hurdle h; opening or
closing it costs GAMMA (bp, both legs). s is persistent, so a trade must pay for itself over the time it is held, and
the choice to wait has a value.

Solution (de Lataillade, Deremble, Potters and Bouchaud 2012, arXiv 1203.5957, Proposition 1 and eq. 4-5, here with a
mean m and a hurdle h, which their symmetric case leaves out): the marginal value of holding one unit is the fixed point
    g(s) = (s - h) + E[ clip(g(s'), -GAMMA_out, GAMMA_in) | s ]
and the rule is: enter when g(s) >= GAMMA_in, leave when g(s) <= -GAMMA_out, else keep what is held.
For m = h, a continuous state and eps = 1 - rho small, the half-band is their eq. 12,
    q = beta / sqrt(eps) * Finv(GAMMA * eps**1.5 / beta),   F(x) = x - Dawson(x),
which tends to (1.5 * GAMMA * beta**2)**(1/3) when costs are small (their eq. 13).

Units: s, h, m, beta (innovation standard deviation of the state) in bp a day; GAMMA in bp; rho per day.
Engineering only: no data and no decision here.
"""
import numpy as np
from numba import njit
from scipy.optimize import brentq
from scipy.special import dawsn, ndtr


def half_band(beta, rho, gamma):
    """Eq. 12 of arXiv 1203.5957: the symmetric half-band, continuous state."""
    eps = 1.0 - rho
    eta = gamma * eps ** 1.5 / beta
    x = brentq(lambda v: v - dawsn(v) - eta, 0.0, eta + 2.0)
    return beta / np.sqrt(eps) * x


def small_cost_half_band(beta, gamma):
    """Eq. 13: the cube-root law."""
    return (1.5 * gamma * beta ** 2) ** (1 / 3)


def solve(rho, beta, m, h, g_in, g_out, n=801, width=8.0, tol=1e-9, max_iter=200_000):
    """(grid of s, g(s), exit threshold a, entry threshold b) for s' = m + rho (s - m) + beta * N(0, 1).
    A threshold outside the grid comes back as -inf (never leave) or +inf (never enter)."""
    sd = beta / np.sqrt(1 - rho ** 2)
    q = max(small_cost_half_band(beta, max(g_in, g_out)), beta)
    lo, hi = min(m - width * sd, h - 4 * q), max(m + width * sd, h + 4 * q)
    s = np.linspace(lo, hi, n)
    step = s[1] - s[0]
    edges = np.concatenate([[-np.inf], s[:-1] + step / 2, [np.inf]])
    mean = m + rho * (s - m)
    cdf = ndtr((edges[None, :] - mean[:, None]) / beta)
    trans = np.diff(cdf, axis=1)
    g = (s - h).copy()
    for _ in range(max_iter):
        new = (s - h) + trans @ np.clip(g, -g_out, g_in)
        if np.max(np.abs(new - g)) < tol:
            g = new
            break
        g = new
    b = np.inf if g[-1] < g_in else float(np.interp(g_in, g, s))
    a = -np.inf if g[0] > -g_out else float(np.interp(-g_out, g, s))
    return s, g, a, b


@njit(cache=True)
def hold_path(s, a, b):
    """Position (0 or 1) from the threshold rule on a path of the state."""
    out = np.zeros(len(s))
    on = 0
    for i in range(len(s)):
        if on and s[i] <= a:
            on = 0
        elif not on and s[i] >= b:
            on = 1
        out[i] = on
    return out


def moments(y, max_lag=14):
    """Pooled autocovariances of the columns of y (days x coins, NaN allowed), each about zero mean removed by coin,
    then the fit of var_x * rho**k over lags 1..max_lag and the noise at lag 0. Returns rho, var_x, noise variance."""
    d = y - np.nanmean(y, axis=0, keepdims=True)
    acov = []
    for k in range(max_lag + 1):
        p = d[k:] * d[: len(d) - k]
        acov.append(np.nanmean(p))
    acov = np.array(acov)
    lags = np.arange(1, max_lag + 1)
    best = None
    for rho in np.linspace(0.30, 0.995, 140):
        w = rho ** lags
        v = float(w @ acov[1:] / (w @ w))
        err = float(((acov[1:] - v * w) ** 2).sum())
        if v > 0 and (best is None or err < best[0]):
            best = (err, rho, v)
    if best is None:
        return np.nan, np.nan, np.nan, acov
    return best[1], best[2], max(acov[0] - best[2], 1e-12), acov


def steady_filter(rho, var_x, var_e):
    """(gain, innovation sd of the filtered state) of the steady Kalman filter for x' = rho x + w, y = x + e."""
    w = var_x * (1 - rho ** 2)
    p = var_x
    for _ in range(100_000):
        prior = rho ** 2 * p + w
        new = prior * var_e / (prior + var_e)
        if abs(new - p) < 1e-14 * var_x:
            break
        p = new
    prior = rho ** 2 * p + w
    k = prior / (prior + var_e)
    return k, k * np.sqrt(prior + var_e)
