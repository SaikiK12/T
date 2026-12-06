"""Evidence speed: pure functions that say how many days a daily series needs before a one-sided test of its mean can
decide, and how to need fewer without raising the false-positive rate. No data access: every input is an array or a
number the caller passes in. Written for docs/reviews/room_20261206/evidence_speed.md (axis C); validated by
tests/test_evidence.py.

Setting. A daily series x_1, x_2, ... has mean mu and (long-run) sd sigma. H0: mu <= 0. The standardized statistic after
n days is z_n = S_n / (sigma sqrt n). Under a true mean mu, E[z_n] = (mu / sigma) sqrt n, so a fixed look at z = 2 needs
n = 4 sigma^2 / mu^2 days (`days_to_t`; the DIRECTION.md table: Sharpe 1 a year is 1,460 days).

What is here, and what the lab already had:
- `lab.anytime` (R512): the HAC half-normal mixture monitor, one tuned rho, a Newey-West sigma. Here: the same mixture
  as a vectorised, invertible boundary (`mixture_z_boundary`), a two-sided Gaussian-mixture confidence sequence, the
  Howard et al. (2021) stitched boundary, and a betting confidence sequence (Waudby-Smith and Ramdas 2024). The
  bounded betting e-process of M479 / R489 lives on the unmerged branch `origin/m479-anytime-monitor`
  (`lab/sequential.py`); `betting_e_process` here is a vectorised version for simulation and for confidence sequences.
- Group-sequential boundaries (Lan and DeMets 1983 spending, Wang-Tsiatis classics), computed by numerical integration
  of the canonical joint distribution, with a Monte Carlo check of the alpha spent (`gs_alpha_spent_mc`).
- Expected days to a decision under a true effect: fixed looks, group sequential, always-valid, pooled sleeves.
- Variance reduction: CUPED / control variate, post-stratification, pooling of sleeves, effective sample sizes.

Validity, stated once. Boundaries on the z scale are exact for a Gaussian walk with known sigma. With a plug-in sigma
(Newey-West) they are asymptotic: the lab's own simulations put the size of such rules at 2-4% for a nominal 2.5%
(`lab/anytime.py`). The betting functions are exact for any distribution on [lo, hi] under the conditional null.
Nothing here changes a frozen lane's rule: the frozen lanes keep theirs.
"""
import math

import numpy as np
from scipy import optimize, special, stats

__all__ = [
    "days_to_t", "days_for_power", "required_mean",
    "log_phi", "mixture_log_e", "mixture_z_boundary", "tune_mixture_rho", "mixture_e_process",
    "gaussian_mixture_cs", "tune_gaussian_mixture_rho", "stitched_z_boundary",
    "betting_e_process", "betting_confidence_sequence",
    "spending_fraction", "gs_boundaries", "gs_stop_probs", "gs_alpha_spent_mc", "gs_operating",
    "simulate_sequential", "p_pass_by", "day_of_power", "wald_sprt_asn", "anytime_vs_fixed",
    "pool_sleeves", "k_eff_common_rho", "k_eff_corr", "pooled_days_to_t",
    "cuped_theta", "cuped_adjust", "cuped_variance_ratio", "cuped_ess",
    "ess_ar1", "ess_autocorr", "stratified_mean",
    "normal_posterior", "predictive_pass_prob", "shrink_prior_from_ratios",
    "compare_methods", "FROZEN_DESIGNS", "frozen_design_inputs",
]

_INF = float("inf")


# ---------------------------------------------------------------------------------------------------------------------
# 0. Fixed-sample arithmetic
# ---------------------------------------------------------------------------------------------------------------------
def _check_alpha(alpha):
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha must be in (0, 1)")


def days_to_t(mu, sd, t=2.0):
    """Days for the expected z to reach t: (t sd / mu)^2. Infinite when mu <= 0."""
    if sd <= 0:
        raise ValueError("sd must be positive")
    return float("inf") if mu <= 0 else (t * sd / mu) ** 2


def days_for_power(mu, sd, alpha=0.025, power=0.8):
    """Days of a one-sided fixed test at level alpha with the given power: ((z_alpha + z_power) sd / mu)^2."""
    _check_alpha(alpha)
    if not (0.0 < power < 1.0):
        raise ValueError("power must be in (0, 1)")
    if mu <= 0:
        return float("inf")
    return ((stats.norm.isf(alpha) + stats.norm.ppf(power)) * sd / mu) ** 2


def required_mean(n, sd, alpha=0.025, power=0.8):
    """Smallest true daily mean a fixed one-sided test of n days detects with the given power."""
    _check_alpha(alpha)
    return (stats.norm.isf(alpha) + stats.norm.ppf(power)) * sd / math.sqrt(n)


# ---------------------------------------------------------------------------------------------------------------------
# 1. Always-valid inference for a mean: mixture, stitched, betting
# ---------------------------------------------------------------------------------------------------------------------
def log_phi(z):
    """log of the standard normal cdf, elementwise, stable in the lower tail."""
    return special.log_ndtr(np.asarray(z, float))


def mixture_log_e(s, n, rho):
    """log E_n of the one-sided half-normal mixture over drift lambda >= 0 (mixing sd rho), at standardized sum
    s = S_n / sigma after n days. The same closed form as `lab.anytime.halfnormal_log_e`, without its python loop.
    E_n is a nonnegative supermartingale with E_0 = 1 for a sub-Gaussian(sigma) increment with mean <= 0, so
    P(exists n: E_n >= 1/alpha) <= alpha (Ville's inequality)."""
    s = np.asarray(s, float)
    n = np.asarray(n, float)
    a = 1.0 + rho * rho * n
    return math.log(2.0) - 0.5 * np.log(a) + rho * rho * s * s / (2.0 * a) + log_phi(rho * s / np.sqrt(a))


def mixture_z_boundary(n, alpha, rho):
    """z-scale boundary b_n = S_n / (sigma sqrt n) at which E_n reaches 1/alpha. Vectorised over n. Reject when
    z_n >= b_n at any day."""
    _check_alpha(alpha)
    n = np.atleast_1d(np.asarray(n, float))
    lo = np.zeros_like(n)
    hi = np.full_like(n, 60.0)
    target = math.log(1.0 / alpha)
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        ok = mixture_log_e(mid * np.sqrt(n), n, rho) >= target
        hi = np.where(ok, mid, hi)
        lo = np.where(ok, lo, mid)
    return hi


def tune_mixture_rho(n_opt, alpha):
    """rho that minimises the boundary at day n_opt (the day the monitor is meant to be sharpest)."""
    _check_alpha(alpha)
    res = optimize.minimize_scalar(lambda lr: float(mixture_z_boundary([n_opt], alpha, math.exp(lr))[0]),
                                   bounds=(math.log(1e-3), math.log(5.0)), method="bounded",
                                   options={"xatol": 1e-6})
    return float(math.exp(res.x))


def mixture_e_process(x, sigma, rho):
    """log E_n along the last axis of x (1-D series or paths x days), for known or pre-registered sigma."""
    x = np.asarray(x, float)
    s = np.cumsum(x, axis=-1) / sigma
    n = np.arange(1, x.shape[-1] + 1, dtype=float)
    return mixture_log_e(s, n, rho)


def tune_gaussian_mixture_rho(n_opt, alpha):
    """Howard et al. (2021) rho for the two-sided Gaussian mixture, tuned for n_opt (variance units of sigma^2)."""
    _check_alpha(alpha)
    a = -2.0 * math.log(alpha)
    return math.sqrt((a + math.log(a + 1.0)) / n_opt)


def gaussian_mixture_cs(x, sigma, alpha, rho, intersect=True):
    """Two-sided (1 - alpha) confidence sequence for the mean of a sub-Gaussian(sigma) series, from the full normal
    mixture martingale M_n(mu) = (1 + rho^2 n)^(-1/2) exp(rho^2 s^2 / (2 (1 + rho^2 n))), s = (S_n - n mu) / sigma:
    M_n < 1/alpha  <=>  |S_n - n mu| < sigma sqrt((n + rho^-2)(log(1 + rho^2 n) + 2 log(1/alpha))).
    P(exists n: mu outside CI_n) <= alpha. `intersect` takes running max of lower and min of upper ends (still valid:
    the guarantee is simultaneous in n). Returns (lower, upper) arrays along the last axis."""
    _check_alpha(alpha)
    x = np.asarray(x, float)
    n = np.arange(1, x.shape[-1] + 1, dtype=float)
    mean = np.cumsum(x, axis=-1) / n
    rad = sigma / n * np.sqrt((n + rho ** -2) * (np.log1p(rho * rho * n) + 2.0 * math.log(1.0 / alpha)))
    lo, hi = mean - rad, mean + rad
    if intersect:
        lo = np.maximum.accumulate(lo, axis=-1)
        hi = np.minimum.accumulate(hi, axis=-1)
    return lo, hi


def stitched_z_boundary(n, alpha):
    """Howard, Ramdas, McAuliffe and Sekhon (2021, eq. 8), one-sided, for a 1-sub-Gaussian increment sequence:
    P(exists t >= 1: S_t >= 1.7 sqrt(t (loglog(2t) + 0.72 log(5.2/alpha)))) <= alpha. Returned on the z scale
    (S_t / (sigma sqrt t)). Nonparametric and nonasymptotic, and loose: it is about 1.4 times a fixed-sample bar."""
    _check_alpha(alpha)
    n = np.asarray(n, float)
    if np.any(n < 1):
        raise ValueError("the stitched boundary is stated for t >= 1")
    return 1.7 * np.sqrt(np.log(np.log(2.0 * n)) + 0.72 * math.log(5.2 / alpha))


def _bet_factors(u, m, c, alpha, side, lambdas):
    """Per-step (1 + lambda (u - m)) or (1 - lambda (u - m)) for bets on [0, 1]-scaled data u (paths x days)."""
    t = np.arange(1, u.shape[-1] + 1, dtype=float)
    if lambdas is None:
        mu_hat = (0.5 + np.cumsum(u, axis=-1)) / (t + 1.0)
        s2 = (0.25 + np.cumsum((u - mu_hat) ** 2, axis=-1)) / (t + 1.0)
        s2_prev = np.concatenate([np.full(u.shape[:-1] + (1,), 0.25), s2[..., :-1]], axis=-1)   # predictable
        lam = np.sqrt(2.0 * math.log(2.0 / alpha) / (s2_prev * t * np.log1p(t)))
        cap = c / m if side == "upper" else c / (1.0 - m)
        lam = np.minimum(lam, cap)
    else:
        lam = np.asarray(lambdas, float)
    sign = 1.0 if side == "upper" else -1.0
    return 1.0 + sign * lam * (u - m)


def betting_e_process(x, m0, lo, hi, *, alpha=0.05, side="upper", c=0.5, lambdas=None):
    """log capital of the predictable plug-in betting process (Waudby-Smith and Ramdas 2024, PrPl-EB) for
    H0: mean <= m0 (side 'upper', bets that the mean is above m0) or mean >= m0 (side 'lower'), for observations in
    [lo, hi]. x is a series or paths x days. Valid for any distribution on [lo, hi] under the conditional null:
    K_t is a nonnegative supermartingale, so P(exists t: K_t >= 1/alpha) <= alpha. `lambdas` replaces the default bets;
    they must be predictable (a function of earlier days only) and keep 1 + lambda (u - m) positive. An observation
    outside [lo, hi] raises: fix the bound, do not clip."""
    _check_alpha(alpha)
    if not lo < hi:
        raise ValueError("need lo < hi")
    if not lo < m0 < hi:
        raise ValueError("m0 must lie strictly inside (lo, hi)")
    if side not in ("upper", "lower"):
        raise ValueError("side must be 'upper' or 'lower'")
    x = np.asarray(x, float)
    if np.any((x < lo) | (x > hi)):
        raise ValueError("an observation lies outside [lo, hi]")
    u = (x - lo) / (hi - lo)
    m = (m0 - lo) / (hi - lo)
    f = _bet_factors(u, m, c, alpha, side, lambdas)
    if np.any(f <= 0):
        raise ValueError("a bet makes the capital nonpositive")
    return np.cumsum(np.log(f), axis=-1)


def betting_confidence_sequence(x, lo, hi, *, alpha=0.05, c=0.5, grid=401, theta=0.5):
    """Time-uniform (1 - alpha) confidence sequence for the mean of a 1-D series in [lo, hi]: the set of m for which
    max(theta K+(m), (1 - theta) K-(m)) < 1/alpha (Waudby-Smith and Ramdas 2024, hedged capital). The ends are
    rounded outward to the m grid, so coverage is not lost to the grid. Returns (lower, upper) in the units of x; nan
    on a day when no grid point survives (the grid is coarser than the interval: raise `grid`). The e-process at a
    single m0 (`betting_e_process`) has no grid and is the test to use for H0: mean <= 0. Cost: len(x) * grid."""
    _check_alpha(alpha)
    x = np.asarray(x, float)
    if x.ndim != 1:
        raise ValueError("a 1-D series is required")
    if np.any((x < lo) | (x > hi)):
        raise ValueError("an observation lies outside [lo, hi]")
    u = (x - lo) / (hi - lo)
    ms = np.linspace(0.0, 1.0, grid + 2)[1:-1]
    T = len(u)
    outside_log = math.log(1.0 / alpha)
    lo_idx = np.full(T, -1, int)
    hi_idx = np.full(T, -1, int)
    keep = np.zeros((T, grid), bool)
    for j, m in enumerate(ms):
        lp = np.cumsum(np.log(_bet_factors(u, m, c, alpha, "upper", None)))
        lm = np.cumsum(np.log(_bet_factors(u, m, c, alpha, "lower", None)))
        stat = np.maximum(math.log(theta) + lp, math.log(1.0 - theta) + lm)
        keep[:, j] = stat < outside_log
    grid_pos = np.concatenate([[0.0], ms, [1.0]])
    for t in range(T):
        idx = np.flatnonzero(keep[t])
        if len(idx):
            lo_idx[t] = idx[0]            # index into grid_pos is idx + 1; one step outward is idx
            hi_idx[t] = idx[-1] + 2
    lower = np.where(lo_idx >= 0, lo + (hi - lo) * grid_pos[np.maximum(lo_idx, 0)], np.nan)
    upper = np.where(hi_idx >= 0, lo + (hi - lo) * grid_pos[np.maximum(hi_idx, 0)], np.nan)
    return lower, upper


# ---------------------------------------------------------------------------------------------------------------------
# 2. Group-sequential boundaries (one-sided), by numerical integration of the canonical joint distribution
# ---------------------------------------------------------------------------------------------------------------------
def spending_fraction(t, alpha, kind="obf", gamma=None):
    """Cumulative alpha spent at information fraction t, alpha the one-sided total.
    'obf': Lan-DeMets O'Brien-Fleming type as in gsDesign / rpact, 2 (1 - Phi(z_{alpha/2} / sqrt t)).
    For three equal looks at alpha = 0.025 it gives the published 3.710 / 2.511 / 1.993 (the classical
    Wang-Tsiatis OBF, `gs_boundaries(kind="wt_obf")`, gives 3.471 / 2.454 / 2.004).
    'pocock': alpha ln(1 + (e - 1) t). 'hsd': Hwang-Shih-DeCani, gamma required. 'linear': alpha t.
    Total spent at t = 1 is alpha for each."""
    _check_alpha(alpha)
    t = np.clip(np.asarray(t, float), 0.0, 1.0)
    if kind == "obf":
        z = stats.norm.isf(alpha / 2.0)
        return np.where(t > 0, 2.0 * stats.norm.sf(z / np.sqrt(np.maximum(t, 1e-300))), 0.0)
    if kind == "pocock":
        return alpha * np.log1p((math.e - 1.0) * t)
    if kind == "hsd":
        if gamma is None:
            raise ValueError("hsd needs gamma")
        return alpha * t if gamma == 0 else alpha * (1.0 - np.exp(-gamma * t)) / (1.0 - math.exp(-gamma))
    if kind == "linear":
        return alpha * t
    raise ValueError(f"unknown spending kind {kind!r}")


def _trap_weights(x):
    w = np.full(len(x), x[1] - x[0])
    w[0] *= 0.5
    w[-1] *= 0.5
    return w


def _grid_ends(t, eta, lb, ub):
    """Ends of the integration grid for B(t) on the continuation region (lb, ub). An infinite end is placed 10 sd from
    the drifted mean, and at least 10 sd from the finite end, so a large drift leaves a thin, nearly empty region."""
    sq = math.sqrt(t)
    if np.isfinite(lb) and np.isfinite(ub):
        if not lb < ub:
            raise ValueError("a lower stopping bound is not below the upper one")
        return lb, ub
    if np.isfinite(ub):
        return min(eta * t - 10.0 * sq, ub - 10.0 * sq), ub
    if np.isfinite(lb):
        return lb, max(eta * t + 10.0 * sq, lb + 10.0 * sq)
    return eta * t - 10.0 * sq, eta * t + 10.0 * sq


def _gs_state(t1, eta, lb, ub, grid):
    """Density of B(t1) (Brownian motion with drift eta) on the continuation interval, as weights * density."""
    lo, hi = _grid_ends(t1, eta, lb, ub)
    x = np.linspace(lo, hi, grid)
    f = stats.norm.pdf((x - eta * t1) / math.sqrt(t1)) / math.sqrt(t1)
    p_up = float(stats.norm.sf((ub - eta * t1) / math.sqrt(t1))) if np.isfinite(ub) else 0.0
    p_lo = float(stats.norm.cdf((lb - eta * t1) / math.sqrt(t1))) if np.isfinite(lb) else 0.0
    return x, _trap_weights(x) * f, p_up, p_lo


def _gs_tail(wf, x, dt, eta, bound, up=True):
    z = (bound - x - eta * dt) / math.sqrt(dt)
    return float(np.sum(wf * (stats.norm.sf(z) if up else stats.norm.cdf(z))))


def _gs_step(x, wf, tprev, tk, eta, lb, ub, grid):
    dt = tk - tprev
    p_up = _gs_tail(wf, x, dt, eta, ub, True) if np.isfinite(ub) else 0.0
    p_lo = _gs_tail(wf, x, dt, eta, lb, False) if np.isfinite(lb) else 0.0
    lo, hi = _grid_ends(tk, eta, lb, ub)
    x2 = np.linspace(lo, hi, grid)
    kern = stats.norm.pdf((x2[:, None] - x[None, :] - eta * dt) / math.sqrt(dt)) / math.sqrt(dt)
    return x2, _trap_weights(x2) * (kern @ wf), p_up, p_lo


def gs_stop_probs(upper, info, drift=0.0, lower=None, grid=1201):
    """Probability of first crossing the upper and the lower bound at each look.

    upper: z-scale efficacy bounds per look (inf = no efficacy test at that look). lower: z-scale stopping bounds
    (stop for futility when z <= lower; -inf or None = none), binding. info: increasing information fractions
    t_k = n_k / n_K in (0, 1], the last equal to 1. drift: E[z] at the last look, (mu / sd) sqrt(n_K). Returns
    (p_up, p_lo), arrays over the looks; whatever mass is left continues past the last look without crossing."""
    t = np.asarray(info, float)
    up = np.asarray(upper, float)
    lw = np.full(len(t), -_INF) if lower is None else np.asarray(lower, float)
    if not (len(t) == len(up) == len(lw)) or np.any(np.diff(t) <= 0) or t[0] <= 0 or abs(t[-1] - 1.0) > 1e-12:
        raise ValueError("info must increase to 1 and match upper and lower")
    sq = np.sqrt(t)
    ub, lb = up * sq, lw * sq
    p_up = np.zeros(len(t))
    p_lo = np.zeros(len(t))
    x, wf, p_up[0], p_lo[0] = _gs_state(t[0], drift, lb[0], ub[0], grid)
    for k in range(1, len(t)):
        x, wf, p_up[k], p_lo[k] = _gs_step(x, wf, t[k - 1], t[k], drift, lb[k], ub[k], grid)
    return p_up, p_lo


def _gs_total(upper, info, grid):
    return float(np.sum(gs_stop_probs(upper, info, 0.0, None, grid)[0]))


def gs_boundaries(info, alpha, kind="obf", gamma=None, grid=1201):
    """One-sided efficacy bounds (z scale) at the information fractions `info`, total type-I error alpha under H0.

    kind: 'obf' / 'pocock' / 'hsd' / 'linear' are Lan-DeMets spending functions (the bound at look k spends the
    increment of the spending function; valid for looks not fixed in advance as long as the spending is);
    'wt_obf' (z_k = c / sqrt(t_k)) and 'wt_pocock' (z_k = c, flat) are the classical constant-shape boundaries of
    O'Brien-Fleming and Pocock for the given looks. Returns a dict with upper, info, spent (increments), cum_spent."""
    _check_alpha(alpha)
    t = np.asarray(info, float)
    if np.any(np.diff(t) <= 0) or t[0] <= 0 or abs(t[-1] - 1.0) > 1e-12:
        raise ValueError("info must increase to 1")
    if kind in ("wt_obf", "wt_pocock"):
        delta = 0.0 if kind == "wt_obf" else 0.5
        shape = t ** (delta - 0.5)
        g = min(grid, 801)
        c = optimize.brentq(lambda c_: _gs_total(c_ * shape, t, g) - alpha, 0.5, 8.0, xtol=1e-9)
        upper = c * shape
        cum = np.cumsum(gs_stop_probs(upper, t, 0.0, None, grid)[0])
        return {"upper": upper, "info": t, "spent": np.diff(np.r_[0.0, cum]), "cum_spent": cum, "c": c}
    cum_target = spending_fraction(t, alpha, kind, gamma)
    inc = np.diff(np.r_[0.0, cum_target])
    upper = np.zeros(len(t))
    sq = np.sqrt(t)
    upper[0] = float(stats.norm.isf(inc[0])) if inc[0] > 0 else _INF
    x = wf = None
    if np.isfinite(upper[0]):
        x, wf, _, _ = _gs_state(t[0], 0.0, -_INF, upper[0] * sq[0], grid)
    else:
        x, wf, _, _ = _gs_state(t[0], 0.0, -_INF, _INF, grid)
    for k in range(1, len(t)):
        dt = t[k] - t[k - 1]
        if inc[k] <= 0:
            upper[k] = _INF
        else:
            f = lambda u: _gs_tail(wf, x, dt, 0.0, u * sq[k], True) - inc[k]   # noqa: E731
            upper[k] = optimize.brentq(f, 0.0, 12.0, xtol=1e-10) if f(12.0) < 0 else 12.0
        x, wf, _, _ = _gs_step(x, wf, t[k - 1], t[k], 0.0, -_INF, upper[k] * sq[k], grid)
    return {"upper": upper, "info": t, "spent": inc, "cum_spent": np.cumsum(inc)}


def gs_alpha_spent_mc(upper, info, n_sims=400_000, seed=0, drift=0.0):
    """Monte Carlo of the probability of first crossing at each look, for the canonical walk: B(t_k) built from
    independent N(drift dt, dt) increments, z_k = B(t_k)/sqrt(t_k). Checks `gs_stop_probs` and the alpha spent."""
    t = np.asarray(info, float)
    up = np.asarray(upper, float)
    rng = np.random.default_rng(seed)
    dt = np.diff(np.r_[0.0, t])
    b = np.cumsum(rng.normal(drift * dt, np.sqrt(dt), size=(n_sims, len(t))), axis=1)
    z = b / np.sqrt(t)
    crossed = z >= up
    first = np.where(crossed.any(axis=1), crossed.argmax(axis=1), -1)
    return np.array([np.mean(first == k) for k in range(len(t))])


def gs_operating(days, upper, mu, sd, lower=None, grid=1201):
    """Operating characteristics of a look schedule `days` (n_1 < ... < n_K, in days or any unit) with z bounds, for a
    true mean mu and sd per day. Returns p_pass (per look), p_stop_lower, cum_power, expected_days (the last look
    absorbs the rest), power (total P(pass)), and the drift used."""
    days = np.asarray(days, float)
    if np.any(np.diff(days) <= 0) or days[0] <= 0:
        raise ValueError("days must be positive and increasing")
    info = days / days[-1]
    drift = mu / sd * math.sqrt(days[-1])
    p_up, p_lo = gs_stop_probs(upper, info, drift, lower, grid)
    stop = p_up + p_lo
    exp_days = float(np.sum(days[:-1] * stop[:-1]) + days[-1] * (1.0 - np.sum(stop[:-1])))
    return {"p_pass": p_up, "p_stop_lower": p_lo, "cum_power": np.cumsum(p_up), "expected_days": exp_days,
            "power": float(np.sum(p_up)), "drift": drift}


# ---------------------------------------------------------------------------------------------------------------------
# 3. Expected days under a true effect, by simulation (always-valid boundaries, daily looks)
# ---------------------------------------------------------------------------------------------------------------------
def simulate_sequential(mu, sd, n_max, boundaries, *, futility=None, n_sims=20_000, seed=0, chunk=4000):
    """Common-random-numbers Monte Carlo of the standardized walk s_n = sum of N(mu/sd, 1), z_n = s_n / sqrt n.

    boundaries: dict name -> array of length n_max with the z bound for each day (inf = no test that day).
    futility: dict {day: z_thr} (1-based days): the lane stops for futility at the first such day with z_day <= z_thr.
    A path passes at the first day z_n >= bound_n if that comes before any futility stop. Returns
    dict name -> {'T': stop day (n_max when neither), 'passed': bool array}."""
    names = list(boundaries)
    bnd = {k: np.asarray(v, float) for k, v in boundaries.items()}
    for v in bnd.values():
        if v.shape != (n_max,):
            raise ValueError("each boundary must have length n_max")
    fut = sorted((futility or {}).items())
    eta = mu / sd
    rng = np.random.default_rng(seed)
    n = np.arange(1, n_max + 1, dtype=float)
    sq = np.sqrt(n)
    out = {k: {"T": [], "passed": []} for k in names}
    done = 0
    while done < n_sims:
        m = min(chunk, n_sims - done)
        s = np.cumsum(rng.normal(eta, 1.0, size=(m, n_max)), axis=1)
        z = s / sq
        tf = np.full(m, n_max + 1)
        for day, thr in reversed(fut):
            tf = np.where(z[:, day - 1] <= thr, day, tf)
        for k in names:
            cr = z >= bnd[k]
            tc = np.where(cr.any(axis=1), cr.argmax(axis=1) + 1, n_max + 1)
            passed = tc < tf
            stop = np.where(passed, tc, np.where(tf <= n_max, tf, n_max))
            out[k]["T"].append(stop)
            out[k]["passed"].append(passed)
        done += m
    return {k: {"T": np.concatenate(v["T"]), "passed": np.concatenate(v["passed"])} for k, v in out.items()}


def p_pass_by(sim, day):
    """P(pass at or before `day`) from a `simulate_sequential` entry."""
    return float(np.mean(sim["passed"] & (sim["T"] <= day)))


def day_of_power(sim, q, n_max):
    """Smallest day by which P(pass) >= q, or nan if it is never reached by n_max."""
    t = np.sort(sim["T"][sim["passed"]])
    need = int(math.ceil(q * len(sim["T"])))
    return float(t[need - 1]) if len(t) >= need else float("nan")


def wald_sprt_asn(delta1, delta_true, alpha=0.025, beta=0.2):
    """Wald's approximation (no overshoot) to the expected number of days of the SPRT of mu = 0 against mu = delta1 sd,
    when the true mean is delta_true sd (delta in sd-per-day units). The SPRT has the smallest expected sample size at
    both hypotheses among all tests with these error rates, so it bounds what any sequential design can save at its own
    design effect. Off the design effect it can need more days than a fixed test. Wald's formula ignores the overshoot
    of the likelihood ratio past its bounds, so it understates the simulated expectation by 4-6% for delta1 = 0.1."""
    _check_alpha(alpha)
    if delta1 <= 0:
        raise ValueError("delta1 must be positive")
    a, b = math.log((1.0 - beta) / alpha), math.log(beta / (1.0 - alpha))     # accept H1 / accept H0 log bounds
    p_h1 = _sprt_p_accept_h1(delta1, delta_true, alpha, beta)
    drift = delta_true * delta1 - 0.5 * delta1 ** 2                          # E of the per-day log-likelihood ratio
    if abs(drift) < 1e-14:
        var = delta1 ** 2
        return float(-a * b / var)
    return float((p_h1 * a + (1.0 - p_h1) * b) / drift)


def _sprt_p_accept_h1(delta1, delta_true, alpha, beta):
    """Wald's operating characteristic: P(accept H1) with the exponent h solving E[exp(h * llr)] = 1."""
    a, b = math.log((1.0 - beta) / alpha), math.log(beta / (1.0 - alpha))
    h = 1.0 - 2.0 * delta_true / delta1                  # E exp(h llr) = 1 for a normal llr
    if abs(h) < 1e-12:
        return -b / (a - b)
    num = 1.0 - math.exp(h * b)
    den = math.exp(h * a) - math.exp(h * b)
    return float(num / den)


def anytime_vs_fixed(n_fixed, n_opt, alpha=0.025, power=0.8, *, effect_multiple=1.0, n_max=None, n_sims=20_000,
                     seed=0, burn=1):
    """What always-valid monitoring costs and buys, in units of the fixed test. A fixed one-sided test of n_fixed days
    has the given power at the effect delta = (z_alpha + z_power) / sqrt(n_fixed) sd per day. The mixture boundary
    (tuned at n_opt, daily looks from `burn`) is run on the same walk. Returns the power of the mixture by n_fixed, the
    median and 80th-percentile crossing days relative to n_fixed (nan when not reached by n_max), and its measured size
    by n_max under delta = 0 (below alpha: the unspent part of alpha is what the infinite horizon costs).
    `effect_multiple` m scales the true effect to m * delta; the ratios are then against the fixed test that has the
    same power at that effect, n_fixed / m^2 days. `power_by_n_fixed` is the power by the day the fixed test (the one
    with the given power at m = 1) ends."""
    n_max = n_max or int(3 * n_fixed)
    delta = effect_multiple * (stats.norm.isf(alpha) + stats.norm.ppf(power)) / math.sqrt(n_fixed)
    rho = tune_mixture_rho(n_opt, alpha)
    b = mixture_z_boundary(np.arange(1, n_max + 1), alpha, rho)
    b[: max(burn - 1, 0)] = _INF
    s1 = simulate_sequential(delta, 1.0, n_max, {"m": b}, n_sims=n_sims, seed=seed)["m"]
    s0 = simulate_sequential(0.0, 1.0, n_max, {"m": b}, n_sims=n_sims, seed=seed + 1)["m"]
    n_equiv = n_fixed / effect_multiple ** 2
    return {"power_by_n_fixed": p_pass_by(s1, int(n_fixed)), "median_ratio": day_of_power(s1, 0.5, n_max) / n_equiv,
            "p80_ratio": day_of_power(s1, 0.8, n_max) / n_equiv, "size_by_n_max": float(np.mean(s0["passed"])),
            "rho": rho, "delta": delta}


# ---------------------------------------------------------------------------------------------------------------------
# 4. Pooling sleeves
# ---------------------------------------------------------------------------------------------------------------------
def k_eff_common_rho(k, rho):
    """Effective number of independent bets of k equal-Sharpe, equal-risk sleeves with common correlation rho:
    k / (1 + (k - 1) rho). The pooled Sharpe is the single-sleeve Sharpe times sqrt(k_eff). rho = -1/(k-1) is the
    singular limit and raises."""
    den = 1.0 + (k - 1) * rho
    if den <= 0:
        raise ValueError("correlation matrix is not positive definite at this rho")
    return k / den


def k_eff_corr(corr):
    """k^2 / sum(corr): effective independent bets of k equal-Sharpe sleeves, equal-risk weights, correlation matrix."""
    r = np.asarray(corr, float)
    tot = float(r.sum())
    if tot <= 0:
        raise ValueError("sum of correlations must be positive")
    return r.shape[0] ** 2 / tot


def pool_sleeves(mu, sd, corr, weights="equal_risk"):
    """Daily mean, sd and Sharpe of a weighted pool of sleeves with daily means mu, sds sd and correlation matrix corr.
    weights: 'equal_risk' (w_i = 1/sd_i, fixed ahead of time: the test then needs no estimated weights),
    'equal' (w_i = 1), 'max_sharpe' (w = Sigma^-1 mu: an upper bound that uses the unknown means, so it is a
    planning number, not a test), or an array. The pooled z test uses the pooled series' own mean and sd."""
    mu = np.asarray(mu, float)
    sd = np.asarray(sd, float)
    corr = np.asarray(corr, float)
    cov = corr * np.outer(sd, sd)
    if isinstance(weights, str):
        if weights == "equal_risk":
            w = 1.0 / sd
        elif weights == "equal":
            w = np.ones_like(mu)
        elif weights == "max_sharpe":
            w = np.linalg.solve(cov, mu)
        else:
            raise ValueError("unknown weights")
    else:
        w = np.asarray(weights, float)
    var = float(w @ cov @ w)
    if var <= 0:
        raise ValueError("pool has no variance")
    m, s = float(w @ mu), math.sqrt(var)
    return {"mu": m, "sd": s, "sharpe_daily": m / s, "weights": w / np.sum(np.abs(w))}


def pooled_days_to_t(mu, sd, corr, t=2.0, weights="equal_risk"):
    """Days for the pooled series' expected z to reach t."""
    p = pool_sleeves(mu, sd, corr, weights)
    return days_to_t(p["mu"], p["sd"], t)


# ---------------------------------------------------------------------------------------------------------------------
# 5. Variance reduction: control variate (CUPED), stratification, effective sample size
# ---------------------------------------------------------------------------------------------------------------------
def cuped_theta(y, x):
    """OLS slope cov(x, y) / var(x); 0 when x is constant."""
    y = np.asarray(y, float)
    x = np.asarray(x, float)
    vx = float(np.var(x, ddof=1))
    return 0.0 if vx <= 0 else float(np.cov(x, y, ddof=1)[0, 1] / vx)


def cuped_adjust(y, x, x_mean, theta=None):
    """y - theta (x - x_mean). x_mean is the control's mean fixed ahead of time (0 for a hedge leg that earns nothing in
    expectation; the pre-period mean for CUPED on a covariate). If x_mean is wrong by d the adjusted mean is biased
    by +theta d. theta estimated on the same days is asymptotically right; estimate it on earlier days for an exact
    test. Returns (y_adj, theta)."""
    y = np.asarray(y, float)
    x = np.asarray(x, float)
    if y.shape != x.shape:
        raise ValueError("y and x must have the same shape")
    th = cuped_theta(y, x) if theta is None else float(theta)
    return y - th * (x - x_mean), th


def cuped_variance_ratio(rho):
    """Var(adjusted) / Var(raw) = 1 - rho^2 at the optimal theta."""
    if not -1.0 <= rho <= 1.0:
        raise ValueError("rho must be in [-1, 1]")
    return 1.0 - rho * rho


def cuped_ess(n, rho):
    """Sample size of the raw series that has the precision of n adjusted days: n / (1 - rho^2)."""
    v = cuped_variance_ratio(rho)
    return float("inf") if v == 0 else n / v


def ess_ar1(n, phi):
    """Asymptotic effective sample size of n days of an AR(1) series with coefficient phi: n (1 - phi) / (1 + phi)."""
    if not -1.0 < phi < 1.0:
        raise ValueError("phi must be in (-1, 1)")
    return n * (1.0 - phi) / (1.0 + phi)


def ess_autocorr(x, max_lag=None):
    """n / (1 + 2 sum_k (1 - k/(L+1)) rho_k): Bartlett-weighted effective sample size, the same long-run variance
    estimator as `lab.anytime.long_run_sd` (default L = floor(n^(1/3)))."""
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    v0 = float(d @ d) / n
    if v0 <= 0:
        raise ValueError("series has no variance")
    big_l = int(math.floor(n ** (1.0 / 3.0))) if max_lag is None else int(max_lag)
    s = 1.0
    for k in range(1, big_l + 1):
        s += 2.0 * (1.0 - k / (big_l + 1.0)) * float(d[k:] @ d[:-k]) / n / v0
    return n / max(s, 1e-12)


def stratified_mean(y, strata, weights):
    """Post-stratified mean with known population weights {stratum: weight} (sum 1, for example weekend 2/7,
    weekday 5/7). Returns (mean, se, variance ratio against the unstratified mean of the same y)."""
    y = np.asarray(y, float)
    strata = np.asarray(strata)
    keys = list(weights)
    if abs(sum(weights.values()) - 1.0) > 1e-9:
        raise ValueError("weights must sum to 1")
    mean = var = 0.0
    for k in keys:
        yk = y[strata == k]
        if len(yk) < 2:
            raise ValueError(f"stratum {k!r} needs at least 2 observations")
        mean += weights[k] * yk.mean()
        var += weights[k] ** 2 * yk.var(ddof=1) / len(yk)
    raw = y.var(ddof=1) / len(y)
    return float(mean), math.sqrt(var), float(var / raw)


# ---------------------------------------------------------------------------------------------------------------------
# 6. Bayesian layer: a prior from the lab's own decay history. Not an error-controlled test: it prices decisions.
# ---------------------------------------------------------------------------------------------------------------------
def shrink_prior_from_ratios(ratios):
    """(median, robust sd) of realised out-of-sample / in-sample ratios, sd = 1.4826 * MAD. The robust sd keeps one
    outlier (the 1.86 in R541's decisions) from setting the prior."""
    r = np.asarray(ratios, float)
    med = float(np.median(r))
    return med, float(1.4826 * np.median(np.abs(r - med)))


def normal_posterior(xbar, se, prior_mean, prior_sd):
    """Normal-normal update of an effect: prior N(prior_mean, prior_sd^2), observed mean xbar (scalar or array) with
    standard error se. Returns (post_mean, post_sd)."""
    if se <= 0 or prior_sd <= 0:
        raise ValueError("se and prior_sd must be positive")
    prec = 1.0 / prior_sd ** 2 + 1.0 / se ** 2
    return (prior_mean / prior_sd ** 2 + np.asarray(xbar, float) / se ** 2) / prec, math.sqrt(1.0 / prec)


def predictive_pass_prob(xbar, n_now, n_final, sd, z_final, prior_mean, prior_sd):
    """P(the z_final test passes at n_final | n_now days with mean xbar), integrating the effect over its posterior
    (Bayesian predictive power; with prior_sd -> infinity this is the usual conditional power at the observed mean).
    Future days m = n_final - n_now have mean f ~ N(theta, sd^2 / m); the final mean is (n_now xbar + m f) / n_final and
    must exceed z_final sd / sqrt(n_final). xbar may be an array. This prices a continue-or-stop decision; it is not
    an error-controlled test, and it is only as good as the prior."""
    if not 0 < n_now < n_final:
        raise ValueError("need 0 < n_now < n_final")
    pm, ps = normal_posterior(xbar, sd / math.sqrt(n_now), prior_mean, prior_sd)
    m = n_final - n_now
    need = z_final * sd / math.sqrt(n_final)
    mean_final = (n_now * np.asarray(xbar, float) + m * pm) / n_final
    sd_final = m * math.sqrt(ps ** 2 + sd ** 2 / m) / n_final
    return stats.norm.sf((need - mean_final) / sd_final)


# ---------------------------------------------------------------------------------------------------------------------
# 7. Frozen designs (descriptive inputs, quoted from the PREREGs) and the method comparison
# ---------------------------------------------------------------------------------------------------------------------
# Units are 'unit_days' calendar days per unit. mu and sd are per unit. Sources are PREREG paths; see the review doc.
# R551: mean 8.64 %/yr, NW t 4.58 at 361 days (experiments/bitstamp_px_v1/FINDINGS.md:98, quoted in the R551 PREREG
# forecast): SE = 8.64 / 4.58 %/yr, long-run daily sd = SE_daily * sqrt(361).
_R551_SE_YR = 8.64 / 4.58
FROZEN_DESIGNS = {
    "R551": {"unit_days": 1.0, "mu": 8.64 / 365.0, "sd": _R551_SE_YR / 365.0 * math.sqrt(361.0),
             "looks": [90, 180, 365], "upper": [_INF, 2.0, 2.0], "lower": [0.0, 0.0, -_INF],
             "note": "PREREG: look 1 futility (2x net <= 0), looks 2 and 3 PASS at NW t >= 2.0; units %/day of one-leg notional"},
    "R530": {"unit_days": 7.25, "mu": 36.4, "sd": 32.0, "burn": 5,
             "looks": [15, 20, 30], "upper": [_INF, float(stats.norm.isf(0.01)), float(stats.norm.isf(0.04))],
             "lower": [0.0, -_INF, -_INF],
             "note": "PREREG power section: half effect 18.2 bp, SD 32 bp; futility at 15, PASS p<0.01 at 20, p<0.04 at 30"},
    "R463": {"unit_days": 7.25, "mu": 33.0, "sd": 67.0, "burn": 5,
             "looks": [15, 20, 30], "upper": [_INF, float(stats.norm.isf(0.01)), float(stats.norm.isf(0.04))],
             "lower": [0.0, -_INF, -_INF],
             "note": "PREREG power section: mean +33 bp, SD 67 bp a traded weekend; same schedule as R530"},
    "R278_A": {"unit_days": 1.0, "mu": 1.77, "sd": 9.3, "looks": [90, 180], "upper": [2.5, 2.5], "lower": [0.0, -_INF],
               "note": "PREREG: R275's 2025-26 days; NW t >= 2.5 at 90 and 180; FAIL at 90 if mean <= 0"},
    "R278_B": {"unit_days": 1.0, "mu": 1.73, "sd": 4.7, "looks": [90, 180], "upper": [2.5, 2.5], "lower": [0.0, -_INF],
               "note": "as A"},
    "R278_C": {"unit_days": 1.0, "mu": 4.46, "sd": 14.3, "looks": [90, 180], "upper": [2.5, 2.5], "lower": [0.0, -_INF],
               "note": "as A (post hoc book)"},
    "R390": {"unit_days": 1.0, "mu": 0.78, "sd": 0.78 / 4.03 * math.sqrt(345.0), "looks": [90, 180],
             "upper": [2.5, 2.5], "lower": [0.0, -_INF],
             "note": "PREREG: R286's 2020 strength +0.78 bp/day, NW t 4.03 over 345 days (sd derived)"},
}


def frozen_design_inputs(name, fraction=1.0):
    """The design dict with the effect scaled by `fraction` (0.5 = the lab's half-effect planning convention)."""
    d = dict(FROZEN_DESIGNS[name])
    d["mu"] = d["mu"] * fraction
    return d


def _mixture_boundary_days(horizon, alpha, rho, burn):
    b = mixture_z_boundary(np.arange(1, horizon + 1), alpha, rho)
    b[: max(burn - 1, 0)] = _INF
    return b


def compare_methods(design, *, alpha=None, n_opt=None, burn=None, step=None, pool_rhos=(-0.04, 0.17, 0.35),
                    n_sims=20_000, seed=0, grid=1201):
    """Days to a decision under one frozen design's effect, for the frozen look schedule and for alternatives at the
    same family-wise alpha. `design` is a dict like FROZEN_DESIGNS[name] (use frozen_design_inputs for a half effect).

    Rows (each: method, alpha_h0 = P(false pass) under mu = 0 with futility non-binding (the guarantee), power, expected_units, day_pass50 / day_pass80
    in units, p_by: P(pass by each frozen look), all in the design's units):
    - frozen: the frozen looks and bounds (exact integration);
    - gs_obf_same: Lan-DeMets OBF at the same looks, total alpha = the frozen design's alpha without its futility credit;
    - gs_obf_step / gs_pocock_step: Lan-DeMets OBF / Pocock spending with a look every `step` units (default about
      horizon / 52, weekly for a year) plus the frozen futility looks;
    - anytime: the half-normal mixture on every unit from `burn` (design["burn"], default 30), tuned at `n_opt`
      (default the first PASS look),
      same alpha, same futility looks (Monte Carlo, common random numbers);
    - pool_k2_rho: the frozen schedule on the pooled equal-risk series of two sleeves with this design's Sharpe and
      correlation rho (a hypothetical second sleeve; the design's own units).
    The frozen alpha is computed, not quoted: P(pass | mu = 0) of the upper bounds alone, ignoring futility."""
    burn = int(design.get("burn", 30)) if burn is None else int(burn)
    looks = np.asarray(design["looks"], float)
    upper = np.asarray(design["upper"], float)
    lower = np.asarray(design["lower"], float)
    mu, sd = float(design["mu"]), float(design["sd"])
    horizon = int(looks[-1])
    info = looks / looks[-1]
    a_frozen = float(np.sum(gs_stop_probs(upper, info, 0.0, None, grid)[0]))
    a = a_frozen if alpha is None else alpha
    rows = []

    def gs_row(name, days, up, lw, m):
        h0 = gs_operating(days, up, 0.0, sd, None, grid)          # the guarantee: futility is non-binding
        h1 = gs_operating(days, up, m, sd, lw, grid)
        cum = h1["cum_power"]
        d50 = next((float(days[i]) for i in range(len(days)) if cum[i] >= 0.5), float("nan"))
        d80 = next((float(days[i]) for i in range(len(days)) if cum[i] >= 0.8), float("nan"))
        p_by = {int(L): float(cum[np.searchsorted(days, L)]) for L in looks if L in days}
        rows.append({"method": name, "alpha_h0": h0["power"], "power": h1["power"],
                     "expected_units": h1["expected_days"], "day_pass50": d50, "day_pass80": d80, "p_by": p_by})

    gs_row("frozen", looks, upper, lower, mu)
    ob = gs_boundaries(info, a, "obf", grid=grid)
    gs_row("gs_obf_same", looks, ob["upper"], lower, mu)
    st = step or max(int(round(horizon / 52.0)), 1)
    days2 = np.array(sorted(set(range(st, horizon + 1, st)) | {int(L) for L in looks[lower > -_INF]} | {horizon}), float)
    ob2 = gs_boundaries(days2 / horizon, a, "obf", grid=grid)
    low2 = np.array([lower[list(looks).index(d)] if d in looks else -_INF for d in days2])
    gs_row("gs_obf_step", days2, ob2["upper"], low2, mu)
    pk2 = gs_boundaries(days2 / horizon, a, "pocock", grid=grid)
    gs_row("gs_pocock_step", days2, pk2["upper"], low2, mu)

    first_pass = float(looks[np.isfinite(upper)][0])
    rho = tune_mixture_rho(n_opt or first_pass, a)
    bnd = {"anytime": _mixture_boundary_days(horizon, a, rho, burn)}
    fut = {int(L): float(z) for L, z in zip(looks, lower) if z > -_INF}
    s1 = simulate_sequential(mu, sd, horizon, bnd, futility=fut, n_sims=n_sims, seed=seed)["anytime"]
    s0 = simulate_sequential(0.0, sd, horizon, bnd, futility=None, n_sims=n_sims, seed=seed + 1)["anytime"]
    rows.append({"method": "anytime", "alpha_h0": float(np.mean(s0["passed"])), "power": float(np.mean(s1["passed"])),
                 "expected_units": float(np.mean(s1["T"])), "day_pass50": day_of_power(s1, 0.5, horizon),
                 "day_pass80": day_of_power(s1, 0.8, horizon),
                 "p_by": {int(L): p_pass_by(s1, int(L)) for L in looks}, "rho": rho})
    for r in pool_rhos:
        gain = math.sqrt(k_eff_common_rho(2, r))
        gs_row(f"pool_k2_rho{r:+.2f}", looks, upper, lower, mu * gain)
    return {"alpha_frozen": a_frozen, "alpha_used": a, "rows": rows}


if __name__ == "__main__":      # python -m lab.evidence: the frozen-design comparison at full and half effect
    for nm in FROZEN_DESIGNS:
        for frac in (1.0, 0.5):
            d = frozen_design_inputs(nm, frac)
            res = compare_methods(d)
            print(f"== {nm} effect x{frac}: alpha_frozen {res['alpha_frozen']:.4f}")
            for r in res["rows"]:
                print(f"  {r['method']:<18} alpha {r['alpha_h0']:.4f} power {r['power']:.3f} "
                      f"E[units] {r['expected_units']:.1f} d50 {r['day_pass50']:.0f} d80 {r['day_pass80']:.0f}")
