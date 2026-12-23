"""Vault return decomposition (VAULTLVR unit, R891, 2026-12-23): loss-versus-rebalancing, liquidation premium and a
real-time deposit rule. Pure functions; known-answer tests in tests/test_vault_lvr.py.

- LVR (Milionis, Moallemi, Roughgarden and Zhang 2022, eq. 19): a maker whose risky inventory moves by x'(P) per unit
  price loses (sigma^2 / 2) P^2 |x'(P)| per unit time to arbitrageurs. With book scale b = P^2 |x'(P)| / equity, the
  loss per unit of equity is b sigma^2 / 2. A constant-product pool has b = 1/4, so it loses sigma^2 / 8.
  A regression of the vault's return per day on its variance per day then has slope -b / 2; the CPMM multiple is
  m = b / (1/4) = -8 x slope (m = 1: the vault loses like a constant-product pool of its own size).
- Owner hurdle (EURBASE): the vault's income is taxed at the 31.4% flat tax; Livret A pays 1.70%/yr tax-free.
  Pre-tax, the vault must earn LA / (1 - tax) = 0.679 bp/day to match it, plus the expected drain loss
  (VAULTHAZARD: 3.66%/yr = 1.00 bp/day) while deposited.
- Inference: OLS with HC1 errors (one observation per day, so day clusters = HC1) and Newey-West (Bartlett) errors;
  a decision uses the larger of the two.
"""
import math

import numpy as np

TAX_PFU = 0.314
LIVRET_A_YR = 0.017
HAZARD_BP_DAY = 1.00  # VAULTHAZARD expected loss, docs/reviews/vault_hazard_20261222.md section 4 (3.66%/yr)
CPMM_SCALE = 0.25


def lvr_per_day(var_per_day, scale=CPMM_SCALE):
    """Loss to arbitrageurs per unit of equity per day: scale x sigma^2 / 2 (sigma^2 = variance per day)."""
    return scale * np.asarray(var_per_day, float) / 2.0


def predicted_slope(scale=CPMM_SCALE):
    """Slope of return per day on variance per day under pure LVR: -scale / 2 (-1/8 for a CPMM)."""
    return -scale / 2.0


def cpmm_multiple(slope):
    """CPMM-equivalent multiple m = -8 x slope (1 for a constant-product pool of the vault's equity)."""
    return slope / predicted_slope(CPMM_SCALE)


def livret_bp_day(rate_yr=LIVRET_A_YR):
    """Livret A per calendar day in bp (tax-free): 1.70%/yr / 365 = 0.4658 bp/day."""
    return rate_yr / 365.0 * 1e4


def pretax_hurdle_bp_day(rate_yr=LIVRET_A_YR, tax=TAX_PFU, hazard_bp=0.0):
    """Pre-tax vault return per day that matches Livret A after tax: hazard + LA / (1 - tax)."""
    return hazard_bp + livret_bp_day(rate_yr) / (1.0 - tax)


def ols_robust(y, X, nw_lag):
    """OLS of y on X (X includes any constant). Returns beta, HC1 se, Newey-West (Bartlett, nw_lag) se, n, k."""
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    n, k = X.shape
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ X.T @ y
    u = y - X @ beta
    s = X * u[:, None]
    meat_hc = s.T @ s
    v_hc1 = xtx_inv @ meat_hc @ xtx_inv * n / (n - k)
    meat_nw = meat_hc.copy()
    for lag in range(1, nw_lag + 1):
        w = 1.0 - lag / (nw_lag + 1.0)
        g = s[lag:].T @ s[:-lag]
        meat_nw += w * (g + g.T)
    v_nw = xtx_inv @ meat_nw @ xtx_inv * n / (n - k)
    return {"beta": beta, "se_hc1": np.sqrt(np.diag(v_hc1)), "se_nw": np.sqrt(np.diag(v_nw)), "n": n, "k": k,
            "resid": u}


def mde_slope(sd_y, sd_x_partial, n, deff=1.0, z_alpha=1.959964, z_power=0.841621):
    """Minimum detectable slope (two-sided 5%, 80% power): (z_a + z_b) sd_y sqrt(deff) / (sd_x_partial sqrt(n))."""
    return (z_alpha + z_power) * sd_y * math.sqrt(deff) / (sd_x_partial * math.sqrt(n))


def overlap_fraction(day_start, day_len, w_start, w_end):
    """Share of the bucket [day_start, day_start + day_len) inside the window (w_start, w_end] (same time units)."""
    lo = np.maximum(np.asarray(day_start, float), w_start)
    hi = np.minimum(np.asarray(day_start, float) + day_len, w_end)
    return np.clip(hi - lo, 0.0, None) / day_len


def holm(pvalues):
    """Holm step-down adjusted p-values (same order as given)."""
    p = np.asarray(pvalues, float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * p[i])
        adj[i] = min(1.0, run)
    return adj


def two_sided_p(t):
    return math.erfc(abs(t) / math.sqrt(2.0))


def deposit_scores(r_bp, in_flag, days, cost_bp, tax=TAX_PFU, hazard_bp=HAZARD_BP_DAY, la_bp=None, start_in=True):
    """Per-period after-tax excess over Livret A, in bp per day, of a book that is in the vault when in_flag is 1.

    r_bp: vault return per day over each period (bp/day); days: period length in days; cost_bp: cost of one switch
    (in or out) in bp of the deposit. In the vault: (1 - tax) (r - hazard) - LA per day; out: 0 (Livret A, the
    reference). A switch at the start of a period costs (1 - tax) cost_bp / days of that period. Both books start in
    the vault when start_in (no initial cost)."""
    la = livret_bp_day() if la_bp is None else la_bp
    r = np.asarray(r_bp, float)
    f = np.asarray(in_flag, float)
    d = np.asarray(days, float)
    prev = np.concatenate([[1.0 if start_in else 0.0], f[:-1]])
    switch = np.abs(f - prev)
    score = f * ((1.0 - tax) * (r - hazard_bp) - la) - (1.0 - tax) * cost_bp * switch / d
    return score, switch


def expanding_predictions(X, y, min_obs):
    """Real-time predictions: for period i, OLS of y[j] on X[j] (constant added) over all j < i whose target is
    known before period i starts (j <= i - 1), using only rows with finite values; NaN until min_obs rows exist.
    X[j] must be known at the start of period j + 1, i.e. it describes period j; y[j] is the return of period j + 1."""
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    n = len(y)
    out = np.full(n, np.nan)
    for i in range(n):
        idx = np.arange(i)  # targets y[j] (period j+1) end before decision i's period (i+1) starts when j <= i - 1
        ok = idx[np.isfinite(y[idx]) & np.isfinite(X[idx]).all(axis=1)] if len(idx) else idx
        if len(ok) < min_obs or not np.isfinite(X[i]).all():
            continue
        A = np.column_stack([np.ones(len(ok)), X[ok]])
        b, *_ = np.linalg.lstsq(A, y[ok], rcond=None)
        out[i] = float(np.concatenate([[1.0], X[i]]) @ b)
    return out
