"""DYN2 (DYN2BUILD, 2026-12-24): the lane's pre-specified weekly policies over R933's 12 experts. New lane module;
R933's rules are called from lab/revdyn.py (frozen, read-only) wherever R933 defined them.

Every policy returns W (weeks x 12, R933's expert order, rows sum to 1), W[t] decided from weeks < t only; a NaN row
is a burn-in week and holds CASH in every accounting (lab/dyn2.clean_weights, lab/revdyn.meta_returns).
Inputs: G_net (weeks x 12, each expert's weekly net at the run's cost level), F_gross (weeks x 12, gross 1x),
cohort (R933's TID input: {t: array of the cohort-at-(t-1) returns over weeks t-26..t-1}), Z (weeks x 11, each
non-cash expert's end-of-week position, mean over the two assets, known at the end of week t).

- CASH, BETA_LONG, TSMOM_30d: one expert held throughout (TSMOM_30d is R933's best static).
- TREND_ENS: equal-risk mix of TSMOM_7d, TSMOM_30d and BREAKOUT_20d (trend ensembles across lookbacks, e.g. Hurst,
  Ooi and Pedersen 2017; Baltas and Kosowski 2013): weights proportional to 1 / sd of each one's gross weekly 1x
  return over weeks t-13..t-1; equal weights when no sd is positive; NaN rows for t < 13.
- TREND13: the sign of the equal-weight BTC + ETH book's trailing 13-week return (sum of BETA_LONG's gross weekly
  returns over t-13..t-1): BETA_LONG if positive, BETA_SHORT if negative, CASH if zero; NaN rows for t < 13.
- SM13, FS_Q, TID13: lab/revdyn.variant_weights (R933's rules, unchanged). TID13 takes any cohort series in R933's
  form; `cohort_from_panel` builds it from a weekly account panel and its top-1% membership (as
  scripts/run_x_revdyn.load_inputs), on any grid through `week_map_by_from`.
- DMA: dynamic model averaging (Raftery, Karny and Ettler 2010, Technometrics 52: 52-66; Koop and Korobilis 2012,
  International Economic Review 53: 867-886). Model k (one per non-cash expert): y_t = theta_k,t' [1, Z[t-1, k]] +
  e_k,t, y_t = the book's week-t gross return (BETA_LONG's), theta a random walk handled by forgetting: P_t|t-1 =
  P_t-1|t-1 / lambda, lambda = 0.99. Model probabilities: pi_t|t-1,k proportional to pi_t-1|t-1,k ^ alpha, alpha =
  0.99; pi_t|t,k proportional to pi_t|t-1,k N(y_t; yhat_k,t, F_k,t). Measurement variance V_k: bias-corrected EWMA
  of model k's squared one-step errors, kappa = 0.94 (stated choice; Koop and Korobilis use an EWMA estimator, their
  constant was not checked here). Priors: theta_0 = 0, P_0 = I, V = 0.01 until a first error. Averaged forecast
  yhat_t = sum_k pi_t|t-1,k yhat_k,t; the position is its sign: BETA_LONG if > 0, BETA_SHORT if < 0, CASH if 0,
  then the execution layer sizes it. NaN rows for t < 13 (burn-in, the shortest of R933's lookbacks).
"""
import math

import numpy as np
import pandas as pd

from lab import revdyn as rd

EXPERTS = rd.EXPERTS
CASH = rd.CASH
BETA_LONG = EXPERTS.index("BETA_LONG")
BETA_SHORT = EXPERTS.index("BETA_SHORT")
NONCASH = tuple(e for e in EXPERTS if e != "CASH")
POLICIES = ("CASH", "BETA_LONG", "TSMOM_30d", "TREND_ENS", "TREND13", "SM13", "FS_Q", "TID13", "DMA")
STATIC = ("CASH", "BETA_LONG", "TSMOM_30d")
TREND_ENS_MEMBERS = ("TSMOM_7d", "TSMOM_30d", "BREAKOUT_20d")
LOOKBACK = 13
DMA_LAMBDA = 0.99
DMA_ALPHA = 0.99
DMA_KAPPA = 0.94
DMA_P0 = 1.0
DMA_V0 = 1e-2
DMA_BURN = 13


def _one_hot(T, name):
    W = np.zeros((T, len(EXPERTS)))
    W[:, EXPERTS.index(name)] = 1.0
    return W


def trend_ens(F_gross, L=LOOKBACK, members=TREND_ENS_MEMBERS):
    F = np.asarray(F_gross, dtype=float)
    T = F.shape[0]
    idx = [EXPERTS.index(m) for m in members]
    W = np.full((T, len(EXPERTS)), np.nan)
    for t in range(L, T):
        sd = np.nan_to_num(F[t - L:t, idx]).std(axis=0, ddof=1)
        inv = np.where(sd > 0, 1.0 / np.where(sd > 0, sd, 1.0), 0.0)
        w = inv / inv.sum() if inv.sum() > 0 else np.full(len(idx), 1.0 / len(idx))
        W[t] = 0.0
        W[t, idx] = w
    return W


def trend13(F_gross, L=LOOKBACK):
    F = np.asarray(F_gross, dtype=float)
    T = F.shape[0]
    W = np.full((T, len(EXPERTS)), np.nan)
    for t in range(L, T):
        s = float(np.nansum(F[t - L:t, BETA_LONG]))
        W[t] = 0.0
        W[t, BETA_LONG if s > 0 else BETA_SHORT if s < 0 else CASH] = 1.0
    return W


def dma(y, Z, lam=DMA_LAMBDA, alpha=DMA_ALPHA, kappa=DMA_KAPPA, burn=DMA_BURN, p0=DMA_P0, v0=DMA_V0):
    """Dynamic model averaging over one regression per expert (see the module docstring).
    Returns W (T x 12), yhat (T,), prob (T x K: pi_t|t-1 used for week t's forecast)."""
    y = np.asarray(y, dtype=float)
    Z = np.asarray(Z, dtype=float)
    T, K = Z.shape
    theta = np.zeros((K, 2))
    P = np.tile(np.eye(2) * p0, (K, 1, 1))
    acc = np.zeros(K)
    wsum = 0.0
    logpi = np.full(K, -math.log(K))
    W = np.full((T, len(EXPERTS)), np.nan)
    yhat = np.full(T, np.nan)
    prob = np.full((T, K), np.nan)
    for t in range(1, T):
        x = np.column_stack([np.ones(K), np.nan_to_num(Z[t - 1])])
        Pp = P / lam
        f = (x * theta).sum(axis=1)
        V = acc / wsum if wsum > 0 else np.full(K, v0)
        F = np.einsum("ki,kij,kj->k", x, Pp, x) + V
        lp = alpha * logpi
        lp -= lp.max()
        pp = np.exp(lp)
        pp /= pp.sum()
        yhat[t] = float(pp @ f)
        prob[t] = pp
        if t >= burn:
            W[t] = 0.0
            W[t, BETA_LONG if yhat[t] > 0 else BETA_SHORT if yhat[t] < 0 else CASH] = 1.0
        if not np.isfinite(y[t]):
            P, logpi = Pp, np.log(pp)
            continue
        e = y[t] - f
        ll = -0.5 * (np.log(2 * math.pi * F) + e * e / F)
        post = np.log(pp) + ll
        logpi = post - (post.max() + math.log(np.exp(post - post.max()).sum()))
        gain = np.einsum("kij,kj->ki", Pp, x) / F[:, None]
        theta = theta + gain * e[:, None]
        P = Pp - np.einsum("ki,kj->kij", gain, np.einsum("ki,kij->kj", x, Pp))
        acc = kappa * acc + (1 - kappa) * e * e
        wsum = kappa * wsum + (1 - kappa)
    return W, yhat, prob


def end_of_week_positions(P, wk, n_weeks):
    """Z (weeks x 11): each non-cash expert's position held over the last hour of week t, mean over the assets."""
    wk = np.asarray(wk)
    Z = np.full((n_weeks, np.asarray(P).shape[2]), np.nan)
    for t in range(n_weeks):
        h = np.where(wk == t)[0]
        if len(h):
            Z[t] = np.asarray(P, dtype=float)[h.max()].mean(axis=0)
    return Z


def week_map_by_from(src_from, dst_from):
    """{source week number: target week number} for weeks that start at the same second."""
    pos = {int(a): j for j, a in enumerate(np.asarray(dst_from))}
    return {i: pos[int(a)] for i, a in enumerate(np.asarray(src_from)) if int(a) in pos}


def cohort_from_panel(panel, membership, n_weeks, week_map=None, L_max=26):
    """R933's TID input from a weekly account panel (account, week, ret_on_max_capital) and the trailing 13-week
    top-1% membership (account, week), as scripts/run_x_revdyn.load_inputs, through lab/revdyn.cohort_returns.
    week_map: optional {table week: policy-grid week}; rows without a target week are dropped."""
    pan = panel[["account", "week", "ret_on_max_capital"]].copy()
    mem = membership[["account", "week"]].copy()
    if week_map is not None:
        pan["week"] = pan.week.map(week_map)
        mem["week"] = mem.week.map(week_map)
        pan, mem = pan.dropna(subset=["week"]), mem.dropna(subset=["week"])
    pan = pan[(pan.week >= 0) & (pan.week < n_weeks)].astype({"week": int})
    mem = mem[(mem.week >= 0) & (mem.week < n_weeks)].astype({"week": int})
    accounts = np.sort(pd.unique(pd.concat([pan.account, mem.account])))
    idx = pd.Index(accounts)
    ret = np.full((len(accounts), n_weeks), np.nan)
    ret[idx.get_indexer(pan.account), pan.week.values] = pan.ret_on_max_capital.astype(float).values
    members = {int(w): idx.get_indexer(g.account.values) for w, g in mem.groupby("week")}
    return rd.cohort_returns(members, ret, range(1, n_weeks), L_max)


def policy_weights(name, G_net, F_gross, cohort=None, Z=None):
    """W (weeks x 12) of one policy of POLICIES."""
    G = np.asarray(G_net, dtype=float)
    T = G.shape[0]
    if name in STATIC:
        return _one_hot(T, name)
    if name == "TREND_ENS":
        return trend_ens(F_gross)
    if name == "TREND13":
        return trend13(F_gross)
    if name in ("SM13", "FS_Q", "TID13"):
        if name == "TID13" and cohort is None:
            raise ValueError("TID13 needs a cohort series (R933's form)")
        return rd.variant_weights(name, G, np.asarray(F_gross, dtype=float), cohort)
    if name == "DMA":
        if Z is None:
            raise ValueError("DMA needs the end-of-week positions Z")
        return dma(np.asarray(F_gross, dtype=float)[:, BETA_LONG], Z)[0]
    raise KeyError(name)
