"""Fee and issuance yield helpers for FEESTAKE (R867, experiments/x_feestake_v1).

These functions were first appended to lab/yieldtri.py by FEESTAKE on 2026-12-23. HOMETOKEN's frozen PREREG
(experiments/x_hometoken_v1, R866) hashes lab/yieldtri.py at the version before that addition (sha256 62d0c36d...),
and the lab's rule is that a frozen file keeps its frozen version (scripts/frozen_inputs_check.py). So the additions
live here, verbatim, and lab/yieldtri.py is back at 62d0c36d. FEESTAKE's frozen read ran on lab/yieldtri.py sha256
f655a1cb..., which held exactly these bodies after the unchanged yieldtri code.
"""
from __future__ import annotations

import math

import numpy as np

from lab.yieldtri import BP

def fee_yield_bp_day(paid_usd_per_day: float, staked_usd: float) -> float:
    """Fee yield of a stake, bp/day: USD paid to stakers per day / USD value staked x 1e4 (NaN when staked <= 0)."""
    return paid_usd_per_day / staked_usd * BP if staked_usd > 0 else float("nan")


def emission_yield_bp_day(emission_per_second: float, total_staked: float) -> float:
    """Issuance yield, bp/day: tokens emitted to stakers per second x 86,400 / tokens staked x 1e4 (same units)."""
    return emission_per_second * 86400.0 / total_staked * BP if total_staked > 0 else float("nan")


def gas_bp(cost_usd: float, notional_usd: float) -> float:
    """A fixed USD cost (gas, a claim transaction) as bp of a notional."""
    return cost_usd / notional_usd * BP


def ols_cluster(X, y, groups):
    """OLS of y on the columns of X (the caller adds the intercept column) with the CR1 cluster-robust covariance
    (G/(G-1) on the sum of outer products of group scores). Rows with a non-finite value are dropped.
    Returns (beta, V, n, G)."""
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    g = np.asarray(groups)
    ok = np.isfinite(y) & np.isfinite(X).all(axis=1)
    X, y, g = X[ok], y[ok], g[ok]
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    u = y - X @ beta
    bread = np.linalg.pinv(X.T @ X)
    keys = np.unique(g)
    meat = np.zeros((X.shape[1], X.shape[1]))
    for k in keys:
        s = X[g == k].T @ u[g == k]
        meat += np.outer(s, s)
    G = keys.size
    V = bread @ meat @ bread * (G / (G - 1) if G > 1 else float("nan"))
    return beta, V, int(y.size), int(G)


def slope_gap(beta, V, i: int, j: int):
    """beta[i] - beta[j], its standard error from the covariance V and the t ratio."""
    d = float(beta[i] - beta[j])
    var = float(V[i, i] + V[j, j] - 2.0 * V[i, j])
    se = math.sqrt(var) if var > 0 else float("nan")
    return d, se, (d / se if se == se and se > 0 else float("nan"))
