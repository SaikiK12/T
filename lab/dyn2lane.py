"""DYN2LANE R941 (experiments/x_dyn2_v1, 2026-12-24): frozen tests, labels, forward pick rule and forward guards of
the DYN2 lane. New lane module; it edits no shared module and calls lab/dyn2.py, lab/dyn2pol.py and lab/revdyn.py
read-only.

- `run_cell`: one policy in one execution mode at one cost level on one window's arrays: weekly net, and for RAW and
  NET the parts of NET - RAW (netting saving, cash on unused capacity, residual).
- Tests: Newey-West t of a mean weekly difference (lab/revdyn.nw_t, Bartlett lag 4); the Ledoit and Wolf (2008)
  delta-method HAC test of a Sharpe-ratio difference (their section 3.1 with a Bartlett kernel at the same lag; not
  their prewhitened QS kernel and not their bootstrap); Holm (1979) step-down at a one-sided family-wise 5%.
- Labels: Sharpe (weekly x sqrt 52, ddof 1 as R933), simple %/yr, after the French 31.4% flat tax on a positive
  year, max drawdown of the summed path, worst 4-week sum, skewness, one-side turnover per year, BTC beta.
- Forward: the pick rule (highest backward net Sharpe at 2x EXEC, ties to the simplest), T-FWD, and the guards (no
  read before 2027-06-30T01:00Z, one read only).
"""
import math
import os

import numpy as np
from scipy import stats

from lab import dyn2
from lab import dyn2pol as pol
from lab import revdyn as rd

RID = "R941"
NW_LAG = 4
T_PASS = 2.0
ALPHA = 0.05                               # Holm family-wise level, one-sided
MODES = ("RAW", "NET", "EXEC")
COSTS = {"1x": 1.0, "2x": 2.0, "3x": 3.0, "maker": dyn2.MAKER_EFF_BP / dyn2.COST_BP}
NONCASH_POLICIES = tuple(p for p in pol.POLICIES if p != "CASH")
SIMPLICITY = ("BETA_LONG", "TSMOM_30d", "TREND13", "TREND_ENS", "SM13", "FS_Q", "DMA", "TID13")
TID_L = 13
TID_MIN_VALID = math.ceil(TID_L / 2)       # R933's rule: fewer valid cohort weeks -> all CASH
SCORE_ALL = 13                             # first B week where every non-TID policy has a decision
CUT_S = rd.CUT_S                           # 2026-10-01T00:00Z
READ_FROM_S = rd.READ_FROM_S               # 2027-06-30T01:00Z
TAX = rd.TAX
LIVRET_A = rd.LIVRET_A


# ---------------------------------------------------------------- weekly expert matrices
def g_at(net1, cost1, mult, exact=None):
    """Weekly expert nets at a cost multiplier: the file's own values for 1x/2x/3x when given, else the linear form
    net_1 - (mult - 1) cost_1 (R933: costs linear in the multiplier, largest deviation 4.4e-16)."""
    if exact is not None and float(mult) in exact:
        return exact[float(mult)]
    return np.asarray(net1, dtype=float) - (mult - 1.0) * np.asarray(cost1, dtype=float)


# ---------------------------------------------------------------- one cell
def weights(name, G, F, cohort=None, Z=None):
    return pol.policy_weights(name, G, F, cohort=cohort, Z=Z)


def run_cell(W, mode, mult, ctx):
    """Weekly series of one weight path. ctx: G (weekly nets at mult), Gc (weekly costs at mult), P, ret, fund, opens,
    wk, n. Returns {"net": weekly net, "turnover": weekly one-side turnover per unit of book, and for NET the parts}."""
    n = ctx["n"]
    if mode == "RAW":
        r, own, sw = dyn2.raw_book(W, ctx["G"], ctx["Gc"], mult)
        side = mult * dyn2.COST_BP * 1e-4
        return {"net": r, "own_cost": own, "switch_cost": sw, "turnover": (own + sw) / side}
    if mode == "NET":
        comp, _ = dyn2.net_book(W, ctx["P"], ctx["ret"], ctx["fund"], ctx["wk"], cost_mult=mult)
    elif mode == "EXEC":
        comp, _, _, _ = dyn2.exec_book(W, ctx["P"], ctx["ret"], ctx["fund"], ctx["wk"], ctx["opens"], cost_mult=mult)
    else:
        raise KeyError(mode)
    out = {k: dyn2.weekly(comp[k], ctx["wk"], n) for k in ("net", "gross", "cost", "funding", "cash", "turnover")}
    return out


def net_minus_raw(raw, net, W, n_days):
    """NET - RAW split per week: netting saving = RAW's costs (own + switching) - NET's cost; cash on unused capacity =
    NET's cash - the CASH weight's cash; residual = the rest (gross and funding are linear in the weights, so ~0)."""
    w_cash = dyn2.clean_weights(W)[:, rd.CASH]
    netting = raw["own_cost"] + raw["switch_cost"] - net["cost"]
    cash_unused = net["cash"] - w_cash * dyn2.CASH_BP_DAY * 1e-4 * np.asarray(n_days, dtype=float)
    resid = net["net"] - raw["net"] - netting - cash_unused
    return {"netting_saving": netting, "cash_unused": cash_unused, "residual": resid}


# ---------------------------------------------------------------- statistics
def nw_t(d, lag=NW_LAG):
    return rd.nw_t(d, lag)


def p_one_sided(t):
    return float(1.0 - stats.norm.cdf(t))


def sharpe(x):
    return rd.sharpe(x)


def sharpe_diff_test(a, b, lag=NW_LAG):
    """Ledoit and Wolf (2008), section 3.1: SR_a - SR_b with SR = mu / sqrt(gamma - mu^2) (gamma the uncentred second
    moment), delta method, Psi by a Bartlett kernel at `lag`. Returns weekly and annualized (x sqrt 52) differences,
    the HAC standard error, z and the one-sided p of H0: SR_a <= SR_b."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    n = len(a)
    ma, mb = a.mean(), b.mean()
    ga, gb = (a * a).mean(), (b * b).mean()
    va, vb = ga - ma * ma, gb - mb * mb
    if va <= 0 or vb <= 0:
        return {"n": n, "sr_a_week": 0.0, "sr_b_week": 0.0, "diff_week": 0.0, "diff_annual": 0.0, "se_week": 0.0,
                "z": 0.0, "p_one_sided": 0.5}
    diff = ma / math.sqrt(va) - mb / math.sqrt(vb)
    grad = np.array([ga / va ** 1.5, -gb / vb ** 1.5, -ma / (2 * va ** 1.5), mb / (2 * vb ** 1.5)])
    Y = np.column_stack([a - ma, b - mb, a * a - ga, b * b - gb])
    Psi = Y.T @ Y / n
    for l in range(1, min(lag, n - 1) + 1):
        G = Y[l:].T @ Y[:-l] / n
        Psi += (1.0 - l / (lag + 1.0)) * (G + G.T)
    se = math.sqrt(max(float(grad @ Psi @ grad), 0.0) / n)
    z = diff / se if se > 0 else 0.0
    return {"n": n, "sr_a_week": ma / math.sqrt(va), "sr_b_week": mb / math.sqrt(vb), "diff_week": diff,
            "diff_annual": diff * math.sqrt(52), "se_week": se, "z": z, "p_one_sided": p_one_sided(z)}


def holm(pvals, alpha=ALPHA):
    """Holm (1979) step-down: {name: rejected}; ties keep the input order."""
    order = sorted(pvals, key=lambda k: pvals[k])
    m = len(order)
    out, going = {}, True
    for i, k in enumerate(order):
        going = going and pvals[k] <= alpha / (m - i)
        out[k] = bool(going)
    return out


def labels(x, btc=None, days=None, turnover=None):
    """Label statistics of a weekly net series (fractions of book capital, summed as R933)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    cum = np.cumsum(x)
    peak = np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:]
    worst4 = float(min(x[i:i + 4].sum() for i in range(max(n - 3, 1)))) if n else 0.0
    yr = 52.0 * float(x.mean()) if n else 0.0
    out = {"n_weeks": n, "mean_week": float(x.mean()) if n else 0.0, "sharpe": sharpe(x) if n > 1 else 0.0,
           "pct_yr": 100 * yr, "after_tax_pct_yr": 100 * rd.after_tax_year(float(x.mean())) if n else 0.0,
           "max_drawdown_pct": 100 * float((peak - cum).max()) if n else 0.0, "worst_4wk_pct": 100 * worst4,
           "skew": float(stats.skew(x, bias=False)) if n > 2 and x.std() > 0 else 0.0}
    out["after_tax_minus_livret_a_pct_yr"] = out["after_tax_pct_yr"] - 100 * LIVRET_A
    if turnover is not None and n:
        out["turnover_per_yr"] = float(np.asarray(turnover, dtype=float).sum() * 52.0 / n)
    if btc is not None and n > 2:
        bt = np.asarray(btc, dtype=float)
        ok = np.isfinite(bt)
        v = bt[ok].var(ddof=1)
        out["btc_beta"] = float(np.cov(x[ok], bt[ok], ddof=1)[0, 1] / v) if v > 0 else 0.0
    return out


def diff_cell(a, b, lag=NW_LAG):
    m, t = nw_t(np.asarray(a) - np.asarray(b), lag)
    return {"mean_week": m, "pct_yr": 5200 * m, "nw_t": t, "p_one_sided": p_one_sided(t), "n": len(a)}


# ---------------------------------------------------------------- coverage and scale (no outcome)
def tid_coverage(cohort, n_weeks, L=TID_L):
    """{decision week: valid cohort weeks among t-L..t-1} (0 when the cohort at t-1 is absent)."""
    out = {}
    for t in range(L, n_weeks):
        r = cohort.get(t)
        out[t] = 0 if r is None else int(np.isfinite(np.asarray(r, dtype=float)[-L:]).sum())
    return out


def first_valid_week(cov, k=TID_MIN_VALID):
    ok = [t for t, v in sorted(cov.items()) if v >= k]
    return ok[0] if ok else None


def cohort_week_returns(cohort):
    """The cohort's own weekly return for each decision week t: the last element (week t-1), finite ones only."""
    v = np.array([np.asarray(r, dtype=float)[-1] for _, r in sorted(cohort.items())])
    return v[np.isfinite(v)]


def scale_ratio(cohort_v2, cohort_v1):
    """Median |weekly cohort return| of v2 over v1 (computed from the two cohort series only)."""
    a, b = np.abs(cohort_week_returns(cohort_v2)), np.abs(cohort_week_returns(cohort_v1))
    return float(np.median(a) / np.median(b)), float(np.median(a)), float(np.median(b))


def scaled_cohort(cohort, ratio):
    return {t: np.asarray(r, dtype=float) * ratio for t, r in cohort.items()}


# ---------------------------------------------------------------- power (dispersion only)
def mde80_sharpe(n):
    """R933's formula (scripts/rev3_power.py): (t_0.975 + t_0.80 at n - 1 df) / sqrt(n) x sqrt(52)."""
    k = stats.t.ppf(0.975, n - 1) + stats.t.ppf(0.80, n - 1)
    return float(k / math.sqrt(n) * math.sqrt(52))


def mde80_pct_yr(sd_week, n):
    k = stats.t.ppf(0.975, n - 1) + stats.t.ppf(0.80, n - 1)
    return float(100 * k * sd_week / math.sqrt(n) * 52)


# ---------------------------------------------------------------- pick and forward
def pick(sharpes, order=SIMPLICITY, tol=1e-9):
    """Highest score; a tie within tol goes to the earlier (simpler) policy of `order`."""
    return rd.select_variant(sharpes, order, tol)


def tfwd_verdict(pick_ser, cash_ser, tsmom_exec_ser, lag=NW_LAG, pick_is_tsmom=False):
    """PASS iff mean(pick - CASH) > 0 and mean(pick - TSMOM_30d EXEC) > 0, each NW t >= 2 and both rejected by Holm
    at a one-sided family-wise 5%. REVERSAL (label) iff either t <= -2. Otherwise NULL. When the pick is TSMOM_30d
    itself, the second contrast is void (identically 0): the contrast with CASH alone decides (Holm over one) and the
    verdict carries the suffix _VS_CASH_ONLY."""
    c1, c2 = diff_cell(pick_ser, cash_ser, lag), diff_cell(pick_ser, tsmom_exec_ser, lag)
    parts = (c1,) if pick_is_tsmom else (c1, c2)
    pv = {"vs_cash": c1["p_one_sided"]} if pick_is_tsmom else {"vs_cash": c1["p_one_sided"],
                                                                "vs_tsmom30d_exec": c2["p_one_sided"]}
    h = holm(pv)
    ok = all(c["mean_week"] > 0 and c["nw_t"] >= T_PASS for c in parts) and all(h.values())
    v = "PASS" if ok else ("REVERSAL" if min(c["nw_t"] for c in parts) <= -T_PASS else "NULL")
    if pick_is_tsmom:
        v += "_VS_CASH_ONLY"
    return v, {"vs_cash": c1, "vs_tsmom30d_exec": c2, "holm": h, "nw_lag": lag, "n_weeks": len(pick_ser)}


class TooEarly(Exception):
    pass


class AlreadyRead(Exception):
    pass


def refuse_before(now_s, read_from_s=READ_FROM_S):
    if now_s < read_from_s:
        raise TooEarly(f"refused: R941's forward window may be read only on or after 2027-06-30T01:00Z "
                       f"(now {now_s:.0f} < {read_from_s})")


def claim_once(marker):
    """Create the one-shot marker atomically; AlreadyRead when it exists."""
    os.makedirs(os.path.dirname(os.path.abspath(marker)), exist_ok=True)
    try:
        fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise AlreadyRead(f"refused: {marker} exists, the read already started once")
    os.close(fd)
