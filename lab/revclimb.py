"""REVERSE-3 R932 (experiments/x_revclimb_v1): frozen T1 functions, weekly skill re-selection and its half-life.

New lane module (REV3-PREREG, 2026-12-24). It reuses lab/rev3data.py (grid, nearest-neighbour rule) and edits no
shared module. Pure functions on dense accounts x weeks matrices that the caller reads with bounds before 2026-10-01.

T1 (decisive at gate 0, on pre):
- Selection at week w (end of week w): eligible accounts E_w have >= 6 active weeks of the 8 weeks w-7..w, a trailing
  8-week traded volume >= 10,000 USD (the REV3-DATA dust floor) and a positive sd of weekly mtm pnl over w-7..w.
  The score is t = mean / sd x sqrt(8) of the 8 weekly mtm pnl values (ddof 1, 0 where no frame row).
- Top group T_w: the first 100 of E_w by t (ties by account id). Controls: for each top account, its 5 nearest
  accounts of E_w outside the top 100, inside the same active-week count (6, 7 or 8), by z-scored Euclidean
  distance on [log1p volume, log1p max capital, asinh(sd / 1k)] of w-7..w (with replacement). E_w holds only
  222-749 accounts a week on pre (power.json), so R930's exclusion of the top 250 would empty the pool.
- Outcome over h weeks: y = clip(sum of mtm pnl over w+1..w+h / (sd_w x sqrt(h)), -10, 10), the forward pnl in
  units of the account's own trailing weekly sd. An account with no later row earns 0 (no survivor filter).
- D_{w,h} = mean y of T_w minus the mean over T_w of its controls' mean y. TOP_{w,h} = mean y of T_w (raw).
- Test: mean of D_{w,h} over the selection weeks, Newey-West se (Bartlett, lag h - 1 + floor(4 (n/100)^(2/9))),
  one-sided p from Student t with n - 1 df, Holm over h = 1 and h = 4.
"""
import math

import numpy as np
from scipy import stats

from lab import rev3data as r3

T_WIN = 8                 # trailing selection window, weeks w-7..w
MIN_ACTIVE = 6            # active weeks of the 8
MIN_VOLUME = 10_000.0     # trailing 8-week traded volume, USD (dust floor, as lab/rev3data.UNIVERSE_MIN_VOLUME)
TOP_N = 100
EXCLUDE_N = 100           # controls come from outside the top 100 by t (E_w is 222-749 accounts on pre)
K_CTRL = 5
HORIZONS = (1, 4, 13, 26)
DECISIVE = (1, 4)
Y_CLIP = 10.0
ALPHA = 0.05
CURVE_K = 26
BOOT_N = 1000
BOOT_BLOCK = 4
SEED = 20261224
# grid weeks of each segment (inclusive); a (w, h) cell belongs to the segment holding all its outcome weeks
SEGMENTS = {"pre": (0, 60), "formation": (61, 112), "evaluation": (113, 164)}


def selection_weeks(segment, h):
    """Selection weeks w whose outcome weeks w+1..w+h all lie in `segment` (trailing windows may reach back)."""
    lo, hi = SEGMENTS[segment]
    first = max(T_WIN - 1, lo - 1)
    return list(range(first, hi - h + 1))


def curve_weeks(segment):
    """Common selection weeks of the persistence curve (k = 1..26 inside the segment)."""
    return selection_weeks(segment, CURVE_K)


def trailing_stats(mtm, act, vol, cap, w):
    """Per account over weeks w-7..w: active weeks, volume, max capital, mean, sd (ddof 1) and t (NaN if sd = 0)."""
    a = w - T_WIN + 1
    assert a >= 0, "the trailing window must lie on the grid"
    m = mtm[:, a:w + 1]
    n_act = act[:, a:w + 1].sum(axis=1)
    v8 = vol[:, a:w + 1].sum(axis=1)
    c8 = cap[:, a:w + 1].max(axis=1)
    mean = m.mean(axis=1)
    sd = m.std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(sd > 0, mean / sd * math.sqrt(T_WIN), np.nan)
    return n_act, v8, c8, mean, sd, t


def eligible(n_act, v8, sd):
    return (n_act >= MIN_ACTIVE) & (v8 >= MIN_VOLUME) & (sd > 0)


def rank_by_t(t, elig, accounts):
    """Indices of eligible accounts by t, highest first, ties by account id ascending."""
    idx = np.where(elig)[0]
    ids = np.asarray(accounts)[idx]
    order = np.lexsort((ids, -t[idx]))
    return idx[order]


def match(top_idx, pool_idx, n_act, v8, c8, sd, k=K_CTRL):
    """Controls per top account: k nearest pool accounts with the same active-week count (z-scored by that
    stratum's pool sd). Returns {top index: array of control indices} (empty when the stratum pool is empty)."""
    x = np.column_stack([np.log1p(v8), np.log1p(c8), np.arcsinh(sd / 1e3)])
    out = {}
    pool_idx = np.asarray(pool_idx)
    for i in top_idx:
        cand = pool_idx[n_act[pool_idx] == n_act[i]]
        if len(cand) == 0:
            out[int(i)] = np.array([], dtype=int)
            continue
        o, _ = r3.nearest(x[i], x[cand], min(k, len(cand)))
        out[int(i)] = cand[o]
    return out


def select_week(mtm, act, vol, cap, w, accounts, top_n=TOP_N, exclude_n=EXCLUDE_N):
    """The T1 selection at week w: top indices, their controls and the trailing sd of every account."""
    n_act, v8, c8, _, sd, t = trailing_stats(mtm, act, vol, cap, w)
    el = eligible(n_act, v8, sd)
    ranked = rank_by_t(t, el, accounts)
    top = ranked[:top_n]
    pool = ranked[exclude_n:]
    return top, match(top, pool, n_act, v8, c8, sd), sd, int(el.sum())


def outcome(mtm, idx, w, h, sd):
    """Clipped forward pnl over w+1..w+h in units of the trailing sd (h weeks: divided by sd x sqrt(h)), and USD."""
    idx = np.asarray(idx, dtype=int)
    s = mtm[idx, w + 1:w + h + 1].sum(axis=1)
    y = np.clip(s / (sd[idx] * math.sqrt(h)), -Y_CLIP, Y_CLIP)
    return y, s


def cell(mtm, top, ctrl, sd, w, h):
    """(TOP, CTRL, D) in sd units and (TOP, CTRL, D) in USD for one selection week and horizon."""
    y_top, s_top = outcome(mtm, top, w, h, sd)
    y_c, s_c = [], []
    for i in top:
        c = ctrl[int(i)]
        if len(c) == 0:
            y_c.append(np.nan)
            s_c.append(np.nan)
            continue
        yc, sc = outcome(mtm, c, w, h, sd)
        y_c.append(yc.mean())
        s_c.append(sc.mean())
    y_c, s_c = np.array(y_c), np.array(s_c)
    ok = ~np.isnan(y_c)
    nan = float("nan")
    top_y, top_s = float(y_top.mean()), float(s_top.mean())
    if not ok.any():                           # no top account has a control: the week has no difference
        return {"top": top_y, "ctrl": nan, "diff": nan, "top_usd": top_s, "ctrl_usd": nan, "diff_usd": nan,
                "n_top": int(len(top)), "n_matched": 0}
    ctrl_y, ctrl_s = float(y_c[ok].mean()), float(s_c[ok].mean())
    return {"top": top_y, "ctrl": ctrl_y, "diff": float(y_top[ok].mean() - ctrl_y),
            "top_usd": top_s, "ctrl_usd": ctrl_s, "diff_usd": float(s_top[ok].mean() - ctrl_s),
            "n_top": int(len(top)), "n_matched": int(ok.sum())}


def nw_lag(h, n):
    return h - 1 + int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))


def nw_se(x, lag):
    """Newey-West (Bartlett) standard error of the mean of a series."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    e = x - x.mean()
    s = e @ e / n
    for l in range(1, min(lag, n - 1) + 1):
        s += 2.0 * (1.0 - l / (lag + 1.0)) * (e[l:] @ e[:-l]) / n
    return math.sqrt(max(s, 0.0) / n)


def one_sided(x, lag, upper=True):
    """(mean, se, t, one-sided p) of a series: p = P(T_{n-1} >= t) (upper) or P(T_{n-1} <= t) (lower)."""
    x = np.asarray(x, dtype=float)
    m, se = float(x.mean()), nw_se(x, lag)
    t = m / se if se > 0 else (math.inf if m > 0 else (-math.inf if m < 0 else 0.0))
    df = len(x) - 1
    p = float(stats.t.sf(t, df)) if upper else float(stats.t.cdf(t, df))
    return m, se, t, p


def holm(pvals):
    """Holm-adjusted p-values (step-down), in the input order."""
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p, kind="stable")
    adj = np.empty(m)
    run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * p[i]))
        adj[i] = run
    return adj


def t1_verdict(d_series, lags):
    """d_series: {h: weekly D series} for h in DECISIVE. PASS: every mean > 0 and every Holm-adjusted upper p < 0.05.
    REVERSAL (label): every mean < 0 and every Holm-adjusted lower p < 0.05. Otherwise NULL."""
    hs = list(DECISIVE)
    up = [one_sided(d_series[h], lags[h], True) for h in hs]
    lo = [one_sided(d_series[h], lags[h], False) for h in hs]
    adj_up = holm([u[3] for u in up])
    adj_lo = holm([x[3] for x in lo])
    if all(u[0] > 0 for u in up) and all(a < ALPHA for a in adj_up):
        verdict = "PASS"
    elif all(x[0] < 0 for x in lo) and all(a < ALPHA for a in adj_lo):
        verdict = "REVERSAL"
    else:
        verdict = "NULL"
    cells = {h: {"mean": up[j][0], "se": up[j][1], "t": up[j][2], "p_upper": up[j][3], "p_upper_holm": float(adj_up[j]),
                 "p_lower_holm": float(adj_lo[j]), "n_weeks": len(d_series[h]), "nw_lag": lags[h]}
             for j, h in enumerate(hs)}
    return verdict, cells


def week_curve(mtm, top, ctrl, sd, w, k_max=CURVE_K):
    """Per later week k = 1..k_max: (excess, raw) of clip(m_{w+k} / sd, +-10), top minus controls and top alone."""
    ex, raw = np.empty(k_max), np.empty(k_max)
    for k in range(1, k_max + 1):
        col = w + k
        y_top = np.clip(mtm[top, col] / sd[top], -Y_CLIP, Y_CLIP)
        yc = np.array([np.clip(mtm[ctrl[int(i)], col] / sd[ctrl[int(i)]], -Y_CLIP, Y_CLIP).mean()
                       if len(ctrl[int(i)]) else np.nan for i in top])
        ok = ~np.isnan(yc)
        ex[k - 1] = y_top[ok].mean() - yc[ok].mean()
        raw[k - 1] = y_top.mean()
    return ex, raw


RHO_GRID = np.round(np.arange(1, 1000) / 1000.0, 3)      # 0.001 .. 0.999


def fit_decay(curve):
    """Least-squares fit of curve_k = a rho^(k-1), k = 1..K, rho on a 0.001 grid in (0, 1), a in closed form.
    Returns (a, rho, half-life in weeks = ln 0.5 / ln rho). a <= 0 (no excess to decay): half-life 0."""
    c = np.asarray(curve, dtype=float)
    k = np.arange(len(c))
    best = None
    for rho in RHO_GRID:
        g = rho ** k
        a = float(c @ g / (g @ g))
        sse = float(((c - a * g) ** 2).sum())
        if best is None or sse < best[0] - 1e-15:
            best = (sse, a, float(rho))
    _, a, rho = best
    hl = 0.0 if a <= 0 else math.log(0.5) / math.log(rho)
    return a, rho, hl


def block_indices(n, block, rng):
    """Moving-block bootstrap indices of length n (circular blocks)."""
    starts = rng.integers(0, n, size=int(math.ceil(n / block)))
    idx = np.concatenate([(s + np.arange(block)) % n for s in starts])[:n]
    return idx


def boot_half_life(curves, n_boot=BOOT_N, block=BOOT_BLOCK, seed=SEED):
    """curves: selection weeks x K matrix. Percentile 95% interval of the fitted half-life and of rho."""
    curves = np.asarray(curves, dtype=float)
    rng = np.random.default_rng(seed)
    hl, rho = [], []
    for _ in range(n_boot):
        idx = block_indices(len(curves), block, rng)
        a, r, h = fit_decay(curves[idx].mean(axis=0))
        hl.append(h)
        rho.append(r)
    return {"half_life_ci95": [float(np.percentile(hl, 2.5)), float(np.percentile(hl, 97.5))],
            "rho_ci95": [float(np.percentile(rho, 2.5)), float(np.percentile(rho, 97.5))], "n_boot": n_boot}
