"""Bayesian allocator (brick 4 of the adaptive meta-strategy, docs/reviews/dynamic_strategy_20261222.md section 4).

Information, not orders (AGENTS.md rules 5-6). Pure functions, no network, no file writes. The allocator turns the
lab's published reads into one dynamic allocation:
1. Posterior of each strategy's mean daily return mu_k (bp/day of the capital given to it, at 1x): an empirical-Bayes
   prior N(beta x IS_k, sd_beta^2 IS_k^2 + beta^2 se_IS^2 + (tau IS_k)^2) from docs/reviews/truth_math_20261222
   (tau is on truth_math's ratio scale, scripts/truth_math.py fit_ratio, so its variance in bp is (tau IS)^2), then a
   normal-normal update with each published forward read (mean, se).
2. Posterior-predictive scenarios over one year (S draws, fixed seed): mu_k from its posterior, plus a block-bootstrap
   noise sum from the strategy's committed in-sample daily series (de-meaned, so the posterior sets the level), minus
   jump losses: Poisson counts at a hazard drawn from its Gamma(events + 0.5, exposure) posterior with empirical
   severities. Common shocks: a market crash day hits every exposed book; one Hyperliquid venue failure hits HLP and
   the carry's Hyperliquid leg in the same scenario. Leverage L scales a book's return and sets its liquidation
   threshold (lab.margin.liq_move per venue account, cross margin).
3. Allocation: maximise E[log(1 + R_p)] (Kelly growth) over w_k >= 0 with sum(w) <= 1 (the rest in cash), subject to
   CVaR_95(annual loss) <= c (Rockafellar-Uryasev auxiliary variable, sample-average approximation, scipy SLSQP),
   per-strategy caps (venue caps, gating) and linear exposure caps (total Hyperliquid). P(loss >= 20%) <= 5% is
   implied by CVaR_95 <= c whenever c <= 20% (CVaR_95 >= VaR_95), and checked. Fractional Kelly scales the risky
   weights (MacLean, Thorp and Ziemba 2010). rck_weights() is the Busseti, Ryu and Boyd (2016) cross-check.
4. Decision calendar: preposterior outcomes of a frozen read (PASS / NOT YET / FAIL) with their predictive
   probabilities and the posterior each leaves.
5. Stop rule for a real stake: lab.anytime_v2's e-process on the owner's daily P&L excess, plus a drawdown stop.
   Output CONTINUE or STOP and the e-value only.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import optimize, stats

from . import anytime_v2, margin

BP = 1e-4
DAYS = 365


# ---- units ---------------------------------------------------------------------------------------------------------

def capital_per_notional(leverage, legs=2):
    """Capital per unit notional of ONE leg for a book of `legs` legs, each margined at `leverage`: legs / L."""
    if leverage <= 0:
        raise ValueError("leverage must be positive")
    return legs / leverage


def stake_bp(per_leg_notional_bp, leverage, legs=2):
    """Return on capital (bp/day) of a book earning `per_leg_notional_bp` per unit notional of one leg: r x L / legs.
    R620's 'stake return = net x L/2' (experiments/a_orderly_clamp_fwd/PREREG.md:149) is legs = 2."""
    return per_leg_notional_bp / capital_per_notional(leverage, legs)


# ---- posterior -----------------------------------------------------------------------------------------------------

def shrinkage_prior(is_effect, is_se, beta, beta_lo, beta_hi, tau):
    """Empirical-Bayes prior (mean, variance) of the forward mean from an in-sample effect. sd_beta comes from the
    95% interval (hi - lo) / 3.92; tau is truth_math's unit-free heterogeneity (a share of IS)."""
    sd_beta = (beta_hi - beta_lo) / 3.92
    m = beta * is_effect
    v = sd_beta ** 2 * is_effect ** 2 + beta ** 2 * is_se ** 2 + (tau * is_effect) ** 2
    return float(m), float(v)


def normal_update(m0, v0, observations):
    """Closed-form normal-normal update of N(m0, v0) with independent observations [(mean, se), ...]."""
    prec, num = 1.0 / v0, m0 / v0
    for x, se in observations:
        prec += 1.0 / se ** 2
        num += x / se ** 2
    return num / prec, 1.0 / prec


def p_above(m, v, bar):
    """P(mu > bar) under N(m, v)."""
    return float(stats.norm.sf(bar, loc=m, scale=math.sqrt(v)))


def read_outcomes(m, v, n_new, sd_daily, design_effect=1.0, booked_sum=0.0, n_total=None, pass_mean=None,
                  fail_mean=0.0):
    """Preposterior analysis of a frozen read on a mean rule. The read's mean is (booked_sum + n_new x xbar) / n_total
    with xbar ~ N(mu, sd^2 D / n_new) and mu ~ N(m, v). PASS when the read's mean >= pass_mean, FAIL when <= fail_mean,
    NOT YET between. Returns {outcome: (probability, expected xbar given the outcome, se of xbar)}: the allocator then
    updates its posterior with (expected xbar, se), the read's expected effect under its frozen rule."""
    n_total = n_total or n_new
    se = sd_daily * math.sqrt(design_effect / n_new)
    pred_sd = math.sqrt(v + se ** 2)
    to_x = lambda c: (c * n_total - booked_sum) / n_new  # noqa: E731  threshold on the read mean -> on xbar
    cuts = [-np.inf, to_x(fail_mean) if fail_mean is not None else -np.inf,
            to_x(pass_mean) if pass_mean is not None else np.inf, np.inf]
    out = {}
    for name, lo, hi in (("FAIL", cuts[0], cuts[1]), ("NOT YET", cuts[1], cuts[2]), ("PASS", cuts[2], cuts[3])):
        a, b = (lo - m) / pred_sd, (hi - m) / pred_sd
        p = float(stats.norm.cdf(b) - stats.norm.cdf(a))
        if p < 1e-12:
            continue
        ex = m + pred_sd * float((stats.norm.pdf(a) - stats.norm.pdf(b)) / p)  # truncated-normal mean
        out[name] = (p, ex, se)
    return out


# ---- scenarios -----------------------------------------------------------------------------------------------------

def block_bootstrap_sums(series, horizon, block, rng, n):
    """n sums over `horizon` days of the de-meaned series, resampled in circular blocks of `block` days."""
    x = np.asarray(series, float)
    x = x[np.isfinite(x)]
    x = x - x.mean()
    k = int(math.ceil(horizon / block))
    starts = rng.integers(0, len(x), size=(n, k))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % len(x)
    return x[idx].reshape(n, -1)[:, :horizon].sum(axis=1)


def ar1_sum_sd(sd, rho, horizon):
    """Exact sd of a sum of `horizon` stationary AR(1) days with marginal sd and lag-1 correlation rho."""
    k = np.arange(1, horizon)
    return sd * math.sqrt(horizon + 2.0 * float(((horizon - k) * rho ** k).sum()))


def gamma_poisson_losses(events, exposure_years, severities, rng, n, horizon_years=1.0, rate=None, max_events=12):
    """Compounded loss fraction 1 - prod(1 - s_i) over Poisson arrivals in the horizon. The rate is drawn from its
    Gamma(events + 0.5, exposure) posterior per scenario (Jeffreys), or fixed at `rate` (sensitivity runs)."""
    lam = rng.gamma(events + 0.5, 1.0 / exposure_years, n) if rate is None else np.full(n, float(rate))
    counts = np.minimum(rng.poisson(lam * horizon_years), max_events)
    sev = np.asarray(severities, float)[rng.integers(0, len(severities), size=(n, max_events))]
    keep = np.arange(max_events)[None, :] < counts[:, None]
    return 1.0 - np.prod(np.where(keep, 1.0 - sev, 1.0), axis=1), counts


def annual_max_move(p0, x0, alpha, rng, n, days=DAYS, u=None):
    """Annual maximum of a daily adverse basket move with Pareto tail P(move >= x) = p0 (x / x0)^-alpha per day:
    P(M >= x) = 1 - exp(-days p0 (x / x0)^-alpha). p0 may be an array (a posterior draw per scenario)."""
    u = rng.random(n) if u is None else u
    e = -np.log(np.clip(u, 1e-300, 1.0))
    return x0 * (days * np.asarray(p0, float) / e) ** (1.0 / alpha)


def account_liq_move(leverage, mm, side):
    """Adverse uniform move that liquidates one venue account holding one side of the book at `leverage` (equity 1,
    notional L), by lab.margin.liq_move (maintenance on the notional at the moved price)."""
    return margin.liq_move(1.0, [(side * leverage, mm)])


def tail_index(thresholds, per_day_freq):
    """Least-squares slope of log frequency on log threshold: the Pareto tail index of daily adverse moves."""
    x, y = np.log(np.asarray(thresholds, float)), np.log(np.asarray(per_day_freq, float))
    return float(-np.polyfit(x, y, 1)[0])


@dataclass
class Shock:
    """A jump process: Gamma(events + 0.5, exposure) hazard per year, empirical severities (fraction of the exposed
    capital lost per event). `hits` maps a strategy id to the share of its capital exposed."""
    name: str
    events: float
    exposure_years: float
    severities: list
    hits: dict = field(default_factory=dict)
    rate: float | None = None      # fixed rate for sensitivity runs


@dataclass
class Book:
    """One strategy row in the units the scenarios need. mu in bp/day of the capital given to it at 1x."""
    id: str
    m: float
    v: float
    noise: np.ndarray | None = None      # committed in-sample daily series, bp/day of capital at 1x
    noise_block: int = 10
    noise_sum_sd: float | None = None    # Gaussian noise sum sd (bp, one year) when no daily series is committed
    levered: bool = False
    leverage_grid: tuple = (1.0,)
    mm: tuple = (0.05, 0.05)             # (long venue, short venue) maintenance rates
    venue_share: tuple = (0.5, 0.5)      # capital share on the long and short venue accounts
    liq_extra: float = 0.0               # re-entry cost after a liquidation, fraction of the liquidated notional
    crash_bp: float = 0.0                # loss on a crash day, bp of capital at 1x (scaled by L when levered)
    yield_bp: float = 0.0                # attached collateral yield, bp/day of capital, any leverage
    real_ok: bool = False                # gate passed AND owner checks done


def scenario_base(books, shocks, crash, basket, S=20_000, seed=20261222, horizon=DAYS, fx_sd_annual=None):
    """Common random numbers for every allocation run: mu draws, noise sums, jump losses, crash counts and the annual
    maximum basket moves. Returns a dict; scenario_returns() turns it into an (S, K) matrix for given leverages."""
    rng = np.random.default_rng(seed)
    base = {"S": S, "z": {}, "noise": {}, "shock": {}, "seed": seed}
    for b in books:
        base["z"][b.id] = rng.standard_normal(S)
        if b.noise is not None:
            base["noise"][b.id] = block_bootstrap_sums(b.noise, horizon, b.noise_block, rng, S)
        elif b.noise_sum_sd:
            base["noise"][b.id] = b.noise_sum_sd * rng.standard_normal(S)
        else:
            base["noise"][b.id] = np.zeros(S)
    for sh in shocks:
        loss, counts = gamma_poisson_losses(sh.events, sh.exposure_years, sh.severities, rng, S, horizon / DAYS,
                                            rate=sh.rate)
        base["shock"][sh.name] = (loss, counts, dict(sh.hits))
    lam = rng.gamma(crash["events"] + 0.5, 1.0 / crash["exposure_years"], S) if crash.get("rate") is None else \
        np.full(S, crash["rate"])
    base["crash_n"] = rng.poisson(lam * horizon / DAYS)
    p0 = rng.gamma(basket["events"] + 0.5, 1.0 / basket["days"], S)
    down = annual_max_move(p0, basket["down"], basket["alpha"], rng, S, horizon)
    up = annual_max_move(p0, basket["up"], basket["alpha"], rng, S, horizon)
    hit = base["crash_n"] > 0  # a crash year holds at least the crash day's measured basket move (its mark wick)
    base["move_down"] = np.where(hit, np.maximum(down, basket.get("crash_down", basket["down"])), down)
    base["move_up"] = np.where(hit, np.maximum(up, basket.get("crash_up", basket["up"])), up)
    base["fx"] = (np.exp(fx_sd_annual * rng.standard_normal(S) - 0.5 * fx_sd_annual ** 2) - 1.0
                  if fx_sd_annual else np.zeros(S))
    base["horizon"] = horizon
    return base


def book_returns(b, base, leverage=1.0, m=None, v=None):
    """Annual return per unit of capital (fraction, floored at -1) of one book at `leverage`, for every scenario."""
    m = b.m if m is None else m
    v = b.v if v is None else v
    L = leverage if b.levered else 1.0
    h = base["horizon"]
    mu = m + math.sqrt(max(v, 0.0)) * base["z"][b.id]
    r = L * (h * mu + base["noise"][b.id]) * BP + h * b.yield_bp * BP
    r = r - base["crash_n"] * b.crash_bp * L * BP
    if b.levered:
        # cross-margin venue accounts: long account liquidated by a down move, short account by an up move
        x_long = account_liq_move(L, b.mm[0], +1)
        x_short = account_liq_move(L, b.mm[1], -1)
        liq_long = base["move_down"] >= x_long
        liq_short = base["move_up"] >= x_short
        # the liquidated account loses its maintenance margin at the moved price plus the re-entry cost
        r = r - liq_long * b.venue_share[0] * L * (b.mm[0] * (1 - min(x_long, 1.0)) + b.liq_extra)
        r = r - liq_short * b.venue_share[1] * L * (b.mm[1] * (1 + x_short) + b.liq_extra)
    for loss, _, hits in base["shock"].values():
        if b.id in hits:
            r = r - hits[b.id] * loss  # loss of the exposed capital share (deposits do not scale with L)
    return np.maximum(r, -1.0)


# ---- allocation ----------------------------------------------------------------------------------------------------

def _cvar(loss, alpha=0.05):
    q = np.quantile(loss, 1 - alpha)
    tail = loss[loss >= q]
    return float(tail.mean()) if tail.size else float(q)


def portfolio_stats(R, w, cash, alpha=0.05):
    """Growth and tail figures of weights w on the (S, K) annual return matrix R, the rest in cash (annual)."""
    w = np.asarray(w, float)
    rp = cash + (R - cash) @ w
    loss = -rp
    return {"growth": float(np.mean(np.log1p(np.maximum(rp, -1 + 1e-9)))), "mean": float(rp.mean()),
            "cvar95": _cvar(loss, alpha), "var95": float(np.quantile(loss, 1 - alpha)),
            "p_loss20": float((loss >= 0.20).mean()), "sd": float(rp.std())}


def kelly_cvar(R, cash, c=0.10, alpha=0.05, ub=None, A=None, b=None, budget=1.0, x0=None):
    """max_w mean(log(1 + R_p)) s.t. w >= 0, w <= ub, sum(w) <= budget (None: no budget), A w <= b, and the
    Rockafellar-Uryasev CVaR: zeta + mean(max(0, loss - zeta)) / alpha <= c (c None: no CVaR). Solved by SLSQP on the
    sample average, with analytic (sub)gradients. Returns (w, info)."""
    R = np.asarray(R, float)
    S, K = R.shape
    X = R - cash
    ub = np.full(K, 1.0 if budget else 10.0) if ub is None else np.asarray(ub, float)
    active = ub > 0
    if not active.any():
        return np.zeros(K), {"status": "all gated", **portfolio_stats(R, np.zeros(K), cash, alpha)}

    def unpack(z):
        w = np.zeros(K)
        w[active] = z[:-1]
        return w, z[-1]

    def neg_growth(z):
        w, _ = unpack(z)
        g = 1.0 + cash + X @ w
        g = np.maximum(g, 1e-9)
        val = -np.mean(np.log(g))
        grad = np.zeros_like(z)
        grad[:-1] = -(X[:, active] / g[:, None]).mean(axis=0)
        return val, grad

    cons = []
    if c is not None:
        def ru(z):
            w, zeta = unpack(z)
            loss = -(cash + X @ w)
            return c - (zeta + np.maximum(loss - zeta, 0.0).mean() / alpha)

        def ru_jac(z):
            w, zeta = unpack(z)
            loss = -(cash + X @ w)
            ind = (loss > zeta).astype(float)
            jac = np.zeros_like(z)
            jac[:-1] = (ind[:, None] * X[:, active]).mean(axis=0) / alpha
            jac[-1] = -(1.0 - ind.mean() / alpha)
            return jac
        cons.append({"type": "ineq", "fun": ru, "jac": ru_jac})
    if budget is not None:
        cons.append({"type": "ineq", "fun": lambda z: budget - z[:-1].sum(),
                     "jac": lambda z: np.r_[-np.ones(active.sum()), 0.0]})
    if A is not None:
        A = np.atleast_2d(np.asarray(A, float))[:, active]
        b = np.atleast_1d(np.asarray(b, float))
        cons.append({"type": "ineq", "fun": lambda z: b - A @ z[:-1],
                     "jac": lambda z: np.c_[-A, np.zeros(len(b))]})
    bounds = [(0.0, u) for u in ub[active]] + [(-1.0, 1.0)]
    starts = [np.r_[np.minimum(ub[active], 0.05), 0.0]] if x0 is None else [np.r_[np.asarray(x0)[active], 0.0]]
    starts.append(np.r_[np.zeros(active.sum()), 0.0])
    best = None
    for s0 in starts:
        w0, _ = unpack(s0)
        s0[-1] = float(np.quantile(-(cash + X @ w0), 1 - alpha))
        res = optimize.minimize(neg_growth, s0, jac=True, method="SLSQP", bounds=bounds, constraints=cons,
                                options={"maxiter": 400, "ftol": 1e-12})
        w, _ = unpack(res.x)
        w = np.clip(w, 0.0, ub)
        st = portfolio_stats(R, w, cash, alpha)
        ok = c is None or st["cvar95"] <= c + 1e-3
        if best is None or (ok and (not best[2] or st["growth"] > best[1]["growth"])):
            best = (w, {**st, "status": res.message, "success": bool(res.success)}, ok)
    w, info, _ = best
    if c is not None and info["cvar95"] > c + 1e-3:   # SLSQP stalled on the kink: scale the risky part down
        w = _scale_to(R, w, cash, lambda s: s["cvar95"] <= c, alpha)
        info = {**portfolio_stats(R, w, cash, alpha), "status": "scaled to the CVaR bound", "success": True}
    return w, info


def _scale_to(R, w, cash, ok, alpha=0.05):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(portfolio_stats(R, w * mid, cash, alpha)) else (lo, mid)
    return w * lo


def rck_weights(R, cash, drawdown=0.20, prob=0.05, ub=None, budget=1.0):
    """Busseti, Ryu and Boyd (2016) risk-constrained Kelly, one period: max mean log(1 + R_p) s.t.
    log mean((1 + R_p)^-lam) <= 0 with lam = log(prob) / log(1 - drawdown), which bounds P(wealth ever <= 1 -
    drawdown) by prob in their model. Cross-check of kelly_cvar."""
    R = np.asarray(R, float)
    S, K = R.shape
    X = R - cash
    lam = math.log(prob) / math.log(1.0 - drawdown)
    ub = np.ones(K) if ub is None else np.asarray(ub, float)

    def f(w):
        g = np.maximum(1.0 + cash + X @ w, 1e-9)
        return -np.mean(np.log(g)), -(X / g[:, None]).mean(axis=0)

    def con(w):
        g = np.maximum(1.0 + cash + X @ w, 1e-9)
        return -(np.log(np.mean(g ** -lam)))

    cons = [{"type": "ineq", "fun": con}]
    if budget is not None:
        cons.append({"type": "ineq", "fun": lambda w: budget - w.sum()})
    res = optimize.minimize(f, np.minimum(ub, 0.01), jac=True, method="SLSQP", bounds=[(0, u) for u in ub],
                            constraints=cons, options={"maxiter": 400, "ftol": 1e-12})
    return np.clip(res.x, 0, ub), lam


def allocate(books, base, cash_annual, c=0.10, venue_caps=None, hl_cap=None, hl_share=None, gated=False,
             leverage_cap=2.0, posteriors=None, alpha=0.05):
    """Best risk-constrained Kelly allocation over the leverage grid of each levered book (<= leverage_cap).
    venue_caps: {book id: max weight}; hl_cap with hl_share {book id: share of its capital on Hyperliquid} adds
    sum(share x w) <= hl_cap. gated: only books with real_ok may get weight. posteriors: {id: (m, v)} overrides."""
    posteriors = posteriors or {}
    ids = [b.id for b in books]
    ub = np.ones(len(books))
    for i, b in enumerate(books):
        if venue_caps and b.id in venue_caps:
            ub[i] = min(ub[i], venue_caps[b.id])
        if gated and not b.real_ok:
            ub[i] = 0.0
    A = bvec = None
    if hl_cap is not None and hl_share:
        A = np.array([[hl_share.get(i, 0.0) for i in ids]])
        bvec = np.array([hl_cap])
    grids = [tuple(x for x in b.leverage_grid if x <= leverage_cap + 1e-9) or (1.0,) if b.levered else (1.0,)
             for b in books]
    best = None
    for combo in np.array(np.meshgrid(*grids)).T.reshape(-1, len(books)):
        R = np.column_stack([book_returns(b, base, lev, *posteriors.get(b.id, (None, None)))
                             for b, lev in zip(books, combo)])
        w, info = kelly_cvar(R, cash_annual, c=c, alpha=alpha, ub=ub, A=A, b=bvec)
        if info.get("p_loss20", 0) > 0.05:
            w = _scale_to(R, w, cash_annual, lambda s: s["p_loss20"] <= 0.05 and (c is None or s["cvar95"] <= c),
                          alpha)
            info = {**portfolio_stats(R, w, cash_annual, alpha), "status": "scaled to P(loss>=20%)<=5%"}
        if best is None or info["growth"] > best["info"]["growth"] + 1e-12:
            best = {"w": w, "leverage": dict(zip(ids, map(float, combo))), "info": info, "R": R}
    return best


def fractional(best, cash_annual, fractions=(1.0, 0.5, 0.25), alpha=0.05):
    """Full, half and quarter Kelly: the risky weights scaled, the rest in cash, at the chosen leverages."""
    out = {}
    for f in fractions:
        w = best["w"] * f
        out[f] = {"w": w, **portfolio_stats(best["R"], w, cash_annual, alpha)}
    return out


def eur_stats(R, w, cash_usd, fx, eur_cash, alpha=0.05):
    """EUR-base figures of USD weights: (1 + R)(1 + fx) - 1 on the USD capital, the cash part in EUR cash."""
    w = np.asarray(w, float)
    risky = (((1.0 + R) * (1.0 + fx)[:, None]) - 1.0) @ w
    rp = risky + (1.0 - w.sum()) * eur_cash
    loss = -rp
    return {"mean": float(rp.mean()), "cvar95": _cvar(loss, alpha), "var95": float(np.quantile(loss, 1 - alpha)),
            "growth": float(np.mean(np.log1p(np.maximum(rp, -1 + 1e-9))))}


# ---- stop rule -----------------------------------------------------------------------------------------------------

def stop_rule(daily_pnl, stake, hurdle_bp=0.0, drawdown_stop=0.25, **monitor_kw):
    """CONTINUE or STOP for a real stake from its daily P&L (currency units) and the stake. The e-process
    (lab.anytime_v2.monitor) runs on the daily SHORTFALL hurdle - pnl / stake (bp), so it grows when the mean excess
    is negative; it STOPs once it crosses its threshold (E >= 40 by default). The drawdown stop fires when the
    cumulative P&L falls below -drawdown_stop x stake (the money mapping's 25%). Returns only the word and the
    e-value."""
    x = np.asarray(daily_pnl, float)
    x = x[np.isfinite(x)]
    short = hurdle_bp - x / stake / BP
    res = anytime_v2.monitor(short, **monitor_kw)
    vals = [v for v in res["log_e"] if v is not None]
    log_e = vals[-1] if vals else 0.0
    cum = np.cumsum(x)
    dd_hit = bool(cum.size and cum.min() <= -drawdown_stop * stake)
    word = "STOP" if (res["first_cross"] is not None or dd_hit) else "CONTINUE"
    return {"decision": word, "e_value": float(math.exp(min(log_e, 700.0)))}
