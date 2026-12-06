"""Trading a persistent gap under proportional cost: pure functions, no data access.

POST HOC / EXPLORATORY helper for docs/reviews/room_20261206/math_switching.md. Nothing here is frozen or registered.

Model. A daily gap G_t (a funding difference, so a rate per day and a return, not a price) is AR(1)/OU around mu,
possibly observed with noise. The position x_t in [-1, 1] is chosen after seeing day t and earns x_t * G_{t+1}, minus
`cost` per unit of |x_t - x_{t-1}|. With alpha_t = E_t[G_{t+1}] the expected reward is x_t * alpha_t, and alpha_t is
itself AR(1) with the same persistence:  alpha_{t+1} - mu = rho (alpha_t - mu) + innovation.

  * fit_ar1, fit_ar1_noise, kalman_filter, alpha_innov_sd: estimate and filter alpha_t.
  * solve_band: linear cost, positions {-1, 0, +1}: discounted dynamic programme by policy iteration. The optimal
    policy is a no-trade band (entry above, exit below; hysteresis).
  * entry_threshold_deterministic: closed form for the noise-free limit.
  * gp_trading_rate, gp_aim_weight, gp_aim_scale, gp_step: Garleanu-Pedersen (2013, JF 68(6)) quadratic-cost
    partial adjustment toward an aim portfolio, scalar case.

All rates are per day, in the same unit as `cost` (a fraction of notional).
"""
import math

import numpy as np
from scipy import optimize
from scipy.special import ndtr

POSITIONS = (-1.0, 0.0, 1.0)


# ------------------------------------------------------------------------------------------------ AR(1) estimation
def half_life(phi):
    """Days for a deviation to halve under AR(1) coefficient phi: ln(0.5)/ln(phi). inf at phi >= 1, nan below 0."""
    if phi >= 1.0:
        return math.inf
    if phi <= 0.0:
        return math.nan if phi < 0.0 else 0.0
    return math.log(0.5) / math.log(phi)


def fit_ar1(x):
    """OLS of x[t+1] on x[t] over consecutive pairs where both are finite (NaN = unobserved day).

    Returns dict(phi, mu, sigma, n_pairs, half_life): mu = intercept / (1 - phi) (nan if phi >= 1), sigma = residual
    standard deviation (ddof 2). Needs at least 4 pairs and a non-constant regressor.
    """
    x = np.asarray(x, dtype=float)
    a, b = x[:-1], x[1:]
    m = np.isfinite(a) & np.isfinite(b)
    n = int(m.sum())
    if n < 4:
        raise ValueError("fit_ar1 needs at least 4 consecutive observed pairs")
    a, b = a[m], b[m]
    va = float(((a - a.mean()) ** 2).sum())
    if va <= 0.0:
        raise ValueError("fit_ar1: constant regressor")
    phi = float(((a - a.mean()) * (b - b.mean())).sum() / va)
    c = float(b.mean() - phi * a.mean())
    res = b - c - phi * a
    mu = c / (1.0 - phi) if phi < 1.0 else math.nan
    return {"phi": phi, "mu": mu, "sigma": float(math.sqrt((res ** 2).sum() / (n - 2))), "n_pairs": n,
            "half_life": half_life(phi)}


# ------------------------------------------------------------------------------------------- Kalman filter / noise
def kalman_filter(x, mu, rho, s_eta, s_e, m0=0.0, p0=None):
    """Filter y_t = mu + m_t + e_t, m_t = rho m_{t-1} + eta_t (eta ~ N(0, s_eta^2), e ~ N(0, s_e^2)).

    (m0, p0) is the prior mean and variance of m at the first element (default 0 and the stationary variance). NaN
    entries of x are skipped (prediction only). Returns dict(alpha, m_filt, p_filt, loglik, next_prior):
    alpha[t] = mu + rho * m_filt[t] = E[y_{t+1} | y_0..y_t]; next_prior = prior (mean, var) of m at index len(x).
    With s_e = 0 this is exactly the AR(1) forecast mu + rho (x_t - mu).
    """
    x = np.asarray(x, dtype=float)
    if p0 is None:
        p0 = s_eta ** 2 / (1.0 - rho ** 2) if rho < 1.0 else 1e12
    n = len(x)
    alpha, mf, pf = np.empty(n), np.empty(n), np.empty(n)
    m, p = float(m0), float(p0)
    ll = 0.0
    for t in range(n):
        y = x[t]
        if math.isfinite(y):
            f = p + s_e ** 2
            v = y - mu - m
            k = p / f
            m, p = m + k * v, (1.0 - k) * p
            ll += -0.5 * (math.log(2.0 * math.pi * f) + v * v / f)
        mf[t], pf[t] = m, p
        alpha[t] = mu + rho * m
        m, p = rho * m, rho * rho * p + s_eta ** 2
    return {"alpha": alpha, "m_filt": mf, "p_filt": pf, "loglik": ll, "next_prior": (m, p)}


def fit_ar1_noise(x, mu=None):
    """Maximum likelihood for the AR(1)-plus-noise (ARMA(1,1)) model; mu is fixed at the sample mean unless given.

    Returns dict(mu, rho, s_eta, s_e, loglik, half_life, noise_share): noise_share = s_e^2 / var(x) is the share of the
    gap variance that is day-level noise rather than the persistent component. Needs at least 20 finite values.
    """
    x = np.asarray(x, dtype=float)
    ok = np.isfinite(x)
    if ok.sum() < 20:
        raise ValueError("fit_ar1_noise needs at least 20 finite values")
    mu = float(x[ok].mean()) if mu is None else float(mu)
    sd = float(x[ok].std())
    if sd <= 0.0:
        raise ValueError("fit_ar1_noise: constant series")

    def nll(theta):
        rho, ls_eta, ls_e = theta
        return -kalman_filter(x, mu, rho, math.exp(ls_eta), math.exp(ls_e))["loglik"]

    best = None
    for rho0 in (0.5, 0.9, 0.98):
        th0 = [rho0, math.log(sd * 0.5), math.log(sd * 0.5)]
        r = optimize.minimize(nll, th0, method="L-BFGS-B",
                              bounds=[(0.01, 0.999), (math.log(sd) - 8.0, math.log(sd) + 2.0),
                                      (math.log(sd) - 8.0, math.log(sd) + 2.0)])
        if best is None or r.fun < best.fun:
            best = r
    rho, s_eta, s_e = float(best.x[0]), math.exp(best.x[1]), math.exp(best.x[2])
    return {"mu": mu, "rho": rho, "s_eta": s_eta, "s_e": s_e, "loglik": float(-best.fun),
            "half_life": half_life(rho), "noise_share": s_e ** 2 / float(x[ok].var())}


def alpha_innov_sd(rho, s_eta, s_e, iters=500):
    """Steady-state standard deviation of the innovation of alpha_t = mu + rho m_{t|t}: rho * K * sqrt(F).

    With s_e = 0 this is rho * s_eta, the AR(1) value phi * sigma.
    """
    p = s_eta ** 2 / (1.0 - rho ** 2)
    for _ in range(iters):
        f = p + s_e ** 2
        k = p / f
        p_new = rho * rho * (1.0 - k) * p + s_eta ** 2
        if abs(p_new - p) < 1e-15 * max(1.0, p):
            p = p_new
            break
        p = p_new
    f = p + s_e ** 2
    return float(rho * (p / f) * math.sqrt(f))


# ------------------------------------------------------------------------------- no-trade band by policy iteration
def _transition(mu, rho, sd_innov, grid):
    mid = 0.5 * (grid[1:] + grid[:-1])
    edges = np.concatenate(([-np.inf], mid, [np.inf]))
    mean = mu + rho * (grid - mu)
    cdf = ndtr((edges[None, :] - mean[:, None]) / sd_innov)
    return np.diff(cdf, axis=1)


def solve_band(mu, rho, sd_innov, cost, beta=1.0 - 0.0413 / 365.0, n_grid=241, n_sd=5.0, max_iter=60):
    """Optimal policy for max E sum beta^t [x_t alpha_t - cost |x_t - x_{t-1}|], x in {-1, 0, +1}.

    alpha_{t+1} = mu + rho (alpha_t - mu) + sd_innov * N(0, 1). Policy iteration on the grid alpha x position.
    Returns dict(grid, policy, value, q, thresholds, ...). policy[i, j] = index into POSITIONS chosen when the previous
    position is POSITIONS[i] and alpha is grid[j]. thresholds are interpolated crossings of the Q functions:
    enter_long / enter_short (from flat), exit_long / exit_short (leave the position for flat); +-inf when never
    (no trade) or always.
    """
    if not (0.0 <= rho < 1.0) or sd_innov <= 0.0 or cost < 0.0 or not (0.0 < beta <= 1.0):
        raise ValueError("solve_band: need 0 <= rho < 1, sd_innov > 0, cost >= 0, 0 < beta <= 1")
    sd_stat = sd_innov / math.sqrt(1.0 - rho ** 2)
    grid = mu + sd_stat * np.linspace(-n_sd, n_sd, n_grid)
    P = _transition(mu, rho, sd_innov, grid)
    pos = np.array(POSITIONS)
    k = len(pos)
    tc = cost * np.abs(pos[None, :] - pos[:, None])           # tc[i, j]: cost of going from position i to j
    pol = np.ones((k, n_grid), dtype=int)                     # start: stay flat
    V = np.zeros((k, n_grid))
    eye = np.eye(k * n_grid)
    for _ in range(max_iter):
        # evaluate: V(i, a) = pos[p] a - tc[i, p] + beta sum_b P[a, b] V(p, b),  p = pol[i, a]
        M = np.zeros((k * n_grid, k * n_grid))
        r = np.empty(k * n_grid)
        for i in range(k):
            for a in range(n_grid):
                p = pol[i, a]
                row = i * n_grid + a
                r[row] = pos[p] * grid[a] - tc[i, p]
                M[row, p * n_grid:(p + 1) * n_grid] = beta * P[a]
        V = np.linalg.solve(eye - M, r).reshape(k, n_grid)
        cont = beta * (V @ P.T)                                # cont[p, a] = beta E[V(p, alpha') | alpha_a]
        q = pos[None, :, None] * grid[None, None, :] - tc[:, :, None] + cont[None, :, :]   # q[i, p, a]
        new = q.argmax(axis=1)
        # keep the incumbent action on ties (to ~1e-12 relative) so the iteration terminates
        inc = np.take_along_axis(q, pol[:, None, :], axis=1)[:, 0, :]
        new = np.where(q.max(axis=1) - inc <= 1e-12 * (1.0 + np.abs(inc)), pol, new)
        if np.array_equal(new, pol):
            break
        pol = new
    thr = {
        "enter_long": _cross(grid, q[1, 2] - q[1, 1], rising=True),
        "exit_long": _cross(grid, q[2, 1] - q[2, 2], rising=False),
        "enter_short": _cross(grid, q[1, 0] - q[1, 1], rising=False),
        "exit_short": _cross(grid, q[0, 1] - q[0, 0], rising=True),
    }
    return {"grid": grid, "policy": pol, "value": V, "q": q, "thresholds": thr, "cost": cost, "mu": mu, "rho": rho,
            "sd_innov": sd_innov, "beta": beta}


def _cross(grid, d, rising):
    """alpha at which d changes sign (d > 0 means 'act'): first crossing scanning from the 'acting' end.

    rising=True: d > 0 for large alpha. Returns +inf if d <= 0 everywhere, -inf if d > 0 everywhere.
    """
    act = d > 0.0
    if not act.any():
        return math.inf if rising else -math.inf
    if act.all():
        return -math.inf if rising else math.inf
    if rising:
        j = int(np.flatnonzero(~act)[-1])        # last non-acting index; acting for j+1 .. end
        if j == len(grid) - 1:
            return math.inf
        i0, i1 = j, j + 1
    else:
        j = int(np.flatnonzero(~act)[0])         # first non-acting index; acting for 0 .. j-1
        if j == 0:
            return -math.inf
        i0, i1 = j - 1, j
    d0, d1 = d[i0], d[i1]
    if d1 == d0:
        return float(grid[i0])
    return float(grid[i0] + (grid[i1] - grid[i0]) * (0.0 - d0) / (d1 - d0))


def band_act(sol, x_prev, alpha):
    """Optimal next position (-1, 0 or +1) for previous position x_prev and expected next gap alpha (nearest grid)."""
    i = POSITIONS.index(float(x_prev))
    g = sol["grid"]
    j = int(np.clip(np.searchsorted(0.5 * (g[1:] + g[:-1]), alpha), 0, len(g) - 1))
    return POSITIONS[int(sol["policy"][i, j])]


def entry_threshold_deterministic(phi, cost, beta=1.0, round_trip=False):
    """Noise-free benchmark (mu = 0, alpha_{t+1} = phi alpha_t): smallest alpha_0 whose discounted carry covers cost.

    A position that is held for ever and never unwound needs alpha_0 / (1 - beta phi) >= cost, so the threshold is
    cost (1 - beta phi). If the position must be unwound (an end date, a regime break) the exit is paid too:
    2 cost (1 - beta phi).
    """
    return (2.0 if round_trip else 1.0) * cost * (1.0 - beta * phi)


# ------------------------------------------------------------------- Garleanu-Pedersen partial adjustment (scalar)
def gp_a(gamma, lam, rho):
    """Garleanu-Pedersen (2013) eq. (9): a = A_xx in units of the variance Sigma, for cost (lam/2) Sigma dx^2,
    risk aversion gamma and per-period discount (1 - rho). Positive root of
    (1-rho) a^2 + (lam rho + (1-rho) gamma) a - lam (1-rho) gamma = 0.
    """
    if gamma <= 0.0 or lam <= 0.0 or not (0.0 <= rho < 1.0):
        raise ValueError("gp_a: need gamma > 0, lam > 0, 0 <= rho < 1")
    b = gamma * (1.0 - rho) + lam * rho
    return (-b + math.sqrt(b * b + 4.0 * gamma * lam * (1.0 - rho) ** 2)) / (2.0 * (1.0 - rho))


def gp_trading_rate(gamma, lam, rho=0.0):
    """Fraction of the distance to the aim portfolio traded each period: a / lam, in (0, 1)."""
    return gp_a(gamma, lam, rho) / lam


def gp_lambda_for_rate(gamma, rate, rho=0.0):
    """Cost curvature lam that makes the GP trading rate equal `rate` (0 < rate < 1), given gamma and rho.

    Inverts a = rate * lam in the quadratic of gp_a: lam = gamma (1-rho)(1-rate) / ((1-rho) rate^2 + rho rate).
    """
    if gamma <= 0.0 or not (0.0 < rate < 1.0) or not (0.0 <= rho < 1.0):
        raise ValueError("gp_lambda_for_rate: need gamma > 0, 0 < rate < 1, 0 <= rho < 1")
    return gamma * (1.0 - rho) * (1.0 - rate) / ((1.0 - rho) * rate * rate + rho * rate)


def gp_aim_weight(gamma, lam, rho=0.0):
    """z = gamma / (gamma + a): weight of the current Markowitz portfolio in the aim (GP eq. 12)."""
    return gamma / (gamma + gp_a(gamma, lam, rho))


def gp_aim_scale(z, phi):
    """Aim = scale * (Markowitz - its mean) + mean for an AR(1) signal with coefficient phi:
    sum_{tau>=0} z (1-z)^tau phi^tau = z / (1 - (1-z) phi)  (GP eq. 13)."""
    return z / (1.0 - (1.0 - z) * phi)


def gp_step(x_prev, alpha, mu, phi, gamma, lam, var, rho=0.0, cap=1.0):
    """One GP update for the scalar gap model. Markowitz = alpha / (gamma var); returns the new position,
    clipped to [-cap, cap]. var is the variance of the one-day gap (the risk of the position)."""
    z = gp_aim_weight(gamma, lam, rho)
    rate = gp_trading_rate(gamma, lam, rho)
    m, m_bar = alpha / (gamma * var), mu / (gamma * var)
    aim = m_bar + gp_aim_scale(z, phi) * (m - m_bar)
    x = (1.0 - rate) * x_prev + rate * aim
    return float(min(cap, max(-cap, x)))
