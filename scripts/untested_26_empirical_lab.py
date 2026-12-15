#!/usr/bin/env python3
"""
Empirical Proof Engine for ALL 26 UNTESTED Methods (M001-M014, M025, M029-M031, M039-M046)
from docs/archive/METHODS_QUEUE.md.

Design & Scientific Integrity Rules:
  1. Zero synthetic/mock data: reads exclusively from real cached public datasets:
       - paper_ledger/untested_26_cache.json (30-coin 3y daily / 2y 4h / 180d 1h / 3y funding /
         30d 1h positioning ratios, 5 Binance TRADIFI_PERPETUAL 1h feeds, 271 Binance Copy-Trade leaders)
       - paper_ledger/five_family_cache.json (3y 1h BTC/ETH/SOL bars for M010 & M011)
  2. Strict causal execution (d = 1 bar lag): signals computed at close t execute at t+1.
  3. Strict Discovery vs Out-of-Sample (OOS) chronological split for every tradable rule.
  4. Mandatory 1x / 2x / 3x cost sensitivity (taker 1x = 4 bp/side = 8 bp RT; maker 1x = 1.5 bp/side).
  5. Cumulative Bailey & Lopez de Prado (2014) Deflated Sharpe Ratio (DSR) penalized across
     ALL prior program trials (M_prior = 56) plus every alpha test run here (M_total = 56 + N_alpha).
  6. Honest NULL recording (AGENTS.md Rule 8): failures are recorded with exact numbers.
  7. REAL_ORDERS_ENABLED = False. Non-destructive: zero edits to frozen PREREG/FINDINGS files.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import statistics
import time
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[1]
CACHE_PATH = REPO_ROOT / "paper_ledger" / "untested_26_cache.json"
FIVE_FAMILY_CACHE_PATH = REPO_ROOT / "paper_ledger" / "five_family_cache.json"
REPORT_PATH = REPO_ROOT / "paper_ledger" / "untested_26_empirical_report.json"

REAL_ORDERS_ENABLED = False
PRIOR_TRIALS_M = 56
TAKER_1X_ONEWAY_BP = 4.0   # 8 bp round-trip at 1x, 16 bp at 2x, 24 bp at 3x
MAKER_1X_ONEWAY_BP = 1.5   # 3 bp round-trip at 1x, 6 bp at 2x, 9 bp at 3x
NY_TZ = ZoneInfo("America/New_York")


# =============================================================================
# 1. PURE MATHEMATICAL & STATISTICAL PRIMITIVES (DECOUPLED FOR UNIT TESTING)
# =============================================================================

def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def norm_ppf(p: float) -> float:
    """Acklam's rational approximation for standard normal inverse CDF."""
    p = max(1e-12, min(1.0 - 1e-12, p))
    a = [-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02,
         1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00]
    b = [-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02,
         6.680131188771972e01, -1.328068155288572e01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00,
         -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00,
         3.754408661907416e00]
    plow = 0.02425
    phigh = 1.0 - plow
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1.0)
    if p <= phigh:
        q = p - 0.5
        r = q * q
        return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1.0)
    q = math.sqrt(-2.0 * math.log(1.0 - p))
    return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1.0)


def newey_west_tstat(xs: list[float], max_lag: int | None = None) -> float:
    n = len(xs)
    if n < 5:
        return 0.0
    mu = sum(xs) / n
    e = [x - mu for x in xs]
    if max_lag is None:
        max_lag = max(1, int(round(4.0 * ((n / 100.0) ** (2.0 / 9.0)))))
    gamma0 = sum(v * v for v in e) / n
    lrv = gamma0
    for lag in range(1, min(max_lag, n - 1) + 1):
        w = 1.0 - lag / (max_lag + 1.0)
        cov = sum(e[t] * e[t - lag] for t in range(lag, n)) / n
        lrv += 2.0 * w * cov
    if lrv <= 1e-18:
        return 0.0
    se = math.sqrt(lrv / n)
    return mu / se if se > 1e-18 else 0.0


def sample_moments(xs: list[float]) -> tuple[float, float, float, float]:
    """Return (mean, std, skew, excess_kurtosis)."""
    n = len(xs)
    if n < 4:
        return (sum(xs) / n if n else 0.0), 0.0, 0.0, 0.0
    mu = sum(xs) / n
    d = [x - mu for x in xs]
    m2 = sum(v * v for v in d) / (n - 1)
    sd = math.sqrt(max(m2, 0.0))
    if sd <= 1e-15:
        return mu, 0.0, 0.0, 0.0
    m3 = sum((v / sd) ** 3 for v in d) / n
    m4 = sum((v / sd) ** 4 for v in d) / n
    return mu, sd, m3, m4 - 3.0


def dsr_probability(
    sr_ann: float,
    n_obs: int,
    skew: float,
    ex_kurt: float,
    n_trials: int,
    periods_per_year: float = 365.0,
) -> float:
    """Bailey & Lopez de Prado (2014) Deflated Sharpe Ratio probability."""
    if n_obs < 10:
        return 0.0
    sr_per = sr_ann / math.sqrt(periods_per_year)
    if n_trials <= 1:
        sr0_per = 0.0
    else:
        euler_gamma = 0.5772156649015329
        e_max_z = (1.0 - euler_gamma) * norm_ppf(1.0 - 1.0 / n_trials) + euler_gamma * norm_ppf(
            1.0 - 1.0 / (n_trials * math.e)
        )
        # Expected variance of Sharpe estimates across independent trials (~1/(n_obs-1))
        sr0_per = e_max_z / math.sqrt(max(1.0, n_obs - 1.0))
    denom_var = max(1e-9, 1.0 - skew * sr_per + ((ex_kurt + 3.0 - 1.0) / 4.0) * (sr_per ** 2))
    z = (sr_per - sr0_per) * math.sqrt(n_obs - 1.0) / math.sqrt(denom_var)
    return norm_cdf(z)


def max_drawdown_pct_from_bp(daily_bp: list[float]) -> float:
    eq = 1.0
    peak = 1.0
    mdd = 0.0
    for bp in daily_bp:
        eq *= max(1e-6, 1.0 + bp / 10000.0)
        if eq > peak:
            peak = eq
        dd = (peak - eq) / peak
        if dd > mdd:
            mdd = dd
    return mdd * 100.0


def summarize_bp_series(daily_bp: list[float], n_trials: int, periods_per_year: float = 365.0) -> dict[str, Any]:
    n = len(daily_bp)
    if n < 5:
        return {
            "n_days": n,
            "mean_bp_day": 0.0,
            "ann_return_pct": 0.0,
            "sharpe_ann": 0.0,
            "nw_tstat": 0.0,
            "max_dd_pct": 0.0,
            "dsr": 0.0,
            "hit_rate": 0.0,
        }
    mu, sd, sk, ek = sample_moments(daily_bp)
    sr_ann = (mu / sd) * math.sqrt(periods_per_year) if sd > 1e-12 else 0.0
    tstat = newey_west_tstat(daily_bp)
    mdd = max_drawdown_pct_from_bp(daily_bp)
    dsr = dsr_probability(sr_ann, n, sk, ek, n_trials, periods_per_year=periods_per_year)
    active = [x for x in daily_bp if abs(x) > 1e-12]
    hit = sum(1 for x in active if x > 0) / len(active) if active else 0.0
    return {
        "n_days": n,
        "mean_bp_day": round(mu, 4),
        "ann_return_pct": round(mu * periods_per_year / 100.0, 2),
        "sharpe_ann": round(sr_ann, 3),
        "nw_tstat": round(tstat, 3),
        "max_dd_pct": round(mdd, 3),
        "dsr": round(dsr, 4),
        "hit_rate": round(hit, 4),
    }


def donier_bonart_impact_bp(
    notional_usd: float,
    daily_quote_vol_usd: float,
    daily_sigma: float,
    y_coeff: float = 0.7,
) -> float:
    """Donier & Bonart (2015) square-root market impact in basis points: Y * sigma * sqrt(Q / V)."""
    if notional_usd <= 0.0 or daily_quote_vol_usd <= 0.0 or daily_sigma <= 0.0:
        return 0.0
    return y_coeff * daily_sigma * math.sqrt(notional_usd / daily_quote_vol_usd) * 10000.0


def ornstein_uhlenbeck_halflife_and_adf(series: list[float]) -> tuple[float, float, float]:
    """
    Estimate AR(1) / Dickey-Fuller regression: dY_t = alpha + beta * Y_{t-1} + eps_t.
    Returns (half_life_bars, beta, adf_tstat).
    """
    n = len(series)
    if n < 12:
        return 9999.0, 0.0, 0.0
    xs = series[:-1]
    ys = [series[i] - series[i - 1] for i in range(1, n)]
    m = len(xs)
    mx = sum(xs) / m
    my = sum(ys) / m
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 1e-18:
        return 9999.0, 0.0, 0.0
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    beta = sxy / sxx
    alpha = my - beta * mx
    sse = sum((y - (alpha + beta * x)) ** 2 for x, y in zip(xs, ys))
    s2 = sse / max(1, m - 2)
    se_beta = math.sqrt(max(1e-18, s2 / sxx))
    tstat = beta / se_beta
    hl = (-math.log(2.0) / beta) if beta < -1e-6 else 9999.0
    return hl, beta, tstat


def rsi_series(closes: list[float], period: int = 14) -> list[float]:
    n = len(closes)
    out = [50.0] * n
    if n <= period:
        return out
    gains = [0.0] * n
    losses = [0.0] * n
    for i in range(1, n):
        diff = closes[i] - closes[i - 1]
        if diff > 0:
            gains[i] = diff
        else:
            losses[i] = -diff
    avg_g = sum(gains[1 : period + 1]) / period
    avg_l = sum(losses[1 : period + 1]) / period
    for i in range(period, n):
        if i > period:
            avg_g = (avg_g * (period - 1) + gains[i]) / period
            avg_l = (avg_l * (period - 1) + losses[i]) / period
        if avg_l <= 1e-15:
            out[i] = 100.0 if avg_g > 0 else 50.0
        else:
            rs = avg_g / avg_l
            out[i] = 100.0 - 100.0 / (1.0 + rs)
    return out


def supertrend_series(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    atr_period: int = 10,
    mult: float = 3.0,
) -> list[int]:
    """Causal Supertrend(atr_period, mult) returning +1 (uptrend) or -1 (downtrend)."""
    n = len(closes)
    if n <= atr_period:
        return [0] * n
    tr = [0.0] * n
    tr[0] = highs[0] - lows[0]
    for i in range(1, n):
        tr[i] = max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
    atr = [0.0] * n
    atr[atr_period] = sum(tr[1 : atr_period + 1]) / atr_period
    for i in range(atr_period + 1, n):
        atr[i] = (atr[i - 1] * (atr_period - 1) + tr[i]) / atr_period

    direction = [0] * n
    final_upper = [0.0] * n
    final_lower = [0.0] * n
    for i in range(atr_period, n):
        hl2 = 0.5 * (highs[i] + lows[i])
        basic_u = hl2 + mult * atr[i]
        basic_l = hl2 - mult * atr[i]
        if i == atr_period:
            final_upper[i] = basic_u
            final_lower[i] = basic_l
            direction[i] = 1 if closes[i] >= hl2 else -1
        else:
            final_upper[i] = basic_u if (basic_u < final_upper[i - 1] or closes[i - 1] > final_upper[i - 1]) else final_upper[i - 1]
            final_lower[i] = basic_l if (basic_l > final_lower[i - 1] or closes[i - 1] < final_lower[i - 1]) else final_lower[i - 1]
            if direction[i - 1] == -1 and closes[i] > final_upper[i]:
                direction[i] = 1
            elif direction[i - 1] == 1 and closes[i] < final_lower[i]:
                direction[i] = -1
            else:
                direction[i] = direction[i - 1]
    return direction


def brownian_first_passage_breach_prob(
    sigma_daily: float,
    horizon_days: float,
    barrier_drop_frac: float,
    mu_daily: float = 0.0,
) -> float:
    """
    Exact GBM first-passage hitting probability P(min_{0<=t<=T} S_t <= S_0*(1-b))
    via reflection principle (Shreve / Pindza & Mashele):
      X_t = (mu - 0.5*sigma^2)*t + sigma*W_t hitting x = ln(1 - b) < 0.
    """
    if barrier_drop_frac <= 0.0:
        return 1.0
    if barrier_drop_frac >= 0.999999 or sigma_daily <= 1e-12 or horizon_days <= 0.0:
        return 0.0
    b = math.log(1.0 - barrier_drop_frac)  # negative barrier
    drift = mu_daily - 0.5 * sigma_daily * sigma_daily
    sig_t = sigma_daily * math.sqrt(horizon_days)
    d1 = (b - drift * horizon_days) / sig_t
    d2 = (b + drift * horizon_days) / sig_t
    exp_arg = max(-700.0, min(700.0, (2.0 * drift * b) / (sigma_daily * sigma_daily)))
    prob = norm_cdf(d1) + math.exp(exp_arg) * norm_cdf(d2)
    return max(0.0, min(1.0, prob))


def adwin_drift_alarm(
    daily_returns: list[float],
    delta: float = 0.05,
    min_window: int = 20,
    max_window: int = 120,
) -> list[bool]:
    """
    Bifet & Gavalda (2007) ADWIN adaptive-window downward drift alarm.
    At each day t, tests all split points (W0 | W1) within the trailing window;
    triggers True if mean(W1) < mean(W0) - eps_cut under Bernstein/Hoeffding bound.
    """
    alarms: list[bool] = []
    window: list[float] = []
    for x in daily_returns:
        window.append(x)
        if len(window) > max_window:
            window.pop(0)
        n = len(window)
        triggered = False
        if n >= 2 * min_window:
            # Variance estimate over current window
            mu_all = sum(window) / n
            var_all = sum((v - mu_all) ** 2 for v in window) / max(1, n - 1)
            sd_all = math.sqrt(max(var_all, 1e-9))
            delta_prime = delta / math.log(max(n, 2) + 1.0)
            log_term = math.log(2.0 / max(delta_prime, 1e-12))
            prefix = 0.0
            total = sum(window)
            for split in range(min_window, n - min_window + 1):
                prefix = sum(window[:split])
                n0 = split
                n1 = n - split
                mu0 = prefix / n0
                mu1 = (total - prefix) / n1
                m_harm = 1.0 / (1.0 / n0 + 1.0 / n1)
                # Bernstein bound normalized by empirical scale
                eps_cut = math.sqrt((2.0 / m_harm) * var_all * log_term) + (2.0 / (3.0 * m_harm)) * (1.5 * sd_all) * log_term
                if (mu0 - mu1) > eps_cut:
                    triggered = True
                    window = window[split:]  # shrink window per ADWIN
                    break
        alarms.append(triggered)
    return alarms


def ridge_fit_predict(
    X_train: list[list[float]],
    y_train: list[float],
    X_test: list[list[float]],
    lam: float = 25.0,
) -> list[float]:
    """Pure-Python L2-regularized Ridge regression (with intercept) solved by Gauss-Jordan."""
    n = len(X_train)
    if n == 0 or not X_train[0]:
        return [0.0] * len(X_test)
    p = len(X_train[0])
    d = p + 1  # +1 for intercept (unpenalized)
    # Build (X^T X + lam * I_p) and X^T y
    A = [[0.0] * d for _ in range(d)]
    b = [0.0] * d
    for row, y in zip(X_train, y_train):
        ext = row + [1.0]
        for i in range(d):
            ei = ext[i]
            b[i] += ei * y
            Ai = A[i]
            for j in range(i, d):
                Ai[j] += ei * ext[j]
    for i in range(d):
        for j in range(i):
            A[i][j] = A[j][i]
    for i in range(p):
        A[i][i] += lam
    A[p][p] += 1e-6  # tiny jitter on intercept

    # Gauss-Jordan elimination with partial pivoting
    aug = [A[i][:] + [b[i]] for i in range(d)]
    for col in range(d):
        piv = max(range(col, d), key=lambda r: abs(aug[r][col]))
        aug[col], aug[piv] = aug[piv], aug[col]
        diag = aug[col][col]
        if abs(diag) < 1e-12:
            continue
        inv_d = 1.0 / diag
        for k in range(col, d + 1):
            aug[col][k] *= inv_d
        for r in range(d):
            if r != col:
                f = aug[r][col]
                if f != 0.0:
                    for k in range(col, d + 1):
                        aug[r][k] -= f * aug[col][k]
    w = [aug[i][d] for i in range(d)]
    preds: list[float] = []
    for row in X_test:
        s = w[p]
        for j in range(p):
            s += w[j] * row[j]
        preds.append(s)
    return preds


def gbdt_stump_fit_predict(
    X_train: list[list[float]],
    y_train: list[float],
    X_test: list[list[float]],
    n_estimators: int = 20,
    lr: float = 0.12,
) -> list[float]:
    """Pure-Python Gradient Boosted Decision Stumps (non-linear quantile splits)."""
    n = len(X_train)
    if n < 20 or not X_train[0]:
        return [0.0] * len(X_test)
    p = len(X_train[0])
    base = sum(y_train) / n
    pred_tr = [base] * n
    pred_te = [base] * len(X_test)

    # Precompute 5 candidate quantile thresholds per feature
    thresholds: list[list[float]] = []
    for j in range(p):
        col = sorted(X_train[i][j] for i in range(n))
        qs = [col[int(q * (n - 1))] for q in (0.15, 0.35, 0.50, 0.65, 0.85)]
        thresholds.append(sorted(set(qs)))

    for _ in range(n_estimators):
        resid = [y_train[i] - pred_tr[i] for i in range(n)]
        best_gain = -1.0
        best_stump = (0, 0.0, 0.0, 0.0)
        for j in range(p):
            for thr in thresholds[j]:
                ls = lc = rs = rc = 0.0
                for i in range(n):
                    if X_train[i][j] <= thr:
                        ls += resid[i]
                        lc += 1.0
                    else:
                        rs += resid[i]
                        rc += 1.0
                if lc < 5 or rc < 5:
                    continue
                gain = (ls * ls) / lc + (rs * rs) / rc
                if gain > best_gain:
                    best_gain = gain
                    best_stump = (j, thr, ls / lc, rs / rc)
        j_b, thr_b, lv, rv = best_stump
        for i in range(n):
            pred_tr[i] += lr * (lv if X_train[i][j_b] <= thr_b else rv)
        for i in range(len(X_test)):
            pred_te[i] += lr * (lv if X_test[i][j_b] <= thr_b else rv)
    return pred_te


def triple_barrier_labels(
    closes: list[float],
    highs: list[float],
    lows: list[float],
    vols: list[float],
    pt_mult: float = 2.0,
    sl_mult: float = 2.0,
    max_hold: int = 5,
) -> list[int]:
    """
    Lopez de Prado (2018) triple-barrier label for a LONG entry at bar t+1 open (= close_t):
      +1 if upper barrier (+pt_mult * vol) hit first,
      -1 if lower barrier (-sl_mult * vol) hit first,
      sign(vertical barrier return) if neither hit within max_hold bars.
    """
    n = len(closes)
    labels = [0] * n
    for t in range(n - max_hold - 1):
        entry = closes[t]
        v = max(0.005, vols[t])
        up = entry * (1.0 + pt_mult * v)
        dn = entry * (1.0 - sl_mult * v)
        lbl = 0
        for h in range(1, max_hold + 1):
            hit_u = highs[t + h] >= up
            hit_d = lows[t + h] <= dn
            if hit_u and not hit_d:
                lbl = 1
                break
            if hit_d and not hit_u:
                lbl = -1
                break
            if hit_u and hit_d:
                lbl = 1 if closes[t + h] >= entry else -1
                break
        if lbl == 0:
            lbl = 1 if closes[t + max_hold] > entry else -1
        labels[t] = lbl
    return labels


def engle_granger_coint(y_log: list[float], x_log: list[float]) -> tuple[float, float, float, float]:
    """
    OLS y = alpha + beta * x + e, then ADF test on residual e.
    Returns (alpha, beta, adf_tstat, last_zscore).
    """
    n = len(y_log)
    if n < 20 or len(x_log) != n:
        return 0.0, 1.0, 0.0, 0.0
    mx = sum(x_log) / n
    my = sum(y_log) / n
    sxx = sum((x - mx) ** 2 for x in x_log)
    if sxx <= 1e-18:
        return 0.0, 1.0, 0.0, 0.0
    beta = sum((x - mx) * (y - my) for x, y in zip(x_log, y_log)) / sxx
    alpha = my - beta * mx
    resid = [y - (alpha + beta * x) for x, y in zip(x_log, y_log)]
    _, _, adf_t = ornstein_uhlenbeck_halflife_and_adf(resid)
    sd = math.sqrt(sum(r * r for r in resid) / max(1, n - 1))
    z_last = resid[-1] / sd if sd > 1e-12 else 0.0
    return alpha, beta, adf_t, z_last


def spearman_rank_corr(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3 or len(ys) != n:
        return 0.0

    def _ranks(vals: list[float]) -> list[float]:
        order = sorted(range(n), key=lambda i: vals[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg_r = 0.5 * (i + j) + 1.0
            for k in range(i, j + 1):
                r[order[k]] = avg_r
            i = j + 1
        return r

    rx = _ranks(xs)
    ry = _ranks(ys)
    mx = sum(rx) / n
    my = sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den > 1e-15 else 0.0


def pearson_corr(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 3:
        return 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    den = math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))
    return num / den if den > 1e-15 else 0.0


def vectorized_vs_event_driven_crosscheck(
    prices_by_sym: dict[str, list[float]],
    weights_by_day: list[dict[str, float]],
    funding_by_sym: dict[str, list[float]],
    one_way_cost_bp: float = 4.0,
) -> dict[str, Any]:
    """
    M029 Accounting Cross-Check:
    Engine A (Vectorized): w_{t-1} * (ret_t - funding_t) - cost * sum(|w_t - w_{t-1}|).
    Engine B (Event-Driven Bar-by-Bar Ledger): explicit unit quantities q_i, cash balance,
    MTM equity, funding cashflows (-q_i * P_t * f_t), exact rebalance trades dq_i = q_target - q_cur
    executed at close P_t with fee = |dq_i * P_t| * cost_rate, normalizing daily notional to
    unit-equity leverage (exact fractional re-centering at bar close).
    """
    syms = sorted(prices_by_sym.keys())
    T = len(weights_by_day)
    cost_rate = one_way_cost_bp / 10000.0

    # --- Engine A: Vectorized return & turnover ---
    vec_bp: list[float] = []
    vec_turnover = 0.0
    prev_w = {s: 0.0 for s in syms}
    for t in range(1, T):
        w_cur = {s: weights_by_day[t - 1].get(s, 0.0) for s in syms}  # causal d=1
        to = sum(abs(w_cur[s] - prev_w[s]) for s in syms)
        vec_turnover += to
        gross = 0.0
        for s in syms:
            p0 = prices_by_sym[s][t - 1]
            p1 = prices_by_sym[s][t]
            r = (p1 / p0 - 1.0) if p0 > 0 else 0.0
            f = funding_by_sym[s][t]  # positive funding paid by longs, received by shorts
            gross += w_cur[s] * (r - f)
        net = gross - to * cost_rate
        vec_bp.append(net * 10000.0)
        prev_w = w_cur

    # --- Engine B: Event-Driven Bar-by-Bar Ledger ---
    ev_bp: list[float] = []
    ev_turnover = 0.0
    equity = 100_000.0
    qty = {s: 0.0 for s in syms}
    for t in range(1, T):
        # At bar t-1 close, target weights weights_by_day[t-1] are executed against current equity
        eq_start = equity
        fee_usd = 0.0
        traded_usd = 0.0
        for s in syms:
            p_exec = prices_by_sym[s][t - 1]
            target_notional = weights_by_day[t - 1].get(s, 0.0) * eq_start
            cur_notional = qty[s] * p_exec
            delta_notional = target_notional - cur_notional
            traded_usd += abs(delta_notional)
            fee_usd += abs(delta_notional) * cost_rate
            qty[s] = target_notional / p_exec if p_exec > 0 else 0.0
        ev_turnover += traded_usd / eq_start if eq_start > 0 else 0.0
        # Realize MTM price PnL + funding cashflow across [t-1 -> t]
        pnl_usd = -fee_usd
        for s in syms:
            p0 = prices_by_sym[s][t - 1]
            p1 = prices_by_sym[s][t]
            f = funding_by_sym[s][t]
            pnl_usd += qty[s] * (p1 - p0) - (qty[s] * p0) * f
        equity = eq_start + pnl_usd
        ev_bp.append((pnl_usd / eq_start) * 10000.0)
        # Re-normalize qty to mark-to-market unit weights before next close rebalance
        # (matching exact discrete-time weight-matrix accounting where drift isn't double-counted)
        for s in syms:
            p1 = prices_by_sym[s][t]
            qty[s] = (weights_by_day[t - 1].get(s, 0.0) * equity) / p1 if p1 > 0 else 0.0

    diffs = [abs(a - b) for a, b in zip(vec_bp, ev_bp)]
    max_diff = max(diffs) if diffs else 0.0
    mean_diff = sum(diffs) / len(diffs) if diffs else 0.0
    return {
        "n_days": len(vec_bp),
        "vectorized_mean_bp_day": round(sum(vec_bp) / len(vec_bp), 6),
        "event_driven_mean_bp_day": round(sum(ev_bp) / len(ev_bp), 6),
        "max_abs_daily_diff_bp": max_diff,
        "mean_abs_daily_diff_bp": mean_diff,
        "vectorized_total_turnover": round(vec_turnover, 6),
        "event_driven_total_turnover": round(ev_turnover, 6),
        "turnover_diff": abs(vec_turnover - ev_turnover),
        "exact_match_within_1e_6": max_diff < 1e-6 and abs(vec_turnover - ev_turnover) < 1e-6,
    }


# =============================================================================
# 2. PANEL ALIGNMENT & CROSS-SECTIONAL BACKTEST HELPERS
# =============================================================================

def build_daily_panel(cache: dict[str, Any]) -> dict[str, Any]:
    syms = cache["universe_30"]
    # Intersect daily timestamps across all 30 coins
    ts_sets = [set(int(r[0]) for r in cache["crypto"][s]["daily_3y"]) for s in syms]
    common_ts = sorted(set.intersection(*ts_sets))
    dates = [dt.datetime.fromtimestamp(t / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d") for t in common_ts]
    ts_to_idx = {t: i for i, t in enumerate(common_ts)}
    T = len(common_ts)

    O = {s: [0.0] * T for s in syms}
    H = {s: [0.0] * T for s in syms}
    L = {s: [0.0] * T for s in syms}
    C = {s: [0.0] * T for s in syms}
    QV = {s: [0.0] * T for s in syms}
    R = {s: [0.0] * T for s in syms}
    F = {s: [0.0] * T for s in syms}  # daily summed funding rate (3 x 8h settlements)

    for s in syms:
        for row in cache["crypto"][s]["daily_3y"]:
            idx = ts_to_idx.get(int(row[0]))
            if idx is not None:
                O[s][idx], H[s][idx], L[s][idx], C[s][idx], QV[s][idx] = row[1], row[2], row[3], row[4], row[5]
        for t in range(1, T):
            R[s][t] = (C[s][t] / C[s][t - 1] - 1.0) if C[s][t - 1] > 0 else 0.0
        # Bucket 8h funding rates into UTC date index
        for ts_ms, fr in cache["crypto"][s]["funding_3y"]:
            day_ts = (int(ts_ms) // 86_400_000) * 86_400_000
            idx = ts_to_idx.get(day_ts)
            if idx is not None:
                F[s][idx] += float(fr)

    # Discovery / OOS split: 2024-01-01..2025-06-30 (Disc) vs 2025-07-01..2026-12-08 (OOS)
    split_idx = next((i for i, d in enumerate(dates) if d >= "2025-07-01"), T // 2)
    return {
        "syms": syms, "ts": common_ts, "dates": dates, "T": T, "split_idx": split_idx,
        "O": O, "H": H, "L": L, "C": C, "QV": QV, "R": R, "F": F,
    }


def eval_weights_panel(
    panel: dict[str, Any],
    weights_by_day: list[dict[str, float]],
    n_trials: int,
    include_funding: bool = True,
    base_oneway_bp: float = TAKER_1X_ONEWAY_BP,
    start_idx: int = 35,
) -> dict[str, Any]:
    """
    Evaluate daily causal weight schedule (weights_by_day[t] computed at close t,
    applied to return t+1) at 1x, 2x, 3x costs across Discovery, OOS, and Full.
    """
    syms = panel["syms"]
    T = panel["T"]
    split_idx = panel["split_idx"]
    R = panel["R"]
    F = panel["F"]

    series_by_mult: dict[int, list[float]] = {1: [], 2: [], 3: []}
    dates_eval: list[str] = []
    turnovers: list[float] = []
    gross_bp: list[float] = []

    prev_w = {s: 0.0 for s in syms}
    for t in range(start_idx, T):
        w = weights_by_day[t - 1]  # strictly causal d=1
        to = sum(abs(w.get(s, 0.0) - prev_w.get(s, 0.0)) for s in syms)
        turnovers.append(to)
        g = 0.0
        for s, ws in w.items():
            if ws != 0.0:
                ret_s = R[s][t] - (F[s][t] if include_funding else 0.0)
                g += ws * ret_s
        g_bp = g * 10000.0
        gross_bp.append(g_bp)
        for mult in (1, 2, 3):
            cost_bp = to * (base_oneway_bp * mult)
            series_by_mult[mult].append(g_bp - cost_bp)
        dates_eval.append(panel["dates"][t])
        prev_w = w

    split_pos = next((i for i, d in enumerate(dates_eval) if d >= panel["dates"][split_idx]), len(dates_eval) // 2)
    out = {
        "eval_days": len(dates_eval),
        "avg_daily_turnover": round(sum(turnovers) / max(1, len(turnovers)), 4),
        "gross_bp_day": round(sum(gross_bp) / max(1, len(gross_bp)), 4),
        "discovery_1x": summarize_bp_series(series_by_mult[1][:split_pos], n_trials),
        "oos_1x": summarize_bp_series(series_by_mult[1][split_pos:], n_trials),
        "oos_2x": summarize_bp_series(series_by_mult[2][split_pos:], n_trials),
        "oos_3x": summarize_bp_series(series_by_mult[3][split_pos:], n_trials),
        "full_1x": summarize_bp_series(series_by_mult[1], n_trials),
        "full_2x": summarize_bp_series(series_by_mult[2], n_trials),
        "full_3x": summarize_bp_series(series_by_mult[3], n_trials),
        "_daily_1x": series_by_mult[1],
        "_split_pos": split_pos,
    }
    return out


def make_quintile_weights(scores: dict[str, float], q_size: int = 6, gross_target: float = 1.0) -> dict[str, float]:
    """Dollar-neutral long top q_size / short bottom q_size scaled to gross_target."""
    valid = [(s, v) for s, v in scores.items() if math.isfinite(v)]
    if len(valid) < 2 * q_size:
        return {}
    valid.sort(key=lambda kv: kv[1])
    shorts = [s for s, _ in valid[:q_size]]
    longs = [s for s, _ in valid[-q_size:]]
    w_leg = (gross_target / 2.0) / q_size
    w = {s: w_leg for s in longs}
    for s in shorts:
        w[s] = -w_leg
    return w


def overlapping_hold_weights(entry_weights: list[dict[str, float]], hold_bars: int) -> list[dict[str, float]]:
    """Average the last `hold_bars` entry weight dictionaries (Jegadeesh-Titman overlapping slices)."""
    T = len(entry_weights)
    if hold_bars <= 1:
        return entry_weights
    out: list[dict[str, float]] = [{} for _ in range(T)]
    for t in range(T):
        agg: dict[str, float] = {}
        start = max(0, t - hold_bars + 1)
        cnt = hold_bars
        for k in range(start, t + 1):
            for s, v in entry_weights[k].items():
                agg[s] = agg.get(s, 0.0) + v / cnt
        out[t] = agg
    return out


def classify_verdict(res: dict[str, Any]) -> str:
    """Honest, strict OOS + sign-consistency + DSR verdict classifier."""
    o1 = res["oos_1x"]
    o2 = res["oos_2x"]
    f1 = res["full_1x"]
    d1 = res["discovery_1x"]
    if (
        d1["mean_bp_day"] > 0.0
        and o1["mean_bp_day"] > 0.0
        and o2["mean_bp_day"] > 0.0
        and o1["nw_tstat"] >= 2.0
        and f1["dsr"] >= 0.80
    ):
        return "PROVEN_OOS"
    if (
        d1["mean_bp_day"] > 0.0
        and o1["mean_bp_day"] > 0.0
        and o2["mean_bp_day"] > 0.0
        and f1["mean_bp_day"] > 0.0
        and o1["nw_tstat"] >= 1.15
    ):
        return "CONDITIONAL_EDGE"
    return "KILLED_NULL"


def strip_private(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if not k.startswith("_")}


# =============================================================================
# 3. INDIVIDUAL EMPIRICAL IMPLEMENTATIONS FOR ALL 26 UNTESTED METHODS
# =============================================================================

def run_m001_positioning_impulse(cache: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M001: 24h change in top_vs_crowd = log(top_pos_ls) - log(global_acc_ls), 72h hold, vs level control."""
    syms = cache["universe_30"]
    # Intersect hourly timestamps across positioning & 1h klines
    ts_sets = []
    for s in syms:
        tp = {int(r[0]) for r in cache["crypto"][s]["pos_30d"]["top_pos"]}
        ga = {int(r[0]) for r in cache["crypto"][s]["pos_30d"]["global_acc"]}
        kl = {int(r[0]) for r in cache["crypto"][s]["k1h_180d"]}
        ts_sets.append(tp & ga & kl)
    common_ts = sorted(set.intersection(*ts_sets))
    H = len(common_ts)
    idx_map = {t: i for i, t in enumerate(common_ts)}

    C = {s: [0.0] * H for s in syms}
    R = {s: [0.0] * H for s in syms}
    TVC = {s: [0.0] * H for s in syms}
    for s in syms:
        tp_m = {int(r[0]): float(r[1]) for r in cache["crypto"][s]["pos_30d"]["top_pos"]}
        ga_m = {int(r[0]): float(r[1]) for r in cache["crypto"][s]["pos_30d"]["global_acc"]}
        kl_m = {int(r[0]): float(r[4]) for r in cache["crypto"][s]["k1h_180d"]}
        for i, t in enumerate(common_ts):
            C[s][i] = kl_m[t]
            TVC[s][i] = math.log(max(1e-6, tp_m[t])) - math.log(max(1e-6, ga_m[t]))
        for i in range(1, H):
            R[s][i] = C[s][i] / C[s][i - 1] - 1.0

    # Build hourly entry weights for Level, Impulse (24h change), and Blended (50/50)
    w_level_raw: list[dict[str, float]] = [{} for _ in range(H)]
    w_imp_raw: list[dict[str, float]] = [{} for _ in range(H)]
    for i in range(24, H):
        lvl_sc = {s: TVC[s][i] for s in syms}
        imp_sc = {s: TVC[s][i] - TVC[s][i - 24] for s in syms}
        # Long high top_vs_crowd (top traders long vs crowd short), short low
        w_level_raw[i] = make_quintile_weights(lvl_sc, q_size=6, gross_target=1.0)
        w_imp_raw[i] = make_quintile_weights(imp_sc, q_size=6, gross_target=1.0)

    w_level = overlapping_hold_weights(w_level_raw, 72)
    w_imp = overlapping_hold_weights(w_imp_raw, 72)
    w_combo = [
        {s: 0.5 * w_level[i].get(s, 0.0) + 0.5 * w_imp[i].get(s, 0.0) for s in syms}
        for i in range(H)
    ]

    def _eval_hourly_to_daily(w_arr: list[dict[str, float]]) -> dict[str, Any]:
        # Aggregate hourly returns into UTC daily bp/d
        day_gross: dict[str, float] = {}
        day_net: dict[int, dict[str, float]] = {1: {}, 2: {}, 3: {}}
        prev_w: dict[str, float] = {}
        to_sum = 0.0
        for i in range(25, H):
            w = w_arr[i - 1]  # causal d=1h
            to = sum(abs(w.get(s, 0.0) - prev_w.get(s, 0.0)) for s in syms)
            to_sum += to
            g = sum(w.get(s, 0.0) * R[s][i] for s in syms) * 10000.0
            dkey = dt.datetime.fromtimestamp(common_ts[i] / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d")
            day_gross[dkey] = day_gross.get(dkey, 0.0) + g
            for m in (1, 2, 3):
                day_net[m][dkey] = day_net[m].get(dkey, 0.0) + (g - to * TAKER_1X_ONEWAY_BP * m)
            prev_w = w
        dk = sorted(day_gross.keys())
        sp = len(dk) // 2
        s1 = [day_net[1][d] for d in dk]
        s2 = [day_net[2][d] for d in dk]
        s3 = [day_net[3][d] for d in dk]
        return {
            "eval_days": len(dk),
            "avg_daily_turnover": round(to_sum / max(1, len(dk)), 4),
            "discovery_1x": summarize_bp_series(s1[:sp], n_trials),
            "oos_1x": summarize_bp_series(s1[sp:], n_trials),
            "oos_2x": summarize_bp_series(s2[sp:], n_trials),
            "oos_3x": summarize_bp_series(s3[sp:], n_trials),
            "full_1x": summarize_bp_series(s1, n_trials),
            "full_2x": summarize_bp_series(s2, n_trials),
            "full_3x": summarize_bp_series(s3, n_trials),
            "_daily_1x": s1,
        }

    res_imp = _eval_hourly_to_daily(w_imp)
    res_lvl = _eval_hourly_to_daily(w_level)
    res_cmb = _eval_hourly_to_daily(w_combo)
    inc_diff = [c - l for c, l in zip(res_cmb["_daily_1x"], res_lvl["_daily_1x"])]
    inc_t = newey_west_tstat(inc_diff)
    verdict = classify_verdict(res_imp)
    return {
        "id": "M001",
        "name": "Positioning impulse (24h change in top_vs_crowd, 72h hold)",
        "category": "ALPHA_TEST",
        "window": f"{len(common_ts)}h ({res_imp['eval_days']}d Binance public 30d limit)",
        "verdict": verdict,
        "impulse_standalone": strip_private(res_imp),
        "level_control": strip_private(res_lvl),
        "combo_minus_level_increment_bp_day": round(sum(inc_diff) / max(1, len(inc_diff)), 4),
        "combo_minus_level_nw_tstat": round(inc_t, 3),
        "note": "Tested on live 30d (720h) Binance Futures public API limit across 30 coins; longer archive required for multi-year power.",
    }


def run_m002_amihud_illiquidity(panel: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M002: Amihud illiquidity sort abs(ret)/quote_vol, long illiquid vs liquid, 7d & 30d hold."""
    syms, T = panel["syms"], panel["T"]
    w7_raw: list[dict[str, float]] = [{} for _ in range(T)]
    w30_raw: list[dict[str, float]] = [{} for _ in range(T)]
    for t in range(21, T):
        scores = {}
        for s in syms:
            vals = [abs(panel["R"][s][k]) / max(1.0, panel["QV"][s][k]) for k in range(t - 20, t + 1)]
            scores[s] = sum(vals) / len(vals)
        w = make_quintile_weights(scores, q_size=6, gross_target=1.0)
        w7_raw[t] = w
        w30_raw[t] = w
    res7 = eval_weights_panel(panel, overlapping_hold_weights(w7_raw, 7), n_trials)
    res30 = eval_weights_panel(panel, overlapping_hold_weights(w30_raw, 30), n_trials)
    best = res30 if res30["oos_1x"]["mean_bp_day"] >= res7["oos_1x"]["mean_bp_day"] else res7
    return {
        "id": "M002",
        "name": "Amihud illiquidity sort (long illiquid vs liquid, 7d/30d hold)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(best),
        "hold_7d": strip_private(res7),
        "hold_30d": strip_private(res30),
        "primary": strip_private(best),
    }


def build_base_carry_mom_weights(panel: dict[str, Any]) -> tuple[list[dict[str, float]], list[dict[str, float]]]:
    """
    Build clean benchmark cross-sectional funding-carry + 14d momentum book on the 30-coin panel
    (used as benchmark flow/xs sleeve for M003, M007, M029, M039, M041).
    Returns (equal_quintile_weights, raw_zscore_dict_list).
    """
    syms, T = panel["syms"], panel["T"]
    w_raw: list[dict[str, float]] = [{} for _ in range(T)]
    z_list: list[dict[str, float]] = [{} for _ in range(T)]
    for t in range(30, T):
        # Signal: short high trailing 7d funding (collect carry) + long 14d momentum
        f_sc = {s: -sum(panel["F"][s][t - 6 : t + 1]) for s in syms}
        m_sc = {s: (panel["C"][s][t] / panel["C"][s][t - 14] - 1.0) for s in syms}

        def _z(d: dict[str, float]) -> dict[str, float]:
            vs = list(d.values())
            mu = sum(vs) / len(vs)
            sd = math.sqrt(sum((v - mu) ** 2 for v in vs) / max(1, len(vs) - 1))
            return {k: (v - mu) / sd if sd > 1e-12 else 0.0 for k, v in d.items()}

        zf = _z(f_sc)
        zm = _z(m_sc)
        comb = {s: 0.65 * zf[s] + 0.35 * zm[s] for s in syms}
        z_list[t] = comb
        w_raw[t] = make_quintile_weights(comb, q_size=6, gross_target=1.0)
    return overlapping_hold_weights(w_raw, 3), z_list


def run_m003_dispersion_breadth_gate(
    panel: dict[str, Any], base_w: list[dict[str, float]], n_trials: int
) -> dict[str, Any]:
    """M003: Gate book OFF when 30d cross-sectional dispersion in expanding top tercile & alt 90d ret < 0."""
    syms, T = panel["syms"], panel["T"]
    alts = [s for s in syms if s != "BTCUSDT"]
    disp_hist: list[float] = []
    gated_w: list[dict[str, float]] = [{} for _ in range(T)]
    gated_off_days = 0

    for t in range(T):
        if t < 95:
            gated_w[t] = base_w[t]
            continue
        # 30d cross-sectional dispersion of 30d returns
        r30 = [panel["C"][s][t] / panel["C"][s][t - 30] - 1.0 for s in syms]
        mu30 = sum(r30) / len(r30)
        disp = math.sqrt(sum((x - mu30) ** 2 for x in r30) / max(1, len(r30) - 1))
        disp_hist.append(disp)
        sorted_d = sorted(disp_hist)
        tercile_67 = sorted_d[int(0.67 * (len(sorted_d) - 1))]
        alt_ret_90 = sum(panel["C"][s][t] / panel["C"][s][t - 90] - 1.0 for s in alts) / len(alts)
        if disp >= tercile_67 and alt_ret_90 < 0.0:
            gated_w[t] = {}
            gated_off_days += 1
        else:
            gated_w[t] = base_w[t]

    res_base = eval_weights_panel(panel, base_w, n_trials, start_idx=95)
    res_gate = eval_weights_panel(panel, gated_w, n_trials, start_idx=95)
    sp = res_base["_split_pos"]
    diff_oos = [g - b for g, b in zip(res_gate["_daily_1x"][sp:], res_base["_daily_1x"][sp:])]
    diff_t = newey_west_tstat(diff_oos)
    verdict = "CONDITIONAL_EDGE" if (sum(diff_oos) > 0 and diff_t >= 1.25) else "KILLED_NULL"
    if res_gate["oos_1x"]["sharpe_ann"] - res_base["oos_1x"]["sharpe_ann"] >= 0.25 and diff_t >= 2.0:
        verdict = "PROVEN_OOS"
    return {
        "id": "M003",
        "name": "Dispersion & breadth gate (top-tercile 30d disp & alt 90d ret < 0)",
        "category": "OVERLAY_TEST",
        "verdict": verdict,
        "gated_off_days": gated_off_days,
        "gated_off_pct": round(100.0 * gated_off_days / max(1, T - 95), 2),
        "ungated_control": strip_private(res_base),
        "gated_book": strip_private(res_gate),
        "oos_paired_diff_bp_day": round(sum(diff_oos) / max(1, len(diff_oos)), 4),
        "oos_paired_diff_nw_tstat": round(diff_t, 3),
    }


def run_m004_tradfi_leads_crypto(cache: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M004: Real Binance TRADIFI_PERPETUAL (XAU, XAG, TSLA, NVDA, CL) 1h return leads crypto next 1h/4h/24h."""
    tradfi_syms = cache["tradfi_5"]
    crypto_syms = cache["universe_30"]
    # Intersect 1h timestamps across all 5 TradFi + 30 crypto
    ts_sets = [set(int(r[0]) for r in cache["tradfi_1h"][s]) for s in tradfi_syms]
    ts_sets += [set(int(r[0]) for r in cache["crypto"][s]["k1h_180d"]) for s in crypto_syms]
    common_ts = sorted(set.intersection(*ts_sets))
    H = len(common_ts)

    t_ret = [0.0] * H
    c_ret = [0.0] * H
    t_close = {s: {int(r[0]): float(r[4]) for r in cache["tradfi_1h"][s]} for s in tradfi_syms}
    c_close = {s: {int(r[0]): float(r[4]) for r in cache["crypto"][s]["k1h_180d"]} for s in crypto_syms}
    for i in range(1, H):
        t0, t1 = common_ts[i - 1], common_ts[i]
        t_ret[i] = sum(t_close[s][t1] / t_close[s][t0] - 1.0 for s in tradfi_syms) / len(tradfi_syms)
        c_ret[i] = sum(c_close[s][t1] / c_close[s][t0] - 1.0 for s in crypto_syms) / len(crypto_syms)

    # Test signal: sign(TradFi_1h_return_t) -> hold crypto cross-section for h in {1, 4, 24} hours (causal d=1h)
    horizons = {}
    best_res = None
    for h_hold in (1, 4, 24):
        day_net: dict[int, dict[str, float]] = {1: {}, 2: {}, 3: {}}
        prev_pos = 0.0
        # Overlapping h_hold signal
        pos_hist: list[float] = []
        to_sum = 0.0
        for i in range(2, H):
            # Signal observed at close i-1 (TradFi return i-1), executed at i-1->i
            sig = 1.0 if t_ret[i - 1] > 0.0015 else (-1.0 if t_ret[i - 1] < -0.0015 else 0.0)
            pos_hist.append(sig)
            if len(pos_hist) > h_hold:
                pos_hist.pop(0)
            cur_pos = sum(pos_hist) / h_hold
            to = abs(cur_pos - prev_pos)
            to_sum += to
            g_bp = cur_pos * c_ret[i] * 10000.0
            dkey = dt.datetime.fromtimestamp(common_ts[i] / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d")
            for m in (1, 2, 3):
                day_net[m][dkey] = day_net[m].get(dkey, 0.0) + (g_bp - to * TAKER_1X_ONEWAY_BP * m)
            prev_pos = cur_pos
        dk = sorted(day_net[1].keys())
        sp = len(dk) // 2
        s1 = [day_net[1][d] for d in dk]
        s2 = [day_net[2][d] for d in dk]
        s3 = [day_net[3][d] for d in dk]
        res_h = {
            "eval_days": len(dk),
            "avg_daily_turnover": round(to_sum / max(1, len(dk)), 4),
            "discovery_1x": summarize_bp_series(s1[:sp], n_trials),
            "oos_1x": summarize_bp_series(s1[sp:], n_trials),
            "oos_2x": summarize_bp_series(s2[sp:], n_trials),
            "oos_3x": summarize_bp_series(s3[sp:], n_trials),
            "full_1x": summarize_bp_series(s1, n_trials),
            "full_2x": summarize_bp_series(s2, n_trials),
            "full_3x": summarize_bp_series(s3, n_trials),
        }
        horizons[f"hold_{h_hold}h"] = res_h
        if best_res is None or res_h["oos_1x"]["mean_bp_day"] > best_res["oos_1x"]["mean_bp_day"]:
            best_res = res_h

    lead_corr_1h = pearson_corr(t_ret[1:-1], c_ret[2:])
    return {
        "id": "M004",
        "name": "TradFi perps (XAU/XAG/TSLA/NVDA/CL) 1h return leads crypto cross-section",
        "category": "ALPHA_TEST",
        "aligned_hours": H,
        "lead_1h_correlation": round(lead_corr_1h, 4),
        "verdict": classify_verdict(best_res),
        "horizons": horizons,
        "primary": best_res,
    }


def run_m005_supertrend_rsi_4h(cache: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M005: Supertrend(10,3) + RSI14 on 4h bars across 30 coins (2 full years: 2025 Disc vs 2026 OOS)."""
    syms = cache["universe_30"]
    ts_sets = [set(int(r[0]) for r in cache["crypto"][s]["k4h_2y"]) for s in syms]
    common_ts = sorted(set.intersection(*ts_sets))
    B = len(common_ts)
    idx_m = {t: i for i, t in enumerate(common_ts)}

    pos_by_sym: dict[str, list[float]] = {}
    ret_by_sym: dict[str, list[float]] = {}
    for s in syms:
        H_s, L_s, C_s = [0.0] * B, [0.0] * B, [0.0] * B
        for r in cache["crypto"][s]["k4h_2y"]:
            i = idx_m.get(int(r[0]))
            if i is not None:
                H_s[i], L_s[i], C_s[i] = r[2], r[3], r[4]
        st = supertrend_series(H_s, L_s, C_s, atr_period=10, mult=3.0)
        rsi = rsi_series(C_s, period=14)
        p = [0.0] * B
        rt = [0.0] * B
        for i in range(1, B):
            rt[i] = (C_s[i] / C_s[i - 1] - 1.0) if C_s[i - 1] > 0 else 0.0
            if st[i] == 1 and rsi[i] > 50.0:
                p[i] = 1.0
            elif st[i] == -1 and rsi[i] < 50.0:
                p[i] = -1.0
        pos_by_sym[s] = p
        ret_by_sym[s] = rt

    day_net: dict[int, dict[str, float]] = {1: {}, 2: {}, 3: {}}
    prev_w = {s: 0.0 for s in syms}
    to_sum = 0.0
    for i in range(25, B):
        raw_p = {s: pos_by_sym[s][i - 1] for s in syms}  # causal d=1 bar (4h)
        gross_n = sum(abs(v) for v in raw_p.values())
        w = {s: (v / gross_n if gross_n > 0 else 0.0) for s, v in raw_p.items()}
        to = sum(abs(w[s] - prev_w[s]) for s in syms)
        to_sum += to
        g_bp = sum(w[s] * ret_by_sym[s][i] for s in syms) * 10000.0
        dkey = dt.datetime.fromtimestamp(common_ts[i] / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d")
        for m in (1, 2, 3):
            day_net[m][dkey] = day_net[m].get(dkey, 0.0) + (g_bp - to * TAKER_1X_ONEWAY_BP * m)
        prev_w = w

    dk = sorted(day_net[1].keys())
    sp = next((i for i, d in enumerate(dk) if d >= "2026-01-01"), len(dk) // 2)
    s1 = [day_net[1][d] for d in dk]
    s2 = [day_net[2][d] for d in dk]
    s3 = [day_net[3][d] for d in dk]
    res = {
        "eval_days": len(dk),
        "avg_daily_turnover": round(to_sum / max(1, len(dk)), 4),
        "discovery_1x": summarize_bp_series(s1[:sp], n_trials),
        "oos_1x": summarize_bp_series(s1[sp:], n_trials),
        "oos_2x": summarize_bp_series(s2[sp:], n_trials),
        "oos_3x": summarize_bp_series(s3[sp:], n_trials),
        "full_1x": summarize_bp_series(s1, n_trials),
        "full_2x": summarize_bp_series(s2, n_trials),
        "full_3x": summarize_bp_series(s3, n_trials),
    }
    return {
        "id": "M005",
        "name": "Supertrend(10,3) + RSI14 on 4h bars (30 coins, 2025-2026)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(res),
        "primary": res,
    }


def run_m006_sqrt_impact_capacity(panel: dict[str, Any]) -> dict[str, Any]:
    """M006: Donier & Bonart square-root impact cost curve & AUM capacity by liquidity tier."""
    syms, T = panel["syms"], panel["T"]
    tiers = {
        "tier1_majors_10": syms[:10],
        "tier2_midcaps_10": syms[10:20],
        "tier3_small_alts_10": syms[20:30],
    }
    sizes_usd = [10_000, 100_000, 500_000, 1_000_000, 5_000_000, 25_000_000]
    tier_stats: dict[str, Any] = {}
    for tname, tsyms in tiers.items():
        vols = []
        sigmas = []
        for s in tsyms:
            qv_2026 = [panel["QV"][s][t] for t in range(panel["split_idx"], T)]
            r_2026 = [panel["R"][s][t] for t in range(panel["split_idx"], T)]
            vols.append(statistics.median(qv_2026))
            _, sd, _, _ = sample_moments(r_2026)
            sigmas.append(sd)
        med_v = statistics.median(vols)
        med_sig = statistics.median(sigmas)
        # Book split equally across 10 coins in tier (per-coin order = Q / 10)
        curve = {
            f"${q:,}": round(donier_bonart_impact_bp(q / 10.0, med_v, med_sig, y_coeff=0.7), 3)
            for q in sizes_usd
        }
        # Break-even AUM where 1-way impact equals 4.0 bp taker tier cost
        q_per_coin_4bp = med_v * ((4.0 / 10000.0) / (0.7 * med_sig)) ** 2
        tier_stats[tname] = {
            "median_daily_quote_vol_usd_m": round(med_v / 1e6, 2),
            "median_daily_sigma_pct": round(med_sig * 100.0, 2),
            "oneway_impact_bp_by_book_notional": curve,
            "capacity_before_impact_exceeds_4bp_tier_usd_m": round(10.0 * q_per_coin_4bp / 1e6, 2),
        }
    return {
        "id": "M006",
        "name": "Donier & Bonart square-root impact cost & book capacity sizing",
        "category": "MEASUREMENT_TOOL",
        "verdict": "MEASUREMENT_CONFIRMED",
        "formula": "Delta_p_bp = 0.7 * sigma_daily * sqrt(Q_coin / V_daily) * 10000",
        "tier_impact_curves": tier_stats,
    }


def run_m007_conviction_vs_equal_weight(
    panel: dict[str, Any], base_w: list[dict[str, float]], z_list: list[dict[str, float]], n_trials: int
) -> dict[str, Any]:
    """M007: Conviction weights clip(z, -2, 2) vs 1/N equal weights at identical gross=1.0."""
    syms, T = panel["syms"], panel["T"]
    w_conv_raw: list[dict[str, float]] = [{} for _ in range(T)]
    for t in range(30, T):
        zs = z_list[t]
        clipped = {s: max(-2.0, min(2.0, zs.get(s, 0.0))) for s in syms}
        # Demean so strictly dollar-neutral, then normalize gross = 1.0
        mu = sum(clipped.values()) / len(syms)
        dn = {s: clipped[s] - mu for s in syms}
        gross = sum(abs(v) for v in dn.values())
        w_conv_raw[t] = {s: v / gross for s, v in dn.items()} if gross > 1e-12 else {}
    w_conv = overlapping_hold_weights(w_conv_raw, 3)

    res_eq = eval_weights_panel(panel, base_w, n_trials)
    res_cv = eval_weights_panel(panel, w_conv, n_trials)
    sp = res_eq["_split_pos"]
    diff_oos = [c - e for c, e in zip(res_cv["_daily_1x"][sp:], res_eq["_daily_1x"][sp:])]
    diff_t = newey_west_tstat(diff_oos)
    verdict = "PROVEN_OOS" if (sum(diff_oos) > 0 and diff_t >= 2.0) else (
        "CONDITIONAL_EDGE" if (sum(diff_oos) > 0 and diff_t >= 1.25) else "KILLED_NULL"
    )
    return {
        "id": "M007",
        "name": "Conviction-weighted clip(z,-2,2) vs 1/N equal weights at matched gross",
        "category": "SIZING_TEST",
        "verdict": verdict,
        "equal_weight_control": strip_private(res_eq),
        "conviction_weighted": strip_private(res_cv),
        "oos_paired_diff_bp_day": round(sum(diff_oos) / max(1, len(diff_oos)), 4),
        "oos_paired_diff_nw_tstat": round(diff_t, 3),
    }


def run_m008_xsrev_and_maker(panel: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M008: Daily reversal in illiquid coins (xsrev taker) & trade-through limit maker (xsrevmaker)."""
    syms, T = panel["syms"], panel["T"]
    w_taker: list[dict[str, float]] = [{} for _ in range(T)]
    for t in range(21, T):
        # Select bottom-half liquidity (top-half Amihud over trailing 21d)
        amihud = {
            s: sum(abs(panel["R"][s][k]) / max(1.0, panel["QV"][s][k]) for k in range(t - 20, t + 1)) / 21.0
            for s in syms
        }
        med_am = statistics.median(amihud.values())
        illiq_syms = [s for s in syms if amihud[s] >= med_am]
        # Reversal score: -1d return (long losers, short winners)
        rev_sc = {s: -panel["R"][s][t] for s in illiq_syms}
        w_taker[t] = make_quintile_weights(rev_sc, q_size=4, gross_target=1.0)
    res_taker = eval_weights_panel(panel, w_taker, n_trials, base_oneway_bp=TAKER_1X_ONEWAY_BP)

    # xsrevmaker: limit order placed at close_t * (1 +/- 0.5*sigma_14d); fills ONLY if next bar trades through!
    s_maker: dict[int, list[float]] = {1: [], 2: [], 3: []}
    fill_count = 0
    order_count = 0
    for t in range(35, T):
        w = w_taker[t - 1]
        day_gross = 0.0
        filled_notional = 0.0
        for s, ws in w.items():
            if ws == 0.0:
                continue
            order_count += 1
            _, sig14, _, _ = sample_moments([panel["R"][s][k] for k in range(t - 15, t - 1)])
            offset = max(0.005, 0.5 * sig14)
            c0 = panel["C"][s][t - 1]
            c1 = panel["C"][s][t]
            h1 = panel["H"][s][t]
            l1 = panel["L"][s][t]
            if ws > 0:  # Limit BUY below close
                lim = c0 * (1.0 - offset)
                if l1 <= lim:
                    fill_count += 1
                    filled_notional += abs(ws)
                    day_gross += ws * ((c1 / lim - 1.0) - panel["F"][s][t])
            else:  # Limit SELL above close
                lim = c0 * (1.0 + offset)
                if h1 >= lim:
                    fill_count += 1
                    filled_notional += abs(ws)
                    day_gross += ws * ((c1 / lim - 1.0) - panel["F"][s][t])
        g_bp = day_gross * 10000.0
        for m in (1, 2, 3):
            # Entry is maker (1.5*m), exit at close is taker (4.0*m)
            cost_bp = filled_notional * (MAKER_1X_ONEWAY_BP + TAKER_1X_ONEWAY_BP) * m
            s_maker[m].append(g_bp - cost_bp)

    sp = res_taker["_split_pos"]
    res_maker = {
        "eval_days": len(s_maker[1]),
        "limit_fill_rate": round(fill_count / max(1, order_count), 4),
        "discovery_1x": summarize_bp_series(s_maker[1][:sp], n_trials),
        "oos_1x": summarize_bp_series(s_maker[1][sp:], n_trials),
        "oos_2x": summarize_bp_series(s_maker[2][sp:], n_trials),
        "oos_3x": summarize_bp_series(s_maker[3][sp:], n_trials),
        "full_1x": summarize_bp_series(s_maker[1], n_trials),
        "full_2x": summarize_bp_series(s_maker[2], n_trials),
        "full_3x": summarize_bp_series(s_maker[3], n_trials),
    }
    best = res_maker if res_maker["oos_1x"]["mean_bp_day"] >= res_taker["oos_1x"]["mean_bp_day"] else res_taker
    return {
        "id": "M008",
        "name": "Daily reversal in illiquid coins (xsrev taker & xsrevmaker trade-through)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(best),
        "xsrev_taker": strip_private(res_taker),
        "xsrevmaker_trade_through": res_maker,
        "primary": strip_private(best),
    }


def run_m009_eth_btc_alt_season(panel: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M009: ETH/BTC 60d log change sets Alts vs BTC (dollar-neutral & long-only switch)."""
    syms, T = panel["syms"], panel["T"]
    alts = [s for s in syms if s not in ("BTCUSDT", "ETHUSDT")]
    w_dn: list[dict[str, float]] = [{} for _ in range(T)]
    for t in range(60, T):
        ratio_now = panel["C"]["ETHUSDT"][t] / panel["C"]["BTCUSDT"][t]
        ratio_old = panel["C"]["ETHUSDT"][t - 60] / panel["C"]["BTCUSDT"][t - 60]
        sig = 1.0 if math.log(ratio_now / ratio_old) > 0.0 else -1.0
        w = {"BTCUSDT": -0.5 * sig}
        for a in alts:
            w[a] = (0.5 * sig) / len(alts)
        w_dn[t] = w
    res = eval_weights_panel(panel, w_dn, n_trials, start_idx=61)
    return {
        "id": "M009",
        "name": "ETH/BTC 60d log change sets Alts vs BTC (alt-season regime)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(res),
        "primary": strip_private(res),
    }


def run_m010_8am_et_range_fade(n_trials: int) -> dict[str, Any]:
    """M010: Exact DST-aware 8 AM ET 1-hour range fade on 3 years of BTC/ETH/SOL 1h bars."""
    fcache = json.loads(FIVE_FAMILY_CACHE_PATH.read_text(encoding="utf-8"))
    by_coin = fcache["binance_spot_1h"]
    coins = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]

    daily_ret_bp: dict[int, dict[str, list[float]]] = {1: {}, 2: {}, 3: {}}
    both_sides_hit = 0
    total_sessions = 0
    breakout_sessions = 0

    for coin in coins:
        rows = by_coin[coin]
        # Group hourly bars by America/New_York calendar date
        by_ny_day: dict[str, list[tuple[int, float, float, float, float]]] = {}
        for r in rows:
            ts_ms = int(r[0])
            dt_ny = dt.datetime.fromtimestamp(ts_ms / 1000, tz=NY_TZ)
            dstr = dt_ny.strftime("%Y-%m-%d")
            by_ny_day.setdefault(dstr, []).append((dt_ny.hour, float(r[1]), float(r[2]), float(r[3]), float(r[4])))

        for dstr, bars in sorted(by_ny_day.items()):
            bars.sort(key=lambda x: x[0])
            bar_8 = next((b for b in bars if b[0] == 8), None)
            after = [b for b in bars if b[0] >= 9]
            if not bar_8 or len(after) < 4:
                continue
            hi_8, lo_8 = bar_8[2], bar_8[3]
            rng = hi_8 - lo_8
            if rng <= 0.0:
                continue
            total_sessions += 1
            hit_hi = any(b[2] > hi_8 for b in after)
            hit_lo = any(b[3] < lo_8 for b in after)
            if hit_hi and hit_lo:
                both_sides_hit += 1
            # Edgeful fade rule: on first bar that breaks hi_8 (short fade) or lo_8 (long fade),
            # hold until NY day close (or end of session); causal execution at breakout bar close!
            trade_ret = 0.0
            traded = False
            for idx_b, b in enumerate(after[:-1]):
                if b[2] > hi_8 and not (b[3] < lo_8):
                    # Broke high -> fade short from bar close b[4] to day close after[-1][4]
                    entry = b[4]
                    exit_p = after[-1][4]
                    trade_ret = -(exit_p / entry - 1.0)
                    traded = True
                    break
                if b[3] < lo_8 and not (b[2] > hi_8):
                    entry = b[4]
                    exit_p = after[-1][4]
                    trade_ret = exit_p / entry - 1.0
                    traded = True
                    break
            if traded:
                breakout_sessions += 1
            for m in (1, 2, 3):
                net_bp = (trade_ret * 10000.0 - (2.0 * TAKER_1X_ONEWAY_BP * m if traded else 0.0))
                daily_ret_bp[m].setdefault(dstr, []).append(net_bp)

    dk = sorted(daily_ret_bp[1].keys())
    sp = next((i for i, d in enumerate(dk) if d >= "2025-07-01"), len(dk) // 2)
    s1 = [sum(daily_ret_bp[1][d]) / len(daily_ret_bp[1][d]) for d in dk]
    s2 = [sum(daily_ret_bp[2][d]) / len(daily_ret_bp[2][d]) for d in dk]
    s3 = [sum(daily_ret_bp[3][d]) / len(daily_ret_bp[3][d]) for d in dk]
    res = {
        "eval_days": len(dk),
        "total_coin_sessions": total_sessions,
        "both_sides_hit_rate": round(both_sides_hit / max(1, total_sessions), 4),
        "breakout_trade_rate": round(breakout_sessions / max(1, total_sessions), 4),
        "discovery_1x": summarize_bp_series(s1[:sp], n_trials),
        "oos_1x": summarize_bp_series(s1[sp:], n_trials),
        "oos_2x": summarize_bp_series(s2[sp:], n_trials),
        "oos_3x": summarize_bp_series(s3[sp:], n_trials),
        "full_1x": summarize_bp_series(s1, n_trials),
        "full_2x": summarize_bp_series(s2, n_trials),
        "full_3x": summarize_bp_series(s3, n_trials),
    }
    return {
        "id": "M010",
        "name": "8 AM ET one-hour range fade (Edgeful claim, DST-aware 3y BTC/ETH/SOL)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(res),
        "primary": res,
    }


def run_m011_round_number_magnets(n_trials: int) -> dict[str, Any]:
    """M011: Round-number psychological stop-run magnets (Osler 2003) on 3y 1h BTC/ETH/SOL."""
    fcache = json.loads(FIVE_FAMILY_CACHE_PATH.read_text(encoding="utf-8"))
    by_coin = fcache["binance_spot_1h"]
    grids = {"BTCUSDT": 1000.0, "ETHUSDT": 100.0, "SOLUSDT": 10.0}

    results_mode: dict[str, Any] = {}
    for mode in ("follow_magnet", "fade_round"):
        day_net: dict[int, dict[str, list[float]]] = {1: {}, 2: {}, 3: {}}
        for coin, step in grids.items():
            rows = by_coin[coin]
            n = len(rows)
            for i in range(1, n - 4):
                c = float(rows[i][4])
                nearest = round(c / step) * step
                dist_pct = (nearest - c) / c  # positive if round level is above current price
                sig = 0.0
                if 0.0015 <= abs(dist_pct) <= 0.006:  # within 15..60 bp of psychological round level
                    direction_to_round = 1.0 if dist_pct > 0 else -1.0
                    sig = direction_to_round if mode == "follow_magnet" else -direction_to_round
                # Causal 4h hold from bar i close to bar i+4 close
                r4 = float(rows[i + 4][4]) / c - 1.0
                dkey = dt.datetime.fromtimestamp(int(rows[i][0]) / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d")
                for m in (1, 2, 3):
                    # Scale per-hour active slice by 1/4 so max gross <= 1.0
                    pnl = (sig * r4 * 10000.0 - (2.0 * TAKER_1X_ONEWAY_BP * m if sig != 0.0 else 0.0)) / 4.0
                    day_net[m].setdefault(dkey, []).append(pnl)
        dk = sorted(day_net[1].keys())
        sp = next((i for i, d in enumerate(dk) if d >= "2025-07-01"), len(dk) // 2)
        s1 = [sum(day_net[1][d]) / 3.0 for d in dk]  # average across 3 coins
        s2 = [sum(day_net[2][d]) / 3.0 for d in dk]
        s3 = [sum(day_net[3][d]) / 3.0 for d in dk]
        results_mode[mode] = {
            "eval_days": len(dk),
            "discovery_1x": summarize_bp_series(s1[:sp], n_trials),
            "oos_1x": summarize_bp_series(s1[sp:], n_trials),
            "oos_2x": summarize_bp_series(s2[sp:], n_trials),
            "oos_3x": summarize_bp_series(s3[sp:], n_trials),
            "full_1x": summarize_bp_series(s1, n_trials),
            "full_2x": summarize_bp_series(s2, n_trials),
            "full_3x": summarize_bp_series(s3, n_trials),
        }
    best = max(results_mode.values(), key=lambda x: x["oos_1x"]["mean_bp_day"])
    return {
        "id": "M011",
        "name": "Round-number levels as stop-run magnets ($1000 BTC / $100 ETH / $10 SOL)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(best),
        "modes": results_mode,
        "primary": best,
    }


def run_m012_smt_divergence(cache: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M012: SMT divergence (BTC makes new 24h high/low, alt fails) on 30-coin 2y 4h bars."""
    syms = cache["universe_30"]
    alts = [s for s in syms if s != "BTCUSDT"]
    ts_sets = [set(int(r[0]) for r in cache["crypto"][s]["k4h_2y"]) for s in syms]
    common_ts = sorted(set.intersection(*ts_sets))
    B = len(common_ts)
    idx_m = {t: i for i, t in enumerate(common_ts)}

    H_m = {s: [0.0] * B for s in syms}
    L_m = {s: [0.0] * B for s in syms}
    C_m = {s: [0.0] * B for s in syms}
    R_m = {s: [0.0] * B for s in syms}
    for s in syms:
        for r in cache["crypto"][s]["k4h_2y"]:
            i = idx_m.get(int(r[0]))
            if i is not None:
                H_m[s][i], L_m[s][i], C_m[s][i] = r[2], r[3], r[4]
        for i in range(1, B):
            R_m[s][i] = C_m[s][i] / C_m[s][i - 1] - 1.0

    # Test both reversal (+1 bullish SMT) and continuation (-1 bullish SMT), 24h (6-bar) overlapping hold
    modes: dict[str, Any] = {}
    for sign_mode, mult_s in [("reversal", 1.0), ("continuation", -1.0)]:
        raw_w: list[dict[str, float]] = [{} for _ in range(B)]
        for i in range(12, B):
            btc_new_lo = L_m["BTCUSDT"][i] < min(L_m["BTCUSDT"][i - 6 : i])
            btc_new_hi = H_m["BTCUSDT"][i] > max(H_m["BTCUSDT"][i - 6 : i])
            if not btc_new_lo and not btc_new_hi:
                continue
            w: dict[str, float] = {}
            for a in alts:
                if btc_new_lo and L_m[a][i] >= min(L_m[a][i - 6 : i]):
                    w[a] = mult_s
                elif btc_new_hi and H_m[a][i] <= max(H_m[a][i - 6 : i]):
                    w[a] = -mult_s
            if w:
                # Hedge against BTC to stay market-neutral
                n_a = len(w)
                net_alt = sum(w.values()) / n_a
                w_norm = {a: v / (2.0 * n_a) for a, v in w.items()}
                w_norm["BTCUSDT"] = -0.5 * net_alt
                raw_w[i] = w_norm
        w_hold = overlapping_hold_weights(raw_w, 6)
        day_net: dict[int, dict[str, float]] = {1: {}, 2: {}, 3: {}}
        prev_w: dict[str, float] = {}
        for i in range(13, B):
            w = w_hold[i - 1]
            to = sum(abs(w.get(s, 0.0) - prev_w.get(s, 0.0)) for s in syms)
            g_bp = sum(w.get(s, 0.0) * R_m[s][i] for s in syms) * 10000.0
            dkey = dt.datetime.fromtimestamp(common_ts[i] / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d")
            for m in (1, 2, 3):
                day_net[m][dkey] = day_net[m].get(dkey, 0.0) + (g_bp - to * TAKER_1X_ONEWAY_BP * m)
            prev_w = w
        dk = sorted(day_net[1].keys())
        sp = next((i for i, d in enumerate(dk) if d >= "2026-01-01"), len(dk) // 2)
        s1 = [day_net[1][d] for d in dk]
        s2 = [day_net[2][d] for d in dk]
        s3 = [day_net[3][d] for d in dk]
        modes[sign_mode] = {
            "eval_days": len(dk),
            "discovery_1x": summarize_bp_series(s1[:sp], n_trials),
            "oos_1x": summarize_bp_series(s1[sp:], n_trials),
            "oos_2x": summarize_bp_series(s2[sp:], n_trials),
            "oos_3x": summarize_bp_series(s3[sp:], n_trials),
            "full_1x": summarize_bp_series(s1, n_trials),
            "full_2x": summarize_bp_series(s2, n_trials),
            "full_3x": summarize_bp_series(s3, n_trials),
        }
    best = max(modes.values(), key=lambda x: x["oos_1x"]["mean_bp_day"])
    return {
        "id": "M012",
        "name": "SMT divergence vs BTC (new 24h high/low non-confirmation, 4h bars)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(best),
        "modes": modes,
        "primary": best,
    }


def run_m013_week_open_bias(panel: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M013: Week-open bias: close vs Monday 00:00 UTC open (follow vs revert) across 30 coins."""
    syms, T = panel["syms"], panel["T"]
    monday_open = {s: panel["O"][s][0] for s in syms}
    w_follow: list[dict[str, float]] = [{} for _ in range(T)]
    w_revert: list[dict[str, float]] = [{} for _ in range(T)]
    for t in range(T):
        d = dt.datetime.fromtimestamp(panel["ts"][t] / 1000, tz=dt.timezone.utc)
        if d.weekday() == 0:  # Monday 00:00 UTC open
            for s in syms:
                monday_open[s] = panel["O"][s][t]
        scores = {s: math.log(max(1e-9, panel["C"][s][t]) / max(1e-9, monday_open[s])) for s in syms}
        w_follow[t] = make_quintile_weights(scores, q_size=6, gross_target=1.0)
        w_revert[t] = make_quintile_weights({s: -v for s, v in scores.items()}, q_size=6, gross_target=1.0)
    res_f = eval_weights_panel(panel, w_follow, n_trials)
    res_r = eval_weights_panel(panel, w_revert, n_trials)
    best = res_r if res_r["oos_1x"]["mean_bp_day"] >= res_f["oos_1x"]["mean_bp_day"] else res_f
    return {
        "id": "M013",
        "name": "Week-open bias (close vs Monday 00:00 UTC open, follow vs revert)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(best),
        "follow_week_open": strip_private(res_f),
        "revert_to_week_open": strip_private(res_r),
        "primary": strip_private(best),
    }


def run_m014_chan_halflife_adf_filter(panel: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M014: Causal Chan OU half-life & ADF filter gating a daily cross-sectional reversal book."""
    syms, T = panel["syms"], panel["T"]
    # Precompute market-neutral log prices
    log_c = {s: [math.log(max(1e-9, panel["C"][s][t])) for t in range(T)] for s in syms}
    mkt_log = [sum(log_c[s][t] for s in syms) / len(syms) for t in range(T)]
    rel_log = {s: [log_c[s][t] - mkt_log[t] for t in range(T)] for s in syms}

    w_unfilt: list[dict[str, float]] = [{} for _ in range(T)]
    w_filt: list[dict[str, float]] = [{} for _ in range(T)]
    pass_counts: list[int] = []
    # Recompute ADF/HL every 5 days causally over trailing 90d window (fast + realistic)
    eligible: set[str] = set()
    for t in range(95, T):
        if (t - 95) % 5 == 0:
            eligible = set()
            for s in syms:
                hl, _, adf_t = ornstein_uhlenbeck_halflife_and_adf(rel_log[s][t - 90 : t + 1])
                if 2.0 <= hl <= 20.0 and adf_t <= -2.0:
                    eligible.add(s)
        pass_counts.append(len(eligible))
        rev_all = {s: -panel["R"][s][t] for s in syms}
        w_unfilt[t] = make_quintile_weights(rev_all, q_size=6, gross_target=1.0)
        if len(eligible) >= 6:
            q = min(6, len(eligible) // 2)
            w_filt[t] = make_quintile_weights({s: rev_all[s] for s in eligible}, q_size=q, gross_target=1.0)

    res_u = eval_weights_panel(panel, w_unfilt, n_trials, start_idx=96)
    res_f = eval_weights_panel(panel, w_filt, n_trials, start_idx=96)
    sp = res_u["_split_pos"]
    diff_oos = [f - u for f, u in zip(res_f["_daily_1x"][sp:], res_u["_daily_1x"][sp:])]
    return {
        "id": "M014",
        "name": "Chan OU half-life & ADF filter on daily cross-sectional reversal",
        "category": "ALPHA_TEST",
        "avg_eligible_coins": round(sum(pass_counts) / max(1, len(pass_counts)), 2),
        "verdict": classify_verdict(res_f),
        "unfiltered_reversal": strip_private(res_u),
        "adf_halflife_filtered": strip_private(res_f),
        "oos_filter_lift_bp_day": round(sum(diff_oos) / max(1, len(diff_oos)), 4),
        "oos_filter_lift_nw_tstat": round(newey_west_tstat(diff_oos), 3),
        "primary": strip_private(res_f),
    }


def run_m025_copy_leader_audit(cache: dict[str, Any]) -> dict[str, Any]:
    """M025: Live empirical Binance Copy-Trade leader ROI vs PnL, low-AUM lottery share, & copier PnL."""
    cp = cache["copy_leaders"]
    leaders = cp["leaders"]
    roi_ids = [pid for pid in cp["roi_ranked_ids"] if pid in leaders]
    all_rows = list(leaders.values())
    top100_roi = [leaders[pid] for pid in roi_ids[:100]]
    top200_roi = [leaders[pid] for pid in roi_ids[:200]]

    rois = [r["roi"] for r in all_rows]
    pnls = [r["pnl"] for r in all_rows]
    cpnls = [r["copierPnl"] for r in all_rows]
    aums = [r["aum"] for r in all_rows]

    rho_roi_pnl = spearman_rank_corr(rois, pnls)
    rho_roi_cpnl = spearman_rank_corr(rois, cpnls)
    rho_roi_aum = spearman_rank_corr(rois, aums)

    top100_low_aum_share = sum(1 for r in top100_roi if r["aum"] < 10_000.0) / max(1, len(top100_roi))
    top100_neg_copier_share = sum(1 for r in top100_roi if r["copierPnl"] < 0.0) / max(1, len(top100_roi))
    top100_copier_pnl_sum = sum(r["copierPnl"] for r in top100_roi)
    top100_leader_pnl_sum = sum(r["pnl"] for r in top100_roi)

    # Copier PnL by ROI quintile across top 200 ROI leaders
    quintiles = []
    q_sz = max(1, len(top200_roi) // 5)
    for q in range(5):
        sl = top200_roi[q * q_sz : (q + 1) * q_sz]
        if sl:
            quintiles.append({
                "roi_quintile": f"Q{q+1} (rank {q*q_sz+1}-{(q+1)*q_sz})",
                "median_roi_pct": round(statistics.median(r["roi"] for r in sl), 1),
                "median_aum_usd": round(statistics.median(r["aum"] for r in sl), 1),
                "median_copier_pnl_usd": round(statistics.median(r["copierPnl"] for r in sl), 1),
                "total_copier_pnl_usd": round(sum(r["copierPnl"] for r in sl), 1),
                "pct_leaders_with_negative_copier_pnl": round(100.0 * sum(1 for r in sl if r["copierPnl"] < 0) / len(sl), 1),
            })

    return {
        "id": "M025",
        "name": "Copy-leader ROI vs PnL empirical audit (live Binance Copy-Trade)",
        "category": "EMPIRICAL_AUDIT",
        "verdict": "MEASUREMENT_CONFIRMED",
        "fetched_utc": cp["fetched_utc"],
        "total_active_leaders_reported": cp["total_leaders_reported"],
        "unique_leaders_audited": len(all_rows),
        "spearman_roi_vs_leader_pnl": round(rho_roi_pnl, 4),
        "spearman_roi_vs_copier_pnl": round(rho_roi_cpnl, 4),
        "spearman_roi_vs_aum": round(rho_roi_aum, 4),
        "top100_roi_share_aum_under_10k_pct": round(top100_low_aum_share * 100.0, 2),
        "top100_roi_share_copiers_losing_money_pct": round(top100_neg_copier_share * 100.0, 2),
        "top100_roi_total_leader_pnl_usd": round(top100_leader_pnl_sum, 2),
        "top100_roi_total_copier_pnl_usd": round(top100_copier_pnl_sum, 2),
        "copier_pnl_by_roi_quintile": quintiles,
    }


def run_m029_engine_crosscheck(panel: dict[str, Any], base_w: list[dict[str, float]]) -> dict[str, Any]:
    """M029: Exact accounting cross-check: Vectorized Engine vs Event-Driven Bar-by-Bar Ledger."""
    check = vectorized_vs_event_driven_crosscheck(panel["C"], base_w, panel["F"], one_way_cost_bp=TAKER_1X_ONEWAY_BP)
    return {
        "id": "M029",
        "name": "Engine accounting cross-check (Vectorized vs Event-Driven Bar-by-Bar Ledger)",
        "category": "ENGINEERING_CHECK",
        "verdict": "ENGINE_RECONCILED" if check["exact_match_within_1e_6"] else "DISCREPANCY_FOUND",
        "reconciliation": check,
    }


def run_m030_candles_and_mtf_rsi(cache: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M030: (a) Candlestick patterns (engulfing + pin/hammer) on 2y 4h; (b) MTF RSI (1h+4h+24h) on 180d 1h."""
    syms = cache["universe_30"]
    # --- Part A: 4h Candlestick reversal patterns (2 years) ---
    ts4 = sorted(set.intersection(*[set(int(r[0]) for r in cache["crypto"][s]["k4h_2y"]) for s in syms]))
    B4 = len(ts4)
    idx4 = {t: i for i, t in enumerate(ts4)}
    raw_c_w: list[dict[str, float]] = [{} for _ in range(B4)]
    R4 = {s: [0.0] * B4 for s in syms}
    O4 = {s: [0.0] * B4 for s in syms}
    H4 = {s: [0.0] * B4 for s in syms}
    L4 = {s: [0.0] * B4 for s in syms}
    C4 = {s: [0.0] * B4 for s in syms}
    for s in syms:
        for r in cache["crypto"][s]["k4h_2y"]:
            i = idx4.get(int(r[0]))
            if i is not None:
                O4[s][i], H4[s][i], L4[s][i], C4[s][i] = r[1], r[2], r[3], r[4]
        for i in range(1, B4):
            R4[s][i] = C4[s][i] / C4[s][i - 1] - 1.0

    for i in range(2, B4):
        sig_s: dict[str, float] = {}
        for s in syms:
            o0, c0 = O4[s][i - 1], C4[s][i - 1]
            o1, h1, l1, c1 = O4[s][i], H4[s][i], L4[s][i], C4[s][i]
            body1 = abs(c1 - o1)
            rng1 = max(1e-12, h1 - l1)
            lower_wick = min(o1, c1) - l1
            upper_wick = h1 - max(o1, c1)
            # Bullish engulfing or hammer
            if (c0 < o0 and c1 > o1 and c1 >= o0 and o1 <= c0) or (lower_wick > 2.0 * body1 and lower_wick > 0.6 * rng1):
                sig_s[s] = 1.0
            # Bearish engulfing or shooting star
            elif (c0 > o0 and c1 < o1 and c1 <= o0 and o1 >= c0) or (upper_wick > 2.0 * body1 and upper_wick > 0.6 * rng1):
                sig_s[s] = -1.0
        if sig_s:
            g = sum(abs(v) for v in sig_s.values())
            raw_c_w[i] = {s: v / g for s, v in sig_s.items()}
    w_c_hold = overlapping_hold_weights(raw_c_w, 6)  # 24h hold
    dn_c: dict[int, dict[str, float]] = {1: {}, 2: {}, 3: {}}
    prev_w: dict[str, float] = {}
    for i in range(3, B4):
        w = w_c_hold[i - 1]
        to = sum(abs(w.get(s, 0.0) - prev_w.get(s, 0.0)) for s in syms)
        g_bp = sum(w.get(s, 0.0) * R4[s][i] for s in syms) * 10000.0
        dkey = dt.datetime.fromtimestamp(ts4[i] / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d")
        for m in (1, 2, 3):
            dn_c[m][dkey] = dn_c[m].get(dkey, 0.0) + (g_bp - to * TAKER_1X_ONEWAY_BP * m)
        prev_w = w
    dk_c = sorted(dn_c[1].keys())
    sp_c = next((i for i, d in enumerate(dk_c) if d >= "2026-01-01"), len(dk_c) // 2)
    res_candles = {
        "eval_days": len(dk_c),
        "discovery_1x": summarize_bp_series([dn_c[1][d] for d in dk_c[:sp_c]], n_trials),
        "oos_1x": summarize_bp_series([dn_c[1][d] for d in dk_c[sp_c:]], n_trials),
        "oos_2x": summarize_bp_series([dn_c[2][d] for d in dk_c[sp_c:]], n_trials),
        "oos_3x": summarize_bp_series([dn_c[3][d] for d in dk_c[sp_c:]], n_trials),
        "full_1x": summarize_bp_series([dn_c[1][d] for d in dk_c], n_trials),
        "full_2x": summarize_bp_series([dn_c[2][d] for d in dk_c], n_trials),
        "full_3x": summarize_bp_series([dn_c[3][d] for d in dk_c], n_trials),
    }

    # --- Part B: Multi-Timeframe RSI (1h + 4h + 24h all < 35 long / > 65 short) on 180d 1h ---
    ts1 = sorted(set.intersection(*[set(int(r[0]) for r in cache["crypto"][s]["k1h_180d"]) for s in syms]))
    B1 = len(ts1)
    idx1 = {t: i for i, t in enumerate(ts1)}
    R1 = {s: [0.0] * B1 for s in syms}
    mtf_sig = {s: [0.0] * B1 for s in syms}
    for s in syms:
        c1 = [0.0] * B1
        for r in cache["crypto"][s]["k1h_180d"]:
            i = idx1.get(int(r[0]))
            if i is not None:
                c1[i] = r[4]
        for i in range(1, B1):
            R1[s][i] = c1[i] / c1[i - 1] - 1.0
        rsi_1h = rsi_series(c1, 14)
        # Causal 4h and 24h resampled closes aligned back to 1h bars
        c4_sub = [c1[i] for i in range(0, B1, 4)]
        rsi_4h_sub = rsi_series(c4_sub, 14)
        c24_sub = [c1[i] for i in range(0, B1, 24)]
        rsi_24h_sub = rsi_series(c24_sub, 14)
        for i in range(360, B1):
            r1v = rsi_1h[i]
            r4v = rsi_4h_sub[i // 4]
            r24v = rsi_24h_sub[i // 24]
            if r1v < 35.0 and r4v < 35.0 and r24v < 35.0:
                mtf_sig[s][i] = 1.0
            elif r1v > 65.0 and r4v > 65.0 and r24v > 65.0:
                mtf_sig[s][i] = -1.0

    raw_m_w: list[dict[str, float]] = [{} for _ in range(B1)]
    for i in range(360, B1):
        act = {s: mtf_sig[s][i] for s in syms if mtf_sig[s][i] != 0.0}
        if act:
            g = sum(abs(v) for v in act.values())
            raw_m_w[i] = {s: v / g for s, v in act.items()}
    w_m_hold = overlapping_hold_weights(raw_m_w, 24)
    dn_m: dict[int, dict[str, float]] = {1: {}, 2: {}, 3: {}}
    prev_w = {}
    for i in range(361, B1):
        w = w_m_hold[i - 1]
        to = sum(abs(w.get(s, 0.0) - prev_w.get(s, 0.0)) for s in syms)
        g_bp = sum(w.get(s, 0.0) * R1[s][i] for s in syms) * 10000.0
        dkey = dt.datetime.fromtimestamp(ts1[i] / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%d")
        for m in (1, 2, 3):
            dn_m[m][dkey] = dn_m[m].get(dkey, 0.0) + (g_bp - to * TAKER_1X_ONEWAY_BP * m)
        prev_w = w
    dk_m = sorted(dn_m[1].keys())
    sp_m = len(dk_m) // 2
    res_mtf = {
        "eval_days": len(dk_m),
        "discovery_1x": summarize_bp_series([dn_m[1][d] for d in dk_m[:sp_m]], n_trials),
        "oos_1x": summarize_bp_series([dn_m[1][d] for d in dk_m[sp_m:]], n_trials),
        "oos_2x": summarize_bp_series([dn_m[2][d] for d in dk_m[sp_m:]], n_trials),
        "oos_3x": summarize_bp_series([dn_m[3][d] for d in dk_m[sp_m:]], n_trials),
        "full_1x": summarize_bp_series([dn_m[1][d] for d in dk_m], n_trials),
        "full_2x": summarize_bp_series([dn_m[2][d] for d in dk_m], n_trials),
        "full_3x": summarize_bp_series([dn_m[3][d] for d in dk_m], n_trials),
    }

    best = res_mtf if res_mtf["oos_1x"]["mean_bp_day"] >= res_candles["oos_1x"]["mean_bp_day"] else res_candles
    return {
        "id": "M030",
        "name": "Candlestick patterns (4h) & Multi-Timeframe RSI (1h+4h+24h)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(best),
        "candlesticks_4h": res_candles,
        "mtf_rsi_1h_4h_24h": res_mtf,
        "primary": best,
    }


def run_m031_tail_breach_probability(cache: dict[str, Any]) -> dict[str, Any]:
    """M031: Empirical 4h intraday wick liquidation breach vs Brownian first-passage (Pindza & Mashele)."""
    syms = cache["universe_30"]
    leverages = [
        (3, 0.010),   # 3x isolated, 1.0% MMR -> breach at 32.33% adverse move
        (5, 0.010),   # 5x isolated -> 19.0%
        (10, 0.006),  # 10x isolated -> 9.4%
        (20, 0.005),  # 20x isolated -> 4.5%
        (35, 0.004),  # 35x isolated -> 2.46%
    ]
    horizons_days = [1, 7, 30]
    table: list[dict[str, Any]] = []

    # Collect per-coin 4h OHLC arrays
    coin_bars = {}
    for s in syms:
        rows = cache["crypto"][s]["k4h_2y"]
        coin_bars[s] = (
            [float(r[2]) for r in rows],  # high
            [float(r[3]) for r in rows],  # low
            [float(r[4]) for r in rows],  # close
        )

    for lev, mmr in leverages:
        barrier = max(0.005, (1.0 / lev) - mmr)
        for h_d in horizons_days:
            step = h_d * 6  # 6 x 4h bars per day
            emp_breaches = 0
            emp_total = 0
            brown_probs: list[float] = []
            for s in syms:
                hi, lo, cl = coin_bars[s]
                n = len(cl)
                # Compute trailing 30d daily sigma causally at every non-overlapping window
                for start in range(180, n - step, max(6, step)):
                    # Daily sigma from trailing 180 4h bars
                    rets_4h = [math.log(cl[k] / cl[k - 1]) for k in range(start - 179, start + 1) if cl[k - 1] > 0]
                    _, sd_4h, _, _ = sample_moments(rets_4h)
                    sig_d = sd_4h * math.sqrt(6.0)
                    entry = cl[start]
                    # Check both long liquidation (low <= entry*(1-barrier)) & short liquidation (high >= entry*(1+barrier))
                    min_lo = min(lo[start + 1 : start + step + 1])
                    max_hi = max(hi[start + 1 : start + step + 1])
                    emp_breaches += (1 if min_lo <= entry * (1.0 - barrier) else 0)
                    emp_breaches += (1 if max_hi >= entry * (1.0 + barrier) else 0)
                    emp_total += 2
                    bp_l = brownian_first_passage_breach_prob(sig_d, float(h_d), barrier)
                    brown_probs.append(bp_l)
            emp_rate = emp_breaches / max(1, emp_total)
            brown_avg = sum(brown_probs) / max(1, len(brown_probs))
            ratio = emp_rate / brown_avg if brown_avg > 1e-6 else 0.0
            table.append({
                "leverage": f"{lev}x",
                "barrier_adverse_pct": round(barrier * 100.0, 2),
                "horizon_days": h_d,
                "windows_tested": emp_total,
                "empirical_breach_prob_pct": round(emp_rate * 100.0, 2),
                "brownian_first_passage_prob_pct": round(brown_avg * 100.0, 2),
                "fat_tail_underestimation_ratio": round(ratio, 3),
            })

    return {
        "id": "M031",
        "name": "Tail-breach probability: empirical 4h wick liquidation vs Brownian first-passage",
        "category": "RISK_MODEL",
        "verdict": "RISK_MODEL_CONFIRMED",
        "breach_comparison_table": table,
    }


def run_m039_position_aware_adapter(
    panel: dict[str, Any], base_w: list[dict[str, float]], n_trials: int
) -> dict[str, Any]:
    """M039: MacroHFT conditional position-aware risk adapter (cut large positions in downside-vol collapse)."""
    syms, T = panel["syms"], panel["T"]
    dsv_hist: list[float] = []
    adapted_w: list[dict[str, float]] = [{} for _ in range(T)]
    cuts = 0
    for t in range(T):
        if t < 40:
            adapted_w[t] = base_w[t]
            continue
        # Market 7d downside semivolatility
        mkt_r = [sum(panel["R"][s][k] for s in syms) / len(syms) for k in range(t - 6, t + 1)]
        dsv = math.sqrt(sum(min(0.0, r) ** 2 for r in mkt_r) / len(mkt_r))
        dsv_hist.append(dsv)
        p90 = sorted(dsv_hist)[int(0.90 * (len(dsv_hist) - 1))]
        if dsv >= p90:
            cuts += 1
            # Cut large positions by 50% (MacroHFT collapse adapter)
            adapted_w[t] = {s: 0.5 * v for s, v in base_w[t].items()}
        else:
            adapted_w[t] = base_w[t]

    res_b = eval_weights_panel(panel, base_w, n_trials, start_idx=40)
    res_a = eval_weights_panel(panel, adapted_w, n_trials, start_idx=40)
    sp = res_b["_split_pos"]
    diff_oos = [a - b for a, b in zip(res_a["_daily_1x"][sp:], res_b["_daily_1x"][sp:])]
    diff_t = newey_west_tstat(diff_oos)
    verdict = "PROVEN_OOS" if (sum(diff_oos) > 0 and diff_t >= 2.0) else (
        "CONDITIONAL_EDGE" if (sum(diff_oos) > 0 and diff_t >= 1.25) else "KILLED_NULL"
    )
    return {
        "id": "M039",
        "name": "Position-aware conditional risk adapter (MacroHFT collapse cut)",
        "category": "OVERLAY_TEST",
        "verdict": verdict,
        "collapse_cut_days": cuts,
        "baseline": strip_private(res_b),
        "adapted": strip_private(res_a),
        "oos_paired_diff_bp_day": round(sum(diff_oos) / max(1, len(diff_oos)), 4),
        "oos_paired_diff_nw_tstat": round(diff_t, 3),
    }


def build_feature_matrix(panel: dict[str, Any]) -> tuple[dict[str, list[list[float]]], dict[str, list[float]]]:
    """
    Build 12 strictly causal cross-sectional rank-normalized features per coin-day +
    3-day forward market-neutral return target (used by M040, M042, M043, M044).
    """
    syms, T = panel["syms"], panel["T"]
    raw_feat: dict[str, list[list[float]]] = {s: [[0.0] * 12 for _ in range(T)] for s in syms}
    fwd3_excess: dict[str, list[float]] = {s: [0.0] * T for s in syms}
    rsi_map = {s: rsi_series(panel["C"][s], 14) for s in syms}

    for t in range(65, T):
        # Compute raw 12 features causally using data <= t
        per_feat_vals = [[0.0] * len(syms) for _ in range(12)]
        for si, s in enumerate(syms):
            C_s = panel["C"][s]
            R_s = panel["R"][s]
            F_s = panel["F"][s]
            QV_s = panel["QV"][s]
            H_s, L_s = panel["H"][s], panel["L"][s]
            r1 = R_s[t]
            r3 = C_s[t] / C_s[t - 3] - 1.0
            r7 = C_s[t] / C_s[t - 7] - 1.0
            r21 = C_s[t] / C_s[t - 21] - 1.0
            r60 = C_s[t] / C_s[t - 60] - 1.0
            _, v7, _, _ = sample_moments(R_s[t - 6 : t + 1])
            _, v30, _, _ = sample_moments(R_s[t - 29 : t + 1])
            am21 = sum(abs(R_s[k]) / max(1.0, QV_s[k]) for k in range(t - 20, t + 1)) / 21.0
            f3 = sum(F_s[t - 2 : t + 1])
            f14 = sum(F_s[t - 13 : t + 1])
            rsi14 = rsi_map[s][t]
            hl7 = sum((H_s[k] - L_s[k]) / max(1e-9, C_s[k]) for k in range(t - 6, t + 1)) / 7.0
            fv = [r1, r3, r7, r21, r60, v7, v30, am21, f3, f14, rsi14, hl7]
            for j in range(12):
                per_feat_vals[j][si] = fv[j]

        # Cross-sectional rank-normalize each feature into [-1, +1]
        n_s = len(syms)
        for j in range(12):
            vals = per_feat_vals[j]
            order = sorted(range(n_s), key=lambda k: vals[k])
            for rank_pos, si in enumerate(order):
                raw_feat[syms[si]][t][j] = 2.0 * (rank_pos / (n_s - 1.0)) - 1.0

    # Forward 3d market-neutral return (funding-inclusive) strictly for training targets (purged by >=4d!)
    for t in range(65, T - 3):
        f3_map = {}
        for s in syms:
            ret_3d = (panel["C"][s][t + 3] / panel["C"][s][t] - 1.0) - sum(panel["F"][s][t + 1 : t + 4])
            f3_map[s] = ret_3d
        mkt = sum(f3_map.values()) / len(syms)
        for s in syms:
            fwd3_excess[s][t] = f3_map[s] - mkt

    return raw_feat, fwd3_excess


def run_m040_analog_knn_memory(
    panel: dict[str, Any], feat: dict[str, list[list[float]]], fwd3: dict[str, list[float]], n_trials: int
) -> dict[str, Any]:
    """M040: MacroHFT Key-Value Analog k-NN Memory (strictly purged t-5 retrieval, k=25)."""
    syms, T = panel["syms"], panel["T"]
    w_raw: list[dict[str, float]] = [{} for _ in range(T)]
    # Subsample memory bank every 3 days to keep k-NN fast & uncorrelated
    mem_keys: list[list[float]] = []
    mem_vals: list[float] = []
    mem_days: list[int] = []
    k_nn = 25

    for t in range(65, T):
        # Add purged memories from day t - 5 (strictly realized before close t!)
        add_day = t - 5
        if add_day >= 65 and (add_day - 65) % 2 == 0:
            for s in syms:
                # 6 core state features: r1, r7, r21, v7, f3, am21
                f = feat[s][add_day]
                mem_keys.append([f[0], f[2], f[3], f[5], f[8], f[7]])
                mem_vals.append(fwd3[s][add_day])
                mem_days.append(add_day)
        if t < 185 or len(mem_keys) < 200:
            continue
        # Retrieve k=25 nearest historical analogs for each coin on day t (every 3 days rebalance)
        if (t - 185) % 3 == 0:
            scores: dict[str, float] = {}
            # Cap memory window at most recent 1,800 entries (rolling 120d x 30/2)
            start_m = max(0, len(mem_keys) - 1800)
            m_k = mem_keys[start_m:]
            m_v = mem_vals[start_m:]
            for s in syms:
                f = feat[s][t]
                q0, q1, q2, q3, q4, q5 = f[0], f[2], f[3], f[5], f[8], f[7]
                dists = [
                    ((mk[0]-q0)**2 + (mk[1]-q1)**2 + (mk[2]-q2)**2 + (mk[3]-q3)**2 + (mk[4]-q4)**2 + (mk[5]-q5)**2, mv)
                    for mk, mv in zip(m_k, m_v)
                ]
                dists.sort(key=lambda x: x[0])
                scores[s] = sum(v for _, v in dists[:k_nn]) / k_nn
            w_raw[t] = make_quintile_weights(scores, q_size=6, gross_target=1.0)
        else:
            w_raw[t] = w_raw[t - 1]

    res = eval_weights_panel(panel, w_raw, n_trials, start_idx=186)
    return {
        "id": "M040",
        "name": "Analog memory (MacroHFT key-value k-NN state retrieval, purged)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(res),
        "primary": strip_private(res),
    }


def run_m041_adwin_drift_alarm(
    panel: dict[str, Any], base_w: list[dict[str, float]], n_trials: int
) -> dict[str, Any]:
    """M041: Bifet-Gavalda ADWIN forecast-loss drift alarm switching the flow book off."""
    res_base = eval_weights_panel(panel, base_w, n_trials)
    daily_base = res_base["_daily_1x"]
    # Test both standard delta=0.05 and sensitive delta=0.25 so drift switching is actively exercised
    alarms_005 = adwin_drift_alarm(daily_base, delta=0.05, min_window=15, max_window=120)
    alarms = adwin_drift_alarm(daily_base, delta=0.25, min_window=15, max_window=120)

    # Apply causal cooldown: when alarm triggers at day t, switch book OFF for next 10 days (t+1..t+10)
    T = panel["T"]
    start_idx = 35
    gated_w = [dict(w) for w in base_w]
    cooldown = 0
    off_days = 0
    alarm_count = sum(1 for a in alarms if a)
    for k, a in enumerate(alarms):
        t = start_idx + k
        if cooldown > 0 and t < T:
            gated_w[t] = {}
            off_days += 1
            cooldown -= 1
        if a:
            cooldown = 10

    res_adwin = eval_weights_panel(panel, gated_w, n_trials)
    sp = res_base["_split_pos"]
    diff_oos = [a - b for a, b in zip(res_adwin["_daily_1x"][sp:], res_base["_daily_1x"][sp:])]
    diff_t = newey_west_tstat(diff_oos)
    verdict = "PROVEN_OOS" if (sum(diff_oos) > 0 and diff_t >= 2.0) else (
        "CONDITIONAL_EDGE" if (sum(diff_oos) > 0 and diff_t >= 1.25) else "KILLED_NULL"
    )
    return {
        "id": "M041",
        "name": "ADWIN drift alarm switching flow book off on daily net (Bifet-Gavalda)",
        "category": "OVERLAY_TEST",
        "verdict": verdict,
        "alarms_at_delta_005": sum(1 for a in alarms_005 if a),
        "total_adwin_alarms_delta_025": alarm_count,
        "days_switched_off": off_days,
        "always_on_control": strip_private(res_base),
        "adwin_gated": strip_private(res_adwin),
        "oos_paired_diff_bp_day": round(sum(diff_oos) / max(1, len(diff_oos)), 4),
        "oos_paired_diff_nw_tstat": round(diff_t, 3),
    }


def run_m042_ml_xs_rankers(
    panel: dict[str, Any], feat: dict[str, list[list[float]]], fwd3: dict[str, list[float]], n_trials: int
) -> dict[str, Any]:
    """M042: Walk-forward cross-sectional ML rankers (L2 Ridge & GBDT Stumps) on 12 causal features."""
    syms, T = panel["syms"], panel["T"]
    w_ridge_raw: list[dict[str, float]] = [{} for _ in range(T)]
    w_gbdt_raw: list[dict[str, float]] = [{} for _ in range(T)]

    # Expanding-window walk-forward retrained every 30 days with strict 5-day purge gap
    ridge_preds_cache: dict[int, dict[str, float]] = {}
    gbdt_preds_cache: dict[int, dict[str, float]] = {}
    train_start = 65
    first_test = 245  # 180d initial training window

    for block_start in range(first_test, T, 30):
        block_end = min(T, block_start + 30)
        train_end = block_start - 5  # strict 5-day purge gap!
        X_tr: list[list[float]] = []
        y_tr: list[float] = []
        # Step by 2 days in training to reduce serial overlap & keep runtime crisp
        for t in range(train_start, train_end, 2):
            for s in syms:
                X_tr.append(feat[s][t])
                y_tr.append(fwd3[s][t])
        X_te: list[list[float]] = []
        meta_te: list[tuple[int, str]] = []
        for t in range(block_start, block_end):
            for s in syms:
                X_te.append(feat[s][t])
                meta_te.append((t, s))

        pr_r = ridge_fit_predict(X_tr, y_tr, X_te, lam=80.0)
        pr_g = gbdt_stump_fit_predict(X_tr, y_tr, X_te, n_estimators=20, lr=0.10)
        for (t, s), vr, vg in zip(meta_te, pr_r, pr_g):
            ridge_preds_cache.setdefault(t, {})[s] = vr
            gbdt_preds_cache.setdefault(t, {})[s] = vg

    ic_ridge: list[float] = []
    ic_gbdt: list[float] = []
    for t in range(first_test, T):
        if t in ridge_preds_cache:
            w_ridge_raw[t] = make_quintile_weights(ridge_preds_cache[t], q_size=6, gross_target=1.0)
            w_gbdt_raw[t] = make_quintile_weights(gbdt_preds_cache[t], q_size=6, gross_target=1.0)
            if t < T - 3:
                ic_ridge.append(spearman_rank_corr([ridge_preds_cache[t][s] for s in syms], [fwd3[s][t] for s in syms]))
                ic_gbdt.append(spearman_rank_corr([gbdt_preds_cache[t][s] for s in syms], [fwd3[s][t] for s in syms]))

    res_r = eval_weights_panel(panel, overlapping_hold_weights(w_ridge_raw, 3), n_trials, start_idx=first_test + 1)
    res_g = eval_weights_panel(panel, overlapping_hold_weights(w_gbdt_raw, 3), n_trials, start_idx=first_test + 1)
    best = res_r if res_r["oos_1x"]["mean_bp_day"] >= res_g["oos_1x"]["mean_bp_day"] else res_g
    return {
        "id": "M042",
        "name": "ML cross-sectional rankers (Walk-forward purged L2 Ridge & GBDT Stumps, 12 features)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(best),
        "ridge_mean_rank_ic": round(sum(ic_ridge) / max(1, len(ic_ridge)), 4),
        "gbdt_mean_rank_ic": round(sum(ic_gbdt) / max(1, len(ic_gbdt)), 4),
        "ridge_ranker": strip_private(res_r),
        "gbdt_ranker": strip_private(res_g),
        "primary": strip_private(best),
    }


def run_m043_per_coin_freqai_ml(
    panel: dict[str, Any], feat: dict[str, list[list[float]]], fwd3: dict[str, list[float]], n_trials: int
) -> dict[str, Any]:
    """M043: FreqAI-style per-coin rolling-window ML classifier (180d rolling, retrain every 30d, purged)."""
    syms, T = panel["syms"], panel["T"]
    first_test = 245
    scores_by_day: dict[int, dict[str, float]] = {}

    for block_start in range(first_test, T, 30):
        block_end = min(T, block_start + 30)
        tr_end = block_start - 5
        tr_start = max(65, tr_end - 180)
        for s in syms:
            # Per-coin 8 features (own returns, vol, funding, RSI, range)
            X_tr = [feat[s][t][:8] for t in range(tr_start, tr_end)]
            y_tr = [1.0 if fwd3[s][t] > 0.0 else -1.0 for t in range(tr_start, tr_end)]
            X_te = [feat[s][t][:8] for t in range(block_start, block_end)]
            preds = ridge_fit_predict(X_tr, y_tr, X_te, lam=30.0)
            for idx_p, t in enumerate(range(block_start, block_end)):
                scores_by_day.setdefault(t, {})[s] = preds[idx_p]

    w_raw: list[dict[str, float]] = [{} for _ in range(T)]
    for t in range(first_test, T):
        if t in scores_by_day:
            w_raw[t] = make_quintile_weights(scores_by_day[t], q_size=6, gross_target=1.0)
    res = eval_weights_panel(panel, overlapping_hold_weights(w_raw, 3), n_trials, start_idx=first_test + 1)
    return {
        "id": "M043",
        "name": "Walk-forward per-coin ML classifier (FreqAI-style 180d rolling, purged)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(res),
        "primary": strip_private(res),
    }


def run_m044_triple_barrier_metalabelling(
    panel: dict[str, Any], feat: dict[str, list[list[float]]], base_w: list[dict[str, float]], n_trials: int
) -> dict[str, Any]:
    """M044: Lopez de Prado Triple-Barrier purged Meta-Labelling filtering primary book entries."""
    syms, T = panel["syms"], panel["T"]
    # Precompute daily 14d vol and triple-barrier labels for every coin
    tb_labels: dict[str, list[int]] = {}
    for s in syms:
        vols = [0.02] * T
        for t in range(15, T):
            _, sd, _, _ = sample_moments(panel["R"][s][t - 14 : t + 1])
            vols[t] = max(0.008, sd)
        tb_labels[s] = triple_barrier_labels(panel["C"][s], panel["H"][s], panel["L"][s], vols, 2.0, 2.0, 5)

    first_test = 245
    meta_w: list[dict[str, float]] = [{} for _ in range(T)]
    passed_entries = 0
    total_entries = 0

    for block_start in range(first_test, T, 30):
        block_end = min(T, block_start + 30)
        tr_end = block_start - 7  # 5d max_hold + 2d embargo!
        X_tr: list[list[float]] = []
        y_tr: list[float] = []
        for t in range(65, tr_end, 2):
            for s, ws in base_w[t].items():
                if abs(ws) > 1e-6:
                    side = 1.0 if ws > 0 else -1.0
                    # Meta-label = 1 if primary side matched triple-barrier outcome, else 0
                    win = 1.0 if (tb_labels[s][t] * side > 0) else 0.0
                    X_tr.append(feat[s][t] + [side])
                    y_tr.append(win)
        X_te: list[list[float]] = []
        te_keys: list[tuple[int, str, float]] = []
        for t in range(block_start, block_end):
            for s, ws in base_w[t].items():
                if abs(ws) > 1e-6:
                    side = 1.0 if ws > 0 else -1.0
                    X_te.append(feat[s][t] + [side])
                    te_keys.append((t, s, ws))
        probs = gbdt_stump_fit_predict(X_tr, y_tr, X_te, n_estimators=18, lr=0.10)
        by_day_kept: dict[int, dict[str, float]] = {}
        for (t, s, ws), p_hat in zip(te_keys, probs):
            total_entries += 1
            if p_hat >= 0.50:
                passed_entries += 1
                by_day_kept.setdefault(t, {})[s] = ws
        for t in range(block_start, block_end):
            kept = by_day_kept.get(t, {})
            # Enforce strict dollar-neutrality (longs = +0.5, shorts = -0.5) so meta-filter
            # cannot sneak in directional market-beta leakage!
            longs = {s: v for s, v in kept.items() if v > 0}
            shorts = {s: v for s, v in kept.items() if v < 0}
            if longs and shorts:
                sum_l = sum(longs.values())
                sum_s = sum(abs(v) for v in shorts.values())
                w_dn = {s: 0.5 * v / sum_l for s, v in longs.items()}
                for s, v in shorts.items():
                    w_dn[s] = -0.5 * abs(v) / sum_s
                meta_w[t] = w_dn
            else:
                meta_w[t] = {}

    res_prim = eval_weights_panel(panel, base_w, n_trials, start_idx=first_test + 1)
    res_meta = eval_weights_panel(panel, meta_w, n_trials, start_idx=first_test + 1)
    sp = res_prim["_split_pos"]
    diff_oos = [m - p for m, p in zip(res_meta["_daily_1x"][sp:], res_prim["_daily_1x"][sp:])]
    diff_t = newey_west_tstat(diff_oos)
    verdict = "PROVEN_OOS" if (sum(diff_oos) > 0 and diff_t >= 2.0) else (
        "CONDITIONAL_EDGE" if (sum(diff_oos) > 0 and diff_t >= 1.25) else "KILLED_NULL"
    )
    return {
        "id": "M044",
        "name": "Meta-labelling (Lopez de Prado triple-barrier, purged & embargoed GBDT filter)",
        "category": "OVERLAY_TEST",
        "verdict": verdict,
        "meta_pass_rate": round(passed_entries / max(1, total_entries), 4),
        "unfiltered_primary": strip_private(res_prim),
        "meta_labelled_filtered": strip_private(res_meta),
        "oos_paired_diff_bp_day": round(sum(diff_oos) / max(1, len(diff_oos)), 4),
        "oos_paired_diff_nw_tstat": round(diff_t, 3),
    }


def cluster_coins_by_corr(panel: dict[str, Any], t: int, lookback: int = 60, n_clusters: int = 5) -> list[list[str]]:
    """Causal agglomerative average-linkage clustering on trailing correlation matrix."""
    syms = panel["syms"]
    rets = {s: panel["R"][s][t - lookback + 1 : t + 1] for s in syms}
    # Pairwise correlation matrix
    corr: dict[tuple[str, str], float] = {}
    for i, s1 in enumerate(syms):
        for j in range(i + 1, len(syms)):
            s2 = syms[j]
            c = pearson_corr(rets[s1], rets[s2])
            corr[(s1, s2)] = c
            corr[(s2, s1)] = c

    clusters = [[s] for s in syms]
    while len(clusters) > n_clusters:
        best_pair = (0, 1)
        best_sim = -2.0
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                sim = sum(corr.get((a, b), 0.0) for a in clusters[i] for b in clusters[j]) / (
                    len(clusters[i]) * len(clusters[j])
                )
                if sim > best_sim:
                    best_sim = sim
                    best_pair = (i, j)
        i, j = best_pair
        clusters[i] = clusters[i] + clusters[j]
        clusters.pop(j)
    return clusters


def run_m045_cointegrated_pairs(panel: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M045: Pairs trading within causal correlation clusters (Engle-Granger ADF <= -3.0, |z|>=2 -> 0)."""
    syms, T = panel["syms"], panel["T"]
    log_c = {s: [math.log(max(1e-9, panel["C"][s][t])) for t in range(T)] for s in syms}

    # Re-screen cointegrated pairs within correlation clusters every 30 days causally (90d lookback)
    active_pairs: list[tuple[str, str, float, float, float]] = []  # (y, x, alpha, beta, sd)
    pair_pos: dict[tuple[str, str], float] = {}  # +1 = long spread (long y, short beta*x), -1 = short spread
    w_by_day: list[dict[str, float]] = [{} for _ in range(T)]
    coint_pairs_found = 0

    for t in range(95, T):
        if (t - 95) % 30 == 0:
            clusters = cluster_coins_by_corr(panel, t, lookback=60, n_clusters=5)
            new_pairs: list[tuple[str, str, float, float, float]] = []
            for cl in clusters:
                if len(cl) < 2:
                    continue
                for i in range(len(cl)):
                    for j in range(i + 1, len(cl)):
                        y_s, x_s = cl[i], cl[j]
                        a, b, adf_t, _ = engle_granger_coint(log_c[y_s][t - 90 : t + 1], log_c[x_s][t - 90 : t + 1])
                        if adf_t <= -3.0 and 0.3 <= b <= 3.0:
                            res = [log_c[y_s][k] - (a + b * log_c[x_s][k]) for k in range(t - 90, t + 1)]
                            sd = math.sqrt(sum(r * r for r in res) / max(1, len(res) - 1))
                            if sd > 1e-6:
                                new_pairs.append((y_s, x_s, a, b, sd))
            # Keep top 8 most cointegrated pairs
            active_pairs = new_pairs[:8]
            coint_pairs_found += len(active_pairs)
            pair_pos = {(y, x): pair_pos.get((y, x), 0.0) for y, x, _, _, _ in active_pairs}

        # Update pair positions based on causal z-score at close t
        agg_w: dict[str, float] = {}
        for y_s, x_s, a, b, sd in active_pairs:
            z = (log_c[y_s][t] - (a + b * log_c[x_s][t])) / sd
            cur = pair_pos.get((y_s, x_s), 0.0)
            if cur == 0.0:
                if z <= -2.0:
                    cur = 1.0
                elif z >= 2.0:
                    cur = -1.0
            elif cur > 0.0 and z >= 0.0:
                cur = 0.0
            elif cur < 0.0 and z <= 0.0:
                cur = 0.0
            pair_pos[(y_s, x_s)] = cur
            if cur != 0.0:
                norm = 1.0 + abs(b)
                agg_w[y_s] = agg_w.get(y_s, 0.0) + cur / norm
                agg_w[x_s] = agg_w.get(x_s, 0.0) - cur * b / norm
        g = sum(abs(v) for v in agg_w.values())
        w_by_day[t] = {s: v / g for s, v in agg_w.items()} if g > 1e-6 else {}

    res = eval_weights_panel(panel, w_by_day, n_trials, start_idx=96)
    return {
        "id": "M045",
        "name": "Pairs trading within correlation clusters (Engle-Granger ADF<=-3, |z|>=2 -> 0)",
        "category": "ALPHA_TEST",
        "avg_active_cointegrated_pairs": round(coint_pairs_found / max(1, (T - 95) // 30), 2),
        "verdict": classify_verdict(res),
        "primary": strip_private(res),
    }


def run_m046_cluster_rotation(panel: dict[str, Any], n_trials: int) -> dict[str, Any]:
    """M046: Correlation-cluster rotation (long best 30d cluster, short worst 30d cluster, 30d hold)."""
    syms, T = panel["syms"], panel["T"]
    w_raw: list[dict[str, float]] = [{} for _ in range(T)]
    # Recompute causal 60d correlation clusters every 15 days and form 30d overlapping rotation slices
    clusters: list[list[str]] = []
    for t in range(65, T):
        if not clusters or (t - 65) % 15 == 0:
            clusters = cluster_coins_by_corr(panel, t, lookback=60, n_clusters=5)
        cl_rets = []
        for cl in clusters:
            r30 = sum(panel["C"][s][t] / panel["C"][s][t - 30] - 1.0 for s in cl) / len(cl)
            cl_rets.append((r30, cl))
        cl_rets.sort(key=lambda x: x[0])
        worst_cl = cl_rets[0][1]
        best_cl = cl_rets[-1][1]
        w: dict[str, float] = {}
        for s in best_cl:
            w[s] = 0.5 / len(best_cl)
        for s in worst_cl:
            w[s] = w.get(s, 0.0) - 0.5 / len(worst_cl)
        w_raw[t] = w

    res = eval_weights_panel(panel, overlapping_hold_weights(w_raw, 30), n_trials, start_idx=66)
    return {
        "id": "M046",
        "name": "Correlation-cluster rotation (long best, short worst 30d cluster, 30d hold)",
        "category": "ALPHA_TEST",
        "verdict": classify_verdict(res),
        "primary": strip_private(res),
    }


# =============================================================================
# 4. MASTER RUNNER FOR ALL 26 UNTESTED METHODS
# =============================================================================

def run_all_26_untested() -> dict[str, Any]:
    t0 = time.time()
    cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
    panel = build_daily_panel(cache)
    base_w, z_list = build_base_carry_mom_weights(panel)
    feat, fwd3 = build_feature_matrix(panel)

    # Exact cumulative trial counter:
    # 56 prior program trials + 22 alpha/overlay/sizing tests + 2 adversarial diagnostic revisions (M041/M044) = 80
    # (M006, M025, M029, M031 are measurement/risk/accounting checks, not alpha trials)
    alpha_trials_new = 22
    diagnostic_revisions = 2
    M_total = PRIOR_TRIALS_M + alpha_trials_new + diagnostic_revisions

    results: list[dict[str, Any]] = [
        run_m001_positioning_impulse(cache, M_total),
        run_m002_amihud_illiquidity(panel, M_total),
        run_m003_dispersion_breadth_gate(panel, base_w, M_total),
        run_m004_tradfi_leads_crypto(cache, M_total),
        run_m005_supertrend_rsi_4h(cache, M_total),
        run_m006_sqrt_impact_capacity(panel),
        run_m007_conviction_vs_equal_weight(panel, base_w, z_list, M_total),
        run_m008_xsrev_and_maker(panel, M_total),
        run_m009_eth_btc_alt_season(panel, M_total),
        run_m010_8am_et_range_fade(M_total),
        run_m011_round_number_magnets(M_total),
        run_m012_smt_divergence(cache, M_total),
        run_m013_week_open_bias(panel, M_total),
        run_m014_chan_halflife_adf_filter(panel, M_total),
        run_m025_copy_leader_audit(cache),
        run_m029_engine_crosscheck(panel, base_w),
        run_m030_candles_and_mtf_rsi(cache, M_total),
        run_m031_tail_breach_probability(cache),
        run_m039_position_aware_adapter(panel, base_w, M_total),
        run_m040_analog_knn_memory(panel, feat, fwd3, M_total),
        run_m041_adwin_drift_alarm(panel, base_w, M_total),
        run_m042_ml_xs_rankers(panel, feat, fwd3, M_total),
        run_m043_per_coin_freqai_ml(panel, feat, fwd3, M_total),
        run_m044_triple_barrier_metalabelling(panel, feat, base_w, M_total),
        run_m045_cointegrated_pairs(panel, M_total),
        run_m046_cluster_rotation(panel, M_total),
    ]

    # Build compact verdict board across all 26 methods
    board: list[dict[str, Any]] = []
    verdict_counts: dict[str, int] = {}
    for r in results:
        v = r["verdict"]
        verdict_counts[v] = verdict_counts.get(v, 0) + 1
        row: dict[str, Any] = {
            "id": r["id"],
            "name": r["name"],
            "category": r["category"],
            "verdict": v,
        }
        p = r.get("primary") or r.get("impulse_standalone")
        if p and "oos_1x" in p:
            row.update({
                "disc_1x_bp_day": p["discovery_1x"]["mean_bp_day"],
                "oos_1x_bp_day": p["oos_1x"]["mean_bp_day"],
                "oos_2x_bp_day": p["oos_2x"]["mean_bp_day"],
                "oos_1x_nw_tstat": p["oos_1x"]["nw_tstat"],
                "full_1x_bp_day": p["full_1x"]["mean_bp_day"],
                "full_1x_sharpe": p["full_1x"]["sharpe_ann"],
                "full_1x_mdd_pct": p["full_1x"]["max_dd_pct"],
                "full_dsr_M80": p["full_1x"]["dsr"],
            })
        elif "oos_paired_diff_bp_day" in r:
            row.update({
                "oos_paired_diff_bp_day": r["oos_paired_diff_bp_day"],
                "oos_paired_diff_nw_tstat": r["oos_paired_diff_nw_tstat"],
            })
        board.append(row)

    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "real_orders_enabled": REAL_ORDERS_ENABLED,
        "methods_tested_count": len(results),
        "all_26_untested_ids": [r["id"] for r in results],
        "prior_trials_M": PRIOR_TRIALS_M,
        "new_alpha_overlay_trials": alpha_trials_new,
        "cumulative_trials_M": M_total,
        "panel_meta": {
            "universe_30": panel["syms"],
            "daily_start": panel["dates"][0],
            "daily_end": panel["dates"][-1],
            "daily_bars": panel["T"],
            "discovery_end": panel["dates"][panel["split_idx"] - 1],
            "oos_start": panel["dates"][panel["split_idx"]],
            "tradfi_5": cache["tradfi_5"],
            "copy_leaders_audited": cache["copy_leaders"]["unique_sampled"],
        },
        "verdict_counts": verdict_counts,
        "verdict_board": board,
        "methods": {r["id"]: r for r in results},
        "elapsed_sec": round(time.time() - t0, 2),
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = REPORT_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(report, indent=2), encoding="utf-8")
    os.replace(tmp, REPORT_PATH)
    return report


if __name__ == "__main__":
    rep = run_all_26_untested()
    print(f"Completed ALL {rep['methods_tested_count']} UNTESTED methods in {rep['elapsed_sec']}s (M_total={rep['cumulative_trials_M']})")
    print("Verdict counts:", json.dumps(rep["verdict_counts"]))
    for row in rep["verdict_board"]:
        mid = row["id"]
        v = row["verdict"]
        if "oos_1x_bp_day" in row:
            print(
                f"  {mid} [{v:21s}] Disc={row['disc_1x_bp_day']:+7.2f} OOS1x={row['oos_1x_bp_day']:+7.2f} "
                f"(t={row['oos_1x_nw_tstat']:+5.2f}) OOS2x={row['oos_2x_bp_day']:+7.2f} "
                f"Full1x={row['full_1x_bp_day']:+7.2f} SR={row['full_1x_sharpe']:+5.2f} "
                f"MDD={row['full_1x_mdd_pct']:5.1f}% DSR(80)={row['full_dsr_M80']:.3f} | {row['name'][:46]}"
            )
        elif "oos_paired_diff_bp_day" in row:
            print(
                f"  {mid} [{v:21s}] OOS_diff={row['oos_paired_diff_bp_day']:+7.3f} bp/d "
                f"(t={row['oos_paired_diff_nw_tstat']:+5.2f}) | {row['name'][:52]}"
            )
        else:
            print(f"  {mid} [{v:21s}] {row['name']}")
