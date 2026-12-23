"""Self-exciting (Hawkes) point processes: likelihood, fit, simulation and a count estimator of the branching ratio n,
plus a logit with day-clustered errors, for lane x_cascade_v1 (R870, M1250-M1254; docs/reviews/cascade_20261223.md).

Sources (open arXiv copies read 2026-12-23):
- Filimonov and Sornette (2012), arXiv:1201.3572, eq. (1)-(3): lambda(t) = mu + sum_{t_i < t} alpha exp(-beta (t - t_i)),
  branching ratio n = alpha / beta, the share of endogenous events.
- Hardiman, Bercot and Bouchaud (2013), arXiv:1302.1405, eq. (1)-(4) and (14): log L = -int lambda dt + sum log lambda(t_i);
  stationary mean Lambda = mu / (1 - n); a power-law kernel integrates to n. Their sec. III: an exponential kernel
  fitted on short windows sees only short-memory reflexivity (n biased low when the true kernel is a power law).
- Bacry, Mastromatteo and Muzy (2015), arXiv:1502.04592, sec. 3.2 eq. (64): count estimator of n from the mean and variance
  of counts in windows of size T. As rendered there it reads n = 1 - (V/E)^(1/2), which is negative for any
  over-dispersed count; HBB eq. (7) (int nu = Lambda / (1 - n)^2, so V[N_T] / E[N_T] -> 1 / (1 - n)^2) gives
  n = 1 - (E/V)^(1/2), the form coded here (tests/test_hawkes.py checks it on simulated data).
- Filimonov and Sornette (2015), arXiv:1308.6756, sec. 3-4: upward bias of n from outliers, from the power-law kernel's
  regularisation and edge effects, and from regime shifts of mu (a 40% shift of mu inside a window turns n = 0.5 into
  0.9 in their sec. 4.4); the lane handles these with a per-window threshold on seasonally standardised returns, short
  windows and an exponential kernel, and reads n as a short-memory gauge, not as distance to criticality.
"""
import math

import numpy as np
from numba import njit
from scipy import optimize


@njit(cache=False)
def _exp_ll(t, T, mu, n, beta):
    alpha = n * beta
    a = 0.0
    s = 0.0
    comp = 0.0
    prev = 0.0
    for i in range(t.shape[0]):
        if i > 0:
            a = math.exp(-beta * (t[i] - prev)) * (1.0 + a)
        lam = mu + alpha * a
        if lam <= 0.0:
            return -1e300
        s += math.log(lam)
        comp += 1.0 - math.exp(-beta * (T - t[i]))
        prev = t[i]
    return s - mu * T - n * comp


@njit(cache=False)
def _pl_ll(t, T, mu, n, eps, tau0):
    c = n * eps * tau0 ** eps
    s = 0.0
    comp = 0.0
    for i in range(t.shape[0]):
        lam = mu
        for j in range(i):
            lam += c * (t[i] - t[j] + tau0) ** (-1.0 - eps)
        if lam <= 0.0:
            return -1e300
        s += math.log(lam)
        comp += 1.0 - (tau0 / (T - t[i] + tau0)) ** eps
    return s - mu * T - n * comp


def exp_loglik(t, T, mu, n, beta):
    """Log-likelihood on [0, T] of sorted event times t under the exponential kernel phi(s) = n beta exp(-beta s)
    (O(N) recursion A_i = exp(-beta (t_i - t_{i-1})) (1 + A_{i-1}), FS 2012 eq. (3))."""
    return float(_exp_ll(np.ascontiguousarray(np.asarray(t, float)), float(T), mu, n, beta))


def pl_loglik(t, T, mu, n, eps, tau0):
    """Log-likelihood on [0, T] under the power-law (Lomax) kernel phi(s) = n eps tau0^eps (s + tau0)^-(1+eps),
    which integrates to n (HBB eq. (4) with a smooth cut-off instead of a step). O(N^2)."""
    return float(_pl_ll(np.ascontiguousarray(np.asarray(t, float)), float(T), mu, n, eps, tau0))


def _sig(x):
    return 1.0 / (1.0 + math.exp(-x))


def _logit(p):
    return math.log(p / (1.0 - p))


def _hessian(f, x, rel=1e-4):
    x = np.asarray(x, float)
    k = len(x)
    h = rel * np.maximum(np.abs(x), 1e-8)
    H = np.zeros((k, k))
    for i in range(k):
        for j in range(i, k):
            ei, ej = np.zeros(k), np.zeros(k)
            ei[i], ej[j] = h[i], h[j]
            H[i, j] = H[j, i] = (f(x + ei + ej) - f(x + ei - ej) - f(x - ei + ej) + f(x - ei - ej)) / (4 * h[i] * h[j])
    return H


def _se(nll_nat, x):
    """Standard errors from the observed information (numerical Hessian of -log L in the natural parameters)."""
    try:
        cov = np.linalg.inv(_hessian(nll_nat, x))
        d = np.diag(cov)
        return np.where(d > 0, np.sqrt(np.abs(d)), np.nan)
    except np.linalg.LinAlgError:
        return np.full(len(x), np.nan)


NAN_FIT = {"mu": np.nan, "n": np.nan, "beta": np.nan, "se_n": np.nan, "ll": np.nan, "N": 0, "ok": False}


def fit_exp(t, T, beta_max=np.inf, min_events=10):
    """ML fit of (mu, n, beta) of the exponential-kernel Hawkes on [0, T]; n in (0, 1), beta <= beta_max.
    Three Nelder-Mead starts in (log mu, logit n, log beta); se_n from the observed information."""
    t = np.ascontiguousarray(np.sort(np.asarray(t, float)))
    N = len(t)
    if N < min_events:
        return {**NAN_FIT, "N": N}
    rate = N / T

    def nll(th):
        if th[1] > 30 or th[1] < -30 or th[2] > 50 or th[2] < -50:
            return 1e300
        mu, n, beta = math.exp(th[0]), _sig(th[1]), math.exp(th[2])
        if beta > beta_max:
            return 1e300
        return -_exp_ll(t, T, mu, n, beta)

    best = None
    for n0, b0 in ((0.3, 10.0 * rate), (0.6, 100.0 * rate), (0.1, rate)):
        b0 = min(b0, 0.5 * beta_max) if np.isfinite(beta_max) else b0
        th0 = np.array([math.log(rate * (1 - n0)), _logit(n0), math.log(b0)])
        r = optimize.minimize(nll, th0, method="Nelder-Mead",
                              options={"xatol": 1e-7, "fatol": 1e-9, "maxiter": 6000, "maxfev": 12000})
        if best is None or r.fun < best.fun:
            best = r
    mu, n, beta = math.exp(best.x[0]), _sig(best.x[1]), math.exp(best.x[2])
    se = _se(lambda p: -_exp_ll(t, T, p[0], p[1], p[2]) if (p[0] > 0 and 0 <= p[1] < 1 and p[2] > 0) else 1e300,
             [mu, n, beta]) if 1e-4 < n < 1 - 1e-4 else np.full(3, np.nan)
    return {"mu": mu, "n": n, "beta": beta, "se_n": float(se[1]), "ll": -float(best.fun), "N": N,
            "ok": bool(best.success)}


def fit_pl(t, T, min_events=10):
    """ML fit of (mu, n, eps, tau0) of the power-law-kernel Hawkes on [0, T]; n in (0, 1)."""
    t = np.ascontiguousarray(np.sort(np.asarray(t, float)))
    N = len(t)
    if N < min_events:
        return {**NAN_FIT, "N": N, "eps": np.nan, "tau0": np.nan}
    rate = N / T

    def nll(th):
        if np.any(np.abs(th[1:]) > 30):
            return 1e300
        return -_pl_ll(t, T, math.exp(th[0]), _sig(th[1]), math.exp(th[2]), math.exp(th[3]))

    best = None
    for n0, e0, s0 in ((0.5, 0.5, 1.0 / rate), (0.3, 1.0, 0.1 / rate)):
        th0 = np.array([math.log(rate * (1 - n0)), _logit(n0), math.log(e0), math.log(s0)])
        r = optimize.minimize(nll, th0, method="Nelder-Mead",
                              options={"xatol": 1e-6, "fatol": 1e-8, "maxiter": 8000, "maxfev": 16000})
        if best is None or r.fun < best.fun:
            best = r
    mu, n, eps, tau0 = math.exp(best.x[0]), _sig(best.x[1]), math.exp(best.x[2]), math.exp(best.x[3])
    se = _se(lambda p: -_pl_ll(t, T, p[0], p[1], p[2], p[3]) if (p[0] > 0 and 0 <= p[1] < 1 and p[2] > 0 and p[3] > 0)
             else 1e300, [mu, n, eps, tau0]) if 1e-4 < n < 1 - 1e-4 else np.full(4, np.nan)
    return {"mu": mu, "n": n, "eps": eps, "tau0": tau0, "se_n": float(se[1]), "ll": -float(best.fun), "N": N,
            "ok": bool(best.success)}


def simulate(mu, n, T, rng, kernel="exp", beta=1.0, eps=0.5, tau0=1.0):
    """Exact simulation on [0, T] from the cluster (branching) representation, empty history before 0: immigrants
    Poisson(mu T) uniform, each event has Poisson(n) children at delays from phi / n (Exp(beta), or Lomax(eps, tau0):
    s = tau0 (U^(-1/eps) - 1))."""
    gen = rng.uniform(0.0, T, rng.poisson(mu * T))
    out = [gen]
    while len(gen):
        parents = np.repeat(gen, rng.poisson(n, len(gen)))
        if kernel == "exp":
            d = rng.exponential(1.0 / beta, len(parents))
        else:
            d = tau0 * (rng.uniform(size=len(parents)) ** (-1.0 / eps) - 1.0)
        gen = parents + d
        gen = gen[gen < T]
        out.append(gen)
    return np.sort(np.concatenate(out))


def count_branching(counts):
    """Model-free n = 1 - sqrt(E[N_T] / V[N_T]) from counts in non-overlapping windows (HBB eq. (7); BMM eq. (64)
    with the ratio the right way up). 0 when the counts are not over-dispersed."""
    c = np.asarray(counts, float)
    c = c[np.isfinite(c)]
    if len(c) < 2:
        return np.nan
    m, v = c.mean(), c.var(ddof=1)
    if m <= 0 or v <= m:
        return 0.0
    return float(1.0 - math.sqrt(m / v))


def logit_cluster(y, X, groups, iters=100):
    """Logit by Newton-Raphson with a cluster-robust (CR1, G / (G - 1)) sandwich covariance, clusters = groups
    (calendar days). Returns coefficients, clustered and naive standard errors."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-(X @ b)))
        H = X.T @ (X * (p * (1 - p))[:, None])
        step = np.linalg.solve(H, X.T @ (y - p))
        b = b + step
        if np.max(np.abs(step)) < 1e-10:
            break
    p = 1.0 / (1.0 + np.exp(-(X @ b)))
    Hi = np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]))
    _, inv = np.unique(np.asarray(groups), return_inverse=True)
    G = int(inv.max()) + 1
    S = np.zeros((G, X.shape[1]))
    np.add.at(S, inv, X * (y - p)[:, None])
    V = G / (G - 1) * Hi @ (S.T @ S) @ Hi
    ll = float(np.sum(y * np.log(np.clip(p, 1e-300, 1)) + (1 - y) * np.log(np.clip(1 - p, 1e-300, 1))))
    return {"b": b, "se": np.sqrt(np.diag(V)), "se_naive": np.sqrt(np.diag(Hi)), "G": G, "N": len(y), "ll": ll}
