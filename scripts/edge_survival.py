"""Edge survival: the life cycle of cross-venue funding-gap episodes (EDGESURVIVAL, 2026-12-22). Descriptive, seen data.

An episode of an ordered pair (coin, long venue L, short venue S) opens when the trailing 3-day mean of the funding
differential g = r_S - r_L (bp/day per unit leg notional, lab/funding_math.py's units) first exceeds
theta = round trip / 14 + 1 bp/day, and closes when that mean falls below 0 (convergence) or below -theta (reversal);
otherwise it is censored at the end of its run of days (data end 2026-09-30, a missing day, a delisting). The full
definition was committed before any statistic: docs/reviews/edge_survival_20261222.md, section "Definition".

Estimators are written here in numpy/scipy (lifelines and statsmodels are not installed): Kaplan-Meier with Greenwood
intervals, log-rank, Cox partial likelihood (Efron ties, counting-process rows, time-varying covariates, clustered
sandwich), Schoenfeld residuals and the Grambsch-Therneau test, Weibull and log-logistic maximum likelihood (exact or
interval-censored times), Aalen-Johansen cumulative incidence, residual life, and the hazard-exit stopping rule.
Known-answer tests: tests/test_edge_survival.py (Freireich/Gehan leukaemia data, hand-built series, toy stopping).

usage: python scripts/edge_survival.py [--out-data data/edge_survival_20261222]
                                       [--out-doc docs/reviews/edge_survival_20261222] [--skip-grid]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy import integrate, optimize, stats

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

DAY = 86_400_000
CUT_MS = 1_790_812_800_000          # 2026-10-01 00:00 UTC: no row at or after it is read
PRICE_CUT_MS = 1_790_726_400_000    # 2026-09-30 00:00 UTC: R200 reserves Binance prices from this day (radar denylist)
D2021 = 18_628                      # 2021-01-01 as a day number (ms / DAY)
PANEL = ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet"
BARS = ROOT / "data" / "allvenue_funding" / "panel_bars_daily.parquet"
FLAGS = ROOT / "data" / "identity_guard_20261222" / "flags.csv"
KRAKEN_CONTRACTS = ROOT / "data" / "allvenue_funding" / "kraken" / "contracts.csv"
BAD_FLAGS = ("reuse", "redenom", "multiplier", "jump", "xvenue_break", "relisted", "rename_candidate")
PERP_VENUES = ("binance", "okx", "okx_xperp", "bitget", "gate", "mexc", "kucoin", "dydx", "kraken", "lighter",
               "hyperliquid", "deribit", "bitfinex")
OLD_VENUES = ("binance", "okx", "gate", "kucoin", "mexc", "bitget", "bitfinex")   # started on or before 2021-01-01
HOLD = 14
EXTRA_BP = 1.0
R275_TH = 0.05 / 365 * 1e4          # 5%/yr in bp/day, R275's th5%
CASH_BP = 1.13                      # 3-month T-bill, bp/day per unit capital (UNIT_RULES sec. 4)
BAR_BP = 1.52                       # the stake's bar, bp/day per unit capital
COX_ADMIN = 365                     # Cox time axis censored at one year of age
EEA = ("okx_xperp", "kraken", "hyperliquid", "lighter", "dydx", "deribit")   # lab/allvenue.FEES eea_access 'yes'


# ================================================================ estimators
def _risk_table(t, dead):
    """Distinct death times, number at risk (t >= u) and deaths at each."""
    ts = np.sort(t)
    ut, d = np.unique(t[dead], return_counts=True)
    n = (len(ts) - np.searchsorted(ts, ut, side="left")).astype(float)
    return ut, n, d.astype(float)


def km(t, e):
    """Kaplan-Meier. Returns event times, at-risk, deaths, S, the Greenwood sum, the median and its 95% interval
    (R's default 'log' interval; the bounds are the times the interval curves first reach 0.5)."""
    t = np.asarray(t, float)
    e = np.asarray(e, int)
    ut, n, d = _risk_table(t, e == 1)
    s = np.cumprod(1.0 - d / n)
    with np.errstate(divide="ignore", invalid="ignore"):
        gw = np.cumsum(np.where(n > d, d / (n * (n - d)), np.inf))
    se = np.sqrt(gw)
    with np.errstate(invalid="ignore"):
        lo, hi = s * np.exp(-1.96 * se), np.minimum(1.0, s * np.exp(1.96 * se))

    def first(curve):
        k = np.flatnonzero(curve <= 0.5)
        return float(ut[k[0]]) if len(k) else float("nan")

    return {"time": ut, "n": n, "d": d, "S": s, "greenwood": gw, "median": first(s), "median_lo": first(lo),
            "median_hi": first(hi)}


def km_at(fit, x):
    """S(x) from a km() fit (right-continuous step)."""
    k = np.searchsorted(fit["time"], x, side="right")
    return np.where(k > 0, fit["S"][np.maximum(k - 1, 0)], 1.0)


def logrank(t, e, group):
    """Two-group log-rank chi-square (1 df) and its p-value."""
    t, e, g = np.asarray(t, float), np.asarray(e, int), np.asarray(group)
    levels = np.unique(g)
    if len(levels) != 2:
        raise ValueError("two groups")
    o_e, v = 0.0, 0.0
    for u in np.unique(t[e == 1]):
        at = t >= u
        n, n1 = at.sum(), (at & (g == levels[1])).sum()
        dd = ((t == u) & (e == 1)).sum()
        d1 = ((t == u) & (e == 1) & (g == levels[1])).sum()
        o_e += d1 - dd * n1 / n
        if n > 1:
            v += dd * (n1 / n) * (1 - n1 / n) * (n - dd) / (n - 1)
    chi2 = o_e ** 2 / v
    return float(chi2), float(stats.chi2.sf(chi2, 1))


def _agg(idx, w, X, size):
    """Per-index sums of w, w x and w x x'."""
    p = X.shape[1]
    s0 = np.bincount(idx, weights=w, minlength=size)
    s1 = np.stack([np.bincount(idx, weights=w * X[:, j], minlength=size) for j in range(p)], axis=1)
    s2 = np.empty((size, p, p))
    for j in range(p):
        wx = w * X[:, j]
        for l_ in range(j, p):
            s2[:, j, l_] = s2[:, l_, j] = np.bincount(idx, weights=wx * X[:, l_], minlength=size)
    return s0, s1, s2


def _cox_pieces(beta, start, stop, event, X, et):
    """Risk-set sums (rows with start < t <= stop) and death sums at each event time et[k]."""
    w = np.exp(np.clip(X @ beta, -50, 50))
    us, ust = np.unique(stop, return_inverse=True)
    A = _agg(ust.ravel(), w, X, len(us))
    ub, ubt = np.unique(start, return_inverse=True)
    B = _agg(ubt.ravel(), w, X, len(ub))
    ia = np.searchsorted(us, et, side="left")            # rows with stop >= t
    ib = np.searchsorted(ub, et, side="left")            # rows with start >= t are not at risk
    out = []
    for a_, b_ in zip(A, B):
        ca = np.cumsum(a_[::-1], axis=0)[::-1]
        cb = np.cumsum(b_[::-1], axis=0)[::-1]
        cb = np.concatenate([cb, np.zeros((1,) + cb.shape[1:])], axis=0)    # index len(ub) = nothing
        out.append(ca[ia] - cb[ib])
    S0, S1, S2 = out
    dmask = event == 1
    ie = np.searchsorted(et, stop[dmask])
    D0, D1, D2 = _agg(ie, w[dmask], X[dmask], len(et))
    nd = np.bincount(ie, minlength=len(et)).astype(float)
    sx = np.stack([np.bincount(ie, weights=X[dmask, j], minlength=len(et)) for j in range(X.shape[1])], axis=1)
    return w, S0, S1, S2, D0, D1, D2, nd, sx


def cox_fit(stop, event, X, start=None, ties="efron", clusters=None, max_iter=30, tol=1e-10):
    """Cox partial likelihood by Newton-Raphson on counting-process rows (start, stop]; start defaults to just below
    0. Returns beta, model-based se, robust se per clustering in `clusters` ({name: labels}; 'row' always), the
    log-likelihoods at beta and at 0, Schoenfeld residuals and their event times."""
    stop = np.asarray(stop, float)
    event = np.asarray(event, int)
    X = np.asarray(X, float)
    if X.ndim == 1:
        X = X[:, None]
    start = np.zeros_like(stop) - 1e-9 if start is None else np.asarray(start, float)
    p = X.shape[1]
    et = np.unique(stop[event == 1])

    def ll_grad_hess(beta):
        w, S0, S1, S2, D0, D1, D2, nd, sx = _cox_pieces(beta, start, stop, event, X, et)
        ll = float((X[event == 1] @ beta).sum())
        g = sx.sum(axis=0)
        H = np.zeros((p, p))
        xbar = np.zeros((len(et), p))
        dlam = np.zeros(len(et))
        for k in range(len(et)):
            d = int(nd[k])
            if ties == "breslow" or d == 1:
                f, mult = np.zeros(1), float(d)       # Breslow: d deaths share one full risk set
            else:
                f, mult = np.arange(d) / d, 1.0       # Efron: the l-th death sees the set less l/d of the deaths
            den = S0[k] - f * D0[k]
            num1 = S1[k][None, :] - f[:, None] * D1[k][None, :]
            num2 = S2[k][None, :, :] - f[:, None, None] * D2[k][None, :, :]
            a = num1 / den[:, None]
            ll -= mult * float(np.log(den).sum())
            g -= mult * a.sum(axis=0)
            H -= mult * ((num2 / den[:, None, None]).sum(axis=0) - np.einsum("li,lj->ij", a, a))
            xbar[k] = a.mean(axis=0)
            dlam[k] = mult * float((1.0 / den).sum())
        return ll, g, H, xbar, dlam

    beta = np.zeros(p)
    ll0, g, H, _, _ = ll_grad_hess(beta)
    ll = ll0
    for _ in range(max_iter):
        step = np.linalg.solve(-H, g)
        t = 1.0
        while True:
            nb = beta + t * step
            nll, ng, nH, _, _ = ll_grad_hess(nb)
            if nll >= ll - 1e-12 or t < 1e-4:
                break
            t /= 2
        done = abs(nll - ll) < tol * (1 + abs(ll))
        beta, ll, g, H = nb, nll, ng, nH
        if done:
            break
    ll, g, H, xbar, dlam = ll_grad_hess(beta)
    V = np.linalg.inv(-H)
    # score residuals (Breslow form with the Efron means), for the sandwich
    w = np.exp(np.clip(X @ beta, -50, 50))
    Lam = np.concatenate([[0.0], np.cumsum(dlam)])
    C = np.vstack([np.zeros(p), np.cumsum(xbar * dlam[:, None], axis=0)])
    i_stop = np.searchsorted(et, stop, side="right")
    i_start = np.searchsorted(et, start, side="right")
    U = -w[:, None] * (X * (Lam[i_stop] - Lam[i_start])[:, None] - (C[i_stop] - C[i_start]))
    ev = event == 1
    k_ev = np.searchsorted(et, stop[ev])
    schoen = X[ev] - xbar[k_ev]
    U[ev] += schoen
    se_by = {"row": np.sqrt(np.diag(V @ (U.T @ U) @ V))}
    for name, cl in (clusters or {}).items():
        _, ci = np.unique(np.asarray(cl), return_inverse=True)
        Uc = np.stack([np.bincount(ci.ravel(), weights=U[:, j]) for j in range(p)], axis=1)
        se_by[name] = np.sqrt(np.diag(V @ (Uc.T @ Uc) @ V))
    return {"beta": beta, "se": np.sqrt(np.diag(V)), "se_by": se_by, "var": V, "loglik": ll, "loglik0": ll0,
            "schoenfeld": schoen, "event_times": stop[ev], "n_events": int(ev.sum())}


def zph(fit, transform="rank"):
    """Grambsch-Therneau test of proportional hazards on Schoenfeld residuals (the pre-3.0 survival::cox.zph form):
    per covariate (rho, chi-square 1 df, p) and the global chi-square. transform: 'rank', 'log' or 'identity'."""
    r = fit["schoenfeld"]
    tt = fit["event_times"]
    gt = stats.rankdata(tt) if transform == "rank" else (np.log(tt) if transform == "log" else tt.astype(float))
    xx = gt - gt.mean()
    nd = len(tt)
    V = fit["var"]
    r2 = r @ V * nd
    test = xx @ r2
    z = test ** 2 / (np.diag(V) * nd * (xx @ xx))
    rho = np.array([np.corrcoef(xx, r2[:, j])[0, 1] if r2[:, j].std() > 0 else np.nan for j in range(r.shape[1])])
    tg = xx @ r
    zg = float(tg @ V @ tg * nd / (xx @ xx))
    return {"rho": rho, "chi2": z, "p": stats.chi2.sf(z, 1), "global_chi2": zg,
            "global_p": float(stats.chi2.sf(zg, r.shape[1]))}


def _surv_param(dist, t, a, b):
    """Survival function: weibull exp(-(t/a)^b), loglogistic 1 / (1 + (t/a)^b)."""
    z = (np.asarray(t, float) / a) ** b
    return np.exp(-z) if dist == "weibull" else 1.0 / (1.0 + z)


def param_fit(t, e, dist="weibull", interval=False, weights=None):
    """MLE of a Weibull or log-logistic law under right censoring. interval=True treats a death at integer t as lying
    in (t-1, t] (daily data). Returns scale, shape, their se (inverse Hessian on the log scale), loglik."""
    t = np.asarray(t, float)
    e = np.asarray(e, int)
    w = np.ones_like(t) if weights is None else np.asarray(weights, float)
    key, inv = np.unique(np.column_stack([t, e]), axis=0, return_inverse=True)
    w = np.bincount(inv.ravel(), weights=w)
    t, e = key[:, 0], key[:, 1].astype(int)

    def nll(theta):
        a, b = math.exp(theta[0]), math.exp(theta[1])
        if interval:
            s_hi = _surv_param(dist, t, a, b)
            s_lo = np.where(t - 1 > 0, _surv_param(dist, np.maximum(t - 1, 1e-300), a, b), 1.0)
            lik = np.where(e == 1, np.maximum(s_lo - s_hi, 1e-300), np.maximum(s_hi, 1e-300))
            return -float((w * np.log(lik)).sum())
        z = (t / a) ** b
        if dist == "weibull":
            logf = math.log(b / a) + (b - 1) * np.log(t / a) - z
            logs = -z
        else:
            logf = math.log(b / a) + (b - 1) * np.log(t / a) - 2 * np.log1p(z)
            logs = -np.log1p(z)
        return -float((w * np.where(e == 1, logf, logs)).sum())

    x0 = np.array([math.log(max(float(np.average(t, weights=w)), 1e-6)), 0.0])
    res = optimize.minimize(nll, x0, method="Nelder-Mead", options={"xatol": 1e-10, "fatol": 1e-10, "maxiter": 4000})
    res = optimize.minimize(nll, res.x, method="BFGS", options={"gtol": 1e-8})
    th = res.x
    h = 1e-4
    H = np.zeros((2, 2))
    for i in range(2):
        for j in range(2):
            ei, ej = np.eye(2)[i] * h, np.eye(2)[j] * h
            H[i, j] = (nll(th + ei + ej) - nll(th + ei - ej) - nll(th - ei + ej) + nll(th - ei - ej)) / (4 * h * h)
    try:
        se = np.sqrt(np.maximum(np.diag(np.linalg.inv(H)), 0))
    except np.linalg.LinAlgError:
        se = np.array([np.nan, np.nan])
    a, b = math.exp(th[0]), math.exp(th[1])
    return {"dist": dist, "scale": a, "shape": b, "scale_se": a * se[0], "shape_se": b * se[1], "loglik": -res.fun}


def param_median(fit):
    return fit["scale"] * (math.log(2) ** (1 / fit["shape"]) if fit["dist"] == "weibull" else 1.0)


def residual_life_weibull(scale, shape, age):
    """E[T - a | T > a] for a Weibull law: the integral of S(a + v) / S(a) over v >= 0 (quadrature)."""
    out = []
    for a in np.atleast_1d(np.asarray(age, float)):
        za = (a / scale) ** shape
        f = lambda v, a=a, za=za: math.exp(za - ((a + v) / scale) ** shape)   # noqa: E731
        out.append(integrate.quad(f, 0, np.inf, limit=200)[0])
    out = np.array(out)
    return out[0] if np.ndim(age) == 0 else out


def residual_life_km(fit, age, tau=365.0):
    """Restricted mean residual life from a km() fit: the integral of S over [a, tau] divided by S(a)."""
    sv = km_at(fit, np.arange(0, int(tau) + 1))
    out = []
    for a in np.atleast_1d(age):
        sa = float(km_at(fit, a))
        out.append(float(sv[int(a):int(tau)].sum()) / sa if sa > 0 else float("nan"))
    return np.array(out)


def aalen_johansen(t, cause):
    """Cumulative incidence by cause (cause 0 = censored): {time, cif: {cause: array}, S (all-cause KM)}."""
    t = np.asarray(t, float)
    c = np.asarray(cause, int)
    ut, n, d = _risk_table(t, c > 0)
    s = np.cumprod(1.0 - d / n)
    s_before = np.r_[1.0, s[:-1]]
    cif = {}
    for k in sorted(set(c[c > 0].tolist())):
        dk = np.zeros(len(ut))
        uk, ck = np.unique(t[c == k], return_counts=True)
        dk[np.searchsorted(ut, uk)] = ck
        cif[k] = np.cumsum(s_before * dk / n)
    return {"time": ut, "cif": cif, "S": s}


def step_at(times, values, x):
    k = np.searchsorted(times, x, side="right")
    return np.where(k > 0, np.asarray(values)[np.maximum(k - 1, 0)], 0.0)


# ================================================================ stopping with a hazard
def osla_exit_age(m_next, kappa=0.0, min_age=1):
    """One-step look-ahead exit: m_next[a] = E[carry of day a+1 | alive at age a], a = 0, 1, ...; exit at the first
    age a >= min_age with m_next[a] < kappa. Returns that age, or None (hold to the close)."""
    for a in range(min_age, len(m_next)):
        if m_next[a] < kappa:
            return a
    return None


def bellman_exit(h, g_alive, g_death, kappa=0.0, cost=0.0):
    """Finite-horizon optimal stopping by backward induction over ages 0..A-1. Alive at age a, staying one more day
    gives, with probability h[a+1], the death-day carry g_death[a+1] and a forced exit, else g_alive[a+1] and the same
    choice at a+1; stopping gives 0; each day held is charged kappa; the exit cost is paid in every branch. Returns
    (V, stop_ages): V[a] is the value of being alive at age a, net of the exit cost."""
    A = len(h)
    V = np.zeros(A)
    V[A - 1] = -cost
    stop = [A - 1]
    for a in range(A - 2, -1, -1):
        cont = h[a + 1] * (g_death[a + 1] - kappa - cost) + (1 - h[a + 1]) * (g_alive[a + 1] - kappa + V[a + 1])
        V[a] = max(-cost, cont)
        if -cost >= cont:
            stop.append(a)
    return V, sorted(stop)


# ================================================================ episodes
def runs(days):
    """[(start, end)) index ranges of consecutive integer days."""
    days = np.asarray(days)
    if len(days) == 0:
        return []
    brk = np.flatnonzero(np.diff(days) != 1) + 1
    return list(zip(np.r_[0, brk].tolist(), np.r_[brk, len(days)].tolist()))


def episodes_from_series(days, g, theta, rev=None, window=3):
    """Episodes of one ordered pair. days: sorted day numbers where both legs have a complete day; g: the daily
    differential (bp/day). Returns (episodes, counts); each episode: open/close index into the series, life (days),
    event (1 closed, 0 censored), cause ('convergence', 'reversal', 'censored'), m_open, m_close, censor reason."""
    days = np.asarray(days)
    g = np.asarray(g, float)
    rev = theta if rev is None else rev
    out = []
    left = zero = 0
    for s, e in runs(days):
        if e - s < window:
            continue
        m = np.convolve(g[s:e], np.ones(window) / window, mode="valid")    # m[j] ends on series index s+j+window-1
        off = s + window - 1
        above = m > theta
        ups = np.flatnonzero(above[1:] & ~above[:-1]) + 1
        neg = np.flatnonzero(m < 0)
        pos = -1
        if above[0]:                       # already open when the run starts: left-censored, dropped
            left += 1
            k = np.searchsorted(neg, 0, side="right")
            pos = neg[k] if k < len(neg) else len(m)
        for u in ups:
            if u <= pos:
                continue
            k = np.searchsorted(neg, u, side="right")
            if k < len(neg):
                c, ev = int(neg[k]), 1
                cause = "reversal" if m[c] < -rev else "convergence"
            else:
                c, ev, cause = len(m) - 1, 0, "censored"
            pos = c
            if c == u:
                zero += 1
                continue
            out.append({"open": off + int(u), "close": off + c, "life": c - int(u), "event": ev, "cause": cause,
                        "m_open": float(m[u]), "m_close": float(m[c]),
                        "censor": "" if ev else ("end" if off + c == len(days) - 1 else "break")})
    return out, {"left_censored": left, "zero_life": zero}


def static_trades(days, g, th=R275_TH, exit_frac=0.5, lookback=14):
    """R275's rule on one ordered pair, no slots: enter at the close of a day whose trailing `lookback`-day mean is
    >= th, exit at the close of the first later day whose mean is below th * exit_frac, or on the last day of the run
    (the mean is undefined after it). Returns [(entry_index, exit_index)]; carry is earned on entry+1..exit."""
    days = np.asarray(days)
    g = np.asarray(g, float)
    out = []
    for s, e in runs(days):
        if e - s < lookback + 1:
            continue
        m = np.convolve(g[s:e], np.ones(lookback) / lookback, mode="valid")
        off = s + lookback - 1
        j, n = 0, len(m)
        while j < n:
            if m[j] >= th:
                k = j + 1
                while k < n and m[k] >= th * exit_frac:
                    k += 1
                x = min(k, n - 1)
                if x > j:
                    out.append((off + j, off + x))
                j = x + 1
            else:
                j += 1
    return out


_CLS = {}


def design_class(long_v, short_v):
    """scripts/radar.py mechanism() on the venues' default interest terms and clamps (radar.interest_of, band_of)."""
    key = (long_v, short_v)
    if key not in _CLS:
        import radar
        il, is_ = radar.interest_of(long_v, {}), radar.interest_of(short_v, {})
        mech = radar.mechanism(il, is_, radar.band_of(long_v, {}), radar.band_of(short_v, {}))
        lab_ = "other"
        for k, v in (("design gap", "design"), ("inverse design", "inverse"), ("clamp gap", "clamp"),
                     ("inverse clamp", "inverse_clamp"), ("level gap", "level")):
            if mech.startswith(k):
                lab_ = v
                break
        _CLS[key] = lab_
    return _CLS[key]


def taker_bp():
    from lab import allvenue
    f = allvenue.fees()
    return {r.venue: float(r.taker_bp) for r in f.itertuples() if r.product == "perp"}


# ================================================================ data
DAY_LO = D2021 - 60
CUT_DAY = CUT_MS // DAY
NDAYS = CUT_DAY - DAY_LO + 2


def load_daily(panel=PANEL, cut_ms=CUT_MS):
    """{(venue, asset): (days, r_bp)}: complete UTC days (24 hourly rows summed), guard ref/pass, Binance-perp assets,
    identity-flagged series dropped; plus counts. Rows at or after cut_ms are dropped before any use."""
    import pandas as pd
    import pyarrow.parquet as pq
    flags = pd.read_csv(FLAGS)
    bad = set(map(tuple, flags[(flags.kind == "perp") & flags.flag.isin(BAD_FLAGS)][["venue", "symbol"]].values))
    pf = pq.ParquetFile(panel)
    parts = []
    max_hour = 0
    for i in range(pf.num_row_groups):
        t = pf.read_row_group(i, columns=["asset", "venue", "symbol", "hour", "rate_per_hour", "guard"])
        df = t.to_pandas()
        df = df[df.hour < cut_ms]
        df = df[df.guard.isin(["ref", "pass"]) & df.venue.isin(PERP_VENUES)]
        df = df[df.asset.notna() & ~df.asset.astype(str).str.startswith("X:")]
        if df.empty:
            continue
        max_hour = max(max_hour, int(df.hour.max()))
        df = df.assign(day=(df.hour // DAY).astype("int64"))
        parts.append(df.groupby(["venue", "symbol", "asset", "day"], observed=True)["rate_per_hour"]
                     .agg(["sum", "count"]).reset_index())
    d = pd.concat(parts).groupby(["venue", "symbol", "asset", "day"], observed=True)[["sum", "count"]].sum()
    d = d.reset_index()
    n_rows = len(d)
    d = d[d["count"] == 24]
    keep = np.array([(v, s) not in bad for v, s in zip(d.venue, d.symbol)])
    dropped_flag = int((~keep).sum())
    d = d[keep]
    dup = d.duplicated(["venue", "asset", "day"], keep=False)
    d = d[~dup]
    out = {}
    for (v, a), gr in d.groupby(["venue", "asset"], observed=True):
        gr = gr.sort_values("day")
        out[(v, a)] = (gr.day.to_numpy(np.int64), gr["sum"].to_numpy(float) * 1e4)
    assert max_hour < cut_ms
    return out, {"series_days": n_rows, "complete_days": int(len(d)), "flag_dropped_days": dropped_flag,
                 "dup_dropped_days": int(dup.sum()), "series": len(out),
                 "last_hour_read": datetime.fromtimestamp(max_hour / 1000, timezone.utc).isoformat()}


def btc_vol_array():
    """Per day (index day - DAY_LO): annualised sd of BTCUSDT daily log close returns over the 30 days ending that
    day (Binance bars dated before PRICE_CUT_MS only)."""
    import pyarrow.parquet as pq
    t = pq.read_table(BARS, columns=["asset", "venue", "day", "close"],
                      filters=[("asset", "=", "BTCUSDT"), ("venue", "=", "binance"), ("day", "<", PRICE_CUT_MS)])
    df = t.to_pandas().sort_values("day")
    day = (df.day.to_numpy() // DAY).astype(np.int64)
    lr = np.diff(np.log(df.close.to_numpy(float)))
    out = np.full(NDAYS, np.nan)
    for i in range(30, len(day)):
        if day[i] - day[i - 30] == 30:
            out[day[i] - DAY_LO] = float(np.std(lr[i - 30:i], ddof=1) * math.sqrt(365))
    return out, int(day.max())


def venue_starts(series):
    import pandas as pd
    first = {}
    for (v, _), (dd, _) in series.items():
        first[v] = min(first.get(v, 10 ** 9), int(dd[0]))
    k = pd.read_csv(KRAKEN_CONTRACTS)
    starts, bound = {}, {}
    for v, f in first.items():
        if v in OLD_VENUES:
            starts[v], bound[v] = D2021, True
        elif v == "kraken":
            starts[v], bound[v] = int(k.listed_ms.min() // DAY), False
        else:
            starts[v], bound[v] = f, f <= D2021
    return starts, bound


def iso(day):
    return datetime.fromtimestamp(int(day) * 86400, timezone.utc).strftime("%Y-%m-%d")


def _pairs(series, min_common=4):
    fees = taker_bp()
    by_asset = {}
    for (v, a), sr in series.items():
        by_asset.setdefault(a, {})[v] = sr
    for a in sorted(by_asset):
        vs = by_asset[a]
        for lv in sorted(vs):
            for sv in sorted(vs):
                if lv == sv:
                    continue
                dl, rl = vs[lv]
                ds, rs = vs[sv]
                common, il, is_ = np.intersect1d(dl, ds, return_indices=True)
                if len(common) < min_common:
                    continue
                yield a, lv, sv, common, rs[is_] - rl[il], 2.0 * (fees[lv] + fees[sv])


def build(series, theta_mult=1.0, rev_mult=1.0, keep_paths=False):
    """Episodes over every ordered pair of every asset. Returns (episode records, counts, paths): paths[i] holds g on
    days open+1..close of episode i (when keep_paths)."""
    eps, paths = [], []
    counts = {"pairs": 0, "left_censored": 0, "zero_life": 0}
    for pid, (a, lv, sv, common, g, rt) in enumerate(_pairs(series)):
        th = rt / HOLD + EXTRA_BP
        e_list, c = episodes_from_series(common, g, th * theta_mult, th * rev_mult)
        counts["pairs"] += 1
        counts["left_censored"] += c["left_censored"]
        counts["zero_life"] += c["zero_life"]
        for ep in e_list:
            o, cl = ep["open"], ep["close"]
            ep.update({"pair_id": pid, "asset": a, "long": lv, "short": sv, "rt_bp": rt, "theta": th * theta_mult,
                       "open_day": int(common[o]), "close_day": int(common[cl]),
                       "carry_bp": float(g[o + 1:cl + 1].sum()), "cls": design_class(lv, sv)})
            eps.append(ep)
            if keep_paths:
                paths.append(g[o + 1:cl + 1].copy())
    return eps, counts, paths


def static_book(series):
    """R275's static rule (no slots) on every ordered pair: one record per trade, with its carry path."""
    trades = []
    for a, lv, sv, common, g, rt in _pairs(series, min_common=16):
        for i0, i1 in static_trades(common, g):
            trades.append({"asset": a, "long": lv, "short": sv, "rt_bp": rt, "entry_day": int(common[i0]),
                           "exit_day": int(common[i1]), "cls": design_class(lv, sv), "path": g[i0 + 1:i1 + 1]})
    return trades


def daily_book(positions, k, day_lo=DAY_LO, ndays=NDAYS):
    """Calendar-day series of the summed net P&L of positions (entry_day, path, rt_bp): carry on held days, half the
    round trip x k charged on the entry day and half on the exit day."""
    pnl = np.zeros(ndays)
    held = np.zeros(ndays)
    for e_day, path, rt in positions:
        i = e_day - day_lo
        n = len(path)
        pnl[i + 1:i + 1 + n] += path
        held[i + 1:i + 1 + n] += 1
        pnl[i] -= k * rt / 2
        pnl[min(i + n, ndays - 1)] -= k * rt / 2
    return pnl, held


def book_summary(positions, k):
    from lab import stats as lstats
    pnl, held = daily_book(positions, k)
    pos_days = float(held.sum())
    active = (held > 0) | (pnl != 0)
    n, _, t = lstats.newey_west_t(np.where(active, pnl, np.nan), 10)
    gross = float(sum(float(p.sum()) for _, p, _ in positions))
    return {"positions": len(positions), "position_days": pos_days,
            "gross_bp_per_position_day": gross / pos_days if pos_days else float("nan"),
            "net_bp_per_position_day": float(pnl.sum() / pos_days) if pos_days else float("nan"),
            "net_bp_per_position": float(pnl.sum() / len(positions)) if positions else float("nan"),
            "net_total_bp": float(pnl.sum()), "active_days": n, "nw_t_daily_sum": t}


# ================================================================ main analysis
COX_NAMES = ["log_gap_open", "class_design", "class_inverse", "venue_age_y", "coin_age_log", "mkt_funding_tv",
             "btc_vol_tv", "other_venues_tv"] + [f"year_{y}" for y in range(2022, 2027)]


def cox_design(eps, vol, mkt, nven):
    """Counting-process rows (age-1, age] per episode up to COX_ADMIN days. Time-varying values are those of day
    open+age-1, known when day open+age starts."""
    Xs, stops, evs, pairs, weeks, causes = [], [], [], [], [], []
    for ep in eps:
        T = min(ep["life"], COX_ADMIN)
        ev = ep["event"] if ep["life"] <= COX_ADMIN else 0
        ages = np.arange(1, T + 1)
        idx = ep["open_day"] + ages - 1 - DAY_LO
        fixed = np.array([math.log(ep["m_open"]), ep["cls"] == "design", ep["cls"] == "inverse", ep["venue_age_y"],
                          ep["coin_age_log"]] + [ep["year"] == y for y in range(2022, 2027)], float)
        tv = np.column_stack([mkt[idx], vol[idx], nven[ep["asset"]][idx]])
        X = np.empty((T, len(COX_NAMES)))
        X[:, :5] = fixed[:5]
        X[:, 5:8] = tv
        X[:, 8:] = fixed[5:]
        Xs.append(X)
        stops.append(ages.astype(float))
        e = np.zeros(T, int)
        e[-1] = ev
        evs.append(e)
        pairs.append(np.full(T, ep["pair_id"]))
        weeks.append(np.full(T, ep["open_day"] // 7))
        cz = np.zeros(T, int)
        cz[-1] = {"convergence": 1, "reversal": 2}.get(ep["cause"], 0) if ev else 0
        causes.append(cz)
    return (np.vstack(Xs), np.concatenate(stops), np.concatenate(evs), np.concatenate(pairs),
            np.concatenate(weeks), np.concatenate(causes))


def fit_cox(X, stop, ev, pair, week, label):
    ok = np.isfinite(X).all(axis=1)
    X, stop, ev, pair, week = X[ok], stop[ok], ev[ok], pair[ok], week[ok]
    keep = [i for i in range(X.shape[1]) if X[:, i].std() > 0]
    names = [COX_NAMES[i] for i in keep]
    X = X[:, keep]
    mu, sd = X.mean(axis=0), X.std(axis=0)
    cont = [i for i, n in enumerate(names) if not n.startswith(("class_", "year_"))]
    Z = X.copy()
    Z[:, cont] = (X[:, cont] - mu[cont]) / sd[cont]
    fit = cox_fit(stop, ev, Z, start=stop - 1, clusters={"pair": pair, "week": week})
    se = np.maximum(fit["se_by"]["pair"], fit["se_by"]["week"])
    ph = zph(fit)
    rows = []
    for i, n in enumerate(names):
        b = fit["beta"][i]
        rows.append({"model": label, "covariate": n, "unit": "1 sd" if i in cont else "indicator", "sd": float(sd[i]),
                     "coef": float(b), "hr": math.exp(b), "hr_lo": math.exp(b - 1.96 * se[i]),
                     "hr_hi": math.exp(b + 1.96 * se[i]), "se_model": float(fit["se"][i]),
                     "se_pair": float(fit["se_by"]["pair"][i]), "se_week": float(fit["se_by"]["week"][i]),
                     "z": float(b / se[i]), "zph_rho": float(ph["rho"][i]), "zph_chi2": float(ph["chi2"][i]),
                     "zph_p": float(ph["p"][i])})
    return rows, {"rows_used": int(ok.sum()), "rows_dropped_nan": int((~ok).sum()), "events": fit["n_events"],
                  "zph_global_chi2": ph["global_chi2"], "zph_global_p": ph["global_p"],
                  "loglik": fit["loglik"], "loglik0": fit["loglik0"]}


def per_age_next_carry(paths, max_age=400):
    """m[a] = mean carry of the day at age a over episodes held on it (T >= a, the death day included) = E[g at age a |
    T > a-1]; n[a] = their count. Index 0 unused."""
    s = np.zeros(max_age + 2)
    n = np.zeros(max_age + 2)
    for p in paths:
        L = min(len(p), max_age + 1)
        s[1:L + 1] += p[:L]
        n[1:L + 1] += 1
    with np.errstate(invalid="ignore", divide="ignore"):
        return s / n, n


BINS = [(1, 1), (2, 2), (3, 3), (4, 7), (8, 14), (15, 30), (31, 60), (61, 120), (121, 240), (241, 10 ** 6)]


def binned(m, n):
    """Pool the per-age next-day carry over age bins (count-weighted)."""
    out = np.full(len(m), np.nan)
    for lo, hi in BINS:
        if lo >= len(m):
            break
        sl = slice(lo, min(hi, len(m) - 1) + 1)
        nn = n[sl].sum()
        if nn > 0:
            out[sl] = np.nansum(m[sl] * n[sl]) / nn
    return out


def survival_rows(E):
    import pandas as pd  # noqa: F401
    rows, hl = [], []
    groups = [("class", c) for c in sorted(E.cls.unique())] + [("year", y) for y in sorted(E.year.unique())] \
        + [("class_year", (c, y)) for c in sorted(E.cls.unique()) for y in sorted(E.year.unique())] + [("all", "all")] \
        + [("eea", "both legs EEA"), ("venues", "kraken>hyperliquid"), ("venues", "hyperliquid>kraken"),
           ("venues", "binance>hyperliquid"), ("venues", "hyperliquid>binance")]
    for key, grp in groups:
        if key == "all":
            sub = E
        elif key == "class":
            sub = E[E.cls == grp]
        elif key == "year":
            sub = E[E.year == grp]
        elif key == "eea":
            sub = E[E.long.isin(EEA) & E.short.isin(EEA)]
        elif key == "venues":
            lv, sv = grp.split(">")
            sub = E[(E.long == lv) & (E.short == sv)]
        else:
            sub = E[(E.cls == grp[0]) & (E.year == grp[1])]
        if len(sub) < 20 or sub.event.sum() < 5:
            continue
        f = km(sub.life.values, sub.event.values)
        w = param_fit(sub.life.values, sub.event.values, "weibull", interval=True)
        ll = param_fit(sub.life.values, sub.event.values, "loglogistic", interval=True)
        cause = sub.cause.map({"convergence": 1, "reversal": 2}).fillna(0).astype(int).values
        aj = aalen_johansen(sub.life.values, cause)
        z = np.zeros(len(aj["time"]))
        row = {"group": key, "value": str(grp), "episodes": len(sub), "events": int(sub.event.sum()),
               "km_median": f["median"], "km_median_lo": f["median_lo"], "km_median_hi": f["median_hi"],
               "S_7": float(km_at(f, 7)), "S_30": float(km_at(f, 30)), "S_90": float(km_at(f, 90)),
               "weibull_k": w["shape"], "weibull_k_se": w["shape_se"], "weibull_scale": w["scale"],
               "weibull_median": param_median(w), "loglogistic_beta": ll["shape"], "loglogistic_beta_se": ll["shape_se"],
               "loglogistic_median": ll["scale"], "aic_weibull": 4 - 2 * w["loglik"],
               "aic_loglogistic": 4 - 2 * ll["loglik"]}
        for h in (7, 30, 90, 365):
            row[f"cif_conv_{h}"] = float(step_at(aj["time"], aj["cif"].get(1, z), h))
            row[f"cif_rev_{h}"] = float(step_at(aj["time"], aj["cif"].get(2, z), h))
        row.update({"share_reversal": float((sub.cause == "reversal").sum() / max(sub.event.sum(), 1)),
                    "mean_gap_open": float(sub.m_open.mean()), "mean_carry_bp": float(sub.carry_bp.mean()),
                    "mean_rt_bp": float(sub.rt_bp.mean())})
        for a in (0, 7, 30, 90):
            row[f"e_weibull_{a}"] = float(residual_life_weibull(w["scale"], w["shape"], a))
            row[f"e_km365_{a}"] = float(residual_life_km(f, [a])[0])
        rows.append(row)
        if key == "class":
            hl.append({"design_class": grp, "episodes": len(sub), "events": int(sub.event.sum()),
                       "half_life_days_km": f["median"], "half_life_lo": f["median_lo"], "half_life_hi": f["median_hi"],
                       "half_life_days_weibull": param_median(w), "weibull_k": w["shape"],
                       "weibull_k_se": w["shape_se"], "e_remaining_at_30d_weibull": row["e_weibull_30"],
                       "share_reversal": row["share_reversal"], "mean_gap_open_bp_day": row["mean_gap_open"],
                       "window": "2021-01-01..2026-09-30",
                       "source": "scripts/edge_survival.py; docs/reviews/edge_survival_20261222.md; seen data"})
    return rows, hl


def power_check(series, oc, k=2, horizon=90):
    """Power (lab/power.py) of a forward test of the post-hoc rule 'enter at age 14' against R275's static rule: the
    daily difference of their mean net per position-day at k x cost, AR(1) design effect, at half the gate-0 effect."""
    from lab import power as lp
    eps, _, paths = build(series, keep_paths=True)
    d14 = [(ep["open_day"] + 14, p[14:], ep["rt_bp"]) for ep, p in zip(eps, paths) if len(p) > 14]
    st = [(t_["entry_day"], t_["path"], t_["rt_bp"]) for t_ in static_book(series)]
    out = {}
    series_ = {}
    for name, pos in (("d14", d14), ("r275", st)):
        pnl, held = daily_book(pos, k)
        series_[name] = np.where(held > 0, pnl / np.maximum(held, 1), np.nan)
    for name, x in list(series_.items()) + [("diff", series_["d14"] - series_["r275"])]:
        x = x[np.isfinite(x)][-730:]                      # the last two years seen
        phi = float(np.corrcoef(x[1:], x[:-1])[0, 1])
        eff = float(x.mean())
        sig = float(x.std(ddof=1))
        deff = lp.ar1_design_effect(phi, horizon)
        out[name] = {"mean_bp_per_position_day": eff, "sd": sig, "phi": phi, "days": len(x),
                     "power_at_half_effect": float(lp.power(eff / 2, sig, horizon, deff)),
                     "mde_90d": float(lp.mde(sig, horizon, deff))}
    (oc / "power.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--power", action="store_true", help="only the power check (writes power.json)")
    ap.add_argument("--out-data", default=str(ROOT / "data" / "edge_survival_20261222"))
    ap.add_argument("--out-doc", default=str(ROOT / "docs" / "reviews" / "edge_survival_20261222"))
    ap.add_argument("--skip-grid", action="store_true")
    args = ap.parse_args()
    import pandas as pd
    t0 = time.time()
    od, oc = Path(args.out_data), Path(args.out_doc)
    od.mkdir(parents=True, exist_ok=True)
    oc.mkdir(parents=True, exist_ok=True)
    series, load_counts = load_daily()
    print("loaded", load_counts, round(time.time() - t0, 1), "s", flush=True)
    if args.power:
        print(json.dumps(power_check(series, oc), indent=1))
        return
    starts, bound = venue_starts(series)
    vol, vol_last = btc_vol_array()
    load_counts["btc_last_bar"] = iso(vol_last)
    bin_rows = [rr for (v, a), (dd, rr) in series.items() if v == "binance"]
    mat = np.full((len(bin_rows), NDAYS), np.nan)
    i = 0
    first_coin, nven = {}, {}
    for (v, a), (dd, rr) in series.items():
        first_coin[a] = min(first_coin.get(a, 10 ** 9), int(dd[0]))
        nven.setdefault(a, np.zeros(NDAYS))[dd - DAY_LO] += 1
        if v == "binance":
            mat[i, dd - DAY_LO] = rr
            i += 1
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mkt = np.nanmedian(mat, axis=0)
    for a in nven:
        nven[a] = np.where(nven[a] > 0, nven[a] - 2, np.nan)
    eps, counts, paths = build(series, keep_paths=True)
    for ep in eps:
        ages = [(ep["open_day"] - starts[v]) / 365.25 for v in (ep["long"], ep["short"])]
        young = int(np.argmin(ages))
        ep["venue_age_y"] = float(min(ages))
        ep["younger_venue"] = (ep["long"], ep["short"])[young]
        ep["venue_age_bound"] = bool(bound[ep["younger_venue"]])
        ep["coin_age_days"] = int(ep["open_day"] - first_coin[ep["asset"]])
        ep["coin_age_bound"] = bool(first_coin[ep["asset"]] <= D2021)
        ep["coin_age_log"] = math.log1p(ep["coin_age_days"])
        j = ep["open_day"] - DAY_LO
        ep["mkt_funding_open"] = float(mkt[j])
        ep["btc_vol_open"] = float(vol[j])
        ep["other_venues_open"] = float(nven[ep["asset"]][j])
        ep["year"] = int(iso(ep["open_day"])[:4])
    print("episodes", len(eps), counts, round(time.time() - t0, 1), "s", flush=True)
    cols = ["pair_id", "asset", "long", "short", "cls", "open_day", "close_day", "life", "event", "cause", "censor",
            "theta", "rt_bp", "m_open", "m_close", "carry_bp", "younger_venue", "venue_age_y", "venue_age_bound",
            "coin_age_days", "coin_age_bound", "mkt_funding_open", "btc_vol_open", "other_venues_open", "year"]
    E = pd.DataFrame(eps)[cols]
    E.insert(6, "open_date", [iso(d_) for d_ in E.open_day])
    E.insert(8, "close_date", [iso(d_) for d_ in E.close_day])
    E.to_csv(od / "episodes.csv.gz", index=False, float_format="%.6g")
    summary = {"load": load_counts, "build": counts, "episodes": len(E),
               "episodes_by_class": E.cls.value_counts().to_dict(),
               "venue_start": {v: [iso(s), bound[v]] for v, s in starts.items()}}

    hz = []
    for c in ["all"] + sorted(E.cls.unique()):
        sub = E if c == "all" else E[E.cls == c]
        life, ev = sub.life.values, sub.event.values
        conv, rev_ = ev * (sub.cause.values == "convergence"), ev * (sub.cause.values == "reversal")
        for a in list(range(1, 31)) + [45, 60, 90, 120, 180, 240, 365]:
            n_at = int((life >= a).sum())
            if n_at:
                hz.append({"class": c, "age": a, "at_risk": n_at, "h": float(((life == a) & (ev == 1)).sum() / n_at),
                           "h_conv": float(((life == a) & (conv == 1)).sum() / n_at),
                           "h_rev": float(((life == a) & (rev_ == 1)).sum() / n_at)})
    pd.DataFrame(hz).to_csv(oc / "hazard_by_age.csv", index=False, float_format="%.6g")
    rows, hl = survival_rows(E)
    pd.DataFrame(rows).to_csv(oc / "km_param.csv", index=False, float_format="%.6g")
    pd.DataFrame(hl).to_csv(oc / "halflife_by_class.csv", index=False, float_format="%.6g")
    print("km done", round(time.time() - t0, 1), "s", flush=True)

    X, stop, ev, pair, week, cz = cox_design(eps, vol, mkt, nven)
    summary["cox_rows"] = int(len(stop))
    allrows = []
    for lab_, evv in (("all", ev), ("convergence", (cz == 1).astype(int)), ("reversal", (cz == 2).astype(int))):
        rr, info = fit_cox(X, stop, evv, pair, week, lab_)
        allrows += rr
        summary[f"cox_{lab_}"] = info
        print("cox", lab_, info, round(time.time() - t0, 1), "s", flush=True)
    pd.DataFrame(allrows).to_csv(oc / "cox.csv", index=False, float_format="%.6g")
    del X, stop, ev, pair, week, cz

    # ---- gate 0
    gate = []
    m_cls, n_cls, cap = {}, {}, {}
    classes = sorted(E.cls.unique())
    for c in classes:
        m, n = per_age_next_carry([p for ep, p in zip(eps, paths) if ep["cls"] == c])
        m_cls[c], n_cls[c] = binned(m, n), n
    for kappa in (0.0, 2 * CASH_BP):
        cap[kappa] = {c: osla_exit_age(np.r_[m_cls[c][1:], np.nan], kappa=kappa) for c in classes}
    grid = [1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120, 180, 365, 10 ** 6]
    best_cap = {}
    for c in classes:
        ps = [p for ep, p in zip(eps, paths) if ep["cls"] == c]
        tot = {A: sum(float(p[:A].sum()) for p in ps) for A in grid}
        best_cap[c] = max(grid, key=lambda A: tot[A])

    def capped(a):
        return [(ep["open_day"], p[:a[ep["cls"]]] if a[ep["cls"]] else p, ep["rt_bp"]) for ep, p in zip(eps, paths)]

    rules = {"a_hold_to_close": [(ep["open_day"], p, ep["rt_bp"]) for ep, p in zip(eps, paths)],
             "b_hazard_exit_kappa0": capped(cap[0.0]),
             "b_hazard_exit_kappa_cash1x": capped(cap[2 * CASH_BP]),
             "b_best_cap_insample": capped(best_cap)}
    for A in (3, 7, 14):       # post hoc (written after reading rules a-c): enter only episodes alive at age A
        rules[f"d_enter_at_age_{A}_posthoc"] = [(ep["open_day"] + A, p[A:], ep["rt_bp"]) for ep, p in zip(eps, paths)
                                                if len(p) > A]
    st = static_book(series)
    rules["c_r275_static"] = [(t_["entry_day"], t_["path"], t_["rt_bp"]) for t_ in st]
    meta = {"c_r275_static": [(t_["cls"], t_["long"], t_["short"]) for t_ in st]}
    for A in (3, 7, 14):
        meta[f"d_enter_at_age_{A}_posthoc"] = [(ep["cls"], ep["long"], ep["short"]) for ep, p in zip(eps, paths)
                                               if len(p) > A]
    subsets = {"eea": lambda m: m[1] in EEA and m[2] in EEA,
               "kraken>hyperliquid": lambda m: m[1] == "kraken" and m[2] == "hyperliquid"}
    for c in classes:
        subsets[c] = (lambda c_: (lambda m: m[0] == c_))(c)
    for name, pos in rules.items():
        labels = meta.get(name, [(ep["cls"], ep["long"], ep["short"]) for ep in eps])
        for c in ["all"] + list(subsets):
            sel = pos if c == "all" else [pp for pp, m in zip(pos, labels) if subsets[c](m)]
            if not sel:
                continue
            for k in (1, 2, 3):
                s = book_summary(sel, k)
                s.update({"rule": name, "cost_x": k, "class": c})
                gate.append(s)
    pd.DataFrame(gate).to_csv(oc / "gate0.csv", index=False, float_format="%.6g")
    age_rows = []
    for c in classes:
        for lo, hi in BINS:
            if lo >= len(n_cls[c]):
                continue
            nn = n_cls[c][lo:min(hi, len(n_cls[c]) - 1) + 1].sum()
            age_rows.append({"class": c, "age_lo": lo, "age_hi": hi, "episode_days": float(nn),
                             "next_day_carry_bp": float(m_cls[c][lo])})
    pd.DataFrame(age_rows).to_csv(oc / "carry_by_age.csv", index=False, float_format="%.6g")
    summary["hazard_exit_age"] = {str(k): v for k, v in cap.items()}
    summary["best_cap_insample"] = best_cap
    summary["static_trades"] = len(st)
    print("gate0 done", round(time.time() - t0, 1), "s", flush=True)

    if not args.skip_grid:
        sens = []
        for tm in (0.5, 1.0, 2.0):
            for rm in (0.5, 1.0, 2.0):
                e2, c2, p2 = build(series, tm, rm, keep_paths=True)
                life = np.array([e["life"] for e in e2])
                evv = np.array([e["event"] for e in e2])
                f = km(life, evv)
                w = param_fit(life, evv, "weibull", interval=True)
                s2 = book_summary([(e["open_day"], p, e["rt_bp"]) for e, p in zip(e2, p2)], 2)
                sens.append({"theta_x": tm, "reversal_x": rm, "episodes": len(e2), "km_median": f["median"],
                             "weibull_k": w["shape"],
                             "share_reversal": float(np.mean([e["cause"] == "reversal" for e in e2 if e["event"]])),
                             "hold_net_2x_bp_per_position_day": s2["net_bp_per_position_day"],
                             "hold_nw_t_2x": s2["nw_t_daily_sum"], "left_censored": c2["left_censored"]})
                print("grid", tm, rm, len(e2), round(time.time() - t0, 1), "s", flush=True)
        pd.DataFrame(sens).to_csv(oc / "sensitivity.csv", index=False, float_format="%.6g")
    summary["seconds"] = round(time.time() - t0, 1)
    (oc / "summary.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print("done", summary["seconds"], "s", flush=True)


if __name__ == "__main__":
    main()
