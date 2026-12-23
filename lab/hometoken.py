"""R866 x_hometoken_v1 (HOMETOKEN, 2026-12-23): formulas for the home-venue token funding premium (M1261).

Units: funding and premia in bp per day of notional; money rows in bp per day of capital unless a name says otherwise.
Positive funding means longs pay shorts. Known-answer tests: tests/test_x_hometoken.py.
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np

DAYS = 365.0
BP = 1e4


def daily_bp(mean_rate_per_hour: float) -> float:
    """A day's mean hourly funding rate (fraction per hour, the panel's rate_per_hour) -> bp per day: x 24 x 1e4."""
    return mean_rate_per_hour * 24.0 * BP


def _cluster_var(e: np.ndarray, groups: Sequence) -> tuple[float, int]:
    """Cluster-robust variance of a mean from residuals e: G/(G-1) x sum_g (sum_{i in g} e_i)^2 / N^2."""
    n = len(e)
    sums: dict = {}
    for v, g in zip(e, groups):
        sums[g] = sums.get(g, 0.0) + float(v)
    k = len(sums)
    if k < 2 or n == 0:
        return float("nan"), k
    return k / (k - 1.0) * sum(s * s for s in sums.values()) / (n * n), k


def twoway_cluster_t(y: Sequence[float], g1: Sequence, g2: Sequence) -> dict:
    """Mean of a panel with a two-way (Cameron-Gelbach-Miller) cluster-robust SE: V = V1 + V2 - V12, where V12
    clusters on the intersection g1 x g2. Each term carries its own G/(G-1) factor. If V <= 0 the larger one-way
    variance is used (flag 'fallback'). Returns mean, se, t, one-way SEs and cluster counts."""
    y = np.asarray(y, dtype=float)
    ok = np.isfinite(y)
    y = y[ok]
    g1 = [g for g, o in zip(g1, ok) if o]
    g2 = [g for g, o in zip(g2, ok) if o]
    n = len(y)
    if n < 2:
        return {"n": n, "mean": float("nan"), "se": float("nan"), "t": float("nan")}
    mu = float(y.mean())
    e = y - mu
    v1, k1 = _cluster_var(e, g1)
    v2, k2 = _cluster_var(e, g2)
    v12, k12 = _cluster_var(e, list(zip(g1, g2)))
    v = v1 + v2 - v12
    fallback = not (v > 0)
    if fallback:
        v = max(v1, v2)
    se = math.sqrt(v) if v > 0 else float("nan")
    return {"n": n, "mean": mu, "se": se, "t": mu / se if se == se and se > 0 else float("nan"),
            "se_g1": math.sqrt(v1) if v1 > 0 else float("nan"), "se_g2": math.sqrt(v2) if v2 > 0 else float("nan"),
            "g1": k1, "g2": k2, "g12": k12, "fallback": fallback}


def mde80(se: float, crit: float = 2.0, z_beta: float = 0.8416212335729143) -> float:
    """Smallest true mean detected with probability 0.8 by a one-sided rule t >= crit: (crit + z_0.8) x SE."""
    return (crit + z_beta) * se


def perp_perp_share(leverage: float) -> float:
    """Notional per unit of capital when a short perp and a long perp each hold margin N / L: C = 2N / L -> N = L/2."""
    return leverage / 2.0


def wrongway_bp_day(rate_per_year: float, severity: float, crash: float, n: float) -> float:
    """Wrong-way allowance, bp of capital per day. If the home venue fails (rate per year) the token falls by `crash`;
    the hedge leg loses crash x N while the short's matching gain is stranded on the failed venue and recovered only
    at 1 - severity. Expected extra loss: rate x severity x crash x n / 365 x 1e4 (n = notional share of capital)."""
    return rate_per_year * severity * crash * n / DAYS * BP


def premium_capture_gross(n: float, f_home: float, f_ref: float, r_ref: float, r_home: float) -> float:
    """Perp-perp day, bp of capital: short the home perp (receives f_home), long the reference perp (pays f_ref);
    price legs: + r_ref (long) - r_home (short), log moves in bp. n = notional share of capital."""
    return n * (f_home - f_ref + r_ref - r_home)
