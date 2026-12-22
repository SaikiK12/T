"""Power, minimum detectable effect (MDE) and sample size for a day-clustered mean with autocorrelation.

Model. One value per cluster (a calendar day, a week or an event) x_1..x_n with mean mu, sd sigma and lag-k
autocorrelation r_k. The variance of the sample mean is sigma^2 / n * D, where D is the design effect:
- AR(1) with coefficient phi, exact at finite n: D_n = 1 + 2 * sum_{k=1}^{n-1} (1 - k/n) phi^k;
  its limit is (1 + phi) / (1 - phi).
- Newey-West (Bartlett) with lag L: D = 1 + 2 * sum_{k=1}^{L} (1 - k/(L+1)) r_k. This is the population value of the
  variance a lane's NW t divides by; with AR(1) autocorrelations r_k = phi^k.

The statistic t = mean / (sigma * sqrt(D / n)) is treated as normal with unit variance and non-centrality
lam = mu * sqrt(n / D) / sigma (the expected t). Small-sample Student-t effects and the bias of an estimated HAC
variance are ignored unless `df` is given, which swaps the normal critical value for a Student-t one.
- one-sided, threshold c: power = Phi(lam - c)
- two-sided, threshold c: power = Phi(lam - c) + Phi(-lam - c)
- MDE at power 1 - beta (one-sided): (c + z_{1-beta}) * sigma * sqrt(D / n)

A lane whose rule is "t >= c" passes `crit=c` instead of alpha.

The sequential boundary is the one `lab.anytime.monitor` uses (AHAC normal mixture, threshold E >= 40, burn-in 30
days, rho tuned to cross earliest at day 90). This module only re-expresses it in t units and simulates it; the
mixture, the tuning and the long-run sd come from `lab.anytime` itself.
"""
import math
from statistics import NormalDist

import numpy as np

from . import anytime

_N = NormalDist()


def z(p):
    """Standard normal quantile."""
    return _N.inv_cdf(p)


def cdf(x):
    """Standard normal cdf."""
    return _N.cdf(x)


def t_quantile(p, df):
    """Student-t quantile by the Cornish-Fisher expansion (error below 0.01 for df >= 5 and p <= 0.995)."""
    if df is None or df == math.inf:
        return z(p)
    q = z(p)
    g1 = (q ** 3 + q) / 4
    g2 = (5 * q ** 5 + 16 * q ** 3 + 3 * q) / 96
    g3 = (3 * q ** 7 + 19 * q ** 5 + 17 * q ** 3 - 15 * q) / 384
    g4 = (79 * q ** 9 + 776 * q ** 7 + 1482 * q ** 5 - 1920 * q ** 3 - 945 * q) / 92160
    return q + g1 / df + g2 / df ** 2 + g3 / df ** 3 + g4 / df ** 4


def critical(alpha=0.05, sided=1, crit=None, df=None):
    """The rule's threshold on t: `crit` if given, else the one- or two-sided normal (or Student-t) quantile."""
    if crit is not None:
        return float(crit)
    if sided not in (1, 2):
        raise ValueError("sided must be 1 or 2")
    return t_quantile(1 - alpha / sided, df)


def ar1_design_effect(phi, n=None):
    """Variance inflation of a mean of n AR(1) values (exact finite n), or its limit (1 + phi)/(1 - phi)."""
    if not -1 < phi < 1:
        raise ValueError("phi must be in (-1, 1)")
    if n is None:
        return (1 + phi) / (1 - phi)
    n = int(n)
    if n < 1:
        raise ValueError("n must be >= 1")
    k = np.arange(1, n)
    return float(1 + 2 * np.sum((1 - k / n) * phi ** k))


def nw_design_effect(rho, lag):
    """Population Newey-West (Bartlett) variance inflation at lag L. `rho` is an AR(1) coefficient (r_k = rho^k)
    or a sequence of autocorrelations r_1, r_2, ... (at least `lag` of them)."""
    lag = int(lag)
    if lag < 0:
        raise ValueError("lag must be >= 0")
    if np.ndim(rho) == 0:
        r = float(rho) ** np.arange(1, lag + 1)
    else:
        r = np.asarray(rho, float)[:lag]
        if len(r) < lag:
            raise ValueError("need at least `lag` autocorrelations")
    w = 1 - np.arange(1, lag + 1) / (lag + 1)
    return float(1 + 2 * np.sum(w * r))


def acf(x, nlags):
    """Sample autocorrelations r_1..r_nlags of x (biased estimator, as in Newey-West)."""
    x = np.asarray(x, float)
    d = x - x.mean()
    v = float(d @ d)
    if v == 0:
        return np.zeros(nlags)
    return np.array([float(d[k:] @ d[:-k]) / v for k in range(1, nlags + 1)])


def se_mean(sigma, n, deff=1.0):
    return sigma * math.sqrt(deff / n)


def expected_t(effect, sigma, n, deff=1.0):
    """The expected t (non-centrality) of the mean at n clusters."""
    if n <= 0:
        return 0.0
    return effect / se_mean(sigma, n, deff)


def power(effect, sigma, n, deff=1.0, alpha=0.05, sided=1, crit=None, df=None):
    """Chance that the rule's t clears its threshold at n clusters when the true mean is `effect`."""
    if n <= 0:
        return 0.0
    c = critical(alpha, sided, crit, df)
    lam = expected_t(effect, sigma, n, deff)
    p = cdf(lam - c)
    if sided == 2:
        p += cdf(-lam - c)
    return p


def mde(sigma, n, deff=1.0, alpha=0.05, target=0.8, sided=1, crit=None, df=None):
    """Smallest true mean detected with probability `target` at n clusters (in the units of sigma)."""
    if n <= 0:
        return math.inf
    c = critical(alpha, sided, crit, df)
    if sided == 1:
        return (c + z(target)) * se_mean(sigma, n, deff)
    # two-sided: solve Phi(l - c) + Phi(-l - c) = target for l >= 0 (the second term is tiny but kept)
    lo, hi = 0.0, c + z(target) + 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if cdf(mid - c) + cdf(-mid - c) < target:
            lo = mid
        else:
            hi = mid
    return hi * se_mean(sigma, n, deff)


def sample_size(effect, sigma, deff=1.0, alpha=0.05, target=0.8, sided=1, crit=None, phi=None, df=None):
    """Clusters needed for power `target` at `effect`. With `phi` the exact finite-n AR(1) design effect is used
    (it depends on n, so the answer is found by search); otherwise `deff` is a constant. Returns math.inf for a
    non-positive effect."""
    if effect <= 0:
        return math.inf
    c = critical(alpha, sided, crit, df)
    k = c + z(target)
    if sided == 2:
        k = mde(1.0, 1, 1.0, alpha, target, 2, crit, df)
    if phi is None:
        return int(math.ceil((k * sigma / effect) ** 2 * deff - 1e-9))
    n = 1
    hi = int(math.ceil((k * sigma / effect) ** 2 * max(ar1_design_effect(phi), 1.0))) + 2
    # power is monotone in n here for phi >= 0; for phi < 0 search the whole range
    for n in range(1, max(hi, 2) * 4):
        if k * se_mean(sigma, n, ar1_design_effect(phi, n)) <= effect:
            return n
    return math.inf


# ---- sequential (anytime-valid) monitoring, consistent with lab.anytime --------------------------------------

def anytime_boundary(ns, tstar=anytime.DEFAULT["tstar"], alpha=anytime.DEFAULT["alpha"],
                     threshold=anytime.DEFAULT["threshold"], rho=None):
    """The t value (S_n / (sigma_LR * sqrt(n))) at which lab.anytime's e-process first reaches `threshold` on day n.

    s = S_n / sigma_LR is the standardized sum `anytime.monitor` uses, so the boundary in t units is s*(n)/sqrt(n).
    Returns an array over `ns` (burn-in is not applied here; days before it have no e-value in the monitor)."""
    if rho is None:
        rho, _ = anytime.tune_rho(tstar, alpha)
    out = []
    target = math.log(threshold)
    for n in np.atleast_1d(ns):
        lo, hi = 0.0, 10.0 * math.sqrt(float(n)) + 60.0     # s* grows like sqrt(n log n); keep it bracketed
        for _ in range(80):
            mid = (lo + hi) / 2
            if anytime.halfnormal_log_e([mid], float(n), rho)[0] >= target:
                hi = mid
            else:
                lo = mid
        out.append(hi / math.sqrt(n))
    return np.array(out)


def anytime_median_day(effect, sigma_lr, horizon=1095, burn=anytime.DEFAULT["burn"], **kw):
    """First day n >= burn at which the expected t, effect*sqrt(n)/sigma_lr, reaches the anytime boundary: the day a
    path with no noise would cross. Noisy paths cross earlier more often than later, so this is a conservative
    (late) stand-in for the median crossing day; `crossing_table` gives the simulated one. `sigma_lr` is the long-run
    sd (sigma * sqrt(D)). Returns None when it does not happen within `horizon` days."""
    if effect <= 0:
        return None
    ns = np.arange(burn, horizon + 1)
    b = anytime_boundary(ns, **kw)
    hit = np.nonzero(effect * np.sqrt(ns) / sigma_lr >= b)[0]
    return int(ns[hit[0]]) if len(hit) else None


def simulate_anytime(paths, burn=anytime.DEFAULT["burn"], threshold=anytime.DEFAULT["threshold"],
                     tstar=anytime.DEFAULT["tstar"], alpha=anytime.DEFAULT["alpha"]):
    """First crossing day (1-based, or None) of lab.anytime's monitor on each row of `paths`.

    Same rule as anytime.monitor, with rho tuned once instead of once per path (the tuning is deterministic), using
    anytime.long_run_sd and anytime.halfnormal_log_e."""
    rho, _ = anytime.tune_rho(tstar, alpha)
    out = []
    target = math.log(threshold)
    for x in np.atleast_2d(np.asarray(paths, float)):
        first = None
        csum = np.cumsum(x)
        for n in range(burn, len(x) + 1):
            s = float(csum[n - 1]) / anytime.long_run_sd(x[:n])
            if float(anytime.halfnormal_log_e([s], n, rho)[0]) >= target:
                first = n
                break
        out.append(first)
    return out


def crossing_table(thetas, horizon=730, n_paths=200, seed=0, **kw):
    """Simulated crossing behaviour of lab.anytime's monitor on i.i.d. normal paths, by standardized drift
    theta = mu / sigma_lr (the monitor divides by the long-run sd, so theta is the quantity that matters).

    Returns {theta: (median first-crossing day or None, cumulative crossing share by day 1..horizon as an array)}."""
    out = {}
    for i, th in enumerate(thetas):
        x = ar1_paths(n_paths, horizon, float(th), 1.0, 0.0, seed=seed + i)
        first = simulate_anytime(x, **kw)
        days = np.array([f if f is not None else horizon + 1 for f in first])
        cum = np.array([np.mean(days <= d) for d in range(1, horizon + 1)])
        med = int(np.median(days)) if np.mean(days <= horizon) >= 0.5 else None
        out[float(th)] = (med, cum)
    return out


def table_lookup(table, theta, n):
    """(median day, crossing share by day n) for drift theta, interpolated in log theta from `crossing_table`.
    Below the smallest tabulated theta the share is reported as 0 and the median as None (beyond the horizon)."""
    keys = sorted(table)
    if theta < keys[0]:
        return None, 0.0
    theta = min(theta, keys[-1])
    j = int(np.searchsorted(keys, theta))
    lo, hi = keys[max(j - 1, 0)], keys[min(j, len(keys) - 1)]
    w = 0.0 if hi == lo else (math.log(theta) - math.log(lo)) / (math.log(hi) - math.log(lo))
    horizon = len(table[lo][1])
    k = int(min(max(n, 1), horizon)) - 1
    share = (1 - w) * table[lo][1][k] + w * table[hi][1][k]
    mlo, mhi = table[lo][0], table[hi][0]
    if mlo is None and mhi is None:
        med = None
    elif mlo is None or mhi is None:
        med = mhi if w >= 0.5 else mlo
    else:
        med = int(round(math.exp((1 - w) * math.log(mlo) + w * math.log(mhi))))
    return med, float(share)


def ar1_paths(n_paths, n_days, mu, sigma, phi=0.0, seed=0):
    """Gaussian AR(1) paths with marginal sd sigma and mean mu (stationary start)."""
    rng = np.random.default_rng(seed)
    e = rng.standard_normal((n_paths, n_days)) * sigma * math.sqrt(1 - phi * phi)
    x = np.empty_like(e)
    x[:, 0] = rng.standard_normal(n_paths) * sigma
    for t in range(1, n_days):
        x[:, t] = phi * x[:, t - 1] + e[:, t]
    return x + mu


def n_at(date_ordinal, start_ordinal, per_day):
    """Expected clusters observed between two dates (proleptic ordinals) at `per_day` clusters a calendar day."""
    return max(0.0, (date_ordinal - start_ordinal) * per_day)
