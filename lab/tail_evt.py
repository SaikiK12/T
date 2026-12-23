"""Conditional extreme-value theory for the carry legs (method M1203; docs/reviews/tail_evt_20261222.md).

McNeil & Frey (2000, J. Empirical Finance 7, sec. 2): filter a return series by AR(1)-GARCH(1,1) fitted by Gaussian
quasi-maximum likelihood, fit a generalized Pareto distribution (GPD) by maximum likelihood to the standardized residuals
above a high threshold (peaks over threshold), and scale back by the one-step forecast of the conditional mean and
volatility. Pure numpy/scipy functions; no file or network access.

Notation (losses are positive):
  r_t = mu + phi r_{t-1} + eps_t,  eps_t = sigma_t z_t,  sigma_t^2 = omega + a eps_{t-1}^2 + b sigma_{t-1}^2.
  Adverse move of a leg X_t >= 0 (an up excursion for a short leg, a down excursion for a long leg) is modelled as
  X_t = s mu_t + sigma_t W_t, s = +1 (short) or -1 (long), W_t iid; its upper tail above u is GPD(xi, beta).
  Tail estimator: P(W > w) = (k/n) (1 + xi (w - u)/beta)^(-1/xi), so (atlas eq., Nolde & Ziegel eqs. 3.5-3.6)
  z_q = u + beta/xi (((1 - q) n / k)^(-xi) - 1),  ES_q = z_q / (1 - xi) + (beta - xi u) / (1 - xi).
  VaR_q,t+1 = s mu_t+1 + sigma_t+1 z_q and ES_q,t+1 = s mu_t+1 + sigma_t+1 ES_q.

Backtests: Kupiec (1995) unconditional coverage LR, Christoffersen (1998) independence LR, and the comparative
(VaR, ES) backtest of Nolde & Ziegel (2017) with the 0-homogeneous strictly consistent score (FZ0 of Patton, Ziegel
& Chen 2019, the QLIKE analogue for (VaR, ES)) and a Diebold-Mariano statistic with Newey-West variance.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import optimize, signal, stats


# ---- AR(1)-GARCH(1,1), Gaussian quasi-ML -----------------------------------------------------------------------------

def garch_filter(r, params, sigma2_0=None):
    """Conditional means mu_t, variances sigma2_t and residuals eps_t of an AR(1)-GARCH(1,1) on r (t = 1..n-1; the
    first observation only seeds the AR term). Returns (mu, sigma2, eps, mu_next, sigma2_next): the last two are the
    one-step forecasts for the day after the sample. sigma2_t uses data up to t-1 only (a linear filter in sigma2)."""
    mu0, phi, omega, a, b = params
    r = np.asarray(r, float)
    mu = mu0 + phi * r[:-1]
    eps = r[1:] - mu
    x = np.empty(len(eps))
    x[0] = np.var(eps) if sigma2_0 is None else sigma2_0
    x[1:] = omega + a * eps[:-1] ** 2
    s2 = signal.lfilter([1.0], [1.0, -b], x)          # s2_t = omega + a eps_{t-1}^2 + b s2_{t-1}
    s2_next = omega + a * eps[-1] ** 2 + b * s2[-1]
    return mu, s2, eps, mu0 + phi * r[-1], s2_next


def _nll(theta, r):
    mu0, phi, lw, la, lb = theta
    omega, a, b = math.exp(lw), 1 / (1 + math.exp(-la)), 1 / (1 + math.exp(-lb))
    b = b * (1 - a)                               # a + b < 1 by construction
    _, s2, eps, _, _ = garch_filter(r, (mu0, phi, omega, a, b))
    s2 = np.maximum(s2, 1e-12)
    return 0.5 * float(np.sum(np.log(s2) + eps ** 2 / s2))


def fit_garch(r, x0=None):
    """Gaussian quasi-ML of AR(1)-GARCH(1,1) (Bollerslev-Wooldridge QML: consistent for non-normal innovations).
    Returns dict(mu, phi, omega, a, b, nll, ok); persistence a + b < 1 is imposed by the parameterisation."""
    r = np.asarray(r, float)
    v = float(np.var(r))
    if x0 is None:
        a0, b0 = 0.08, 0.90
        x0 = (float(np.mean(r)), 0.0, math.log(v * (1 - a0 - b0)), math.log(a0 / (1 - a0)),
              math.log((b0 / (1 - a0)) / (1 - b0 / (1 - a0))))
    res = optimize.minimize(_nll, np.asarray(x0, float), args=(r,), method="L-BFGS-B",
                            bounds=[(-0.05, 0.05), (-0.5, 0.5), (math.log(v * 1e-4), math.log(v * 2)), (-8, 3),
                                    (-6, 8)])
    mu0, phi, lw, la, lb = res.x
    a = 1 / (1 + math.exp(-la))
    b = (1 / (1 + math.exp(-lb))) * (1 - a)
    return {"mu": float(mu0), "phi": float(phi), "omega": float(math.exp(lw)), "a": float(a), "b": float(b),
            "nll": float(res.fun), "ok": bool(res.success), "x": res.x}


def simulate_garch(n, mu, phi, omega, a, b, rng, innov=None):
    """A path of n returns of AR(1)-GARCH(1,1), started at the unconditional variance; innov: standardized draws."""
    z = rng.standard_normal(n) if innov is None else np.asarray(innov, float)
    s2 = omega / (1 - a - b)
    r = np.empty(n)
    prev, eps_prev = mu / (1 - phi), 0.0
    for t in range(n):
        if t:
            s2 = omega + a * eps_prev ** 2 + b * s2
        eps_prev = math.sqrt(s2) * z[t]
        r[t] = mu + phi * prev + eps_prev
        prev = r[t]
    return r


# ---- GPD by maximum likelihood -------------------------------------------------------------------------------------

def gpd_nll(xi, beta, y):
    """Negative log-likelihood of GPD(xi, beta) for exceedances y >= 0."""
    if beta <= 0:
        return np.inf
    if abs(xi) < 1e-9:
        return len(y) * math.log(beta) + float(np.sum(y)) / beta
    t = 1 + xi * y / beta
    if np.any(t <= 0):
        return np.inf
    return len(y) * math.log(beta) + (1 / xi + 1) * float(np.sum(np.log(t)))


def fit_gpd(y):
    """ML fit of GPD(xi, beta) to exceedances y (> 0). Nelder-Mead on (xi, log beta) from the probability-weighted-
    moment start; xi kept in (-0.5, 0.95) so that the ES exists. Returns (xi, beta)."""
    y = np.asarray(y, float)
    m, s2 = float(np.mean(y)), float(np.var(y))
    xi0 = float(np.clip(0.5 * (1 - m * m / s2), -0.4, 0.8)) if s2 > 0 else 0.1
    b0 = max(m * (1 - xi0), 1e-8)
    f = lambda th: gpd_nll(th[0], math.exp(th[1]), y) if -0.5 < th[0] < 0.95 else np.inf  # noqa: E731
    res = optimize.minimize(f, [xi0, math.log(b0)], method="Nelder-Mead",
                            options={"xatol": 1e-7, "fatol": 1e-9, "maxiter": 4000})
    return float(res.x[0]), float(math.exp(res.x[1]))


def pot_var_es(u, xi, beta, n, k, q):
    """Peaks-over-threshold VaR and ES at level q from k exceedances of u in n observations (atlas equation):
    z_q = u + beta/xi (((1 - q) n / k)^(-xi) - 1),  ES_q = z_q / (1 - xi) + (beta - xi u) / (1 - xi)."""
    if abs(xi) < 1e-9:
        z = u - beta * math.log((1 - q) * n / k)
        return z, z + beta
    z = u + beta / xi * (((1 - q) * n / k) ** (-xi) - 1)
    return z, z / (1 - xi) + (beta - xi * u) / (1 - xi)


def threshold_diagnostic(w, fracs=(0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.20)):
    """Mean-excess function and stability of xi across thresholds: rows (exceedance fraction, u, k, mean excess,
    xi, beta). The mean excess e(u) = E[W - u | W > u] is linear in u with slope xi/(1 - xi) for a GPD tail."""
    w = np.sort(np.asarray(w, float)[np.isfinite(w)])
    n = len(w)
    rows = []
    for f in fracs:
        k = max(int(round(f * n)), 10)
        u = w[n - k - 1]
        y = w[n - k:] - u
        xi, beta = fit_gpd(y)
        rows.append({"frac": f, "u": float(u), "k": k, "mean_excess": float(y.mean()), "xi": xi, "beta": beta})
    return rows


class TailModel:
    """Semi-parametric distribution of standardized adverse moves W: empirical below the threshold u, GPD above it
    (u = the (1 - frac) sample quantile). Gives z_q, ES_q and draws for Monte Carlo."""

    def __init__(self, w, frac=0.10):
        w = np.sort(np.asarray(w, float)[np.isfinite(w)])
        self.n = len(w)
        self.k = max(int(round(frac * self.n)), 10)
        self.u = float(w[self.n - self.k - 1])
        self.xi, self.beta = fit_gpd(w[self.n - self.k:] - self.u)
        self.w = w

    def var_es(self, q):
        if 1 - q > self.k / self.n:           # level inside the empirical body: plain sample quantile / tail mean
            z = float(np.quantile(self.w, q))
            return z, float(self.w[self.w >= z].mean())
        return pot_var_es(self.u, self.xi, self.beta, self.n, self.k, q)

    def smooth(self, w, rng):
        """Replace values above u by GPD draws (u + GPD quantile of a fresh uniform), as in McNeil & Frey's
        semi-parametric innovation distribution."""
        w = np.array(w, float)
        hi = w > self.u
        if hi.any():
            w[hi] = self.u + stats.genpareto.ppf(rng.random(int(hi.sum())), self.xi, scale=self.beta)
        return w

    def sf(self, w):
        """P(W > w): GPD tail estimator above u, empirical below."""
        w = np.asarray(w, float)
        emp = 1.0 - np.searchsorted(self.w, w, side="right") / self.n
        t = np.maximum(1 + self.xi * (w - self.u) / self.beta, 0.0)
        with np.errstate(divide="ignore", invalid="ignore"):
            gp = self.k / self.n * (np.exp(-(w - self.u) / self.beta) if abs(self.xi) < 1e-9 else t ** (-1 / self.xi))
        return np.where(w > self.u, gp, emp)


def empirical_var_es(x, q):
    """Historical-simulation VaR (sample q quantile) and ES (mean of the values at or above it)."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    z = float(np.quantile(x, q))
    return z, float(x[x >= z].mean())


# ---- k-day filtered historical simulation ----------------------------------------------------------------------------

def fhs_excursion(params, r_last, s2_next, triples, k, side, n_paths, rng, tail=None):
    """Filtered historical simulation of the k-day adverse excursion from today's close.
    r_last, s2_next: scalars or arrays of length n_paths (one origin per block of paths).
    triples: standardized (z_close, w_up, w_down) of the same historical days, drawn jointly so the day's close and its
    excursions keep their dependence; tail: a TailModel whose GPD replaces the adverse w above its threshold.
    Day j: r_j = mu_j + sigma_j z, high_j = P_{j-1} (1 + mu_j + sigma_j w_up), low_j = P_{j-1} (1 + mu_j - sigma_j w_dn);
    sigma2 follows the GARCH recursion. Returns the excursions max_j high_j/P_0 - 1 (short) or 1 - min_j low_j/P_0."""
    mu0, phi, omega, a, b = params
    idx = rng.integers(0, len(triples), size=(n_paths, k))
    z, wu, wd = (triples[idx, i] for i in range(3))
    adv = wu if side > 0 else wd
    if tail is not None:
        adv = tail.smooth(adv.ravel(), rng).reshape(adv.shape)
    logp = np.zeros(n_paths)
    worst = np.zeros(n_paths)
    s2 = np.broadcast_to(np.asarray(s2_next, float), (n_paths,)).copy()
    prev = np.broadcast_to(np.asarray(r_last, float), (n_paths,)).copy()
    for j in range(k):
        m = mu0 + phi * prev
        s = np.sqrt(s2)
        if side > 0:
            ext = np.log1p(np.maximum(m + s * adv[:, j], -0.99))
            worst = np.maximum(worst, logp + ext)
        else:
            ext = np.log1p(np.maximum(m - s * adv[:, j], -0.99))
            worst = np.minimum(worst, logp + ext)
        eps = s * z[:, j]
        r = np.maximum(m + eps, -0.99)
        logp = logp + np.log1p(r)
        s2 = omega + a * eps ** 2 + b * s2
        prev = r
    return np.expm1(worst) if side > 0 else -np.expm1(worst)


# ---- backtests -----------------------------------------------------------------------------------------------------

def kupiec(n_viol, n, p):
    """Kupiec's proportion-of-failures LR = -2 ln[(1-p)^(n-x) p^x / ((1-x/n)^(n-x) (x/n)^x)] ~ chi2(1); (LR, p-value)."""
    x = n_viol
    pi = x / n
    ll0 = (n - x) * math.log(1 - p) + x * math.log(p)
    ll1 = (n - x) * math.log(1 - pi) if x < n else 0.0
    ll1 += x * math.log(pi) if x > 0 else 0.0
    lr = -2 * (ll0 - ll1)
    return lr, float(stats.chi2.sf(lr, 1))


def christoffersen(hits):
    """Christoffersen's independence LR (first-order Markov against iid) ~ chi2(1); (LR, p-value)."""
    h = np.asarray(hits, int)
    a, b = h[:-1], h[1:]
    n00, n01 = int(((a == 0) & (b == 0)).sum()), int(((a == 0) & (b == 1)).sum())
    n10, n11 = int(((a == 1) & (b == 0)).sum()), int(((a == 1) & (b == 1)).sum())

    def ll(n0, n1, p):
        return (n0 * math.log(1 - p) if n0 else 0.0) + (n1 * math.log(p) if n1 else 0.0)
    p01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    p11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    p = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)
    if p in (0.0, 1.0):
        return 0.0, 1.0
    lr = -2 * (ll(n00 + n10, n01 + n11, p) - ll(n00, n01, p01) - ll(n10, n11, p11))
    return lr, float(stats.chi2.sf(lr, 1))


def fz0(x, var, es, q):
    """0-homogeneous strictly consistent score of (VaR_q, ES_q) for losses x (ES > 0): 1{x > v}(x - v)/((1-q) e)
    + v/e + ln e - 1 (FZ0 of Patton, Ziegel & Chen 2019 in loss sign; Nolde & Ziegel 2017 sec. 2.3)."""
    x, v, e = (np.asarray(a, float) for a in (x, var, es))
    return (x > v) * (x - v) / ((1 - q) * e) + v / e + np.log(e) - 1


def newey_west_se(d, lags=None):
    """Newey-West (Bartlett) standard error of the mean of d."""
    d = np.asarray(d, float)
    d = d[np.isfinite(d)]
    n = len(d)
    lags = int(math.floor(4 * (n / 100) ** (2 / 9))) if lags is None else lags
    e = d - d.mean()
    s = float(e @ e) / n
    for j in range(1, lags + 1):
        s += 2 * (1 - j / (lags + 1)) * float(e[j:] @ e[:-j]) / n
    return math.sqrt(max(s, 0.0) / n)


def comparative_zone(score_internal, score_standard, level=0.05):
    """Nolde & Ziegel three-zone comparative backtest from a Diebold-Mariano t of the mean score difference
    d = S(internal) - S(standard) (smaller is better): red if 'internal at least as good' is rejected (t > c), green
    if 'internal at most as good' is rejected (t < -c), yellow otherwise; c the one-sided normal critical value."""
    d = np.asarray(score_internal, float) - np.asarray(score_standard, float)
    d = d[np.isfinite(d)]
    se = newey_west_se(d)
    t = float(d.mean() / se) if se > 0 else 0.0
    c = float(stats.norm.ppf(1 - level))
    return {"mean_diff": float(d.mean()), "t": t, "zone": "red" if t > c else ("green" if t < -c else "yellow"),
            "n": int(len(d))}


# ---- leverage ------------------------------------------------------------------------------------------------------

def policy_leverage(es, mm, buffer, cap):
    """Leg leverage L = min(cap, 1 / (ES + mm + buffer)): the leg survives an ES-sized adverse move with `buffer` to
    spare (margin 1/L >= ES + mm + buffer)."""
    return np.minimum(cap, 1.0 / (np.asarray(es, float) + mm + buffer))


def pair_notional(stake, lev_long, lev_short):
    """Notional per leg N and collateral split (C_long, C_short) of a hedged pair whose legs run at the given
    leverages and use the whole stake: N / L_long + N / L_short = stake. Effective leverage 2 N / stake."""
    n = stake / (1.0 / lev_long + 1.0 / lev_short)
    return n, n / lev_long, n / lev_short


# ---- allocator hook --------------------------------------------------------------------------------------------------

def allocator_basket(x_grid, freq_down, freq_up, days, events=1, x_min=0.15):
    """Allocator hook: the tail keys of the `basket` dict lab.allocator.scenario_base() reads ('events', 'days',
    'alpha', 'down', 'up'), fitted to the conditional model's average daily exceedance frequencies instead of R602's
    liquidation counts. The allocator's tail is P(X >= x) = p0 (x / x0)^-alpha per day with p0 = (events + 0.5)/days
    (its posterior-mean rate), so ln f = ln p0 + alpha ln x0 - alpha ln x on the grid points x >= x_min (the moves
    that liquidate at 1-3x). Each side's slope is fitted by least squares; the allocator takes one alpha, so the
    smaller (heavier-tailed) one is used for both sides, and x0_side = exp(mean(ln x) + (mean(ln f) - ln p0) / alpha).
    x_grid: adverse moves (fractions); freq_*: mean over days of P_t(X > x) under the conditional model, per side.
    The caller keeps its crash keys ('crash_down', 'crash_up'). lab.allocator is unchanged by this function."""
    p0 = (events + 0.5) / days
    x = np.asarray(x_grid, float)
    parts, slopes = {}, {}
    for side, f in (("down", freq_down), ("up", freq_up)):
        f = np.asarray(f, float)
        ok = (x >= x_min) & (f > 0)
        if ok.sum() < 2:
            raise ValueError(f"need two positive frequencies at x >= {x_min} on the {side} side")
        a, b = np.log(x[ok]), np.log(f[ok])
        parts[side] = (a, b)
        slopes[side] = float(-np.polyfit(a, b, 1)[0])
    alpha = min(slopes.values())
    out = {"events": events, "days": days, "alpha": float(alpha), "alpha_by_side": slopes}
    for side, (a, b) in parts.items():
        out[side] = float(math.exp(a.mean() + (b.mean() - math.log(p0)) / alpha))
    return out
