"""REVERSE-3 R933 (experiments/x_revdyn_v1): frozen meta-policies, switching costs, selection rule, forward guards.

New lane module (REV3-PREREG, 2026-12-24); edits no shared module. Pure functions on weekly matrices
(weeks x experts, fractions of notional). A weight row W[t] is decided from data of weeks < t only.

Experts (fixed rules, none fitted to data): R930's rule library (lab/revtop_clone.py) on an equal-weight BTC + ETH
book, BETA long and short, and CASH (1.13 bp a day), weekly net returns at 1x/2x/3x costs (4.5 bp per side x c,
1-hour delay, Binance funding) as built by scripts/rev3_data.py experts.

Meta-policies (6 variants, in simplicity order; ties of the selection rule go to the earlier one):
- SM4, SM13: strategy momentum, equal weight on the 3 experts with the best trailing 4 (13) week net return.
- FS_Q, FS_M: Fixed-Share (Herbster and Warmuth 1998) on losses (B - clip(g, -B, B)) / 2B, B = 0.10, with the
  theory-tuned rates for T = 52 weeks and m = 4 (FS_Q, a switch a quarter) or m = 13 (FS_M, a switch every 4 weeks)
  switches: alpha = m / (T - 1), eta = sqrt(8 ((m + 1) ln N + (T - 1) H(alpha)) / T).
- TID13, TID26: the trader-informed detector: weights = returns-based style weights (Sharpe 1992; b >= 0, sum 1,
  ridge 1e-6 x mean diagonal) of the cohort currently in the GMX trailing 13-week top 1% (cohort fixed at week t-1),
  equal-weight mean of clip(weekly return on max capital, -1, 1), regressed on the experts' gross 1x returns over
  weeks t-L..t-1 (L = 13, 26). Fewer than ceil(L / 2) cohort weeks: all CASH.
Switching: every change of weight pays c x 4.5 bp per unit of |dW| on non-cash experts (no netting across experts:
conservative), on top of the experts' own costs.
"""
import math
import os

import numpy as np
from scipy import optimize

EXPERTS = ("TSMOM_1d", "TSMOM_7d", "TSMOM_30d", "MR_1h", "MR_1d", "CARRY", "BASIS", "BREAKOUT_20d", "CASCADE_FADE",
           "BETA_LONG", "BETA_SHORT", "CASH")
CASH = EXPERTS.index("CASH")
VARIANTS = ("SM4", "SM13", "FS_Q", "FS_M", "TID13", "TID26")
COST_BP = 4.5
CASH_BP_DAY = 1.13
LIVRET_A = 0.017
TAX = 0.314
FS_B = 0.10
FS_T = 52
FS_M_SWITCHES = {"FS_Q": 4, "FS_M": 13}
SM_LOOKBACK = {"SM4": 4, "SM13": 13}
SM_TOP = 3
TID_LOOKBACK = {"TID13": 13, "TID26": 26}
RIDGE = 1e-6
SCORE_FROM = 26                 # first scored grid week for every variant (TID26 needs weeks 0..25)
NW_LAG = 4
T_PASS = 2.0
WEEK_S = 7 * 86400
CUT_S = 1790812800              # 2026-10-01T00:00:00Z
FWD_END_S = 1814313600          # 2027-06-30T00:00:00Z (exclusive end of the forward window)
READ_FROM_S = 1814317200        # 2027-06-30T01:00:00Z
N_FWD_WEEKS = 39                # 38 x 7 days + a last week of 6 days


def forward_weeks():
    """The forward grid: [from, to) pairs from 2026-10-01 00:00Z; the last week ends 2027-06-30 00:00Z (6 days)."""
    out = []
    a = CUT_S
    while a < FWD_END_S:
        out.append((a, min(a + WEEK_S, FWD_END_S)))
        a += WEEK_S
    assert len(out) == N_FWD_WEEKS and out[-1][1] == FWD_END_S
    return out


class TooEarly(Exception):
    pass


class AlreadyRead(Exception):
    pass


def refuse_before(now_s, read_from_s=READ_FROM_S):
    """Raise TooEarly unless now is on or after the frozen read time."""
    if now_s < read_from_s:
        raise TooEarly(f"refused: R933's forward data may be fetched or read only on or after 2027-06-30T01:00Z "
                       f"(now {now_s:.0f} < {read_from_s})")


def claim_once(marker):
    """Create the one-shot read marker atomically; raise AlreadyRead when it exists (a second read is refused)."""
    os.makedirs(os.path.dirname(os.path.abspath(marker)), exist_ok=True)
    try:
        fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise AlreadyRead(f"refused: {marker} exists, R933's forward read already started once")
    os.close(fd)


def binary_entropy(a):
    return 0.0 if a <= 0 or a >= 1 else -a * math.log(a) - (1 - a) * math.log(1 - a)


def fixed_share_params(n, m, T=FS_T):
    alpha = m / (T - 1)
    eta = math.sqrt(8.0 * ((m + 1) * math.log(n) + (T - 1) * binary_entropy(alpha)) / T)
    return eta, alpha


def fs_weights(G, eta, alpha, B=FS_B):
    """Fixed-Share weights: W[0] uniform; W[t+1] = (1 - alpha) v + alpha / N, v ∝ W[t] exp(-eta loss_t)."""
    G = np.asarray(G, dtype=float)
    T, N = G.shape
    W = np.empty((T, N))
    w = np.full(N, 1.0 / N)
    for t in range(T):
        W[t] = w
        loss = (B - np.clip(np.nan_to_num(G[t]), -B, B)) / (2 * B)
        v = w * np.exp(-eta * loss)
        v /= v.sum()
        w = (1 - alpha) * v + alpha / N
    return W


def sm_weights(G, L, k=SM_TOP):
    """Strategy momentum: W[t] = 1/k on the k experts with the largest sum of G over t-L..t-1 (ties by expert
    order); NaN rows for t < L."""
    G = np.asarray(G, dtype=float)
    T, N = G.shape
    W = np.full((T, N), np.nan)
    for t in range(L, T):
        s = np.nan_to_num(G[t - L:t]).sum(axis=0)
        order = np.lexsort((np.arange(N), -s))[:k]
        W[t] = 0.0
        W[t, order] = 1.0 / k
    return W


def style_weights(R, F, ridge=RIDGE):
    """min ||R - F b||^2 + lam ||b||^2, b >= 0, sum b = 1 (lam = ridge x mean diag F'F), SLSQP from uniform."""
    R = np.asarray(R, dtype=float)
    F = np.asarray(F, dtype=float)
    N = F.shape[1]
    A = F.T @ F
    lam = ridge * max(float(np.trace(A)) / N, 1e-12)
    Q = A + lam * np.eye(N)
    c = F.T @ R

    def f(b):
        return float(b @ Q @ b - 2 * c @ b)

    def g(b):
        return 2 * (Q @ b - c)

    res = optimize.minimize(f, np.full(N, 1.0 / N), jac=g, method="SLSQP", bounds=[(0.0, 1.0)] * N,
                            constraints=[{"type": "eq", "fun": lambda b: b.sum() - 1.0, "jac": lambda b: np.ones(N)}],
                            options={"ftol": 1e-14, "maxiter": 1000})
    b = np.clip(res.x, 0.0, None)
    return b / b.sum()


def tid_weights(cohort_ret, F_gross, L):
    """cohort_ret: {t: array of the cohort-at-(t-1) returns over weeks t-L..t-1 (NaN where no member)}.
    W[t] = style weights on the valid weeks; all CASH when fewer than ceil(L / 2) are valid; NaN rows before."""
    F = np.asarray(F_gross, dtype=float)
    T, N = F.shape
    W = np.full((T, N), np.nan)
    for t in range(L, T):
        r = cohort_ret.get(t)
        if r is None:
            continue
        r = np.asarray(r, dtype=float)[-L:]
        ok = ~np.isnan(r)
        if ok.sum() < math.ceil(L / 2):
            W[t] = 0.0
            W[t, CASH] = 1.0
            continue
        W[t] = style_weights(r[ok], F[t - L:t][ok])
    return W


def variant_weights(name, G_net, F_gross, cohort_ret):
    if name in SM_LOOKBACK:
        return sm_weights(G_net, SM_LOOKBACK[name])
    if name in FS_M_SWITCHES:
        eta, alpha = fixed_share_params(G_net.shape[1], FS_M_SWITCHES[name])
        return fs_weights(G_net, eta, alpha)
    if name in TID_LOOKBACK:
        return tid_weights(cohort_ret, F_gross, TID_LOOKBACK[name])
    raise KeyError(name)


def meta_returns(W, G_net, cost_mult):
    """r_t = W[t] . G[t] - c x 4.5 bp x sum over non-cash experts |W[t] - W[t-1]|; W[-1] (and NaN rows) = all CASH."""
    W = np.asarray(W, dtype=float)
    G = np.nan_to_num(np.asarray(G_net, dtype=float))
    T, N = W.shape
    cash = np.zeros(N)
    cash[CASH] = 1.0
    prev = cash
    r = np.empty(T)
    sw = np.empty(T)
    for t in range(T):
        w = W[t] if not np.isnan(W[t]).any() else cash
        d = np.abs(w - prev)
        d[CASH] = 0.0
        sw[t] = cost_mult * COST_BP * 1e-4 * d.sum()
        r[t] = w @ G[t] - sw[t]
        prev = w
    return r, sw


def sharpe(x):
    x = np.asarray(x, dtype=float)
    sd = x.std(ddof=1)
    return float(x.mean() / sd * math.sqrt(52)) if sd > 0 else 0.0


def nw_t(d, lag=NW_LAG):
    """(mean, Newey-West t) of a weekly series (Bartlett weights)."""
    d = np.asarray(d, dtype=float)
    n = len(d)
    e = d - d.mean()
    s = e @ e / n
    for l in range(1, min(lag, n - 1) + 1):
        s += 2.0 * (1.0 - l / (lag + 1.0)) * (e[l:] @ e[:-l]) / n
    se = math.sqrt(max(s, 0.0) / n)
    return float(d.mean()), (float(d.mean() / se) if se > 0 else 0.0)


def select_variant(scores, order=VARIANTS, tol=1e-9):
    """The variant with the highest score; a tie within tol goes to the earliest in `order` (the simplest)."""
    best = None
    for v in order:
        if v in scores and (best is None or scores[v] > scores[best] + tol):
            best = v
    return best


def best_static(G_net, weeks, experts=EXPERTS):
    """The non-cash expert with the highest net Sharpe over `weeks` (ties by expert order)."""
    s = {e: sharpe(np.asarray(G_net)[weeks, j]) for j, e in enumerate(experts) if e != "CASH"}
    return select_variant(s, order=[e for e in experts if e != "CASH"])


def tfwd_verdict(meta, best, cash, lag=NW_LAG):
    """PASS iff mean(meta - best) > 0 with NW t >= 2 and mean(meta - cash) > 0 with NW t >= 2 (both at 2x costs).
    REVERSAL (label) iff the t against the best static expert is <= -2. Otherwise NULL."""
    m1, t1 = nw_t(np.asarray(meta) - np.asarray(best), lag)
    m2, t2 = nw_t(np.asarray(meta) - np.asarray(cash), lag)
    if m1 > 0 and t1 >= T_PASS and m2 > 0 and t2 >= T_PASS:
        v = "PASS"
    elif t1 <= -T_PASS:
        v = "REVERSAL"
    else:
        v = "NULL"
    return v, {"vs_best_static": {"mean_week": m1, "nw_t": t1}, "vs_cash": {"mean_week": m2, "nw_t": t2},
               "n_weeks": len(meta), "nw_lag": lag}


def after_tax_year(mean_week):
    """Simple annual net (x 52) after the French flat tax on a positive gain (no loss refund)."""
    y = 52.0 * mean_week
    return y * (1 - TAX) if y > 0 else y


def cohort_returns(members, ret, t_range, L_max=26):
    """members: {week: account indices of the trailing 13-week top 1% at that week}; ret: accounts x weeks return on
    max capital (NaN where none). For decision week t: the cohort at t-1, equal-weight mean of clip(ret, -1, 1) over
    its members with a finite return, for weeks t-L_max..t-1 (NaN where no member has one or the week is off grid)."""
    out = {}
    n_w = ret.shape[1]
    for t in t_range:
        idx = members.get(t - 1)
        if idx is None or len(idx) == 0:
            continue
        r = np.full(L_max, np.nan)
        for j, k in enumerate(range(t - L_max, t)):
            if 0 <= k < n_w:
                x = ret[np.asarray(idx, dtype=int), k]
                x = x[np.isfinite(x)]
                if len(x):
                    r[j] = float(np.clip(x, -1.0, 1.0).mean())
        out[t] = r
    return out


def run_variants(G_net, F_gross, cohort_ret, cost_mult, variants=VARIANTS):
    """{variant: (weights, net weekly returns after switching costs, switching costs)} over the whole history."""
    out = {}
    for v in variants:
        W = variant_weights(v, G_net, F_gross, cohort_ret)
        r, sw = meta_returns(W, G_net, cost_mult)
        out[v] = (W, r, sw)
    return out


def decide(G_net2, F_gross, cohort_ret, n_gate, n_fwd):
    """Frozen T-FWD: selection on gate-0 weeks SCORE_FROM..n_gate-1 (net Sharpe at 2x, ties to the simplest), the best
    static non-cash expert on the same weeks, then the forward weeks n_gate..n_gate+n_fwd-1 at 2x costs."""
    runs = run_variants(G_net2, F_gross, cohort_ret, 2)
    gate = list(range(SCORE_FROM, n_gate))
    fwd = list(range(n_gate, n_gate + n_fwd))
    scores = {v: sharpe(runs[v][1][gate]) for v in VARIANTS}
    sel = select_variant(scores)
    best = best_static(G_net2, gate)
    G = np.asarray(G_net2, dtype=float)
    meta = runs[sel][1][fwd]
    verdict, cells = tfwd_verdict(meta, G[fwd, EXPERTS.index(best)], G[fwd, CASH])
    return {"verdict": verdict, "selected": sel, "best_static": best, "gate0_sharpe_2x": scores, **cells,
            "meta_forward_2x": meta.tolist(), "best_forward_2x": G[fwd, EXPERTS.index(best)].tolist(),
            "cash_forward": G[fwd, CASH].tolist()}
