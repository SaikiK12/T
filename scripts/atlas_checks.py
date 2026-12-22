#!/usr/bin/env python3
"""Method atlas, mathematical schools (2026-12-22): independent checks of the material equations read at the source.

Each function implements one published update rule or formula as written in the source (section in the docstring),
and tests/test_atlas_checks.py checks it against a brute-force or numerical answer computed another way:
- Adams & MacKay (arXiv 0710.3742, sec. 2, Algorithm 1): run-length recursion against enumeration of segmentations;
- Hamilton (Palgrave entry 2005, eqs. 7-9): two-state regime filter against enumeration of state paths;
- Raftery, Karny & Ettler (Technometrics 2010, eqs. 5-8): Kalman filter with forgetting against weighted ridge;
- Hazan (arXiv 1909.05207 v3, Thm 1.5 and Alg. 30): Hedge loss bound on any sequence; Fixed Share;
- Li & Hoi (arXiv 1212.2129 v2, sec. 3.3.4, eq. 8): OLMAR prediction and passive-aggressive step against a QP solve;
- Garleanu & Pedersen (2012 author copy, eqs. 4-15): one-asset trading rate and aim against value iteration;
- Gibbs & Candes (arXiv 2106.00170, eq. 2, Prop. 4.1): adaptive conformal coverage bound on a shifting series;
- Moody & Saffell (NeurIPS 1998, sec. 2.2): differential Sharpe ratio against a finite difference;
- McNeil & Frey (J. Empirical Finance 2000) as restated by Nolde & Ziegel (arXiv 1608.05498, eqs. 3.5-3.6):
  peaks-over-threshold VaR and ES against the tail estimator and a numerical integral.
No market data is read and no lane is registered. `power` prints the minimum detectable effects quoted in
docs/reviews/method_atlas_math_20261222.md, from lab.power and the published t values it names.

Run:  python scripts/atlas_checks.py power
"""
import argparse
import itertools
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


# ---- School 1: changing parameters ---------------------------------------------------------------------------
def _gauss_pred(x, mean, var):
    return math.exp(-0.5 * (x - mean) ** 2 / var) / math.sqrt(2 * math.pi * var)


def bocpd(x, hazard, mu0, kappa0, sigma):
    """Adams-MacKay Algorithm 1, constant hazard H, Gaussian data of known sd sigma, mean ~ N(mu0, sigma^2/kappa0).

    Returns (R, evidence): R[t, r] = P(r_t = r | x_1..x_t) for t = 1..T (row t-1), with P(r_0 = 0) = 1. Run length
    r counts the data of the current run, so r_t = 0 is a changepoint just after x_t (steps 4-5 of Algorithm 1)."""
    T = len(x)
    R = np.zeros((T, T + 1))
    joint = np.array([1.0])                      # P(r_{t-1}, x_1..x_{t-1})
    kappa = np.array([kappa0], float)            # sufficient statistics per run length
    total = np.array([0.0])
    log_ev = 0.0
    for t, xt in enumerate(x):
        mean = (kappa0 * mu0 + total) / kappa
        pred = np.array([_gauss_pred(xt, m, sigma ** 2 * (1 + 1 / k)) for m, k in zip(mean, kappa)])
        growth = joint * pred * (1 - hazard)
        change = (joint * pred * hazard).sum()
        new = np.concatenate([[change], growth])
        ev = new.sum()
        log_ev += math.log(ev)
        joint = new / ev
        R[t, :t + 2] = joint
        kappa = np.concatenate([[kappa0], kappa + 1])
        total = np.concatenate([[0.0], total + xt])
    return R, math.exp(log_ev)


def _segment_marginal(y, mu0, kappa0, sigma):
    """Marginal likelihood of one segment: y ~ N(mu0 1, sigma^2 I + sigma^2/kappa0 11'), computed in closed form."""
    from scipy import stats as sps
    m = len(y)
    cov = sigma ** 2 * np.eye(m) + sigma ** 2 / kappa0 * np.ones((m, m))
    return sps.multivariate_normal(mean=np.full(m, mu0), cov=cov).pdf(y)


def bocpd_bruteforce(x, hazard, mu0, kappa0, sigma):
    """P(r_T = r | x) and the evidence by enumerating every boundary set (a boundary after x_b, b = 1..T, iid H)."""
    T = len(x)
    post = np.zeros(T + 1)
    for bits in itertools.product([0, 1], repeat=T):
        prior = np.prod([hazard if b else 1 - hazard for b in bits])
        cuts = [0] + [i + 1 for i, b in enumerate(bits[:-1]) if b] + [T]
        like = np.prod([_segment_marginal(np.asarray(x[a:b]), mu0, kappa0, sigma) for a, b in zip(cuts, cuts[1:])])
        if bits[-1]:
            r = 0
        else:
            last = max([i + 1 for i, b in enumerate(bits) if b], default=0)
            r = T - last
        post[r] += prior * like
    ev = post.sum()
    return post / ev, ev


def hamilton_filter(y, y0, c, phi, sigma, P, xi0):
    """Hamilton's two-state filter (Palgrave entry eqs. 7-9): xi_t(j) = sum_i p_ij xi_{t-1}(i) eta_t(j) / f_t."""
    xi, prev, loglik = np.asarray(xi0, float), y0, 0.0
    out = []
    for yt in y:
        eta = np.array([_gauss_pred(yt, cj + phi * prev, sigma ** 2) for cj in c])
        joint = (xi @ np.asarray(P)) * eta
        f = joint.sum()
        loglik += math.log(f)
        xi = joint / f
        out.append(xi)
        prev = yt
    return np.array(out), loglik


def hamilton_bruteforce(y, y0, c, phi, sigma, P, xi0):
    """P(s_T = j | y_1..y_T) by summing over all 2^T state paths."""
    T, P = len(y), np.asarray(P)
    post = np.zeros(2)
    for path in itertools.product([0, 1], repeat=T):
        prob, prev, state = 1.0, y0, None
        for t, s in enumerate(path):
            prob *= (xi0 @ P)[s] if t == 0 else P[state, s]
            prob *= _gauss_pred(y[t], c[s] + phi * prev, sigma ** 2)
            prev, state = y[t], s
        post[path[-1]] += prob
    return post / post.sum(), math.log(post.sum())


def kalman_forgetting(X, y, lam, V, theta0, Sigma0):
    """Raftery-Karny-Ettler eqs. 5-8: R_t = Sigma_{t-1}/lam, then the Kalman update with observation variance V."""
    theta, Sigma = np.asarray(theta0, float), np.asarray(Sigma0, float)
    for xt, yt in zip(np.asarray(X, float), y):
        R = Sigma / lam
        s = V + xt @ R @ xt
        theta = theta + R @ xt * (yt - xt @ theta) / s
        Sigma = R - np.outer(R @ xt, xt @ R) / s
    return theta, Sigma


def weighted_ridge(X, y, lam, V, theta0, Sigma0):
    """The same estimate in closed form: weights lam^(T-t), prior precision lam^T Sigma0^-1 (age-weighted LS)."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    T = len(y)
    w = lam ** (T - 1 - np.arange(T))
    prec0 = lam ** T * np.linalg.inv(Sigma0)
    A = prec0 + (X * w[:, None]).T @ X / V
    b = prec0 @ np.asarray(theta0, float) + (X * w[:, None]).T @ y / V
    return np.linalg.solve(A, b)


# ---- School 2: online learning -------------------------------------------------------------------------------
def hedge(losses, eps):
    """Hazan Algorithm 1 (Hedge): W_{t+1}(i) = W_t(i) exp(-eps l_t(i)); returns the played distributions x_t."""
    losses = np.asarray(losses, float)
    logw = np.zeros(losses.shape[1])
    xs = []
    for lt in losses:
        x = np.exp(logw - logw.max())
        xs.append(x / x.sum())
        logw -= eps * lt
    return np.array(xs)


def hedge_bound_slack(losses, eps):
    """Theorem 1.5: sum x_t'l_t <= sum l_t(i*) + eps sum x_t'l_t^2 + log N / eps for every i*. Returns min slack."""
    losses = np.asarray(losses, float)
    xs = hedge(losses, eps)
    lhs = (xs * losses).sum()
    rhs = losses.sum(axis=0) + eps * (xs * losses ** 2).sum() + math.log(losses.shape[1]) / eps
    return float((rhs - lhs).min())


def fixed_share(losses, alpha, delta):
    """Hazan Algorithm 30 (Fixed Share) with the loss of each expert's own decision: exponential update then mixing."""
    losses = np.asarray(losses, float)
    N = losses.shape[1]
    p = np.full(N, 1.0 / N)
    xs = []
    for lt in losses:
        xs.append(p)
        q = p * np.exp(-alpha * lt)
        p = (1 - delta) * q / q.sum() + delta / N
    return np.array(xs)


def olmar_predict(prices, w):
    """Li-Hoi eq. 8: x_hat_{t+1} = MA_t(w) / p_t, the moving average of the last w prices over the last price."""
    p = np.asarray(prices, float)
    return p[-w:].mean(axis=0) / p[-1]


def simplex_projection(v):
    """Euclidean projection onto {b >= 0, sum b = 1} (sort-based)."""
    u = np.sort(v)[::-1]
    css = np.cumsum(u) - 1
    k = np.nonzero(u - css / (np.arange(len(v)) + 1) > 0)[0][-1]
    return np.maximum(v - css[k] / (k + 1), 0)


def olmar_step(b, x_hat, eps):
    """Solution of min 1/2 ||b' - b||^2 s.t. sum b' = 1, b'.x_hat >= eps (Lagrange; non-negativity dropped), then
    projection on the simplex. Re-derived here: the survey states the QP and omits the solution."""
    b, x_hat = np.asarray(b, float), np.asarray(x_hat, float)
    dev = x_hat - x_hat.mean()
    denom = dev @ dev
    lam = 0.0 if denom == 0 else max(0.0, (eps - b @ x_hat) / denom)
    raw = b + lam * dev
    return raw, simplex_projection(raw)


# ---- School 3: control with costs ----------------------------------------------------------------------------
def gp_rate(gamma, lam, rho):
    """Garleanu-Pedersen trading-rate constant under Assumption A (Lambda = lam Sigma); the trading rate is a/lam.

    Derived here from the objective (4) and Bellman equation (5) as printed (the cost of period t is discounted one
    period less than its return): (1 - rho) a^2 + (gamma (1 - rho) + lam rho) a - gamma lam (1 - rho) = 0."""
    g = gamma * (1 - rho) + lam * rho
    return (-g + math.sqrt(g * g + 4 * gamma * lam * (1 - rho) ** 2)) / (2 * (1 - rho))


def gp_rate_as_extracted(gamma, lam, rho):
    """Eq. 9 as extracted from the March 2012 author copy, gamma + lam rho in place of gamma (1 - rho) + lam rho,
    with the denominator read as 2 (1 - rho) so that a/lam < 1 as the text states. It is the exact rate when the cost
    is discounted like the return (cost_discounted=True below), not under (5) as printed."""
    g = gamma + lam * rho
    return (-g + math.sqrt(g * g + 4 * gamma * lam * (1 - rho))) / (2 * (1 - rho))


def gp_aim_coef(gamma, sigma2, phi, a, B=1.0):
    """Eq. 15, one asset and one factor: aim_t = B f_t / (gamma sigma^2 (1 + phi a / gamma))."""
    return B / (gamma * sigma2 * (1 + phi * a / gamma))


def gp_value_iteration(gamma, lam, rho, phi, sigma2, B=1.0, iters=5000, cost_discounted=False):
    """Solve the Bellman equation (5) for one asset and one factor by iterating on V = -1/2 Axx x^2 + Axf x f
    + 1/2 Aff f^2 (Prop. 1). Returns the policy x_t = k_x x_{t-1} + k_f f_t. cost_discounted=True multiplies the
    trading cost by (1 - rho) as well (the other timing convention)."""
    Lam = lam * sigma2
    cd = (1 - rho) if cost_discounted else 1.0
    Axx = Axf = Aff = 0.0
    for _ in range(iters):
        H = np.zeros((3, 3))                       # Q(x, x_prev, f) = -1/2 v'Hv, v = (x, x_prev, f)
        H[0, 0] = cd * Lam + (1 - rho) * (gamma * sigma2 + Axx)
        H[0, 1] = H[1, 0] = -cd * Lam
        H[1, 1] = cd * Lam
        H[0, 2] = H[2, 0] = -(1 - rho) * (B + (1 - phi) * Axf)
        H[2, 2] = -(1 - rho) * Aff * (1 - phi) ** 2
        M = H[1:, 1:] - np.outer(H[1:, 0], H[0, 1:]) / H[0, 0]
        new = (M[0, 0], -M[0, 1], -M[1, 1])
        if max(abs(n - o) for n, o in zip(new, (Axx, Axf, Aff))) < 1e-14:
            break
        Axx, Axf, Aff = new
    return -H[0, 1] / H[0, 0], -H[0, 2] / H[0, 0]


# ---- School 4: reinforcement learning ------------------------------------------------------------------------
def ema_sharpe(A, B):
    return A / math.sqrt(B - A * A)


def differential_sharpe(R, A, B):
    """Moody-Saffell sec. 2.2, first-order term in eta of S_t = A_t / sqrt(B_t - A_t^2) with A_t = A + eta (R - A),
    B_t = B + eta (R^2 - B). Derived: D = (B dA - A dB / 2) / (B - A^2)^(3/2)."""
    dA, dB = R - A, R * R - B
    return (B * dA - 0.5 * A * dB) / (B - A * A) ** 1.5


# ---- School 5: learning under drift --------------------------------------------------------------------------
def aci(scores, alpha, gamma, window, alpha1=None):
    """Gibbs-Candes eq. 2: alpha_{t+1} = alpha_t + gamma (alpha - err_t), with Q_t the empirical (1 - alpha_t)
    quantile of the last `window` scores (alpha_t < 0 covers everything, alpha_t > 1 nothing). Returns err, alpha."""
    a = alpha if alpha1 is None else alpha1
    errs, alphas = [], []
    for t in range(window, len(scores)):
        past = np.asarray(scores[t - window:t])
        if a <= 0:
            q = math.inf
        elif a >= 1:
            q = -math.inf
        else:
            q = np.quantile(past, 1 - a, method="higher")
        err = int(scores[t] > q)
        errs.append(err)
        alphas.append(a)
        a = a + gamma * (alpha - err)
    return np.array(errs), np.array(alphas)


def aci_bound(alpha1, gamma, T):
    """Prop. 4.1: |mean err - alpha| <= (max(alpha1, 1 - alpha1) + gamma) / (gamma T), for every T."""
    return (max(alpha1, 1 - alpha1) + gamma) / (gamma * T)


# ---- School 6: tails -----------------------------------------------------------------------------------------
def pot_var_es(u, beta, xi, k, n, q):
    """McNeil-Frey peaks over threshold: z_q = u + beta/xi (((1 - q) n / k)^-xi - 1),
    ES_q = z_q / (1 - xi) + (beta - xi u) / (1 - xi); xi < 1, xi != 0."""
    z = u + beta / xi * (((1 - q) * n / k) ** (-xi) - 1)
    return z, z / (1 - xi) + (beta - xi * u) / (1 - xi)


def pot_tail_prob(z, u, beta, xi, k, n):
    """The tail estimator the quantile inverts: P(X > z) = (k / n) (1 + xi (z - u) / beta)^(-1 / xi), z > u."""
    return k / n * (1 + xi * (z - u) / beta) ** (-1 / xi)


# ---- Decidability --------------------------------------------------------------------------------------------
def power_table():
    """Minimum detectable effects (80% power, one-sided 5%) for the designs named in the review."""
    from lab import power
    rows = []
    # R510 look 1: net 3.97 bp/day, NW t 2.96 over 30 scored days (campaign/UNIT_RULES.md sec. 5) -> long-run sd.
    sd_carry = 3.97 * math.sqrt(30) / 2.96
    # DYN1 daily slow book: +5.8 bp/day, t 2.4, 2022-01..2026-09 (docs/methods/adaptive_policy.md, 'Diagnosis').
    days_hist = 1734
    sd_daily = 5.8 * math.sqrt(days_hist) / 2.4
    # DYN1 hourly gap at the last trade: +12.7 bp/day, t 3.5 over the same days (same file, DYN1 table).
    sd_gap = 12.7 * math.sqrt(days_hist) / 3.5
    for name, sd in (("carry pair net (R510)", sd_carry), ("DYN1 daily book", sd_daily),
                     ("DYN1 hourly gap", sd_gap)):
        for n in (90, 365, days_hist):
            rows.append((name, round(sd, 1), n, round(power.mde(sd, n), 2)))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("power",))
    ap.parse_args(argv)
    print("design | sd bp/day | days | MDE bp/day")
    for row in power_table():
        print(" | ".join(str(v) for v in row))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
