"""R942 x_redeem_v1 (REDEEMLANE): the patient buy-and-redeem book on LST/LRT discounts.

Pure functions only; the data plumbing is in scripts/run_x_redeem.py and the forward window in
scripts/x_redeem_fwd.py. Every rule here is the frozen PREREG's (experiments/x_redeem_v1/PREREG.md, sha256
0e8a6d58...). Units: discounts, costs and excess in bp of the ticket; waits in days; amounts in ETH.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

BP = 1e4
H_BP_DAY = 1.13            # cash bar, bp per capital-day
BUFFER_DAYS = 5.0          # b
HAZARD_YR = 0.0533         # VENUEHAZ2 DeFi class (perp DEXs + bridges), Jeffreys mean
LGD = 0.20                 # assumed loss given a haircut
GAS_TX = 10                # WAITPRICE convention: 10 median L1 transactions per round trip
DEX_SLIP_BP = 1.0          # WAITPRICE DEX slippage beyond the block's quote
PERP_SIDE_BP = 4.5         # B2 perp cost per side
MARGIN = 0.5               # B2 perp margin per unit notional (idle, no yield)
MAX_OPEN = 4
MAX_PER_TOKEN = 2
EPISODE_GAP = 14
TAX = 0.314
CASH_YR_PCT = H_BP_DAY * 365 / 100.0
LIVRET_A_PCT = 1.70
STAKE_TICKETS = 10
ESCROW_SWITCH_TS = 1744929011          # 2025-04-17T22:30:11Z, EigenLayer escrow 7 d -> 14 d
RSETH_EXPLOIT_TS = 1776533735          # 2026-04-18T17:35:35Z
RSETH_STRESS_LOSS = 0.18


def allowance_bp_per_day() -> float:
    """a per day of (W + b): lambda x LGD, bp."""
    return BP * HAZARD_YR * LGD / 365.0


def gas_bp(median_eth: float, s_eth: float) -> float:
    """g: 10 median L1 transactions over the ticket, bp."""
    return BP * GAS_TX * median_eth / s_eth


def lido_wait(exit_wait: float) -> float:
    """L = max(exit_wait, 2) + 1 (lab.waitprice.predicted_wait_days with floor 2, lag 1)."""
    return max(float(exit_wait), 2.0) + 1.0


def escrow_days(ts: int) -> float:
    return 7.0 if ts < ESCROW_SWITCH_TS else 14.0


def threshold_bp(w_days: float, g: float, c: float) -> float:
    """k = h (W + b) + c g + a (W + b)."""
    return H_BP_DAY * (w_days + BUFFER_DAYS) + c * g + allowance_bp_per_day() * (w_days + BUFFER_DAYS)


def discount_bp(tokens_out: float, rate: float, s_eth: float) -> float:
    """d = 1e4 (q R / s - 1): positive when the tokens bought redeem for more than the ETH paid."""
    return BP * (tokens_out * rate / s_eth - 1.0)


def sell_discount_bp(eth_out: float, tokens_in: float, rate: float) -> float:
    """sd = 1e4 (1 - ETH out / (tokens in x R)): what a seller gives up against the redemption value."""
    return BP * (1.0 - eth_out / (tokens_in * rate))


def first_claim(t: int, w_days: float) -> int:
    return t + max(1, math.ceil(w_days - 1e-9))


def claim_day(t: int, w_days: float, paused) -> int:
    """C = t + max(1, ceil(W)); each paused daily block in (t, C] moves C one day later, repeated.

    `paused(u)` -> bool for a day index u."""
    c = first_claim(t, w_days)
    checked = t
    while True:
        extra = sum(1 for u in range(checked + 1, c + 1) if paused(u))
        checked = c
        if extra == 0:
            return c
        c += extra


def payout_eth(tokens: float, rate_entry: float, rate_claim: float, haircut: float = 0.0) -> float:
    """P = q min(R_t, R_C) (1 - H): amount fixed at the request, a rate fall passed on."""
    return tokens * min(rate_entry, rate_claim) * (1.0 - haircut)


def excess_b1_bp(payout: float, s_eth: float, g: float, c: float, days: int) -> float:
    """X = 1e4 (P / s - 1) - c (g + 1) - h D: the excess over cash per trade, bp of the ticket."""
    return BP * (payout / s_eth - 1.0) - c * (g + DEX_SLIP_BP) - H_BP_DAY * days


def excess_b2_bp(x_b1: float, funding_bp: float, c: float, days: int) -> float:
    """X2 = X + F - c 2 x 4.5 - 0.5 h D (margin idle)."""
    return x_b1 + funding_bp - c * 2.0 * PERP_SIDE_BP - MARGIN * H_BP_DAY * days


def episodes(days: list[int], gap: int = EPISODE_GAP) -> dict[int, int]:
    """day index -> episode id; a new episode starts after at least `gap` days without a qualifying day."""
    out, e, prev = {}, -1, None
    for d in sorted(set(days)):
        if prev is None or d - prev > gap:
            e += 1
        out[d] = e
        prev = d
    return out


def cluster_bootstrap(x: list[float], cl: list[int], draws: int = 10_000, seed: int = 20261225) -> dict:
    """Mean of x (ratio of sums) with episodes drawn with replacement; 2.5/97.5 percentiles."""
    if not x:
        return {"n": 0, "mean": None, "lo": None, "hi": None, "clusters": 0}
    groups: dict[int, list[float]] = {}
    for v, c in zip(x, cl):
        groups.setdefault(c, []).append(v)
    keys = sorted(groups)
    sums = [sum(groups[k]) for k in keys]
    ns = [len(groups[k]) for k in keys]
    rng = random.Random(seed)
    m = len(keys)
    stats = []
    for _ in range(draws):
        idx = [rng.randrange(m) for _ in range(m)]
        stats.append(sum(sums[i] for i in idx) / sum(ns[i] for i in idx))
    stats.sort()
    lo = stats[int(0.025 * (draws - 1))]
    hi = stats[int(math.ceil(0.975 * (draws - 1)))]
    return {"n": len(x), "mean": sum(x) / len(x), "lo": lo, "hi": hi, "clusters": m}


def added_value_pct(x_bp: list[float], s_eth: float, years: float, tickets: int = STAKE_TICKETS) -> float:
    """V = sum X s / 1e4 / (tickets s) / years x 100: %/yr of a 10-ticket stake."""
    return 100.0 * sum(v * s_eth / BP for v in x_bp) / (tickets * s_eth) / years


def after_tax(v_pct: float) -> float:
    return v_pct * (1.0 - TAX) if v_pct > 0 else v_pct


def verdict(boot: dict, v_after_tax: float, n_episodes: int, min_ep: int = 5, bar: float = 0.5) -> str:
    """T1/T3 rule: PASS, FAIL, NULL, INCONCLUSIVE (< 5 episodes) or NO_EVENT (no episode)."""
    if n_episodes == 0:
        return "NO_EVENT"
    if n_episodes < min_ep:
        return "INCONCLUSIVE"
    if boot["n"] and boot["mean"] > 0 and boot["lo"] > 0 and v_after_tax >= bar:
        return "PASS"
    if boot["n"] and boot["hi"] < 0:
        return "FAIL"
    return "NULL"


@dataclass
class Candidate:
    """One token-day that passes the entry conditions (before the caps)."""
    day: int
    token: str
    d: float
    k: float
    w: float
    tokens: float            # q, tokens received for s ETH
    rate: float              # R_t
    g: float                 # gas bp
    extra: dict = field(default_factory=dict)


@dataclass
class Trade:
    token: str
    entry: int
    claim: int
    d: float
    k: float
    w: float
    tokens: float
    rate_entry: float
    rate_claim: float
    g: float
    payout: float
    x: float
    episode: int = -1
    extra: dict = field(default_factory=dict)


def run_book(cands: dict[int, list[Candidate]], s_eth: float, c: float, claim_of, rate_at, haircut_of=None,
             max_open: int = MAX_OPEN, max_per_token: int = MAX_PER_TOKEN) -> list[Trade]:
    """Daily book: matured claims return first, then candidates by d - k descending until a cap binds.

    claim_of(cand) -> claim day index; rate_at(token, day) -> R; haircut_of(trade-like) -> H (default 0)."""
    open_: list[Trade] = []
    done: list[Trade] = []
    for day in sorted(cands):
        still = []
        for tr in open_:
            (done if tr.claim <= day else still).append(tr)
        open_ = still
        for cd in sorted(cands[day], key=lambda z: (-(z.d - z.k), z.token)):
            if len(open_) >= max_open:
                break
            if sum(1 for tr in open_ if tr.token == cd.token) >= max_per_token:
                continue
            if any(tr.token == cd.token and tr.entry == day for tr in open_):
                continue
            cl = claim_of(cd)
            r_c = rate_at(cd.token, cl)
            tr = Trade(cd.token, day, cl, cd.d, cd.k, cd.w, cd.tokens, cd.rate, r_c, cd.g, 0.0, 0.0,
                       extra=dict(cd.extra))
            h = haircut_of(tr) if haircut_of else 0.0
            tr.payout = payout_eth(cd.tokens, cd.rate, r_c, h)
            tr.x = excess_b1_bp(tr.payout, s_eth, cd.g, c, cl - day)
            open_.append(tr)
    return done + open_


def dk_ols(y: list[float], X: list[list[float]], t: list[int], lags: int = 30) -> dict:
    """Pooled OLS y = X b (X includes the constant) with Driscoll-Kraay SE: scores summed by period t,
    Bartlett-weighted Newey-West over periods up to `lags`."""
    import numpy as np
    y_ = np.asarray(y, float)
    X_ = np.asarray(X, float)
    b, *_ = np.linalg.lstsq(X_, y_, rcond=None)
    u = y_ - X_ @ b
    tt = np.asarray(t)
    periods = np.unique(tt)
    h = np.vstack([(X_[tt == p] * u[tt == p, None]).sum(axis=0) for p in periods])
    s = h.T @ h
    for lag in range(1, min(lags, len(periods) - 1) + 1):
        w = 1.0 - lag / (lags + 1.0)
        g = h[lag:].T @ h[:-lag]
        s += w * (g + g.T)
    xx_inv = np.linalg.inv(X_.T @ X_)
    v = xx_inv @ s @ xx_inv
    se = np.sqrt(np.diag(v))
    return {"b": b.tolist(), "se": se.tolist(), "t": (b / se).tolist(), "n": int(len(y_)),
            "periods": int(len(periods))}
