"""The lab's formula library (plan step 5; owner 2026-11-30: "on doit créer nos formules via les tiktoks").

Standard estimators from the papers the owner sent (docs/reviews/room_20261126/vince_quant_papers.md) and the method
library, which the lab lacked (Explore audit 2026-11-30). Each is pure numpy/scipy, tested in tests/test_formulas.py
against a case where the answer is known. Already in lab/inference.py and reused, not rewritten: psr, dsr,
cscv_pbo, spa (White's reality check), bh, lord_plus, eb_shrink, stationary bootstrap.

Spreads from prices:
- roll_spread: Roll (1984), 2 sqrt(-cov(dp_t, dp_{t-1})).
- corwin_schultz: Corwin and Schultz (2012), from two-day high/low ranges.
- abdi_ranaldo: Abdi and Ranaldo (2017), from close, high and low.
Volatility from bars:
- parkinson, garman_klass, rogers_satchell, yang_zhang (variance per bar);
- garch11_fit / garch11_forecast: GARCH(1,1) by Gaussian maximum likelihood.
Impact:
- kyle_lambda: OLS slope of price change on signed volume (Kyle 1985, regression form);
- sqrt_impact: Y * sigma * sqrt(Q / V) (the square-root law).
Covariance:
- ledoit_wolf: shrinkage to a scaled identity (Ledoit and Wolf 2004);
- hayashi_yoshida: covariance from asynchronous ticks (Hayashi and Yoshida 2005).
Multiple testing and validation:
- hlz_pass, bonferroni_t: Harvey, Liu and Zhu's t > 3.0 bar and a Bonferroni bar for n tests;
- romano_wolf: step-down adjusted p-values from a bootstrap of the statistics (Romano and Wolf 2005);
- cpcv_splits: combinatorial purged cross-validation splits with an embargo (Lopez de Prado 2018).
"""
import itertools
import math

import numpy as np
import scipy.optimize as spo
import scipy.stats as sps

# ---- spreads -------------------------------------------------------------------------------------------------------


def roll_spread(prices):
    """Roll's implied relative spread from a price series (uses log price changes). 0 when the autocovariance >= 0."""
    dp = np.diff(np.log(np.asarray(prices, float)))
    if len(dp) < 3:
        return float("nan")
    c = np.cov(dp[1:], dp[:-1])[0, 1]
    return float(2 * math.sqrt(-c)) if c < 0 else 0.0


def corwin_schultz(high, low, clip=True):
    """Corwin-Schultz spread per two-day window (array of length n-1), as a fraction of price."""
    h, l = np.asarray(high, float), np.asarray(low, float)
    g1 = np.log(h / l) ** 2
    beta = g1[:-1] + g1[1:]
    h2, l2 = np.maximum(h[:-1], h[1:]), np.minimum(l[:-1], l[1:])
    gamma = np.log(h2 / l2) ** 2
    k = 3 - 2 * math.sqrt(2)
    alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    s = 2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))
    return np.maximum(s, 0.0) if clip else s


def abdi_ranaldo(close, high, low):
    """Abdi-Ranaldo spread over the sample, as a fraction of price."""
    c, h, l = (np.log(np.asarray(x, float)) for x in (close, high, low))
    eta = (h + l) / 2
    s2 = 4 * (c[:-1] - eta[:-1]) * (c[:-1] - eta[1:])
    m = float(np.mean(s2))
    return math.sqrt(m) if m > 0 else 0.0

# ---- volatility ----------------------------------------------------------------------------------------------------


def parkinson(high, low):
    """Parkinson variance per bar."""
    r = np.log(np.asarray(high, float) / np.asarray(low, float))
    return float(np.mean(r ** 2) / (4 * math.log(2)))


def garman_klass(open_, high, low, close):
    """Garman-Klass variance per bar."""
    o, h, l, c = (np.asarray(x, float) for x in (open_, high, low, close))
    return float(np.mean(0.5 * np.log(h / l) ** 2 - (2 * math.log(2) - 1) * np.log(c / o) ** 2))


def rogers_satchell(open_, high, low, close):
    """Rogers-Satchell variance per bar (drift-robust)."""
    o, h, l, c = (np.asarray(x, float) for x in (open_, high, low, close))
    return float(np.mean(np.log(h / c) * np.log(h / o) + np.log(l / c) * np.log(l / o)))


def yang_zhang(open_, high, low, close):
    """Yang-Zhang variance per bar: overnight + k * open-to-close + (1 - k) * Rogers-Satchell."""
    o, h, l, c = (np.asarray(x, float) for x in (open_, high, low, close))
    n = len(o) - 1
    on = np.log(o[1:] / c[:-1])
    oc = np.log(c[1:] / o[1:])
    k = 0.34 / (1.34 + (n + 1) / (n - 1))
    rs = rogers_satchell(o[1:], h[1:], l[1:], c[1:])
    return float(on.var(ddof=1) + k * oc.var(ddof=1) + (1 - k) * rs)


def _garch_nll(params, r):
    omega, alpha, beta = params
    if omega <= 0 or alpha < 0 or beta < 0 or alpha + beta >= 1:
        return 1e12
    s2 = np.empty_like(r)
    s2[0] = r.var()
    for t in range(1, len(r)):
        s2[t] = omega + alpha * r[t - 1] ** 2 + beta * s2[t - 1]
    return 0.5 * float(np.sum(np.log(s2) + r ** 2 / s2))


def garch11_fit(returns):
    """GARCH(1,1) on demeaned returns by Gaussian MLE. Returns dict(omega, alpha, beta, persistence, uncond_var)."""
    r = np.asarray(returns, float)
    r = r - r.mean()
    v = r.var()
    best = None
    for a0, b0 in ((0.05, 0.90), (0.10, 0.85), (0.03, 0.95)):
        x0 = (v * (1 - a0 - b0), a0, b0)
        res = spo.minimize(_garch_nll, x0, args=(r,), method="Nelder-Mead",
                           options={"xatol": 1e-10, "fatol": 1e-10, "maxiter": 4000})
        if best is None or res.fun < best.fun:
            best = res
    o, a, b = best.x
    return {"omega": float(o), "alpha": float(a), "beta": float(b), "persistence": float(a + b),
            "uncond_var": float(o / (1 - a - b)) if a + b < 1 else float("inf")}


def garch11_forecast(fit, last_return, last_var, h=1):
    """h-step variance forecast from a fit, the last demeaned return and the last conditional variance."""
    o, a, b = fit["omega"], fit["alpha"], fit["beta"]
    s2 = o + a * last_return ** 2 + b * last_var
    lr = fit["uncond_var"]
    return float(lr + (a + b) ** (h - 1) * (s2 - lr))

# ---- impact --------------------------------------------------------------------------------------------------------


def kyle_lambda(price_changes, signed_volume):
    """OLS slope of price change on signed volume (with an intercept); returns (lambda, t)."""
    y, x = np.asarray(price_changes, float), np.asarray(signed_volume, float)
    X = np.column_stack([np.ones(len(x)), x])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    s2 = e @ e / (len(y) - 2)
    se = math.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    return float(b[1]), float(b[1] / se)


def sqrt_impact(q, v, sigma, y=1.0):
    """Square-root impact as a fraction of price: Y * sigma * sqrt(Q / V) (Q and V in the same units, sigma per V's
    horizon)."""
    return float(y * sigma * math.sqrt(q / v))

# ---- covariance ----------------------------------------------------------------------------------------------------


def ledoit_wolf(X):
    """Ledoit-Wolf (2004) shrinkage of the sample covariance toward mu * I. X: [T, N]. Returns (cov, shrinkage)."""
    X = np.asarray(X, float)
    T, N = X.shape
    Xc = X - X.mean(axis=0)
    S = Xc.T @ Xc / T
    mu = np.trace(S) / N
    F = mu * np.eye(N)
    d2 = np.sum((S - F) ** 2)
    b2 = sum(np.sum((np.outer(x, x) - S) ** 2) for x in Xc) / T ** 2
    b2 = min(b2, d2)
    delta = b2 / d2 if d2 > 0 else 0.0
    return delta * F + (1 - delta) * S, float(delta)


def hayashi_yoshida(t1, x1, t2, x2):
    """Hayashi-Yoshida covariance of two processes observed at their own times (sorted). Sums the products of every
    pair of increments whose intervals overlap."""
    t1, x1, t2, x2 = (np.asarray(a, float) for a in (t1, x1, t2, x2))
    d1, d2 = np.diff(x1), np.diff(x2)
    total, j0 = 0.0, 0
    for i in range(len(d1)):
        a, b = t1[i], t1[i + 1]
        while j0 < len(d2) and t2[j0 + 1] <= a:
            j0 += 1
        j = j0
        while j < len(d2) and t2[j] < b:
            if min(b, t2[j + 1]) > max(a, t2[j]):
                total += d1[i] * d2[j]
            j += 1
    return float(total)

# ---- multiple testing and validation ------------------------------------------------------------------------------


def hlz_pass(t, bar=3.0):
    """Harvey, Liu and Zhu (2016): 'a newly discovered factor needs to clear… a t-ratio greater than 3.0'."""
    return bool(t > bar)


def bonferroni_t(n_tests, alpha=0.05, two_sided=True):
    """t (normal) a result must exceed to stay significant at family-wise alpha over n_tests."""
    a = alpha / n_tests / (2 if two_sided else 1)
    return float(sps.norm.isf(a))


def romano_wolf(stats, boot_stats):
    """Step-down adjusted p-values. stats: [K] observed statistics (larger = stronger); boot_stats: [B, K] statistics
    recomputed on bootstrap samples centred under the null. Returns [K] adjusted p-values (monotone in the step-down
    order)."""
    s = np.asarray(stats, float)
    bs = np.asarray(boot_stats, float)
    order = np.argsort(-s)
    p = np.empty(len(s))
    prev = 0.0
    remaining = list(order)
    for k in order:
        mx = bs[:, remaining].max(axis=1)
        pk = max(prev, float(np.mean(mx >= s[k])))
        p[k] = pk
        prev = pk
        remaining.remove(k)
    return p


def cpcv_splits(n_obs, n_groups=6, k_test=2, embargo=0):
    """Combinatorial purged CV: split [0, n_obs) into n_groups contiguous groups; every choice of k_test groups is a
    test set; the train set drops the test indices and `embargo` observations after each test block. Yields
    (train_idx, test_idx)."""
    bounds = np.linspace(0, n_obs, n_groups + 1).astype(int)
    groups = [np.arange(bounds[g], bounds[g + 1]) for g in range(n_groups)]
    for combo in itertools.combinations(range(n_groups), k_test):
        test = np.concatenate([groups[g] for g in combo])
        banned = set(test.tolist())
        for g in combo:
            end = bounds[g + 1]
            banned.update(range(end, min(n_obs, end + embargo)))
        train = np.array([i for i in range(n_obs) if i not in banned])
        yield train, test
