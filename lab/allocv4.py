"""Allocator v4 helpers (ALLOCATOR4, docs/reviews/allocator_v4_20261223.md). Pure functions: no network, no file
writes, no order. Information, not orders (AGENTS.md rules 5-6). scripts/allocate.py wires them in.

1. Decay mixture prior (M1313). Two models of CARRY_KHL's level:
   - F, no decay: the level is constant;
   - D, exponential decay with half-life H: the level at time t is mu_0 2^(-t / H).
   Each model turns the in-sample (IS) effect into a prior with the allocator's empirical-Bayes shrinkage
   (lab.allocator.shrinkage_prior). Under D the IS effect is first projected to the forward read's window, using the
   ratio of the window means of 2^(-t / H) (`window_mean`). The prior is then updated with the forward read
   (normal-normal), and the forward year's mean is the posterior level times the model's factor to the horizon. The
   model weights are the prior odds times each model's marginal likelihood of the forward read: Bayesian model
   averaging (Hoeting, Madigan, Raftery and Volinsky 1999, Statistical Science 14(4), eq. 1-2). Per scenario the
   allocator draws the model, then the level from that model's normal posterior (`mixture_draw`).
2. Transfer freeze (M1314). For T days no transfer can move margin between the two mixed accounts. Each account's
   distance to liquidation then drifts with its own cumulative return: in M1103's convention
   d_t = d_0 + C_{t-1} / (1 + mm). The account is liquidated when a day's adverse excursion X_t reaches d_t
   (`freeze_excursion`). d_0 is where REBALANCE's band rule leaves the account: the centre split, or the band edge
   s x d_centre (the moment the rule wants to move money and cannot).
3. Netted tail on priced days (M1315). An AR(1)-GARCH(1,1) filter per account and one GPD on the two accounts' pooled
   standardized excursions (`pooled_tail`). The Kraken and Hyperliquid accounts hold opposite sides of the same coins
   (daily return correlation -0.99), so their standardized excursions share one distribution.
"""
from __future__ import annotations

import math

import numpy as np

from . import allocator as al


# ---- 1. decay mixture (M1313) --------------------------------------------------------------------------------------

def window_mean(half_life_days, start, end):
    """Mean of 2^(-t / H) over t in [start, end] (days from the reference date; negative = in the past):
    H / ((end - start) ln 2) (2^(-start / H) - 2^(-end / H)). H None (no decay) gives 1. A window of zero length
    gives the point value 2^(-start / H)."""
    if half_life_days is None:
        return 1.0
    H, a, b = float(half_life_days), float(start), float(end)
    if b <= a:
        return 2.0 ** (-a / H)
    return H / ((b - a) * math.log(2.0)) * (2.0 ** (-a / H) - 2.0 ** (-b / H))


def normal_logpdf(x, m, v):
    return -0.5 * (math.log(2.0 * math.pi * v) + (x - m) ** 2 / v)


def model_posterior(is_effect, is_se, is_window, obs, prior, half_life_days=None, horizon_days=al.DAYS):
    """One level model. is_window and each observation's window are (start, end) in days from the reference date
    (today). obs: [(mean, se, (start, end)), ...] forward reads in the units of the IS effect. prior: (beta, beta_lo,
    beta_hi, tau) of lab.allocator.shrinkage_prior. Under D (half_life_days set) the IS effect and its se are projected
    to the first read's window (ratio of window means) and later reads are rescaled to that window too, so the
    posterior is the level over the first read's window. Returns {m, v} of the forward year's mean (horizon
    [0, horizon_days]), the log marginal likelihood of the reads under the model's prior, the prior (m0, v0) and the
    factor from the posterior level to the forward year."""
    H = half_life_days
    ref = obs[0][2] if obs else (0.0, float(horizon_days))
    k_ref = window_mean(H, *ref)
    proj = k_ref / window_mean(H, *is_window)
    m0, v0 = al.shrinkage_prior(is_effect * proj, is_se * proj, *prior)
    m, v, logml = m0, v0, 0.0
    for x, se, win in obs:
        a = window_mean(H, *win) / k_ref          # read = a x (level over the reference window) + noise
        pred_m, pred_v = a * m, a * a * v + se ** 2
        logml += normal_logpdf(x, pred_m, pred_v)
        prec = 1.0 / v + a * a / se ** 2
        m, v = (m / v + a * x / se ** 2) / prec, 1.0 / prec
    f = window_mean(H, 0.0, float(horizon_days)) / k_ref
    return {"m": f * m, "v": f * f * v, "log_ml": logml, "prior_m": m0, "prior_v": v0, "factor": f,
            "half_life_days": H}


def bma_weights(log_ml, prior):
    """Posterior model probabilities: prior_k exp(log_ml_k), normalised (log-sum-exp)."""
    with np.errstate(divide="ignore"):           # a prior of 0 gives weight 0
        lm = np.asarray(log_ml, float) + np.log(np.asarray(prior, float))
    w = np.exp(lm - lm.max())
    return w / w.sum()


def decay_mixture(is_effect, is_se, is_window, obs, prior, half_life_days, prior_no_decay, horizon_days=al.DAYS):
    """M1313: the F and D models and their BMA weights. Returns {components: [F, D], weights: [w_F, w_D], m, v}
    (m, v: the mixture's mean and variance, for reports)."""
    F = model_posterior(is_effect, is_se, is_window, obs, prior, None, horizon_days)
    D = model_posterior(is_effect, is_se, is_window, obs, prior, half_life_days, horizon_days)
    w = bma_weights([F["log_ml"], D["log_ml"]], [prior_no_decay, 1.0 - prior_no_decay])
    m = float(w[0] * F["m"] + w[1] * D["m"])
    v = float(w[0] * (F["v"] + F["m"] ** 2) + w[1] * (D["v"] + D["m"] ** 2) - m ** 2)
    return {"components": [F, D], "weights": [float(w[0]), float(w[1])], "m": m, "v": v}


def implied_obs(m0, v0, m1, v1):
    """The single observation (mean, se) that takes N(m0, v0) to N(m1, v1) by a normal-normal update (the inverse
    of lab.allocator.normal_update for one observation). v1 must be below v0."""
    prec = 1.0 / v1 - 1.0 / v0
    if prec <= 0:
        raise ValueError("the posterior variance must be below the prior variance")
    return (m1 / v1 - m0 / v0) / prec, math.sqrt(1.0 / prec)


def mixture_draw(z, u, components, weights):
    """Per-scenario level: the model k with cumulative weight above u (u ~ U(0, 1)), then m_k + sqrt(v_k) z.
    z and u are the scenario's normal and uniform draws (common random numbers)."""
    z, u = np.asarray(z, float), np.asarray(u, float)
    k = np.searchsorted(np.cumsum(weights)[:-1], u, side="right")
    m = np.array([c["m"] for c in components])[k]
    s = np.sqrt(np.array([max(c["v"], 0.0) for c in components]))[k]
    return m + s * z


# ---- 2. transfer freeze (M1314) ------------------------------------------------------------------------------------

def window_paths(R, X, starts, T):
    """Circular T-day windows of an account's daily return R and adverse excursion X (per unit of gross notional),
    one per start index. Returns (x, c_prev): the window's excursions and the cumulative return before each day
    (c_prev[:, 0] = 0)."""
    R, X = np.asarray(R, float), np.asarray(X, float)
    idx = (np.asarray(starts)[:, None] + np.arange(T)[None, :]) % len(R)
    r = R[idx]
    c_prev = np.concatenate([np.zeros((len(idx), 1)), np.cumsum(r, axis=1)[:, :-1]], axis=1)
    return X[idx], c_prev


def freeze_excursion(x, c_prev, mm, tail_move=None, tail_day=None):
    """Largest move against the start distance over a no-transfer window: Y = max_t (X_t - C_{t-1} / (1 + mm)), so
    the account is liquidated during the window when Y >= d_0 (M1103's mixed-account distance, which moves by
    C / (1 + mm) when the equity moves by C per unit notional). tail_move (per window, optional): a day's excursion
    from the fitted tail placed on day tail_day of the window, which adds tail_move - C_{tail_day-1} / (1 + mm)."""
    y = (np.asarray(x, float) - np.asarray(c_prev, float) / (1.0 + mm)).max(axis=1)
    if tail_move is not None:
        c = np.asarray(c_prev, float)[np.arange(len(y)), np.asarray(tail_day)]
        y = np.maximum(y, np.asarray(tail_move, float) - c / (1.0 + mm))
    return y


def band_start(d_centre, s):
    """Distance where REBALANCE's band rule (lab.rebalance.replay, policy 'band') moves money: s x the centre
    distance (s 0.6 in research/allocator/transfer_costs.json)."""
    return s * d_centre


def netted_liq_loss(leverage, mm, d, liq_extra, venue_share=0.5):
    """Loss of one liquidated mixed account, a fraction of the book's capital (lab.allocator.book_returns, netted):
    venue_share x L x (mm (1 + d) + liq_extra)."""
    return venue_share * leverage * (mm * (1.0 + d) + liq_extra)


# ---- 3. netted tail on priced days (M1315) -------------------------------------------------------------------------

def first_priced(R_a, R_b):
    """Index of the first day where either account moves (rows before it carry no price data)."""
    nz = np.flatnonzero((np.asarray(R_a) != 0) | (np.asarray(R_b) != 0))
    if not nz.size:
        raise ValueError("no priced day")
    return int(nz[0])


def pooled_tail(series, fit_garch, garch_filter, tail_model, frac=0.10):
    """One GPD for several accounts: each (R, X) is filtered by its own AR(1)-GARCH(1,1) (lab.tail_evt.fit_garch and
    garch_filter, as SIZING's cond_tail), the standardized excursions w = (X_t + mu_t) / sigma_t are pooled and fitted
    once (lab.tail_evt.TailModel). Returns ([p_1, p_2, ...], model, fits): p_j(x) = mean_t P(W >= (x + mu_t) /
    sigma_t), the average daily exceedance frequency of account j."""
    W, filt, fits = [], [], []
    for R, X in series:
        R, X = np.asarray(R, float), np.asarray(X, float)
        g = fit_garch(R)
        mu, s2, *_ = garch_filter(R, (g["mu"], g["phi"], g["omega"], g["a"], g["b"]))
        sig = np.sqrt(np.maximum(s2, 1e-16))
        W.append((X[1:] + mu) / sig)
        filt.append((mu, sig))
        fits.append({k: float(g[k]) for k in ("mu", "phi", "omega", "a", "b")} | {"ok": bool(g["ok"])})
    tm = tail_model(np.concatenate(W), frac=frac)
    ps = [(lambda x, mu=mu, sig=sig: float(np.mean(tm.sf((x + mu) / sig)))) for mu, sig in filt]
    return ps, tm, fits
