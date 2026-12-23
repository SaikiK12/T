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
    netted: bool = False                 # M1103: liquidations from the netted accounts' own tails (base['acct_*'])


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
    # one tail index for both sides unless the basket gives one per side (side_tail, the v2 TAILEVT hook)
    down = annual_max_move(p0, basket["down"], basket.get("alpha_down", basket["alpha"]), rng, S, horizon)
    up = annual_max_move(p0, basket["up"], basket.get("alpha_up", basket["alpha"]), rng, S, horizon)
    hit = base["crash_n"] > 0  # a crash year holds at least the crash day's measured basket move (its mark wick)
    base["move_down"] = np.where(hit, np.maximum(down, basket.get("crash_down", basket["down"])), down)
    base["move_up"] = np.where(hit, np.maximum(up, basket.get("crash_up", basket["up"])), up)
    base["fx"] = (np.exp(fx_sd_annual * rng.standard_normal(S) - 0.5 * fx_sd_annual ** 2) - 1.0
                  if fx_sd_annual else np.zeros(S))
    acc = basket.get("accounts")
    if acc:   # M1103 netted accounts: drawn after every other draw, so the rest of the scenarios is unchanged
        k = acc.get("events", 1)
        g = rng.gamma(k + 0.5, 1.0 / (k + 0.5), S)       # rate multiplier, mean 1 (the basket's Jeffreys device)
        mk = annual_max_from_freq(acc["x"], acc["f_kraken"], rng, S, horizon, g)
        mh = annual_max_from_freq(acc["x"], acc["f_hl"], rng, S, horizon, g)
        s = np.asarray(acc["net_share"], float)[rng.integers(0, len(acc["net_share"]), S)]
        floor_k, floor_h = netted_crash_floor(s, basket.get("crash_down", basket["down"]),
                                              basket.get("crash_up", basket["up"]))
        base["acct_kraken"] = np.where(hit, np.maximum(mk, floor_k), mk)
        base["acct_hl"] = np.where(hit, np.maximum(mh, floor_h), mh)
    base["horizon"] = horizon
    return base


def mixed_liq_moves(leverage, mm_k, mm_h):
    """M1103 (SIZING, scripts/run_x_sizing.py liq_dist): liquidation distances (d_kraken, d_hl), as a fraction of each
    account's gross notional, of a two-direction book at leverage L. Capital 1, gross notional N = L / 2 on each
    account, equities at REBALANCE's centre split (lab.rebalance.centre_split); each account holds longs and shorts,
    so its distance is the short-side formula (e / N - mm) / (1 + mm), the smaller of the two one-leg distances."""
    from .rebalance import centre_split, distance
    N = leverage / 2.0
    e_k, e_h = centre_split(1.0, N, mm_k, mm_h)
    return distance(e_k, N, mm_k, -1), distance(e_h, N, mm_h, -1)


def annual_max_from_freq(x_grid, freq, rng, n, days=DAYS, g=None, u=None):
    """Annual maximum M of a daily adverse excursion whose per-day exceedance frequency f(x) is tabulated on an
    increasing grid (non-increasing f): P(M >= x) = 1 - exp(-days g f(x)), g a per-scenario rate multiplier (None: 1).
    Inverts at u ~ U(0, 1): M solves f(M) = -ln(u) / (days g), log-log interpolation between grid points. Targets above
    the largest frequency give the first grid point; targets below the smallest positive frequency give the last x
    with a positive frequency (a bounded tail ends there)."""
    x, f = np.asarray(x_grid, float), np.asarray(freq, float)
    ok = f > 0
    x, f = x[ok], np.minimum.accumulate(f[ok])
    u = rng.random(n) if u is None else np.asarray(u, float)
    g = np.ones(n) if g is None else np.asarray(g, float)
    t = -np.log(np.clip(u, 1e-300, 1.0)) / (days * g)
    lt = np.log(np.clip(t, f[-1], f[0]))
    # np.interp needs increasing abscissae: log f decreases along the grid, so reverse both
    return np.exp(np.interp(lt, np.log(f[::-1]), np.log(x[::-1])))


def netted_crash_floor(net_share, wick_down, wick_up):
    """Adverse move of each mixed account on a crash day (SIZING post hoc (a)): the Kraken account's net long share s
    of its gross notional (the Hyperliquid account holds the other legs, net -s) times the market wick. A down wick
    hurts the net long side, an up wick the net short side. Returns (kraken, hl) per scenario."""
    s = np.asarray(net_share, float)
    k = np.maximum(wick_down * np.maximum(s, 0.0), wick_up * np.maximum(-s, 0.0))
    h = np.maximum(wick_down * np.maximum(-s, 0.0), wick_up * np.maximum(s, 0.0))
    return k, h


def book_returns(b, base, leverage=1.0, m=None, v=None):
    """Annual return per unit of capital (fraction, floored at -1) of one book at `leverage`, for every scenario."""
    m = b.m if m is None else m
    v = b.v if v is None else v
    L = leverage if b.levered else 1.0
    h = base["horizon"]
    mu = m + math.sqrt(max(v, 0.0)) * base["z"][b.id]
    r = L * (h * mu + base["noise"][b.id]) * BP + h * b.yield_bp * BP
    r = r - base["crash_n"] * b.crash_bp * L * BP
    if b.levered and b.netted:
        # M1103: two mixed accounts, each liquidated by its own annual maximum adverse excursion (base['acct_*'])
        if "acct_kraken" not in base:
            raise ValueError(f"{b.id} is netted: the basket needs 'accounts' (lab.allocator.scenario_base)")
        d_k, d_h = mixed_liq_moves(L, b.mm[0], b.mm[1])
        r = r - (base["acct_kraken"] >= d_k) * b.venue_share[0] * L * (b.mm[0] * (1 + d_k) + b.liq_extra)
        r = r - (base["acct_hl"] >= d_h) * b.venue_share[1] * L * (b.mm[1] * (1 + d_h) + b.liq_extra)
    elif b.levered:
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
             leverage_cap=2.0, posteriors=None, alpha=0.05, mean_fn=None, transform=None):
    """Best risk-constrained Kelly allocation over the leverage grid of each levered book (<= leverage_cap).
    venue_caps: {book id: max weight}; hl_cap with hl_share {book id: share of its capital on Hyperliquid} adds
    sum(share x w) <= hl_cap. gated: only books with real_ok may get weight. posteriors: {id: (m, v)} overrides.
    mean_fn(book, leverage) -> (m, v) or None: a leverage-dependent mean (the CAPACITY and transfer-cost hooks);
    transform(R) -> R: applied to each leverage combination's matrix before the optimisation (the EUR after-tax
    hook, cash_annual then being the EUR cash rate). Both None reproduce the original allocator exactly."""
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
        cols = []
        for bk, lev in zip(books, combo):
            mv = mean_fn(bk, float(lev)) if mean_fn is not None else None
            cols.append(book_returns(bk, base, lev, *(mv if mv is not None else posteriors.get(bk.id, (None, None)))))
        R = np.column_stack(cols)
        if transform is not None:
            R = transform(R)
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


# ---- v2 hooks (ALLOCATOR2, docs/reviews/allocator_v2_20261223.md) -------------------------------------------------
# Each hook is an explicit input; scripts/allocate.py run makes them the defaults and `run --legacy` uses none.

def size_adjusted_mean(m, netted_bp, drag_bp_day, leverage):
    """CAPACITY hook (docs/reviews/kraken_capacity_20261223.md, 'Proposed allocator change'): the mean per unit
    leverage at a size, m(S, L) = m + netted - drag(S, L) / L, so that L m(S, L) = L (m + netted) - drag(S, L).
    m is the posterior (bp/day at 1x), which nets the costs measured at R510's walk size (netted, bp/day at 1x);
    drag(S, L) is the size-dependent cost in bp/day of the book's capital at leverage L."""
    if leverage <= 0:
        raise ValueError("leverage must be positive")
    return m + netted_bp - drag_bp_day / leverage


def _interp_log(points, x, below="flat"):
    """Linear interpolation in log x on sorted (x, y) points; flat above the last point; below the first point flat
    (below='flat') or y x x0 / x (below='inverse', a fixed cost spread over less capital)."""
    pts = sorted(points)
    if x <= pts[0][0]:
        return pts[0][1] * (pts[0][0] / x if below == "inverse" else 1.0)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            t = (math.log(x) - math.log(x0)) / (math.log(x1) - math.log(x0))
            return y0 + t * (y1 - y0)
    return pts[-1][1]


def grid_cost(table, capital_eur, leverage, below="flat"):
    """bp/day of the book's capital from {leverage: [(capital_eur, bp_day), ...]}: linear in log capital between the
    table's sizes (outside them: see _interp_log), linear in leverage between the table's leverages and extrapolated
    along the last (or first) segment outside them, floored at 0 (drag grows about linearly with L)."""
    levs = sorted(table)
    vals = [_interp_log(table[x], capital_eur, below) for x in levs]
    if len(levs) == 1:
        return vals[0]
    i = 0 if leverage <= levs[0] else len(levs) - 2
    for j in range(len(levs) - 1):
        if levs[j] <= leverage <= levs[j + 1]:
            i = j
            break
    t = (leverage - levs[i]) / (levs[i + 1] - levs[i])
    return max(0.0, vals[i] + t * (vals[i + 1] - vals[i]))


def fixed_transfer_bp_day(usd_per_week, capital_eur, eurusd, weeks=52.0):
    """Transfer-cost default: a fixed USD amount a week (withdrawal fees) over a year, in bp/day of the book's EUR
    capital: usd_per_week x weeks / (eurusd x capital) / 365 / 1e-4 (eurusd = USD per EUR)."""
    return usd_per_week * weeks / (eurusd * capital_eur) / DAYS / BP


def transfer_cost_fn(spec, eurusd):
    """transfer_cost_bp_day(stake_eur, L) from a parsed research/allocator/transfer_costs.json (REBALANCE's table) or
    the default spec {'usd_per_week': x}. A table is {'rows': [{'stake_eur', 'leverage', 'bp_day'}, ...]} (bp/day of
    the book's capital); below its smallest stake the cost scales as 1 / stake (fixed fees), above its largest flat."""
    if spec.get("rows"):
        table = {}
        for r in spec["rows"]:
            table.setdefault(float(r["leverage"]), []).append((float(r["stake_eur"]), float(r["bp_day"])))
        return lambda stake_eur, L: grid_cost(table, stake_eur, L, below="inverse")
    usd = float(spec["usd_per_week"])
    return lambda stake_eur, L: fixed_transfer_bp_day(usd, stake_eur, eurusd)


def weibull_mean_life(median_days, k):
    """EDGESURVIVAL hook: mean of a Weibull life from its median and shape k, lambda = median / ln(2)^(1/k),
    mean = lambda Gamma(1 + 1/k). Used where the allocator needs an episode life: the bootstrap block length."""
    lam = median_days / math.log(2.0) ** (1.0 / k)
    return lam * math.gamma(1.0 + 1.0 / k)


def decay_factor(half_life_days, horizon_days=DAYS):
    """Mean of 2^(-t / H) over t in [0, horizon]: H / (T ln 2) (1 - 2^(-T / H)). The share of today's level a
    mechanism keeps on average over the horizon if its level decays with half-life H (a sensitivity only)."""
    T, H = float(horizon_days), float(half_life_days)
    return H / (T * math.log(2.0)) * (1.0 - 2.0 ** (-T / H))


def radar_caps(alarms, now, max_age_days=10, attached=None):
    """ANNOUNCE hook (research/discovery/radar/README.md, 'Proposed allocator hook'): {book id: 0.0} for every book
    whose radar level is KILL or ALARM, plus the rows attached to it (attached: {row id: book id}, population.csv
    attach_to). A wrong schema, a missing or unparsable generated_utc, or a file older than max_age_days returns {}
    and changes nothing. alarms: the parsed alarms.json; now: a timezone-aware datetime."""
    import datetime as _dt
    if not isinstance(alarms, dict) or alarms.get("schema") != "radar-alarms/1":
        return {}
    try:
        t = _dt.datetime.strptime(alarms["generated_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)
    except (KeyError, TypeError, ValueError):
        return {}
    if not _dt.timedelta(0) <= now - t <= _dt.timedelta(days=max_age_days):
        return {}
    caps = {e["id"]: 0.0 for e in alarms.get("strategies", []) if e.get("level") in ("KILL", "ALARM")}
    for row, book in (attached or {}).items():
        if book in caps:
            caps[row] = 0.0
    return caps


def eur_after_tax(R_usd, s, usd_share, tax):
    """EURBASE hook: (S, K) annual returns in EUR after the flat tax of the allocator's USD book matrix, unhedged
    (h* = 0, docs/reviews/eur_base_20261223.md section 6): R_EUR = r + (u + r) s per book (lab.eur_base.eur_return),
    then gains x (1 - tax), losses kept whole (no refund). usd_share: per book share of its capital held in USD."""
    from . import eur_base
    K = np.asarray(R_usd).shape[1]
    return eur_base.eur_matrix(R_usd, s, list(usd_share), [0.0] * K, [0.0] * K, tax=tax)


def beat_probability(R, w, cash):
    """P(portfolio return over the horizon > cash): the share of scenarios where weights w on R, the rest at the
    cash rate, beat cash alone."""
    w = np.asarray(w, float)
    rp = cash + (np.asarray(R, float) - cash) @ w
    return float((rp > cash).mean())


def side_tail(x_grid, freq, days, events=1, x_min=0.15):
    """TAILEVT hook, one side at a time: the Pareto P(X >= x) = p0 (x / x0)^-alpha per day, p0 = (events + 0.5) /
    days (the allocator's posterior-mean rate), fitted by least squares of ln f on ln x over the grid points
    x >= x_min with this side's own slope (lab.tail_evt.allocator_basket forces the heavier side's slope on both):
    alpha = -slope, x0 = exp(mean(ln x) + (mean(ln f) - ln p0) / alpha). Returns (alpha, x0)."""
    x, f = np.asarray(x_grid, float), np.asarray(freq, float)
    ok = (x >= x_min) & (f > 0)
    if ok.sum() < 2:
        raise ValueError(f"need two positive frequencies at x >= {x_min}")
    a, b = np.log(x[ok]), np.log(f[ok])
    alpha = float(-np.polyfit(a, b, 1)[0])
    p0 = (events + 0.5) / days
    return alpha, float(math.exp(a.mean() + (b.mean() - math.log(p0)) / alpha))


def ladder_interest(amount, ladder):
    """Yearly after-tax interest (EUR) of `amount` placed down the EUR cash ladder [(name, gross, tax, cap)]
    (lab.eur_base.cash_ladder order); 0 for amount <= 0."""
    if amount <= 0:
        return 0.0
    from . import eur_base
    return float(amount) * eur_base.cash_ladder(amount, ladder)[0]


def barbell_weight(q99, stake, core_interest, w_max=1.0, tol=1e-10):
    """M934 barbell (SIZING, x_sizing_v1 R874): the largest sleeve share w in [0, w_max] with
    w x stake x q99 <= core_interest((1 - w) x stake), i.e. the sleeve's 99% one-year loss (q99 per unit of its
    capital) at most the core's yearly interest. q99 <= 0 (no loss at the 99% level) gives w_max. Bisection: the
    left side rises and the right side falls with w."""
    if q99 <= 0:
        return float(w_max)
    gap = lambda w: core_interest((1.0 - w) * stake) - w * stake * q99  # noqa: E731
    if gap(w_max) >= 0:
        return float(w_max)
    lo, hi = 0.0, float(w_max)
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if gap(mid) >= 0 else (lo, mid)
    return lo


def barbell_stats(R_sleeve, w, stake, core_interest):
    """Owner figures of a barbell over one year (EUR): the sleeve's share w of the stake on scenario returns
    R_sleeve (per unit of its capital, after tax), the rest in the core. Losses are positive numbers."""
    R = np.asarray(R_sleeve, float)
    core = core_interest((1.0 - w) * stake)
    alone = core_interest(stake)
    total = w * stake * R + core
    loss = -total
    return {"w": float(w), "sleeve_eur": float(w * stake), "core_eur": float((1.0 - w) * stake),
            "core_interest_eur": float(core), "ladder_alone_eur": float(alone), "eur_yr": float(total.mean()),
            "over_ladder_eur_yr": float(total.mean() - alone), "p_loss_1y": float((total < 0).mean()),
            "one_in_20_loss_eur": float(np.quantile(loss, 0.95)), "one_in_100_loss_eur": float(np.quantile(loss, 0.99)),
            "p_beat_ladder": float((total > alone).mean())}
