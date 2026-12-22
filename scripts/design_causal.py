"""Funding design changes as natural experiments: event-study difference-in-differences (DESIGNCAUSAL, 2026-12-22).

Descriptive causal work, no round, no lane, nothing frozen. The design (events, outcomes, estimators, mechanical
predictions, half-life model and radar formula) was committed before any estimate, in
docs/reviews/design_causal_20261222.md ('Design', commit 334f78bc7). Data: data/allvenue_funding (read-only pool),
rows with t < 2026-10-01 00:00 UTC only (pyarrow filter at read time).

Estimators (pure functions below, tests in tests/test_design_causal.py):
- att_gt / event_aggregate: Callaway and Sant'Anna (2021, arXiv 1803.09015) group-time ATT without covariates,
  universal base period g-1, never-treated or not-yet-treated controls; dynamic aggregation by event time with
  cohort-size weights (equal to Sun and Abraham's 2021 interaction-weighted estimator in this case).
- wild_bootstrap: multiplier bootstrap of the coin-clustered influence functions with Webb six-point weights.
- twfe_static: naive two-way fixed-effects coefficient (the Goodman-Bacon 2021 comparison).
- synth_weights / synth_placebo: Abadie-Diamond-Hainmueller (2010) synthetic control with placebo-in-space ranks.
- cusum_break / binary_segmentation: OLS-CUSUM break test of a mean with a Bartlett long-run variance.
- half_life_fit: theta(e) = theta_inf + (theta_0 - theta_inf) 2^(-e/h) by least squares over a grid of h.
- mech_*: the mechanical change of a settled rate under the new design at an unchanged premium (lab/funding_math.py).

usage: python scripts/design_causal.py [--out DIR] [--boot 1999] [--events E1,E2,E3,E4,BREAKS,SELECT]
Outputs (default data/design_causal_20261222/ and docs/reviews/design_causal_20261222/): panel extracts
(panel_<event>.parquet), att_<event>.csv, summary.json.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.optimize import nnls

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import funding_math as fm  # noqa: E402

POOL = ROOT / "data" / "allvenue_funding"
CUT_MS = int(pd.Timestamp("2026-10-01", tz="UTC").value // 10**6)
DAY_MS = 86_400_000
WEEK_MS = 7 * DAY_MS
I8 = fm.I8
NEVER = np.inf
WEBB = np.array([-math.sqrt(1.5), -1.0, -math.sqrt(0.5), math.sqrt(0.5), 1.0, math.sqrt(1.5)])


# ============================================================== break tests
def long_run_sd(x: np.ndarray, lags: int | None = None) -> float:
    """Bartlett (Newey-West) long-run standard deviation of a demeaned series."""
    e = np.asarray(x, float) - np.mean(x)
    n = len(e)
    if lags is None:
        lags = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    v = float(e @ e) / n
    for k in range(1, min(lags, n - 1) + 1):
        v += 2.0 * (1.0 - k / (lags + 1.0)) * float(e[k:] @ e[:-k]) / n
    return math.sqrt(max(v, 1e-300))


def kolmogorov_p(s: float) -> float:
    """P(sup |Brownian bridge| > s) = 2 sum_{j>=1} (-1)^(j-1) exp(-2 j^2 s^2)."""
    if s <= 0:
        return 1.0
    tot = sum((-1) ** (j - 1) * math.exp(-2.0 * j * j * s * s) for j in range(1, 101))
    return float(min(1.0, max(0.0, 2.0 * tot)))


def cusum_break(x, lags: int | None = None) -> dict:
    """OLS-CUSUM test of a constant mean (Ploberger and Kramer 1992): S_k = sum_{t<=k}(x_t - mean),
    stat = max_k |S_k| / (sigma_LR sqrt(n)); asymptotically sup |Brownian bridge| (5% value 1.358).
    Returns the break index k_hat (first index of the new regime), the statistic and its p-value."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 4:
        return {"k": None, "stat": 0.0, "p": 1.0, "n": n}
    s = np.cumsum(x - x.mean())
    sig = long_run_sd(x, lags)
    k = int(np.argmax(np.abs(s[:-1])))
    stat = float(abs(s[k]) / (sig * math.sqrt(n)))
    return {"k": k + 1, "stat": stat, "p": kolmogorov_p(stat), "n": n}


def binary_segmentation(x, alpha: float = 0.05, min_size: int = 4, max_breaks: int = 5) -> list[int]:
    """Sequential CUSUM splitting (Bai-Perron style sequential search): split at the most significant break, recurse
    on both segments while p < alpha and each segment has at least min_size points. Returns sorted break indices."""
    x = np.asarray(x, float)
    out: list[int] = []
    stack = [(0, len(x))]
    while stack and len(out) < max_breaks:
        best = None
        for lo, hi in stack:
            if hi - lo < 2 * min_size:
                continue
            r = cusum_break(x[lo:hi])
            if r["k"] is None or r["p"] >= alpha:
                continue
            k = lo + r["k"]
            if k - lo < min_size or hi - k < min_size:
                continue
            if best is None or r["stat"] > best[0]:
                best = (r["stat"], lo, hi, k)
        if best is None:
            break
        _, lo, hi, k = best
        stack.remove((lo, hi))
        stack += [(lo, k), (k, hi)]
        out.append(k)
    return sorted(out)


# ============================================================== DiD estimators
def att_gt(df: pd.DataFrame, y: str, leads: int, lags: int, control: str = "never",
           unit: str = "unit", time: str = "period", cohort: str = "cohort", cluster: str = "cluster"):
    """Callaway-Sant'Anna ATT(g,t) without covariates, universal base period g-1.
    ATT(g,t) = mean_{i in G_g}(y_it - y_i,g-1) - mean_{j in C}(y_jt - y_j,g-1), over units observed at both t and g-1.
    control='never': C = never-treated units (cohort = inf); 'notyet': C = units with cohort > max(t, g-1), never
    treated included. Returns (table, psi, clusters): table rows (g, t, e, att, n_t, n_c); psi[c, k] is cluster c's
    summed influence contribution to row k, so att_k + sum_c v_c psi[c, k] is a wild-bootstrap draw."""
    d = df[[unit, time, cohort, cluster, y]].dropna(subset=[y])
    wide = d.pivot_table(index=unit, columns=time, values=y, aggfunc="mean")
    meta = d.groupby(unit)[[cohort, cluster]].first().loc[wide.index]
    coh = meta[cohort].to_numpy(float)
    clusters, cl_idx = np.unique(meta[cluster].astype(str).to_numpy(), return_inverse=True)
    periods = set(wide.columns.tolist())
    rows, cols = [], []
    for g in sorted(int(c) for c in np.unique(coh) if np.isfinite(c)):
        base = g - 1
        if base not in periods:
            continue
        yb = wide[base].to_numpy(float)
        for t in range(int(g - leads), int(g + lags + 1)):
            if t == base or t not in periods:
                continue
            yt = wide[t].to_numpy(float)
            dy = yt - yb
            ok = np.isfinite(dy)
            tr = ok & (coh == g)
            if control == "never":
                cc = ok & ~np.isfinite(coh)
            else:
                cc = ok & (coh > max(t, base)) & (coh != g)
            nt, nc = int(tr.sum()), int(cc.sum())
            if nt == 0 or nc == 0:
                continue
            mt, mc = dy[tr].mean(), dy[cc].mean()
            infl = np.zeros(len(dy))
            infl[tr] = (dy[tr] - mt) / nt
            infl[cc] = -(dy[cc] - mc) / nc
            rows.append((g, t, t - g, mt - mc, nt, nc))
            cols.append(np.bincount(cl_idx, weights=infl, minlength=len(clusters)))
    table = pd.DataFrame(rows, columns=["g", "t", "e", "att", "n_t", "n_c"])
    psi = np.column_stack(cols) if cols else np.zeros((len(clusters), 0))
    return table, psi, clusters


def event_aggregate(table: pd.DataFrame, psi: np.ndarray, emin: int | None = None, emax: int | None = None):
    """theta(e) = sum_g w_g ATT(g, g+e), w_g proportional to the cohort's treated count among cohorts observed at e.
    Returns (agg, psi_e): agg rows (e, theta, n_cohorts, n_t), psi_e[c, j] the influence on theta(e_j)."""
    out, cols = [], []
    for e, grp in table.groupby("e"):
        if (emin is not None and e < emin) or (emax is not None and e > emax):
            continue
        w = grp["n_t"].to_numpy(float)
        w = w / w.sum()
        out.append((int(e), float(w @ grp["att"].to_numpy()), len(grp), int(grp["n_t"].sum())))
        cols.append(psi[:, grp.index.to_numpy()] @ w)
    agg = pd.DataFrame(out, columns=["e", "theta", "n_cohorts", "n_t"])
    return agg, (np.column_stack(cols) if cols else np.zeros((psi.shape[0], 0)))


def wild_bootstrap(psi: np.ndarray, b: int = 1999, seed: int = 20261222, weights: str = "webb") -> np.ndarray:
    """Draws of (theta* - theta) = v' psi, v iid per cluster (Webb six-point or Rademacher). Shape (b, k)."""
    rng = np.random.default_rng(seed)
    nc = psi.shape[0]
    if weights == "webb":
        v = WEBB[rng.integers(0, 6, size=(b, nc))]
    else:
        v = rng.choice([-1.0, 1.0], size=(b, nc))
    return v @ psi


def boot_summary(theta: np.ndarray, draws: np.ndarray, level: float = 0.95) -> dict:
    """Bootstrap se (sd of draws), pointwise CI theta +- z se, and the sup-t critical value for a simultaneous band."""
    se = draws.std(axis=0, ddof=1)
    z = 1.959963984540054
    with np.errstate(divide="ignore", invalid="ignore"):
        tmax = np.nanmax(np.abs(draws) / np.where(se > 0, se, np.nan), axis=1)
    crit = float(np.nanquantile(tmax, level)) if draws.shape[1] else float("nan")
    return {"se": se, "lo": theta - z * se, "hi": theta + z * se, "crit_sup": crit}


def wald_zero(theta: np.ndarray, draws: np.ndarray) -> dict:
    """Bootstrap Wald test of theta = 0 jointly: W = theta' V^-1 theta with V the draws' covariance;
    p-value from the bootstrap distribution of the centred draws' own W."""
    if len(theta) == 0:
        return {"W": float("nan"), "p": float("nan"), "k": 0}
    v = np.cov(draws, rowvar=False).reshape(len(theta), len(theta))
    vi = np.linalg.pinv(v)
    w = float(theta @ vi @ theta)
    wb = np.einsum("ij,jk,ik->i", draws, vi, draws)
    return {"W": w, "p": float((np.sum(wb >= w) + 1) / (len(wb) + 1)), "k": int(len(theta))}


def twfe_static(df: pd.DataFrame, y: str, d: str, unit: str = "unit", time: str = "period",
                iters: int = 500, tol: float = 1e-12) -> float:
    """Naive static TWFE: y_it = a_i + l_t + beta D_it + e, by alternating two-way demeaning (unbalanced-safe)."""
    z = df[[unit, time, y, d]].dropna().copy()
    for c in (y, d):
        v = z[c].astype(float).to_numpy().copy()
        for _ in range(iters):
            v0 = v.copy()
            v = v - pd.Series(v).groupby(z[unit].to_numpy()).transform("mean").to_numpy()
            v = v - pd.Series(v).groupby(z[time].to_numpy()).transform("mean").to_numpy()
            if np.max(np.abs(v - v0)) < tol:
                break
        z[c + "_dm"] = v
    xd, yd = z[d + "_dm"].to_numpy(), z[y + "_dm"].to_numpy()
    return float(xd @ yd / (xd @ xd))


# ============================================================== synthetic control
def synth_weights(y1_pre: np.ndarray, y0_pre: np.ndarray, penalty: float = 1e4) -> np.ndarray:
    """Abadie synthetic-control weights: w >= 0, sum w = 1, minimizing ||y1 - Y0 w||^2 on pre periods.
    The sum-to-one constraint enters as a heavily weighted extra row of a non-negative least squares."""
    y0 = np.asarray(y0_pre, float)
    a = np.vstack([y0, penalty * np.ones((1, y0.shape[1]))])
    b = np.concatenate([np.asarray(y1_pre, float), [penalty]])
    w, _ = nnls(a, b)
    return w / w.sum() if w.sum() > 0 else w


def synth_placebo(mat: np.ndarray, pre: np.ndarray, names: list[str]) -> pd.DataFrame:
    """Placebo in space: each column in turn is 'treated', the others are donors. Returns per column the pre and post
    RMSPE, their ratio, the mean post gap (actual - synthetic) and the weights; column 0 is the real treated one."""
    rows = []
    for j in range(mat.shape[1]):
        others = [k for k in range(mat.shape[1]) if k != j]
        w = synth_weights(mat[pre, j], mat[pre][:, others])
        synth = mat[:, others] @ w
        gap = mat[:, j] - synth
        r_pre = float(np.sqrt(np.mean(gap[pre] ** 2)))
        r_post = float(np.sqrt(np.mean(gap[~pre] ** 2)))
        rows.append({"unit": names[j], "rmspe_pre": r_pre, "rmspe_post": r_post,
                     "ratio": r_post / r_pre if r_pre > 0 else float("inf"),
                     "post_gap": float(gap[~pre].mean()), "pre_gap": float(gap[pre].mean()),
                     "weights": {names[k]: round(float(x), 4) for k, x in zip(others, w) if x > 1e-4}})
    out = pd.DataFrame(rows)
    out["rank"] = out["ratio"].rank(ascending=False, method="min")
    out["p_placebo"] = out.loc[0, "rank"] / len(out)
    return out


# ============================================================== response dynamics
def half_life_fit(e, theta, grid=None) -> dict:
    """theta(e) = a + b 2^(-e/h): for each h on the grid, (a, b) by OLS; keep the h with the least SSE.
    a = theta_inf (the long-run effect), a + b = theta_0 (the impact effect). h at the grid's top means no fade."""
    e = np.asarray(e, float)
    th = np.asarray(theta, float)
    if grid is None:
        grid = np.exp(np.linspace(np.log(0.25), np.log(52.0), 200))
    best = None
    for h in grid:
        x = np.column_stack([np.ones_like(e), 2.0 ** (-e / h)])
        coef, *_ = np.linalg.lstsq(x, th, rcond=None)
        sse = float(np.sum((th - x @ coef) ** 2))
        if best is None or sse < best[0]:
            best = (sse, float(h), float(coef[0]), float(coef[1]))
    sse, h, a, b = best
    return {"h": h, "theta_inf": a, "theta_0": a + b, "sse": sse, "at_grid_top": bool(h >= grid[-1] * 0.999),
            "at_grid_bottom": bool(h <= grid[0] * 1.001)}


def radar_value(theta0_bp: float, h_days: float, z_days: float) -> float:
    """Remaining value (bp per unit notional) of a gap theta0 per day fading with half-life h, entered after z days:
    integral_z^inf theta0 2^(-s/h) ds = theta0 (h / ln 2) 2^(-z/h)."""
    return theta0_bp * h_days / math.log(2.0) * 2.0 ** (-z_days / h_days)


def radar_zmax(theta0_bp: float, h_days: float, cost_bp: float) -> float:
    """Latest entry delay at which the remaining value still covers a round-trip cost: h log2(theta0 h / (c ln 2))."""
    v0 = theta0_bp * h_days / math.log(2.0)
    return float(h_days * math.log2(v0 / cost_bp)) if v0 > cost_bp else 0.0


# ============================================================== mechanical predictions
def mech_hl_clamp(rate_h: float, interest_8h: float = I8, old: float = 0.0003, new: float = fm.DAMPER) -> float:
    """Change of an HL hourly rate when the inner clamp widens from `old` to `new` at the same premium. The premium is
    identified outside the old band (rate8 = P -/+ old); inside it the rate is I under both clamps (change 0)."""
    r8 = 8.0 * rate_h
    if abs(r8 - interest_8h) < 1e-12:
        return 0.0
    p = r8 + old if r8 > interest_8h else r8 - old
    return fm.hyperliquid_rate(p, interest_8h, damper=new) - rate_h


def mech_kucoin_algo(rate_8h: float, interest_8h: float = I8) -> float:
    """Old KuCoin linear form f = P + I (no dead band) -> new form P + clamp(I - P, +-0.05%), same premium
    (the mid premium stands in for the impact premium). Per 8 h settlement."""
    p = rate_8h - interest_8h
    return fm.floor_band(p, interest_8h) - rate_8h


def mech_kucoin_8n(rate_n: float, interval_h: float, interest_8h: float = I8) -> float:
    """KuCoin 8/N normalization on an N-hour contract under the new algorithm: before, f = P + clamp(I_N - P, +-0.05%)
    with the in-band print I_N = I x N/8; after, f = [P + clamp(I - P, +-0.05%)] / (8/N). Change per settlement."""
    i_n = interest_8h * interval_h / 8.0
    if abs(rate_n - i_n) < 5e-7:
        return 0.0
    p = rate_n + fm.DAMPER if rate_n > i_n else rate_n - fm.DAMPER
    return fm.floor_band(p, interest_8h) / (8.0 / interval_h) - rate_n


def mech_kraken_cap(rate_h: float, old_cap: float = 0.0025) -> float:
    """What the old +-0.25%/h cap would have cut from an hour settled under the +-0.5%/h cap (new minus old)."""
    return rate_h - fm.clamp(rate_h, -old_cap, old_cap)


# ============================================================== data
def contracts(venue: str) -> pd.DataFrame:
    c = pd.read_csv(POOL / venue / "contracts.csv")
    return c[["symbol", "asset"]].drop_duplicates("symbol")


def load_settlements(venue: str, start_ms: int, end_ms: int, assets=None) -> pd.DataFrame:
    """Settled funding rows of a venue with start_ms <= t < min(end_ms, CUT_MS), one contract per asset (the one with
    the most settlements in the window). Columns venue, symbol, asset, t, rate, interval_h."""
    end_ms = min(end_ms, CUT_MS)
    c = contracts(venue)
    if assets is not None:
        c = c[c["asset"].isin(set(assets))]
    out = []
    for sym, asset in c.itertuples(index=False):
        f = POOL / venue / "funding" / f"{sym}.parquet"
        if not f.exists():
            continue
        t = pq.read_table(f, columns=["t", "rate", "interval_h"],
                          filters=[("t", ">=", start_ms), ("t", "<", end_ms)]).to_pandas()
        if len(t):
            t["symbol"], t["asset"] = sym, asset
            out.append(t)
    if not out:
        return pd.DataFrame(columns=["venue", "symbol", "asset", "t", "rate", "interval_h"])
    s = pd.concat(out, ignore_index=True)
    s["venue"] = venue
    n = s.groupby(["asset", "symbol"]).size().reset_index(name="n").sort_values("n", ascending=False)
    keep = set(n.drop_duplicates("asset")["symbol"])
    return s[s["symbol"].isin(keep)].reset_index(drop=True)


def inband(rate: pd.Series, interval_h: pd.Series, venue: str) -> pd.Series:
    """Settlement printed at the venue's in-band value: I x N/8 (KuCoin rounds to 6 decimals, hence the 5e-7 tolerance;
    HL prints 1.25e-5 per hour)."""
    return (rate - I8 * interval_h / 8.0).abs() < 5e-7


def period_panel(s: pd.DataFrame, origin_ms: int, period_ms: int, min_cover_h: float) -> pd.DataFrame:
    """Per venue, asset and period: F (bp/day paid by longs) = 1e4 x mean(rate x 24 / N), S (in-band share),
    X (share of settlements beyond 0.25%/h in absolute value), n and covered hours; periods covering fewer than
    min_cover_h hours are dropped."""
    if s.empty:
        return pd.DataFrame()
    z = s.copy()
    z["period"] = np.floor((z["t"] - origin_ms) / period_ms).astype(int)
    z["day_rate"] = z["rate"] * 24.0 / z["interval_h"]
    z["inband"] = inband(z["rate"], z["interval_h"], "").astype(float)
    z["ext"] = ((z["rate"] / z["interval_h"]).abs() >= 0.0025 - 1e-9).astype(float)
    g = z.groupby(["venue", "asset", "period"])
    p = g.agg(F=("day_rate", "mean"), S=("inband", "mean"), X=("ext", "mean"), n=("rate", "size"),
              cover_h=("interval_h", "sum"), interval=("interval_h", "median")).reset_index()
    p["F"] *= 1e4
    return p[p["cover_h"] >= min_cover_h].reset_index(drop=True)


def with_gap(p: pd.DataFrame, ref: pd.DataFrame) -> pd.DataFrame:
    """G = F_venue - F_reference for the same asset and period; |G| as AG."""
    r = ref[["asset", "period", "F"]].rename(columns={"F": "F_ref"})
    out = p.merge(r, on=["asset", "period"], how="left")
    out["G"] = out["F"] - out["F_ref"]
    out["AG"] = out["G"].abs()
    return out


# ============================================================== estimation driver
def estimate(panel: pd.DataFrame, y: str, leads: int, lags: int, control: str, boot: int, seed: int,
             pre_from: int = -99) -> dict:
    table, psi, clusters = att_gt(panel, y, leads, lags, control)
    if table.empty:
        return {"y": y, "control": control, "agg": pd.DataFrame(), "n_clusters": len(clusters)}
    agg, psi_e = event_aggregate(table, psi)
    draws = wild_bootstrap(psi_e, boot, seed)
    bs = boot_summary(agg["theta"].to_numpy(), draws)
    agg = agg.assign(se=bs["se"], lo=bs["lo"], hi=bs["hi"])
    pre = (agg["e"] <= -2) & (agg["e"] >= pre_from)
    post = agg["e"] >= 0
    wpre = wald_zero(agg.loc[pre, "theta"].to_numpy(), draws[:, pre.to_numpy()])
    # average post effect (equal weight over post event times) with its bootstrap CI
    if post.any():
        avg = float(agg.loc[post, "theta"].mean())
        avg_draws = draws[:, post.to_numpy()].mean(axis=1)
        avg_se = float(avg_draws.std(ddof=1))
    else:
        avg, avg_se, avg_draws = float("nan"), float("nan"), None
    # robustness added after the design (not pre-committed): base = mean of the pre weeks -8..-1 instead of g-1,
    # theta_pm(e) = theta(e) - mean_{-8<=e'<=-1} theta(e') (theta(-1) = 0), applied to the draws as well
    pre_all = (agg["e"] < 0) & (agg["e"] >= -8)
    k_pre = int(pre_all.sum()) + 1
    shift = float(agg.loc[pre_all, "theta"].sum()) / k_pre
    shift_d = draws[:, pre_all.to_numpy()].sum(axis=1) / k_pre
    if post.any():
        avg_pm = avg - shift
        avg_pm_se = float((avg_draws - shift_d).std(ddof=1))
    else:
        avg_pm, avg_pm_se = float("nan"), float("nan")
    return {"y": y, "control": control, "agg": agg, "table": table, "draws": draws, "crit_sup": bs["crit_sup"],
            "avg_post_premean": avg_pm, "avg_post_premean_se": avg_pm_se,
            "pretrend": wpre, "avg_post": avg, "avg_post_se": avg_se, "n_clusters": int(len(clusters)),
            "n_treated_units": int(panel.loc[np.isfinite(panel["cohort"]), "unit"].nunique()),
            "n_control_units": int(panel.loc[~np.isfinite(panel["cohort"]), "unit"].nunique())}


def half_life_many(e, th_mat, grid=None) -> np.ndarray:
    """half_life_fit's h for each row of th_mat (bootstrap draws), vectorized over rows."""
    e = np.asarray(e, float)
    if grid is None:
        grid = np.exp(np.linspace(np.log(0.25), np.log(52.0), 200))
    sse = np.empty((len(grid), th_mat.shape[0]))
    for i, h in enumerate(grid):
        x = np.column_stack([np.ones_like(e), 2.0 ** (-e / h)])
        coef = np.linalg.pinv(x) @ th_mat.T
        sse[i] = np.sum((th_mat.T - x @ coef) ** 2, axis=0)
    return grid[np.argmin(sse, axis=0)]


def half_life_with_ci(res: dict, unit_days: float, emax: int | None = None) -> dict:
    agg = res["agg"]
    m = agg["e"] >= 0
    if emax is not None:
        m &= agg["e"] <= emax
    e, th = agg.loc[m, "e"].to_numpy(), agg.loc[m, "theta"].to_numpy()
    if len(e) < 4:
        return {}
    fit = half_life_fit(e, th)
    hs = half_life_many(e, th[None, :] + res["draws"][:, m.to_numpy()])
    return {"h_periods": fit["h"], "h_days": fit["h"] * unit_days, "theta_0": fit["theta_0"],
            "theta_inf": fit["theta_inf"], "no_fade": fit["at_grid_top"],
            "h_days_ci95": [float(np.quantile(hs, 0.025) * unit_days), float(np.quantile(hs, 0.975) * unit_days)],
            "share_draws_no_fade": float(np.mean(hs >= 52.0 * 0.999))}


def coin_mech_slope(panel: pd.DataFrame, y: str, mech: pd.DataFrame, lags: int = 16, leads: int = 8) -> dict:
    """Per treated coin: DiD_i = [post - pre mean of y_i] - [post - pre mean of the same coin's never-treated units]
    (all never-treated units' mean when the coin has none), pre = cohort-8..cohort-1, post = cohort..cohort+lags.
    OLS DiD_i = a + b mech_i with HC1 standard errors; b = 1 means the formula predicts the cross-section."""
    tr = panel[np.isfinite(panel["cohort"])]
    ct = panel[~np.isfinite(panel["cohort"])]
    m = mech.set_index("asset")["d_bp_day"]
    rows = []
    for (unit, asset), g in tr.groupby(["unit", "asset"]):
        if asset not in m.index:
            continue
        c = int(g["cohort"].iloc[0])
        pre = (g["period"] >= c - leads) & (g["period"] < c)
        post = (g["period"] >= c) & (g["period"] <= c + lags)
        if pre.sum() < 2 or post.sum() < 2:
            continue
        cc = ct[ct["asset"] == asset]
        if cc[y].notna().sum() < 4:
            cc = ct
        cm = cc.groupby("period")[y].mean()
        pre_p = g.loc[pre, "period"]
        post_p = g.loc[post, "period"]
        dc_ = cm.reindex(post_p).mean() - cm.reindex(pre_p).mean()
        d = g.loc[post, y].mean() - g.loc[pre, y].mean() - dc_
        if np.isfinite(d):
            rows.append((asset, float(d), float(m[asset]), c))
    if len(rows) < 5:
        return {}
    df = pd.DataFrame(rows, columns=["asset", "did", "mech", "cohort"])
    by_cohort = {str(k): {"n": int(len(g)), "did": round(float(g["did"].mean()), 4), "mech": round(float(g["mech"].mean()), 4)}
                 for k, g in df.groupby("cohort")}
    x = np.column_stack([np.ones(len(df)), df["mech"].to_numpy()])
    yv = df["did"].to_numpy()
    coef, *_ = np.linalg.lstsq(x, yv, rcond=None)
    u = yv - x @ coef
    n, k = x.shape
    xtx = np.linalg.inv(x.T @ x)
    v = xtx @ (x.T * u ** 2) @ x @ xtx * n / (n - k)
    se = np.sqrt(np.diag(v))
    r2 = 1 - float(u @ u) / float(((yv - yv.mean()) ** 2).sum())
    return {"slope": round(float(coef[1]), 4), "slope_se": round(float(se[1]), 4), "intercept": round(float(coef[0]), 4),
            "intercept_se": round(float(se[0]), 4), "n_coins": int(n), "r2": round(r2, 4),
            "mean_did": round(float(yv.mean()), 4), "mean_mech": round(float(df["mech"].mean()), 4),
            "mech_sd": round(float(df["mech"].std()), 4), "by_cohort": by_cohort}


def pre_level(panel: pd.DataFrame, y: str, leads: int = 8) -> float:
    tr = panel[np.isfinite(panel["cohort"])]
    m = (tr["period"] >= tr["cohort"] - leads) & (tr["period"] < tr["cohort"])
    return round(float(tr.loc[m, y].mean()), 4)


def summarize(res: dict) -> dict:
    agg = res.get("agg")
    if agg is None or agg.empty:
        return {"y": res["y"], "control": res["control"], "empty": True}
    pt = res["pretrend"]
    return {"y": res["y"], "control": res["control"], "avg_post": round(res["avg_post"], 4),
            "avg_post_ci": [round(res["avg_post"] - 1.96 * res["avg_post_se"], 4),
                            round(res["avg_post"] + 1.96 * res["avg_post_se"], 4)],
            "avg_post_premean": round(res["avg_post_premean"], 4),
            "avg_post_premean_ci": [round(res["avg_post_premean"] - 1.96 * res["avg_post_premean_se"], 4),
                                    round(res["avg_post_premean"] + 1.96 * res["avg_post_premean_se"], 4)],
            "pretrend_W": round(pt["W"], 3), "pretrend_p": round(pt["p"], 4), "pretrend_k": pt["k"],
            "crit_sup": round(res["crit_sup"], 3), "n_clusters": res["n_clusters"],
            "n_treated_units": res["n_treated_units"], "n_control_units": res["n_control_units"]}


def to_units(p: pd.DataFrame, cohort_of) -> pd.DataFrame:
    p = p.copy()
    p["unit"] = p["venue"] + ":" + p["asset"]
    p["cluster"] = p["asset"]
    p["cohort"] = [cohort_of(v, a) for v, a in zip(p["venue"], p["asset"])]
    return p


def synth_from_panel(p: pd.DataFrame, y: str, treated_venue: str, pre_periods) -> pd.DataFrame:
    """Venue-average outcome by period (treated column first), then placebo-in-space synthetic control."""
    m = p.groupby(["period", "venue"])[y].mean().unstack("venue")
    m = m.dropna(subset=[treated_venue]).dropna(axis=1, how="any")
    names = [treated_venue] + [c for c in m.columns if c != treated_venue]
    mat = m[names].to_numpy(float)
    pre = np.isin(m.index.to_numpy(), list(pre_periods))
    out = synth_placebo(mat, pre, names)
    return out


# ============================================================== events
def ts(s: str) -> int:
    t = pd.Timestamp(s)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    return int(t.value // 10**6)


def event_e1(boot: int, seed: int) -> dict:
    """E1: HL inner clamp +-0.03% -> +-0.05% at 2023-12-11 23:00 UTC (a Monday). Weekly periods from that hour."""
    t0 = fm.HL_DAMPER_SWITCH_MS
    lo, hi = t0 - 8 * WEEK_MS, t0 + 17 * WEEK_MS
    hl = load_settlements("hyperliquid", lo, hi)
    bn = load_settlements("binance", lo, hi, assets=hl["asset"].unique())
    assets = set(hl["asset"]) & set(bn["asset"])
    controls = ["okx", "gate", "bitget", "kucoin", "mexc"]
    parts = [hl[hl["asset"].isin(assets)]] + [load_settlements(v, lo, hi, assets=assets) for v in controls]
    p = period_panel(pd.concat(parts, ignore_index=True), t0, WEEK_MS, 84.0)
    p = with_gap(p, period_panel(bn[bn["asset"].isin(assets)], t0, WEEK_MS, 84.0))
    p = to_units(p, lambda v, a: 0.0 if v == "hyperliquid" else NEVER)
    p = p[(p["period"] >= -8) & (p["period"] <= 16)]
    # mechanical prediction from the 8 pre weeks of HL settlements
    pre = hl[(hl["asset"].isin(assets)) & (hl["t"] < t0)]
    d = np.array([mech_hl_clamp(r) for r in pre["rate"].to_numpy()])
    pre = pre.assign(d_bp_day=d * 24.0 * 1e4)
    mech_unit = pre.groupby("asset")["d_bp_day"].mean()
    r8 = 8 * pre["rate"]
    p_lo = r8 - 0.0003
    p_hi = r8 + 0.0003
    newly_in = ((r8 > I8 + 1e-12) & (p_hi <= I8 + 0.0005 + 1e-12)) | ((r8 < I8 - 1e-12) & (p_lo >= I8 - 0.0005 - 1e-12))
    s_pred = float(newly_in.groupby(pre["asset"]).mean().mean())
    res = {y: estimate(p, y, 8, 16, "never", boot, seed) for y in ("G", "F", "S", "AG")}
    sc = synth_from_panel(p, "G", "hyperliquid", range(-8, 0))
    # supplementary (not pre-committed): the same mechanism at the POST-period premium distribution. Outside the new
    # band P = rate8 -/+ 0.05% is exact; inside it the old-clamp rate lies in [I - 0.02%, I + 0.02%] (bounds).
    post = hl[(hl["asset"].isin(assets)) & (hl["t"] >= t0)]
    r8p = 8 * post["rate"].to_numpy()
    out_band = np.abs(r8p - I8) > 1e-12
    pp = np.where(r8p > I8, r8p + 0.0005, r8p - 0.0005)
    old_rate8 = np.where(pp > I8 + 0.0003, pp - 0.0003, np.where(pp < I8 - 0.0003, pp + 0.0003, I8))
    d_out = np.where(out_band, r8p - old_rate8, 0.0) * 3.0 * 1e4
    lo_b = np.where(out_band, d_out, -0.0002 * 3.0 * 1e4)
    hi_b = np.where(out_band, d_out, 0.0002 * 3.0 * 1e4)
    post_mech = {"point_in_band_zero": float(pd.Series(d_out).groupby(post["asset"].to_numpy()).mean().mean()),
                 "lo": float(pd.Series(lo_b).groupby(post["asset"].to_numpy()).mean().mean()),
                 "hi": float(pd.Series(hi_b).groupby(post["asset"].to_numpy()).mean().mean()),
                 "post_in_band_share": float((~out_band).mean())}
    mech_df = pd.DataFrame({"asset": mech_unit.index, "cohort": 0.0, "d_bp_day": mech_unit.to_numpy()})
    return {"panel": p, "res": res, "mech_bp_day": float(mech_unit.mean()), "mech_post": post_mech, "mech": mech_df,
            "mech_bp_day_median_coin": float(mech_unit.median()), "mech_S": s_pred,
            "n_assets": len(assets), "synth": sc, "unit_days": 7.0}


def kucoin_cohorts(k8: pd.DataFrame, batches: pd.DataFrame, origin: int, period_ms: int, listed_before: int):
    sym_b = dict(zip(batches["symbol"], batches["batch"]))
    eff = {"E2a": ts("2026-06-01T08:00:00Z"), "E2b": ts("2026-06-22T08:00:00Z"), "E2c": ts("2026-07-13T08:00:00Z")}
    first = k8.groupby("symbol")["t"].min()
    out = {}
    for sym, asset in k8[["symbol", "asset"]].drop_duplicates().itertuples(index=False):
        b = sym_b.get(sym)
        if b not in ("E2a", "E2b"):
            if first[sym] >= listed_before:
                continue
            b = "E2c"
        out[asset] = float((eff[b] - origin) // period_ms)
    return out


def event_e2(boot: int, seed: int, batches: pd.DataFrame) -> dict:
    """E2: KuCoin new algorithm, staggered 06-01 / 06-22 / 07-13 08:00 UTC; weekly periods from Monday 2026-06-01
    08:00; KuCoin 8 h contracts only."""
    t0 = ts("2026-06-01T08:00:00Z")
    lo, hi = t0 - 8 * WEEK_MS, t0 + 17 * WEEK_MS
    ku = load_settlements("kucoin", lo, hi)
    share8 = ku.groupby("asset")["interval_h"].apply(lambda x: float((x == 8).mean()))
    k8 = ku[ku["asset"].isin(share8[share8 >= 0.95].index)]
    coh = kucoin_cohorts(k8, batches, t0, WEEK_MS, lo + 2 * DAY_MS)
    assets = set(coh)
    bn = load_settlements("binance", lo, hi, assets=assets)
    ctrl = [load_settlements(v, lo, hi, assets=assets) for v in ("gate", "okx", "bitget")]
    pall = period_panel(pd.concat([k8[k8["asset"].isin(assets)]] + ctrl, ignore_index=True), t0, WEEK_MS, 84.0)
    pall = with_gap(pall, period_panel(bn, t0, WEEK_MS, 84.0))
    p = to_units(pall, lambda v, a: coh.get(a, NEVER) if v == "kucoin" else NEVER)
    p = p[(p["period"] >= -8) & (p["period"] <= 16)]
    res = {y: estimate(p, y, 8, 16, "never", boot, seed) for y in ("G", "F", "S", "AG")}
    pk = p[p["venue"] == "kucoin"]
    res_ny = {y: estimate(pk, y, 8, 16, "notyet", boot, seed) for y in ("G", "F", "S")}
    # naive static TWFE on the KuCoin-plus-controls panel (D = 1 from the unit's cohort on)
    p = p.assign(D=(p["period"] >= p["cohort"]).astype(float))
    twfe = {y: twfe_static(p, y, "D") for y in ("G", "F", "S")}
    # mechanical prediction: each treated contract's settlements in the 8 weeks before its own cohort week
    rows = []
    for asset, g in coh.items():
        s = k8[(k8["asset"] == asset)]
        per = np.floor((s["t"] - t0) / WEEK_MS)
        s = s[(per >= g - 8) & (per < g)]
        if len(s) == 0:
            continue
        d = np.array([mech_kucoin_algo(r) for r in s["rate"].to_numpy()]) * 3.0 * 1e4
        p_ = s["rate"].to_numpy() - I8
        s_new = float((np.abs(p_ - I8) <= 0.0005 + 1e-12).mean())
        s_old = float(inband(s["rate"], s["interval_h"], "kucoin").mean())
        rows.append((asset, g, float(d.mean()), s_new - s_old))
    mech = pd.DataFrame(rows, columns=["asset", "cohort", "d_bp_day", "s_pred"])
    return {"panel": p, "res": res, "res_notyet": res_ny, "twfe": twfe, "mech": mech,
            "mech_bp_day": float(mech["d_bp_day"].mean()), "mech_S": float(mech["s_pred"].mean()),
            "cohort_sizes": pd.Series(coh).value_counts().sort_index().to_dict(), "unit_days": 7.0}


def event_e3(boot: int, seed: int, batches: pd.DataFrame) -> dict:
    """E3: KuCoin 8/N normalization, 07-14 08:00 (15 contracts) and 07-24 08:00 (rest), on 4 h contracts migrated in
    E2a/E2b; controls: KuCoin 8 h contracts migrated in E2a/E2b. Daily periods from 08:00 UTC."""
    t0 = ts("2026-07-14T08:00:00Z")
    lo, hi = ts("2026-06-29T08:00:00Z"), CUT_MS
    ku = load_settlements("kucoin", lo, hi)
    migrated = set(batches.loc[batches["batch"].isin(["E2a", "E2b"]), "symbol"])
    first_list = set(batches.loc[batches["batch"] == "E3a", "symbol"])
    ku = ku[ku["symbol"].isin(migrated)]
    sh = ku.groupby("asset")["interval_h"].agg(lambda x: x.value_counts(normalize=True).to_dict())
    four = {a for a, d in sh.items() if d.get(4.0, 0) >= 0.95}
    eight = {a for a, d in sh.items() if d.get(8.0, 0) >= 0.95}
    sym_of = ku.drop_duplicates("asset").set_index("asset")["symbol"]
    g_first, g_rest = 0.0, float((ts("2026-07-24T08:00:00Z") - t0) // DAY_MS)
    coh = {a: (g_first if sym_of[a] in first_list else g_rest) for a in four}
    bn = load_settlements("binance", lo, hi, assets=four | eight)
    p = period_panel(ku[ku["asset"].isin(four | eight)], t0, DAY_MS, 12.0)
    p = with_gap(p, period_panel(bn, t0, DAY_MS, 12.0))
    p = to_units(p, lambda v, a: coh.get(a, NEVER))
    leads = int((t0 - lo) // DAY_MS)
    res = {y: estimate(p, y, leads, 76, "never", boot, seed) for y in ("G", "F", "S", "AG")}
    rows = []
    for a in four:
        s = ku[(ku["asset"] == a) & (ku["t"] < t0 + coh[a] * DAY_MS)]
        if len(s) == 0:
            continue
        d = np.array([mech_kucoin_8n(r, 4.0) for r in s["rate"].to_numpy()]) * 6.0 * 1e4
        rows.append((a, coh[a], float(d.mean())))
    mech = pd.DataFrame(rows, columns=["asset", "cohort", "d_bp_day"])
    return {"panel": p, "res": res, "mech": mech, "mech_bp_day": float(mech["d_bp_day"].mean()),
            "cohort_sizes": pd.Series(coh).value_counts().sort_index().to_dict(), "n_controls": len(eight),
            "unit_days": 1.0}


def event_e4(boot: int, seed: int) -> dict:
    """E4: Kraken hourly cap +-0.25% -> +-0.5%; t0 = first exact 0.5% print in the panel (expected 2026-06-02)."""
    lo, hi = ts("2026-03-01T00:00:00Z"), ts("2026-09-30T00:00:00Z")
    kr = load_settlements("kraken", lo, hi)
    hit = kr[np.isclose(kr["rate"].abs(), 0.005, atol=1e-9)]
    first_hit = int(hit["t"].min())
    # The venue-wide switch is 2026-06-02 (the design's date): the last exact 0.25% prints are 06-02 03:00-06:00
    # and 10 contracts print beyond 0.25% that day. Earlier beyond-cap prints come from contracts with their own
    # wider cap (PF_MELANIAUSD from 2026-04); such contracts are dropped from the treated set.
    t0 = ts("2026-06-02T00:00:00Z")
    wlo, whi = t0 - 8 * WEEK_MS, t0 + 17 * WEEK_MS
    early = set(kr.loc[(kr["t"] < t0 - DAY_MS) & (kr["rate"].abs() > 0.0025 + 1e-9), "asset"])
    last25 = int(kr.loc[np.isclose(kr["rate"].abs(), 0.0025, atol=1e-9), "t"].max())
    kr = kr[(kr["t"] >= wlo) & (kr["t"] < whi) & ~kr["asset"].isin(early)]
    assets = set(kr["asset"])
    bn = load_settlements("binance", wlo, whi, assets=assets)
    assets &= set(bn["asset"])
    ctrl = [load_settlements(v, wlo, whi, assets=assets) for v in ("hyperliquid", "okx", "gate", "bitget", "mexc")]
    p = period_panel(pd.concat([kr[kr["asset"].isin(assets)]] + ctrl, ignore_index=True), t0, WEEK_MS, 84.0)
    p = with_gap(p, period_panel(bn, t0, WEEK_MS, 84.0))
    p = to_units(p, lambda v, a: 0.0 if v == "kraken" else NEVER)
    p = p[(p["period"] >= -8) & (p["period"] <= 16)]
    res = {y: estimate(p, y, 8, 16, "never", boot, seed) for y in ("G", "F", "X", "AG")}
    post = kr[(kr["t"] >= t0) & (kr["asset"].isin(assets))]
    pre = kr[(kr["t"] < t0) & (kr["asset"].isin(assets))]
    d = post["rate"].map(mech_kraken_cap) * 24.0 * 1e4
    mech_unit = d.groupby(post["asset"]).mean()
    sc = synth_from_panel(p, "G", "kraken", range(-8, 0))
    mech_unit_df = pd.DataFrame({"asset": mech_unit.index, "cohort": 0.0, "d_bp_day": mech_unit.to_numpy()})
    return {"panel": p, "res": res, "t0": pd.Timestamp(t0, unit="ms", tz="UTC").isoformat(),
            "first_hit": pd.Timestamp(first_hit, unit="ms", tz="UTC").isoformat(), "mech": mech_unit_df,
            "last_exact_025": pd.Timestamp(last25, unit="ms", tz="UTC").isoformat(), "dropped_early_cap": sorted(early),
            "mech_bp_day": float(mech_unit.mean()), "pre_share_at_cap": float(np.isclose(
                pre["rate"].abs(), 0.0025, atol=1e-9).mean()),
            "post_share_beyond_old_cap": float((post["rate"].abs() > 0.0025 + 1e-9).mean()),
            "n_assets": len(assets), "synth": sc, "unit_days": 7.0}


def breaks(events: pd.DataFrame) -> pd.DataFrame:
    """CUSUM binary segmentation on each venue's weekly in-band share (Kraken: share beyond 0.25%/h) and mean F."""
    specs = [("hyperliquid", "2023-07-03T23:00:00Z", "2024-06-03T23:00:00Z"),
             ("kucoin", "2026-01-05T08:00:00Z", "2026-09-28T08:00:00Z"),
             ("kraken", "2026-01-06T00:00:00Z", "2026-09-29T00:00:00Z"),
             ("gate", "2026-01-05T08:00:00Z", "2026-09-28T08:00:00Z"),
             ("okx", "2026-01-05T08:00:00Z", "2026-09-28T08:00:00Z"),
             ("bitget", "2026-01-05T08:00:00Z", "2026-09-28T08:00:00Z"),
             ("binance", "2026-01-05T08:00:00Z", "2026-09-28T08:00:00Z")]
    ev = [(r.event_id, str(r.venue).split(" ")[0], pd.Timestamp(str(r.effective_utc)[:10], tz="UTC"))
          for r in events.itertuples() if str(r.effective_utc)[:4].isdigit()]
    rows = []
    for venue, a, b in specs:
        lo, hi = ts(a), ts(b)
        s = load_settlements(venue, lo, hi)
        p = period_panel(s, lo, WEEK_MS, 84.0)
        for col in ("S", "X", "F"):
            if venue != "kraken" and col == "X":
                continue
            if venue == "kraken" and col == "S":
                continue
            w = p.groupby("period")[col].mean().sort_index()
            ks = binary_segmentation(w.to_numpy())
            for k in ks:
                when = pd.Timestamp(lo + int(w.index[k]) * WEEK_MS, unit="ms", tz="UTC")
                near = [(e, abs((when - d).days)) for e, v, d in ev if v == venue]   # same venue only
                near = [x for x in near if x[1] <= 14]
                rows.append({"venue": venue, "series": col, "break_week": when.isoformat()[:16],
                             "mean_before": float(w.iloc[:k].mean()), "mean_after": float(w.iloc[k:].mean()),
                             "matched_event": ";".join(e for e, _ in near) if near else "",
                             "used": bool(near)})
            if not ks:
                rows.append({"venue": venue, "series": col, "break_week": "", "mean_before": float("nan"),
                             "mean_after": float("nan"), "matched_event": "", "used": False})
    return pd.DataFrame(rows)


def select_e2(batches: pd.DataFrame, thresholds=(1.0, 3.0, 5.0), hold_days: int = 84) -> dict:
    """Radar check on E2 (descriptive, history before 2026-10-01): on each cohort's effective time, pick the KuCoin
    8 h coins whose mechanical gap change (mech_E2, from the 8 pre weeks only) is at least a threshold in absolute
    value, hold sign(mech) x G (short KuCoin / long Binance when mech > 0) for hold_days, and report the basket's daily
    mean, sd, AR(1) phi, the pre-change level of the same signed gap, and lab.power's MDE at 90 and 180 days."""
    from lab import power as lp
    t0 = ts("2026-06-01T08:00:00Z")
    mech = pd.read_csv(ROOT / "docs" / "reviews" / "design_causal_20261222" / "mech_E2.csv")
    lo, hi = t0 - 8 * WEEK_MS, CUT_MS
    ku = load_settlements("kucoin", lo, hi, assets=set(mech["asset"]))
    bn = load_settlements("binance", lo, hi, assets=set(mech["asset"]))
    pk = with_gap(period_panel(ku, t0, DAY_MS, 12.0), period_panel(bn, t0, DAY_MS, 12.0))
    out = {}
    for th in thresholds:
        sel = mech[mech["d_bp_day"].abs() >= th]
        rows_post, rows_pre = [], []
        for asset, g, d in sel[["asset", "cohort", "d_bp_day"]].itertuples(index=False):
            g_day = int(g * 7)
            z = pk[pk["asset"] == asset]
            sg = np.sign(d)
            post = z[(z["period"] >= g_day) & (z["period"] < g_day + hold_days)]
            pre = z[(z["period"] >= g_day - 56) & (z["period"] < g_day)]
            rows_post.append(post.assign(sG=sg * post["G"])[["period", "sG"]])
            rows_pre.append(pre.assign(sG=sg * pre["G"])[["period", "sG"]])
        if not rows_post:
            continue
        daily = pd.concat(rows_post).groupby("period")["sG"].mean().sort_index()
        pre_daily = pd.concat(rows_pre).groupby("period")["sG"].mean().sort_index()
        x = daily.to_numpy()
        phi = float(np.corrcoef(x[1:], x[:-1])[0, 1]) if len(x) > 3 else float("nan")
        sd = float(x.std(ddof=1))
        deff = lp.ar1_design_effect(max(min(phi, 0.95), 0.0))
        out[str(th)] = {"n_coins": int(len(sel)), "n_days": int(len(x)), "post_mean_bp_day": round(float(x.mean()), 4),
                        "pre_mean_bp_day": round(float(pre_daily.mean()), 4), "sd_daily": round(sd, 4),
                        "phi": round(phi, 4), "mean_mech": round(float(sel["d_bp_day"].abs().mean()), 4),
                        "mde_90": round(lp.mde(sd, 90, deff), 4), "mde_180": round(lp.mde(sd, 180, deff), 4),
                        "power_90_at_post_mean": round(lp.power(float(x.mean()), sd, 90, deff), 4)}
    return out


# Search-index publication times (remote_web_search 'publishedDate', ms) of the KuCoin announcements, 2026-12-22.
KUCOIN_PUBLISHED_MS = {"E2a": (1779335282000, "2026-06-01T08:00:00Z"), "E2b": (1781257200000, "2026-06-22T08:00:00Z"),
                       "E2c": (1783047060000, "2026-07-13T08:00:00Z"), "E3a": (1783416660000, "2026-07-14T08:00:00Z"),
                       "E3b": (1784435340000, "2026-07-24T08:00:00Z")}


def radar_table(h_days: float = 91.0, thetas=(1.2, 3.0), costs=(20.0, 30.0, 40.0), sd: float = 0.8608,
                phi: float = 0.322) -> dict:
    """The Design's radar formula at the measured lower bound of the half-life (13 weeks), plus one-event power."""
    from lab import power as lp
    rows = []
    for th in thetas:
        for c in costs:
            rows.append({"theta0": th, "h_days": h_days, "cost_bp": c, "value_bp_at_entry": round(radar_value(th, h_days, 0.0), 2),
                         "z_max_days": round(radar_zmax(th, h_days, c), 1),
                         "net_90d_bp_per_day": round((th * 90.0 - c) / 90.0, 3)})
    deff = lp.ar1_design_effect(phi)
    notice = {k: round((ts(eff) - pub) / DAY_MS, 1) for k, (pub, eff) in KUCOIN_PUBLISHED_MS.items()}
    return {"rows": rows, "notice_days": notice,
            "one_event_power_90d": {str(th): round(lp.power(th, sd, 90, deff), 4) for th in (0.3, 0.6, 1.2)},
            "one_event_mde_90d": round(lp.mde(sd, 90, deff), 4), "sd": sd, "phi": phi}


def agg_frame(name: str, ev: dict, key: str = "res") -> pd.DataFrame:
    out = []
    for y, r in ev[key].items():
        if r.get("agg") is None or r["agg"].empty:
            continue
        out.append(r["agg"].assign(event=name, y=y, control=r["control"]))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-out", default=str(ROOT / "data" / "design_causal_20261222"))
    ap.add_argument("--out", default=str(ROOT / "docs" / "reviews" / "design_causal_20261222"))
    ap.add_argument("--boot", type=int, default=1999)
    ap.add_argument("--seed", type=int, default=20261222)
    ap.add_argument("--events", default="E1,E2,E3,E4,BREAKS,SELECT")
    a = ap.parse_args(argv)
    dout, out = Path(a.data_out), Path(a.out)
    dout.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    src = ROOT / "docs" / "reviews" / "design_causal_20261222"
    events = pd.read_csv(src / "events.csv")
    batches = pd.read_csv(src / "kucoin_batches.csv")
    todo = a.events.split(",")
    summary = {"cut_utc": "2026-10-01T00:00:00Z", "boot": a.boot, "seed": a.seed}
    runs = {}
    if "E1" in todo:
        runs["E1"] = event_e1(a.boot, a.seed)
    if "E2" in todo:
        runs["E2"] = event_e2(a.boot, a.seed, batches)
    if "E3" in todo:
        runs["E3"] = event_e3(a.boot, a.seed, batches)
    if "E4" in todo:
        runs["E4"] = event_e4(a.boot, a.seed)
    frames = []
    for name, ev in runs.items():
        ev["panel"].to_parquet(dout / f"panel_{name}.parquet", index=False)
        frames.append(agg_frame(name, ev))
        if "res_notyet" in ev:
            frames.append(agg_frame(name, ev, "res_notyet"))
        s = {"outcomes": {y: summarize(r) for y, r in ev["res"].items()},
             "mech_bp_day": round(ev["mech_bp_day"], 4), "unit_days": ev["unit_days"]}
        for k in ("mech_S", "mech_post", "mech_bp_day_median_coin", "n_assets", "cohort_sizes", "t0", "first_hit",
                  "last_exact_025", "dropped_early_cap",
                  "pre_share_at_cap", "post_share_beyond_old_cap", "n_controls"):
            if k in ev:
                v = ev[k]
                s[k] = {str(kk): vv for kk, vv in v.items()} if isinstance(v, dict) else v
        if "res_notyet" in ev:
            s["notyet"] = {y: summarize(r) for y, r in ev["res_notyet"].items()}
        if "twfe" in ev:
            s["twfe_static"] = {y: round(v, 4) for y, v in ev["twfe"].items()}
        hl = {}
        for y in ("G", "F", "AG"):
            if y in ev["res"] and not ev["res"][y]["agg"].empty:
                hl[y] = half_life_with_ci(ev["res"][y], ev["unit_days"])
        s["half_life"] = hl
        if "mech" in ev:
            s["coin_slope"] = {y: coin_mech_slope(ev["panel"], y, ev["mech"],
                                                  lags=(76 if name == "E3" else 16), leads=(15 if name == "E3" else 8))
                               for y in ("G", "F")}
        s["pre_level"] = {y: pre_level(ev["panel"], y, 15 if name == "E3" else 8) for y in ev["res"]}
        if name == "E2":
            t_, _, _ = att_gt(ev["panel"], "G", 8, 16, "never")
            s["att_G_by_cohort_mean_post"] = {str(g): round(float(x), 4) for g, x in
                                              t_[t_["e"] >= 0].groupby("g")["att"].mean().items()}
        if "synth" in ev:
            sc = ev["synth"]
            sc.to_csv(out / f"synth_{name}.csv", index=False)
            s["synth"] = {"post_gap": round(float(sc.loc[0, "post_gap"]), 4), "p_placebo": float(sc.loc[0, "p_placebo"]),
                          "weights": sc.loc[0, "weights"], "n_units": int(len(sc))}
        if "mech" in ev:
            ev["mech"].to_csv(out / f"mech_{name}.csv", index=False)
        summary[name] = s
    if frames:
        pd.concat(frames, ignore_index=True).to_csv(out / "att_event_time.csv", index=False)
    if "SELECT" in todo:
        summary["select_E2"] = select_e2(batches)
        sel3 = summary["select_E2"].get("3.0", {})
        summary["radar"] = radar_table(sd=sel3.get("sd_daily", 0.8608), phi=sel3.get("phi", 0.322))
    if "BREAKS" in todo:
        br = breaks(events)
        br.to_csv(out / "breaks.csv", index=False)
        summary["breaks"] = br.to_dict(orient="records")
    prev = {}
    if (out / "summary.json").exists() and set(todo) != {"E1", "E2", "E3", "E4", "BREAKS", "SELECT"}:
        prev = json.loads((out / "summary.json").read_text())
    prev.update(summary)
    (out / "summary.json").write_text(json.dumps(prev, indent=1, default=str) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "breaks"}, indent=1, default=str)[:6000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
