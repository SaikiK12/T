#!/usr/bin/env python3
"""Truth math (2026-12-22): effective number of trials, empirical in-sample -> new-data shrinkage, forecast calibration.

A descriptive, program-level study. It registers no lane and reads committed files only:
- per-cell daily series in experiments/*/results: participation ratio and ONC clusters per round;
- placebo and reality-check null maxima: the max-statistic equivalent count (needs the null's t calibration too);
- registry/rounds.csv and registry/lane_families.csv: raw trials and families;
- published in-sample effects and later reads on new data (FINDINGS, december_reads, PREREG lines) for shrinkage;
- registry/forecasts.csv for the Brier score.

Run:  python scripts/truth_math.py [--out docs/reviews/truth_math_20261222] [--boot 2000]
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize
from scipy import stats as sps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import inference, power, registry  # noqa: E402

ALPHA = 0.05


# ---- effective number of trials -----------------------------------------------------------------------------------

def participation_ratio(C):
    """(sum lambda)^2 / sum lambda^2 of a symmetric matrix C, i.e. trace(C)^2 / ||C||_F^2.
    Identity -> N; all-ones -> 1; k equal all-ones blocks -> k."""
    C = np.asarray(C, dtype=float)
    return float(np.trace(C) ** 2 / np.sum(C * C))


def _kmeans(X, k, rng, n_iter=100):
    """Lloyd's k-means with k-means++ seeding. Returns labels (0..k'-1, empty clusters dropped)."""
    n = len(X)
    centers = [X[rng.integers(n)]]
    for _ in range(1, k):
        d2 = np.min(((X[:, None, :] - np.array(centers)[None]) ** 2).sum(-1), axis=1)
        p = d2 / d2.sum() if d2.sum() > 0 else np.full(n, 1.0 / n)
        centers.append(X[rng.choice(n, p=p)])
    centers = np.array(centers)
    labels = np.zeros(n, dtype=int)
    for it in range(n_iter):
        d2 = ((X[:, None, :] - centers[None]) ** 2).sum(-1)
        new = d2.argmin(1)
        if it and np.array_equal(new, labels):
            break
        labels = new
        for j in range(k):
            if (labels == j).any():
                centers[j] = X[labels == j].mean(0)
    _, labels = np.unique(labels, return_inverse=True)
    return labels


def silhouette_samples(X, labels):
    """Silhouette of each row of X (Euclidean), 0 for singletons, as sklearn defines it."""
    D = np.sqrt(np.maximum(((X[:, None, :] - X[None]) ** 2).sum(-1), 0.0))
    labs = np.unique(labels)
    s = np.zeros(len(X))
    for i in range(len(X)):
        own = labels == labels[i]
        if own.sum() <= 1:
            continue
        a = D[i, own].sum() / (own.sum() - 1)
        b = min(D[i, labels == j].mean() for j in labs if j != labels[i])
        s[i] = (b - a) / max(a, b) if max(a, b) > 0 else 0.0
    return s


def _tstat(x):
    sd = np.std(x)
    if sd > 0:
        return float(np.mean(x) / sd)
    return math.inf if np.mean(x) > 0 else 0.0


def _onc_base(C, max_k, n_init, rng):
    X = np.sqrt(np.clip((1.0 - C) / 2.0, 0.0, None))
    best, best_q, best_s = None, -math.inf, None
    for _ in range(n_init):
        for k in range(2, max_k + 1):
            lab = _kmeans(X, k, rng)
            if len(np.unique(lab)) < 2:
                continue
            s = silhouette_samples(X, lab)
            q = _tstat(s)
            if q > best_q:
                best, best_q, best_s = lab, q, s
    if best is None:
        return np.zeros(len(C), dtype=int), np.zeros(len(C))
    return best, best_s


def onc(C, max_k=None, n_init=10, seed=0, _rng=None):
    """Optimal number of clusters (Lopez de Prado 2019, clusterKMeansTop): k-means on the correlation distance
    sqrt((1 - rho)/2) with k picked by the silhouette t-stat, then a re-clustering of the clusters whose silhouette
    t-stat is below the mean, kept only if it improves their mean. Returns integer labels.
    Below 3 items k-means with a silhouette is undefined: then items joined by rho >= 0.5 share a cluster."""
    C = np.asarray(C, dtype=float)
    n = len(C)
    rng = _rng if _rng is not None else np.random.default_rng(seed)
    if n < 3:
        if n == 2 and C[0, 1] < 0.5:
            return np.array([0, 1])
        return np.zeros(n, dtype=int)
    if np.allclose(C, 1.0):
        return np.zeros(n, dtype=int)
    max_k = min(n - 1, max_k or n - 1)
    lab, sil = _onc_base(C, max_k, n_init, rng)
    ts = {c: _tstat(sil[lab == c]) for c in np.unique(lab)}
    mean_t = np.mean(list(ts.values()))
    redo = [c for c in ts if ts[c] < mean_t]
    if len(redo) <= 1:
        return lab
    keys = np.flatnonzero(np.isin(lab, redo))
    if len(keys) < 3:
        return lab
    sub = onc(C[np.ix_(keys, keys)], max_k=min(max_k, len(keys) - 1), n_init=n_init, _rng=rng)
    new = lab.copy()
    top = lab.max() + 1
    new[keys] = sub + top
    _, new = np.unique(new, return_inverse=True)
    X = np.sqrt(np.clip((1.0 - C) / 2.0, 0.0, None))
    s_new = silhouette_samples(X, new)
    new_mean = np.mean([_tstat(s_new[new == c]) for c in np.unique(new)])
    redo_mean = np.mean([ts[c] for c in redo])
    return new if new_mean > redo_mean else lab


def n_clusters(C, **kw):
    return int(len(np.unique(onc(C, **kw))))


def maxstat_count(q, level=0.95, sided=1):
    """Number of independent N(0,1) tests whose maximum has `level` quantile q: the count Bonferroni would need
    to be exact for this null. sided=2 for a max of |t|."""
    F = sps.norm.cdf(q) if sided == 1 else 2 * sps.norm.cdf(q) - 1
    return float(math.log(level) / math.log(F))


def corr_of(df, min_obs=60):
    """Pairwise correlation of the columns on common days; undefined pairs set to 0 (treated as independent)."""
    keep = [c for c in df.columns if df[c].notna().sum() >= min_obs and np.nanstd(df[c].values) > 0]
    d = df[keep]
    C = d.corr(min_periods=min_obs).values
    C = np.where(np.isfinite(C), C, 0.0)
    np.fill_diagonal(C, 1.0)
    return C, keep


def fit_loglog(N, K):
    """OLS of log K on log N. Returns the fit as a dict."""
    x, y = np.log(np.asarray(N, float)), np.log(np.asarray(K, float))
    b, a = np.polyfit(x, y, 1)
    res = y - (a + b * x)
    n = len(x)
    s = float(np.sqrt((res ** 2).sum() / (n - 2)))
    return {"a": float(a), "b": float(b), "s": s, "n": n, "xbar": float(x.mean()), "sxx": float(((x - x.mean()) ** 2).sum())}


def predict_loglog(fit, N, level=0.90):
    """Central value and prediction band of K at N (clipped to [1, N])."""
    x = math.log(N)
    c = fit["a"] + fit["b"] * x
    se = fit["s"] * math.sqrt(1 + 1 / fit["n"] + (x - fit["xbar"]) ** 2 / fit["sxx"])
    q = sps.t.ppf(0.5 + level / 2, fit["n"] - 2)
    clip = lambda v: float(min(max(math.exp(v), 1.0), N))  # noqa: E731
    return clip(c), clip(c - q * se), clip(c + q * se)


def bonferroni_t(K, alpha=ALPHA):
    """One-sided Bonferroni threshold on t for K tests (Holm's first step is the same)."""
    return float(sps.norm.isf(alpha / max(K, 1.0)))


def dsr_at(sr, T, K):
    """Deflated Sharpe of a per-period Sharpe sr over T periods after K trials, lab.inference's formula with the null
    Sharpe variance 1/T and normal moments (as R800's FINDINGS computed it)."""
    sr0 = inference.expected_max_sr(K, 1.0 / T)
    return float(inference.psr(sr, sr0, T))


# ---- empirical shrinkage ------------------------------------------------------------------------------------------

def fit_ratio(is_, oos, oos_se):
    """forward_i ~ N(beta * IS_i, se_i^2 + tau^2 * IS_i^2) by maximum likelihood, i.e. the ratios r_i = OOS_i/IS_i are
    N(beta, (se_i/IS_i)^2 + tau^2). tau is unit-free (a share of the in-sample effect), which lets pairs in %/yr,
    bp/day and bp/event share one model. Returns (beta, tau)."""
    is_, oos, oos_se = (np.asarray(v, float) for v in (is_, oos, oos_se))
    r, v = oos / is_, (oos_se / is_) ** 2

    def nll(tau):
        w = 1 / (v + tau ** 2)
        b = (w * r).sum() / w.sum()
        return 0.5 * (np.log(v + tau ** 2) + w * (r - b) ** 2).sum(), b

    res = optimize.minimize_scalar(lambda t: nll(abs(t))[0], bounds=(0.0, 5.0), method="bounded")
    tau = abs(res.x)
    if nll(0.0)[0] <= res.fun:
        tau = 0.0
    return float(nll(tau)[1]), float(tau)


def fit_eiv(is_, is_se, oos, oos_se):
    """Errors-in-variables hierarchical normal model in units of each pair's in-sample standard error:
    theta_i ~ N(mu, omega^2) (true in-sample t), x_i = IS_i/s_i ~ N(theta_i, 1), y_i = OOS_i/s_i ~ N(beta theta_i,
    v_i + tau^2). Maximum likelihood of the bivariate normal marginal. beta is the decay of the TRUE effect; a reported
    IS t of x predicts beta * (mu + omega^2/(omega^2+1) * (x - mu)). Returns dict(beta, mu, omega, tau)."""
    s = np.asarray(is_se, float)
    x, y = np.asarray(is_, float) / s, np.asarray(oos, float) / s
    v = (np.asarray(oos_se, float) / s) ** 2

    def nll(p):
        b, mu, lo, lt = p
        if abs(b) > 50 or abs(lo) > 8 or abs(lt) > 8:
            return 1e12
        w2, t2 = math.exp(2 * lo), math.exp(2 * lt)
        sxx, sxy, syy = w2 + 1, b * w2, b * b * w2 + v + t2
        det = sxx * syy - sxy ** 2
        dx, dy = x - mu, y - b * mu
        q = (syy * dx * dx - 2 * sxy * dx * dy + sxx * dy * dy) / det
        return 0.5 * (np.log(det) + q).sum()

    best = None
    for b0 in (0.0, 0.5, 1.0):
        for lt0 in (-2.0, 0.0, 1.0):
            r = optimize.minimize(nll, [b0, x.mean(), math.log(max(x.std(), 0.5)), lt0], method="Nelder-Mead",
                                  options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-8})
            if best is None or r.fun < best.fun:
                best = r
    b, mu, lo, lt = best.x
    return {"beta": float(b), "mu": float(mu), "omega": float(math.exp(lo)), "tau": float(math.exp(lt))}


def bootstrap(fun, n, B=2000, seed=0):
    """Pair bootstrap: fun(idx) -> tuple of numbers, over B resamples of range(n)."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(B):
        idx = rng.integers(0, n, n)
        try:
            out.append(fun(idx))
        except (ValueError, FloatingPointError, ZeroDivisionError, OverflowError):
            continue
    return np.array(out)


# ---- calibration --------------------------------------------------------------------------------------------------

def brier(p, o):
    p, o = np.asarray(p, float), np.asarray(o, float)
    return float(np.mean((p - o) ** 2))


def calibration_table(p, o, edges=(0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0)):
    p, o = np.asarray(p, float), np.asarray(o, float)
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & ((p < hi) | (hi == 1.0) & (p <= hi))
        if m.any():
            rows.append({"bin": f"[{lo:.1f}, {hi:.1f})", "n": int(m.sum()), "mean_p": float(p[m].mean()),
                         "hit_rate": float(o[m].mean()), "hits": int(o[m].sum())})
    return rows


def murphy(p, o, edges=(0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0)):
    """Murphy decomposition on the bins: Brier ~ reliability - resolution + uncertainty."""
    p, o = np.asarray(p, float), np.asarray(o, float)
    base = o.mean()
    rel = res = 0.0
    for r in calibration_table(p, o, edges):
        w = r["n"] / len(p)
        rel += w * (r["mean_p"] - r["hit_rate"]) ** 2
        res += w * (r["hit_rate"] - base) ** 2
    return {"reliability": rel, "resolution": res, "uncertainty": base * (1 - base)}


# ---- data ---------------------------------------------------------------------------------------------------------

def _pivot_mean(df, index, columns, values):
    return df.pivot_table(index=index, columns=columns, values=values, aggfunc="mean")


def load_series():
    """rid -> (wide day x cell DataFrame, note). Only rounds whose results hold every cell's daily series."""
    E = ROOT / "experiments"
    out = {}
    for rid, lane in (("R290", "auction_v1"), ("R349", "minflow_v1"), ("R289", "clockflow_v1")):
        out[rid] = (pd.read_csv(E / lane / "results/daily.csv.gz", index_col=0), "all cells, daily net")
    rl = pd.read_csv(E / "risk_limits_v1/results/daily_net_1x.csv", index_col=0)
    groups = sorted({c.rsplit("|", 1)[0] for c in rl.columns})
    out["R526"] = (pd.DataFrame({g: rl[[c for c in rl.columns if c.rsplit("|", 1)[0] == g]].mean(1) for g in groups}),
                   "variant|level books = mean of pair columns")
    out["R525"] = (pd.read_csv(E / "gap_breadth_v1/results/pair_daily_net_1x.csv", index_col=0), "12 pair books")
    wf = pd.read_csv(E / "a_wfcarry_v1/results/daily.csv")
    out["R600"] = (_pivot_mean(wf[wf.universe == "all"], "date", "cell", "net2x"), "6 cells, universe all, 2x")
    cb = pd.read_csv(E / "a_cashbasis_v1/results/daily.csv")
    uni = cb.groupby("book").universe.agg(lambda s: s.value_counts().index[0])
    cb = cb[cb.apply(lambda r: r.universe == uni[r.book], axis=1)]
    out["R601"] = (_pivot_mean(cb.assign(k=cb.book + " " + cb.cell), "date", "k", "net2x"), "book x cell, 2x")
    lb = pd.read_csv(E / "a_levbook_v1/results/daily.csv")
    lb["k"] = lb.book + " " + lb.variant.astype(str) + " " + lb.policy
    out["R602"] = (_pivot_mean(lb, "date", "k", "roe2x"), "book x variant x policy, 2x")
    ef = pd.read_csv(E / "b_etffix_v1/results/dev_days.csv.gz")
    out["R651"] = (_pivot_mean(ef, "day", "cell", "gross_bp"), "6 cells, coin-mean gross")
    ir = pd.read_csv(E / "intrars_v1/results/days.csv")
    out["R300"] = (_pivot_mean(ir, "day", "strategy", "gross"), "strategies, gross")
    ts = pd.read_csv(E / "e_tsmom_long/results/daily.csv", index_col=0)
    out["R800"] = (ts[[c for c in ts.columns if "_2x_" in c]], "spot/perp 2x books")
    band = pd.read_csv(E / "carry_band_v1/results/daily.csv.gz")
    out["R565"] = (band.groupby("date")[["fixed_net_1x", "band_net_1x", "late_net_1x"]].mean(), "variants, pair mean")
    hab = pd.read_csv(E / "carry_habits_v1/results/daily.csv.gz")
    cols = [c for c in hab.columns if c.endswith("_1x")]
    out["R568"] = (hab.groupby("date")[cols].mean(), "variants, pair mean")
    st = pd.read_csv(E / "slow_trend_v1/results/daily.csv")
    out["R229"] = (_pivot_mean(st[st.cost_multiple == 1], "date", "strategy", "net"), "strategies, 1x")
    return out


FAMILY_FIX = {"carry_band_v1": "carry", "carry_habits_v1": "carry"}  # R565/R568 not yet in lane_families.csv


def families():
    fam = {r["lane"]: r["family"] for r in csv.DictReader(open(ROOT / "registry/lane_families.csv"))}
    fam.update(FAMILY_FIX)
    return fam


# Null maxima quoted by the lanes (one-sided max t unless sided=2). n = tests the maximum ran over.
MAXSTAT = [
    ("R288", 6, 2.00, 1, "experiments/xfund_lt_v1/FINDINGS.md:39 (reality check over the 6 books, null p95 t 2.00)"),
    ("R349", 57, 3.28, 1, "registry/rounds.csv R349 notes (rc over 57, null p95 3.28)"),
    ("R289", 24, 2.66, 1, "registry/rounds.csv R289 notes (OPEN block: 24 series, null p95 2.66)"),
    ("R276", 18, 4.94, 2, "docs/reviews/bug_impact_20261222.md (xvfac RC p95 4.94, 18 series)"),
    ("R282", 27, 5.49, 2, "experiments/pitfac_v1/FINDINGS.md:5-6 (null p95 of max |t| 5.49, 27 series)"),
]

# The lab's best historical results and the ones read against program trials. sr = per-day Sharpe when the FINDINGS
# give it (R800), else t / sqrt(T) (the HAC t carries the autocorrelation). set_level marks one-test set claims.
BEST = [
    ("R190", "carry_v1 primary, discovery 2021-23", 3.80, 1095, None, "experiments/carry_v1/FINDINGS.md:12"),
    ("R190", "carry_v1 primary, validation 2024-25H1", 2.82, 547, None, "experiments/carry_v1/FINDINGS.md:13"),
    ("R191", "carry holdout 2025-07..2026-09", 2.07, 457, None, "experiments/carry_holdout/FINDINGS.md:12"),
    ("R288", "xfund_lt gate+lighter (best)", 7.62, 601, None, "experiments/xfund_lt_v1/FINDINGS.md:31"),
    ("R288", "xfund_lt binance+lighter (weakest replicating)", 6.55, 601, None, "experiments/xfund_lt_v1/FINDINGS.md:32"),
    ("R391", "reserved batch 2 long tail", 3.90, 526, None, "experiments/reserved_batch2/FINDINGS.md:34"),
    ("R437", "carry v2 binance+hyperliquid (best)", 8.73, 2078, None, "experiments/carry_v2_audit_v1/FINDINGS.md:35"),
    ("R437", "carry v2 binance+gate R390 A (weakest)", 3.48, 2078, None, "experiments/carry_v2_audit_v1/FINDINGS.md:39"),
    ("R438", "carry v2 gate+kucoin R279 A", 9.63, 2078, None, "experiments/carry_v2_audit_kc_v1/FINDINGS.md:32 (T assumed)"),
    ("R438", "carry v2 binance+kucoin R279 B", 8.50, 2078, None, "experiments/carry_v2_audit_kc_v1/FINDINGS.md:33 (T assumed)"),
    ("R439", "carry5 five venues", 8.71, 2078, None, "experiments/carry5_v1/FINDINGS.md:24"),
    ("R483", "R279 A over sUSDe, 2x", 4.45, 700, None, "experiments/carryhurdle_v1/FINDINGS.md:5 (T assumed)"),
    ("R483", "R279 B over sUSDe, 2x", 3.74, 700, None, "experiments/carryhurdle_v1/FINDINGS.md:7 (T assumed)"),
    ("R483", "R278 C over sUSDe, 2x", 3.29, 700, None, "experiments/carryhurdle_v1/FINDINGS.md:6 (T assumed)"),
    ("R553", "BNSOL -30/0 vs the bar, partial fills", 0.83, 365, None, "experiments/lst_discount_v1/FINDINGS.md:7 (T assumed)"),
    ("R800", "tsmom W1 P net 2x", None, 2556, 0.115, "experiments/e_tsmom_long/FINDINGS.md:121"),
    ("R800", "tsmom W1 timing part (P - beta VTBH)", None, 2556, 0.085, "experiments/e_tsmom_long/FINDINGS.md:122"),
    ("R411", "DVOL - RV30 BTC, lag-30 NW t", 5.50, 1897, None, "experiments/dvolvrp_v1/FINDINGS.md:14"),
    ("R411", "DVOL - RV30 BTC, Hansen-Hodrick t", 4.56, 1897, None, "docs/reviews/bug_impact_20261222.md (REAUDIT)"),
    ("R276", "bn_fund_3d 168h rank IC |t|", 6.14, 2069, None, "registry/rounds.csv R276 notes"),
    ("R276", "bn_fund_3d 72h |t| after HH fix", 4.94, 2069, None, "docs/reviews/bug_impact_20261222.md (REAUDIT)"),
    ("R282", "age 72h IC t after HH fix", 10.1, 2069, None, "docs/reviews/bug_impact_20261222.md (REAUDIT)"),
    ("R282", "age book NW t (the money)", 0.68, 2069, None, "experiments/pitfac_v1/FINDINGS.md:11"),
    ("R600", "wfcarry lead cell, history 2x", 5.05, 2038, None, "experiments/a_wfcarry_v1/FINDINGS.md:26"),
    ("R601", "cashbasis A lead cell, history 2x", 6.81, 2038, None, "experiments/a_cashbasis_v1/FINDINGS.md:29"),
    ("R269", "montag best of 6 variants", 3.81, 300, None, "experiments/montag_v1/FINDINGS.md:86 (T assumed)"),
    ("R198", "flow book B one-shot holdout", 2.70, 457, None, "docs/reviews/lane_scan_20261117.md:40"),
    ("R525", "framework book, 4 design-gap pairs", 10.2, 274, None, "docs/reviews/framework_20261123.md:25"),
    ("R510", "forward look 1 fund_book (30 days)", 4.54, 30, None, "docs/reviews/december_reads/R510_look1_table.txt:3"),
    ("R510", "forward look 1 net_book (30 days)", 2.96, 30, None, "docs/reviews/december_reads/R510_look1_table.txt:4"),
]
SET_LEVEL = [
    ("R185", "atlas_v1 replication 47.6% vs placebo 9.1%", 2673, 0.476, 0.091,
     "experiments/atlas_v1/FINDINGS.md:17-19 (956+896+821 main+clock CGE), rounds.csv R185"),
    ("R195", "atlas_mtf replication 54.3% vs placebo 6.7%", 55592, 0.543, 0.067,
     "experiments/atlas_mtf/FINDINGS.md:15"),
]

# In-sample claim -> later read on data the claim had not used. (id, family, unit, IS, IS t, OOS, OOS t, sources)
PAIRS = [
    ("R190>R191", "carry", "%/yr", 5.9, 2.82, 1.2, 2.07,
     "experiments/carry_v1/FINDINGS.md:13 -> experiments/carry_holdout/FINDINGS.md:12"),
    ("R275 C14>R286", "carry", "%/yr", 10.05, 5.96, 2.86, 4.03,
     "experiments/reserved_batch1/PREREG.md:29 -> experiments/reserved_batch1/FINDINGS.md:25"),
    ("R288 rehearsal>R391", "carry", "%/yr", 7.31, 4.89, 2.48, 3.90,
     "experiments/reserved_batch2/PREREG.md:101 -> experiments/reserved_batch2/FINDINGS.md:29,34"),
    ("R275 GLT>R392", "carry", "%/yr", 14.87, 6.71, 0.73, 2.26,
     "experiments/reserved_batch3/PREREG.md:29 -> experiments/reserved_batch3/FINDINGS.md:78-81"),
    ("R600 lead>sealed", "carry", "%/yr excess", 12.97, 5.05, -6.96, -1.25, "experiments/a_wfcarry_v1/FINDINGS.md:26"),
    ("R601 A lead>sealed", "carry", "%/yr excess", 23.28, 6.81, -2.08, -0.39, "experiments/a_cashbasis_v1/FINDINGS.md:29"),
    ("R525>R535", "carry", "%/yr", 7.47, 5.26, 0.82, 0.25, "experiments/gap_breadth_ext_v1/FINDINGS.md:15,21"),
    ("R508>R510 look 1", "carry", "bp/day", 6.65, 6.65 / (18 / math.sqrt(343)), 3.97, 2.96,
     "experiments/xfund_eea_fast/PREREG.md:19,30,56 -> docs/reviews/december_reads/R510_look1_table.txt:4"),
    ("R519>R520 in R527", "carry", "bp/day", 1.24, 7.02, 0.50, 1.44,
     "experiments/xfund_dhl_fwd/PREREG.md:17-18 -> origin/claude/yo-9a1k5w experiments/gap_combo3_fast/FINDINGS.md (fund)"),
    ("R524 in R527", "carry", "bp/day", 1.427, 11.94, -0.01, -0.05,
     "docs/reviews/pending_power_20261222/params.csv R524 -> origin/claude/yo-9a1k5w gap_combo3_fast FINDINGS (fund)"),
    ("R547 pilot>reserved", "carry", "bp/day", 0.39, 1.01, 0.41, 0.72,
     "experiments/stockperp_gap_v1/PREREG.md:73 -> experiments/stockperp_gap_v1/FINDINGS.md:4-8"),
    ("R265 C01>R286", "pattern", "%/event", 3.24, 3.19, -3.45, -0.87,
     "experiments/reserved_batch1/PREREG.md:30 -> FINDINGS.md:26"),
    ("R271 C10>R286", "pattern", "%/event", 3.85, 1.75, -1.28, -0.36,
     "experiments/reserved_batch1/PREREG.md:32 -> FINDINGS.md:28"),
    ("R263 C11b>R286", "pattern", "bp/day", 1.18, 0.96, 1.53, 0.39,
     "experiments/reserved_batch1/PREREG.md:34 -> FINDINGS.md:30"),
    ("R274 C12d>R286", "pattern", "%/event", 0.11, 0.33, -2.93, -1.66,
     "experiments/reserved_batch1/PREREG.md:38 -> FINDINGS.md:34"),
    ("R300 C17>R392", "pattern", "bp/day", 36.6, 2.11, 86.2, 3.04,
     "experiments/reserved_batch3/PREREG.md:27 -> FINDINGS.md:33,43"),
    ("R300 M319>R392", "pattern", "bp/day", 64.6, 3.14, 56.5, 1.80,
     "experiments/reserved_batch3/PREREG.md:28 -> FINDINGS.md:34,65"),
    ("R800 W1>W3", "pattern", "bp/day alpha 2x", 7.38, 3.58, -5.28, -2.50,
     "experiments/e_tsmom_long/FINDINGS.md:31,33 (W3 2026-10-01..12-21 unread)"),
    ("R290 j*>validation", "pattern", "bp/day", 6.39, 2.50, -2.13, -0.96, "registry/rounds.csv R290 notes"),
]


def lane_scan_pairs(fam):
    """One pair per lane from docs/reviews/lane_scan_20261117/cells.csv: the cell with the highest discovery t
    (t >= 2) that has a holdout read (else validation), discovery -> that read."""
    c = pd.read_csv(ROOT / "docs/reviews/lane_scan_20261117/cells.csv")
    out, seen = [], set()
    for lane, g in c.groupby("lane"):
        disc = g[(g.window == "discovery") & (g.t >= 2) & g.net_bp_day.notna()]
        best = None
        for _, d in disc.sort_values("t", ascending=False).iterrows():
            same = g[(g.file == d.file) & (g.label == d.label)]
            for w in ("holdout", "validation"):
                o = same[(same.window == w) & same.net_bp_day.notna() & (same.t.abs() >= 0.05)]
                if len(o):
                    best = (d, o.iloc[0], w)
                    break
            if best:
                break
        if best and (round(best[0].net_bp_day, 6), round(best[1].net_bp_day, 6)) in seen:
            best = None  # the same cell re-read by another lane (book B in R217/R228/R253) counts once
        if best:
            d, o, w = best
            seen.add((round(d.net_bp_day, 6), round(o.net_bp_day, 6)))
            f = "carry" if fam.get(lane, "") in ("carry", "carry_tradfi") else "pattern"
            out.append((f"{lane}:{d.label}>{w}", f, "bp/day", float(d.net_bp_day), float(d.t),
                        float(o.net_bp_day), float(o.t), f"docs/reviews/lane_scan_20261117/cells.csv ({lane})"))
    return out


def pairs_frame(rows):
    df = pd.DataFrame(rows, columns=["pair", "family", "unit", "is", "is_t", "oos", "oos_t", "source"])
    df["is_se"] = (df["is"] / df.is_t).abs()
    df["oos_se"] = (df.oos / df.oos_t).abs()
    df["ratio"] = df.oos / df["is"]
    return df


def shrink_fits(df, B, seed):
    """Ratio model and EIV model with pair-bootstrap 95% intervals."""
    a = df[["is", "is_se", "oos", "oos_se"]].values
    b, tau = fit_ratio(a[:, 0], a[:, 2], a[:, 3])
    bs = bootstrap(lambda i: fit_ratio(a[i, 0], a[i, 2], a[i, 3]), len(a), B, seed)
    e = fit_eiv(a[:, 0], a[:, 1], a[:, 2], a[:, 3]) if len(a) >= 5 else None
    eb = bootstrap(lambda i: (fit_eiv(a[i, 0], a[i, 1], a[i, 2], a[i, 3])["beta"],), len(a), max(B // 10, 100),
                   seed) if e else np.array([[np.nan]])
    return {"n": int(len(a)), "beta": b, "beta_lo": float(np.percentile(bs[:, 0], 2.5)),
            "beta_hi": float(np.percentile(bs[:, 0], 97.5)), "tau": tau,
            "median_ratio": float(np.median(a[:, 2] / a[:, 0])),
            "eiv_beta": e["beta"] if e else np.nan, "eiv_lo": float(np.nanpercentile(eb[:, 0], 2.5)) if e else np.nan,
            "eiv_hi": float(np.nanpercentile(eb[:, 0], 97.5)) if e else np.nan,
            "eiv_mu": e["mu"] if e else np.nan, "eiv_omega": e["omega"] if e else np.nan,
            "eiv_tau": e["tau"] if e else np.nan}


# ---- R509 / R510 ---------------------------------------------------------------------------------------------------

def r509_conditional(mu, seen_sum=119.1, seen_n=30, n=90, sd=18.0, crit=2.5):
    """P(R509's look at n scored days passes NW t >= crit | the first seen_n days summed seen_sum bp), with the
    remaining days iid N(mu, sd^2) (the reading pending_power used: 0.74 at 6.65, 0.22 at half)."""
    need = crit * sd * math.sqrt(n) - seen_sum
    m = n - seen_n
    return float(sps.norm.sf((need / m - mu) / (sd / math.sqrt(m))))


# ---- main ---------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs/reviews/truth_math_20261222"))
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261222)
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = {}

    rounds = registry.rows(ROOT / "registry/rounds.csv")
    raw_K = registry.program_trials(ROOT / "registry/rounds.csv")
    fam = families()
    lane_of = {r["id"]: r["lane"] for r in rounds}
    summary["raw_K"] = raw_K

    # 1b. within rounds
    series = load_series()
    rows = []
    for rid, (df, note) in series.items():
        C, keep = corr_of(df)
        n = len(keep)
        trials = int(next(r["trials"] for r in rounds if r["id"] == rid) or 0)
        pr = participation_ratio(C)
        k = n_clusters(C, max_k=min(n - 1, 40), n_init=5, seed=1) if n >= 3 else n_clusters(C)
        iu = np.triu_indices(n, 1)
        rows.append({"rid": rid, "lane": lane_of[rid], "family": fam.get(lane_of[rid], "unmapped"), "trials": trials,
                     "n_series": n, "days": int(df.notna().any(axis=1).sum()), "mean_abs_rho": float(np.abs(C[iu]).mean()),
                     "pr": pr, "onc": k, "pr_share": pr / n, "note": note})
    within = pd.DataFrame(rows).sort_values("n_series")
    within.to_csv(out / "within_rounds.csv", index=False)
    fitset = within[within.n_series >= 3]
    fit_pr = fit_loglog(fitset.n_series, fitset.pr)
    fit_onc = fit_loglog(fitset.n_series, fitset.onc)
    summary["fit_pr"], summary["fit_onc"] = fit_pr, fit_onc

    # max-statistic equivalent counts
    ms = []
    pl = pd.read_csv(ROOT / "experiments/atlas_tape_v1/results/placebo.csv")
    sj = json.load(open(ROOT / "experiments/atlas_tape_v1/results/summary.json"))
    n_tape = 2 * int(sj["eligible"])
    for lvl in (0.5, 0.95):
        q = float(pl.max_t_joint.quantile(lvl))
        ms.append({"rid": "R386", "n_tests": n_tape, "level": lvl, "null_max": q, "k_maxstat": maxstat_count(q, lvl),
                   "iid_normal_max": float(sps.norm.isf(1 - lvl ** (1 / n_tape))),
                   "source": "experiments/atlas_tape_v1/results/placebo.csv (300 replicas, eligible cells x 2 sides)"})
    for rid, n, q, sided, src in MAXSTAT:
        F = lambda c: (sps.norm.cdf(c) if sided == 1 else 2 * sps.norm.cdf(c) - 1)  # noqa: E731
        iid = optimize.brentq(lambda c: F(c) ** n - 0.95, 0.0, 12.0)
        ms.append({"rid": rid, "n_tests": n, "level": 0.95, "null_max": q, "k_maxstat": maxstat_count(q, 0.95, sided),
                   "iid_normal_max": iid, "source": src})
    maxstat = pd.DataFrame(ms)
    maxstat["k_over_n"] = maxstat.k_maxstat / maxstat.n_tests
    # the count a maximum needs against the PR, where both exist (R289's null covers its 24 OPEN cells of 40)
    ck = series["R289"][0]
    C_open, _ = corr_of(ck[[c for c in ck.columns if c.startswith("OPEN")]])
    pr_of = {"R289": participation_ratio(C_open), "R349": float(within.set_index("rid").pr["R349"])}
    maxstat["pr"] = maxstat.rid.map(pr_of)
    maxstat["k_over_pr"] = maxstat.k_maxstat / maxstat.pr
    maxstat.to_csv(out / "maxstat.csv", index=False)

    # 1c. across rounds of one family: joint PR of all cells of the family's rounds vs the sum of round PRs
    cross = []
    for f, g in within.groupby("family"):
        if len(g) < 2:
            continue
        frames = []
        for rid in g.rid:
            df = series[rid][0].copy()
            df.index = pd.to_datetime(df.index.astype(str), errors="coerce")
            df = df[df.index.notna()]
            df = df.groupby(level=0).mean()
            df.columns = [f"{rid}:{c}" for c in df.columns]
            frames.append(df)
        joint = pd.concat(frames, axis=1)
        C, keep = corr_of(joint)
        pr_joint = participation_ratio(C)
        rid_of = np.array([k.split(":", 1)[0] for k in keep])
        between = [abs(C[i, j]) for i in range(len(keep)) for j in range(i + 1, len(keep)) if rid_of[i] != rid_of[j]]
        cross.append({"family": f, "rounds": " ".join(g.rid), "n_series": len(keep), "sum_pr": float(g.pr.sum()),
                      "joint_pr": pr_joint, "d": pr_joint / float(g.pr.sum()),
                      "mean_abs_rho_between_rounds": float(np.mean(between)) if between else np.nan})
    cross = pd.DataFrame(cross)
    cross.to_csv(out / "across_rounds.csv", index=False)
    d_med = float(cross.d.median()) if len(cross) else 1.0
    d_min = float(cross.d.min()) if len(cross) else 1.0

    # 1d. program K_eff
    meas = within.set_index("rid")
    per = []
    for r in rounds:
        t = int(r["trials"]) if r["trials"] else 0
        if t <= 0:
            continue
        f = fam.get(r["lane"], "unmapped")
        if r["id"] in meas.index:
            m = meas.loc[r["id"]]
            c_pr = min(t, float(m.pr)); c_onc = min(t, float(m.onc))
            lo_pr = hi_pr = c_pr; lo_onc = hi_onc = c_onc
            src = "measured"
        else:
            c_pr, lo_pr, hi_pr = predict_loglog(fit_pr, t)
            c_onc, lo_onc, hi_onc = predict_loglog(fit_onc, t)
            src = "fitted"
        per.append({"rid": r["id"], "lane": r["lane"], "family": f, "trials": t, "src": src, "pr": c_pr,
                    "pr_lo": lo_pr, "pr_hi": hi_pr, "onc": c_onc, "onc_lo": lo_onc, "onc_hi": hi_onc})
    per = pd.DataFrame(per)
    per.to_csv(out / "rounds_keff.csv", index=False)
    dfam = dict(zip(cross.family, cross.d)) if len(cross) else {}
    byfam = per.groupby("family").agg(trials=("trials", "sum"), rounds=("rid", "count"), pr=("pr", "sum"),
                                      pr_lo=("pr_lo", "sum"), pr_hi=("pr_hi", "sum"), onc=("onc", "sum"),
                                      onc_lo=("onc_lo", "sum"), onc_hi=("onc_hi", "sum")).reset_index()
    byfam["d"] = byfam.family.map(lambda f: dfam.get(f, d_med))
    byfam["k_central"] = np.maximum(1.0, byfam.d * byfam.pr)
    byfam["k_low"] = np.maximum(1.0, d_min * np.minimum(byfam.pr_lo, byfam.onc_lo))
    byfam["k_high"] = np.maximum(byfam.pr_hi, byfam.onc_hi)
    byfam.to_csv(out / "families_keff.csv", index=False)
    K = {"low": float(byfam.k_low.sum()), "central": float(byfam.k_central.sum()), "high": float(byfam.k_high.sum())}
    K["central_onc"] = float(np.maximum(1.0, byfam.d * byfam.onc).sum())
    K["families_with_trials"] = int(len(byfam))
    K["d_median"], K["d_min"] = d_med, d_min
    mines = per[per.trials >= 100000]
    K["mines_trials"] = int(mines.trials.sum())
    K["mines_pr"], K["mines_pr_lo"], K["mines_pr_hi"] = (float(mines.pr.sum()), float(mines.pr_lo.sum()),
                                                        float(mines.pr_hi.sum()))
    f_lo, f_hi = float(maxstat.k_over_pr.min()), float(maxstat.k_over_pr.max())
    K["maxstat_over_pr"] = [f_lo, f_hi]
    K["central_maxstat"] = [K["central"] * f_lo, min(K["central"] * f_hi, raw_K)]
    T0 = 2078
    need = lambda k: optimize.brentq(lambda t: dsr_at(t / math.sqrt(T0), T0, k) - 0.95, 0.1, 20.0)  # noqa: E731
    K["thresholds"] = {name: {"K": v, "bonferroni_t": bonferroni_t(v), "dsr95_t_2078d": need(v)} for name, v in
                       (("raw", raw_K), ("high", K["high"]), ("maxstat_hi", K["central_maxstat"][1]),
                        ("maxstat_lo", K["central_maxstat"][0]), ("central", K["central"]),
                        ("central_onc", K["central_onc"]), ("low", K["low"]))}
    summary["K_eff"] = K

    # 1e. thresholds and deflated Sharpe
    Ks = {"raw": raw_K, "high": K["high"], "maxstat_hi": K["central_maxstat"][1], "maxstat_lo": K["central_maxstat"][0],
          "central": K["central"], "low": K["low"]}
    best = []
    for rid, label, t, T, sr, src in BEST:
        s = sr if sr is not None else t / math.sqrt(T)
        tt = t if t is not None else s * math.sqrt(T)
        row = {"rid": rid, "label": label, "t": tt, "T": T, "sr_day": s, "source": src}
        for name, k in Ks.items():
            row[f"tstar_{name}"] = bonferroni_t(k)
            row[f"dsr_{name}"] = dsr_at(s, T, k)
        best.append(row)
    best = pd.DataFrame(best)
    best["false_null_bonf"] = (best.t < best.tstar_raw) & (best.t >= best.tstar_central)
    best["false_null_dsr"] = (best.dsr_raw < 0.95) & (best.dsr_central >= 0.95)
    best["candidate_false_null"] = best.false_null_bonf | best.false_null_dsr
    best["passes_low_only"] = (best.t < best.tstar_central) & (best.t >= best.tstar_low)
    best["still_bonf_at_maxstat_hi"] = best.t >= best.tstar_maxstat_hi
    best["still_dsr_at_maxstat_lo"] = best.dsr_maxstat_lo >= 0.95
    best.to_csv(out / "best_results.csv", index=False)
    sets = []
    for rid, label, n, p1, p0, src in SET_LEVEL:
        z = (p1 - p0) / math.sqrt(p0 * (1 - p0) / n)
        sets.append({"rid": rid, "label": label, "n": n, "z_iid": z, "deff_to_fail_raw": (z / bonferroni_t(raw_K)) ** 2,
                     "source": src})
    pd.DataFrame(sets).to_csv(out / "set_level.csv", index=False)

    # 2. shrinkage
    reg = pairs_frame(PAIRS)
    scan = pairs_frame(lane_scan_pairs(fam))
    reg.assign(set="registered").to_csv(out / "shrink_pairs.csv", index=False)
    scan.assign(set="lane_scan").to_csv(out / "shrink_pairs_lane_scan.csv", index=False)
    fits = []
    claims = reg[reg.is_t >= 2]
    carry = claims[claims.family == "carry"]
    capacity = {"R288 rehearsal>R391", "R275 GLT>R392"}  # long-tail reserved reads: few slots fill
    for name, d in (("registered, IS t>=2", claims), ("registered, carry/structural", carry),
                    ("carry without R510", carry[carry.pair != "R508>R510 look 1"]),
                    ("carry without long-tail capacity reads", carry[~carry.pair.isin(capacity)]),
                    ("registered, pattern", claims[claims.family == "pattern"]), ("registered, all", reg),
                    ("lane_scan best cells", scan), ("lane_scan carry", scan[scan.family == "carry"]),
                    ("lane_scan pattern", scan[scan.family == "pattern"]),
                    ("pooled claims + lane_scan", pd.concat([claims, scan]))):
        if len(d) >= 3:
            fits.append({"set": name, **shrink_fits(d, args.boot, args.seed)})
    fits = pd.DataFrame(fits)
    fits.to_csv(out / "shrink_fits.csv", index=False)
    summary["shrink"] = fits.to_dict("records")
    rep = pd.read_csv(ROOT / "experiments/atlas_v1/results/replication_main+clock.csv")
    cge = rep[rep.cge == True]  # noqa: E712
    summary["atlas_cge_ratio"] = {"n": int(len(cge)), "mean_disc_bp": float(cge.mean_bp.mean()),
                                  "mean_val_bp": float(cge.v_bp.mean()),
                                  "ratio_of_means": float(cge.v_bp.mean() / cge.mean_bp.mean()),
                                  "sign_aligned_ratio": float((cge.v_bp * np.sign(cge.mean_bp)).mean() /
                                                              cge.mean_bp.abs().mean())}

    # 2c. R509 / R510
    main_fit = fits.set_index("set").loc["registered, carry/structural"]
    prior_fit = fits.set_index("set").loc["carry without R510"]
    all_fit = fits.set_index("set").loc["registered, IS t>=2"]
    IS, sd = 6.65, 18.0
    scen = [("in-sample (beta 1)", 1.0), ("halved (beta 0.5)", 0.5),
            ("carry beta", main_fit.beta), ("carry beta 2.5%", main_fit.beta_lo), ("carry beta 97.5%", main_fit.beta_hi),
            ("all-claims beta", all_fit.beta)]
    app = []
    for name, b in scen:
        mu = b * IS
        app.append({"scenario": name, "beta": b, "effect_bp_day": mu,
                    "R509_look1_uncond": power.power(mu, sd, 90, crit=2.5),
                    "R509_look2_uncond": power.power(mu, sd, 180, crit=2.5),
                    "R509_look1_given_R510_30d": r509_conditional(mu, n=90),
                    "R509_look2_given_R510_30d": r509_conditional(mu, n=180),
                    "R510_30d_net_power": power.power(mu, 13.1, 30, crit=2.5),
                    "over_cash_bp": mu - 1.13, "over_stake_bar_bp": mu - 1.52})
    # posterior for R509's forward mean after R510's 30 days, prior N(beta*IS, (tau*IS)^2)
    se_beta = (prior_fit.beta_hi - prior_fit.beta_lo) / 3.92
    pm, pv = prior_fit.beta * IS, (prior_fit.tau ** 2 + se_beta ** 2) * IS ** 2
    dm, dv = 3.97, (3.97 / 2.96) ** 2
    post_v = 1 / (1 / pv + 1 / dv) if pv > 0 else 0.0
    post_m = post_v * (pm / pv + dm / dv) if pv > 0 else pm
    app.append({"scenario": "carry prior without R510 + R510 look 1 (posterior)", "beta": post_m / IS, "effect_bp_day": post_m,
                "R509_look1_uncond": power.power(post_m, sd, 90, crit=2.5),
                "R509_look2_uncond": power.power(post_m, sd, 180, crit=2.5),
                "R509_look1_given_R510_30d": r509_conditional(post_m, n=90),
                "R509_look2_given_R510_30d": r509_conditional(post_m, n=180),
                "R510_30d_net_power": power.power(post_m, 13.1, 30, crit=2.5),
                "over_cash_bp": post_m - 1.13, "over_stake_bar_bp": post_m - 1.52})
    app = pd.DataFrame(app)
    app.to_csv(out / "r509_r510.csv", index=False)
    summary["posterior_R509"] = {"mean": post_m, "sd": math.sqrt(post_v)}

    # 3. calibration
    import importlib.util  # the lab's own matching of forecast and resolve rows (renames, voids)
    spec = importlib.util.spec_from_file_location("score_forecasts", ROOT / "scripts/score_forecasts.py")
    sf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sf)
    fc = sf.load(ROOT / "registry/forecasts.csv")
    prs = sf.pairs(fc)
    p = np.array([float(x[1]) for x in prs])
    o = np.array([int(x[2]) for x in prs])
    base, n = float(o.mean()), len(o)
    loo = float(np.mean((o - (o.sum() - o) / (n - 1)) ** 2))
    cal = {"n_forecasts": sum(r["kind"] == "forecast" for r in fc), "n_scored": n,
           "n_void": sum(r["kind"] == "void" for r in fc), "brier": brier(p, o), "brier_base_rate": base * (1 - base),
           "brier_loo_base_rate": loo, "brier_half": 0.25, "base_rate": base, "mean_p": float(p.mean()),
           "brier_skill_vs_loo": 1 - brier(p, o) / loo, **murphy(p, o), "table": calibration_table(p, o),
           "lab_scorer": sf.score(prs)["brier"]}
    pd.DataFrame(cal["table"]).to_csv(out / "calibration.csv", index=False)
    summary["calibration"] = cal

    json.dump(summary, open(out / "summary.json", "w"), indent=1, default=float)
    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 30)
    print(within.to_string(index=False))
    print("fit PR", fit_pr, "\nfit ONC", fit_onc)
    print(maxstat.to_string(index=False))
    print(cross.to_string(index=False))
    print(byfam.to_string(index=False))
    print("K_eff", K)
    print(best[["rid", "label", "t", "tstar_raw", "tstar_high", "tstar_central", "tstar_low", "dsr_raw", "dsr_high",
                "dsr_central", "dsr_low", "false_null_bonf", "false_null_dsr", "passes_low_only"]].to_string(index=False))
    print(pd.DataFrame(sets).to_string(index=False))
    print(reg[["pair", "family", "is", "is_t", "oos", "oos_t", "ratio"]].to_string(index=False))
    print(scan[["pair", "family", "is", "is_t", "oos", "oos_t", "ratio"]].to_string(index=False))
    print(fits.to_string(index=False))
    print("atlas", summary["atlas_cge_ratio"])
    print(app.to_string(index=False))
    print("posterior", summary["posterior_R509"])
    print({k: v for k, v in cal.items() if k != "table"})
    print(pd.DataFrame(cal["table"]).to_string(index=False))


if __name__ == "__main__":
    main()
