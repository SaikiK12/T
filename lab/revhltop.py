"""R931 x_revhl_v1 (REVERSE-2 track, REV2-PREREG 2026-12-23): frozen T1, label and T4 helpers on Hyperliquid
leaderboard captures.

Data: data/rev_hl_20261223 (REV2-DATA; docs/provenance/rev_hl_20261223.json; lab/revhl.py). A capture holds, per
address, the account value and the cumulative perp pnl and volume (`pnl_cum`, `vlm_cum`, USD). The windows are
fixed in windows.json: formation 20250227084305 -> 20251112215736 (9 nodes), evaluation 20251112215736 ->
20260914031920 (12 nodes). Sub-period k runs from node k-1 to node k and lasts d_k days (uneven: 1.9 to 84.7).

Risk adjustment on uneven sub-periods. Under a random walk with drift mu (USD a day) and variance sigma^2 a day, the
pnl of sub-period k is p_k ~ N(mu d_k, sigma^2 d_k). So mu_hat = sum p / sum d, sigma_hat^2 = sum_k (p_k - mu_hat
d_k)^2 / d_k / (K - 1), the annualized Sharpe is mu_hat / sigma_hat * sqrt(365) and the t of the drift is mu_hat /
sigma_hat * sqrt(sum d). A row with no variation has Sharpe 0 (no activity).

Every function is pure: the caller reads the parquet files (formation files before the read, evaluation files only
inside the frozen read) and passes arrays in. The lane's PREREG (experiments/x_revhl_v1/PREREG.md) fixes every
constant below.
"""
import math

import numpy as np
import pandas as pd

YEAR_DAYS = 365.0
TOP_N = 100
TOP_SIZES = (50, 100, 250)
CONTROL_EXCLUDE = 250        # the control pool leaves out the top 250 by the same score
K_MATCH = 5
MIN_VLM_BOUNDARY = 1e7       # T1 universe: cumulative perp volume >= 10M USD at the boundary capture
MIN_ACTIVE_SUB = 4           # at least 4 of the 8 formation sub-periods with volume > 0
SIGMA_EPS = 1e-9
T_PASS = 2.0
REPS = 2000
SEED = 20261223
R_CAP = 1.0                  # L2: sub-period return on account value clipped to [-100%, +100%]
EXTRA_COST = 0.00045         # L3: 4.5 bp of volume (Hyperliquid tier-0 taker) added once (2x) and twice (3x)
MAX_ABSENT_TOP = 5           # DATA_GAP: more top accounts than this absent from the end capture
MAX_ABSENT_CTRL_SHARE = 0.05  # DATA_GAP: a larger share of distinct control accounts absent from the end capture
SMALL_AV = 1_000.0           # T4: small start = account value <= 1,000 USD at the cohort's start capture
LARGE_AV = 100_000.0         # T4: LARGE = account value >= 100,000 USD at the end capture
TOP_SHARE = 0.01             # T4: TOP = top 1% of the pnl gain among addresses present at both captures
START_BANDS = (1_000.0, 10_000.0, 100_000.0, 1_000_000.0)
Z_POWER80 = 0.841621


# ---------------------------------------------------------------- node matrices
def node_matrix(long, node_ts, col, addresses=None):
    """Address x node matrix of one column of the long capture table (NaN where an address is absent)."""
    x = long[long.ts.isin(node_ts)].pivot(index="address", columns="ts", values=col)
    x = x.reindex(columns=list(node_ts))
    if addresses is not None:
        x = x.reindex(list(addresses))
    return x.sort_index() if addresses is None else x


def node_days(node_ts):
    """Lengths of the sub-periods between consecutive nodes, in days (from the Wayback timestamps)."""
    t = pd.to_datetime(pd.Series(list(node_ts)), format="%Y%m%d%H%M%S", utc=True).astype("int64") // 10**9
    return np.diff(t.values).astype(float) / 86400.0


def fill_nodes(P, node_ts, worst_loss=None):
    """Cumulative values at every node for addresses present at the first node.

    Interior gaps (absent at a node, present later) are filled by linear interpolation in calendar time, so the pnl
    across a gap is spread over its sub-periods pro rata to their length. After an address's last present node the
    value is carried forward (pnl 0: an account that leaves the board counts as idle, never as dropped). With
    `worst_loss` (one USD value per row: the account value at its last present node), an address absent from the
    last node instead books minus that amount in the sub-period after its last present node (the worst-case
    variant).
    Returns (filled matrix, interpolated cells per row, absent-from-last-node flag per row)."""
    P = np.asarray(P, dtype=float)
    if np.isnan(P[:, 0]).any():
        raise ValueError("every address must be present at the first node")
    t = pd.to_datetime(pd.Series(list(node_ts)), format="%Y%m%d%H%M%S", utc=True).astype("int64").values / 1e9
    out = P.copy()
    n_interp = np.zeros(len(P), dtype=int)
    absent_end = np.isnan(P[:, -1])
    for i in np.nonzero(np.isnan(P).any(axis=1))[0]:
        ok = ~np.isnan(P[i])
        last = int(np.nonzero(ok)[0].max())
        inner = np.arange(len(t)) < last
        gap = inner & ~ok
        if gap.any():
            out[i, gap] = np.interp(t[gap], t[ok], P[i, ok])
            n_interp[i] = int(gap.sum())
        out[i, last + 1:] = P[i, last]
        if worst_loss is not None and last + 1 < P.shape[1]:
            out[i, last + 1:] = P[i, last] - float(worst_loss[i])
    return out, n_interp, absent_end


def subperiod_pnl(P_filled):
    return np.diff(np.asarray(P_filled, dtype=float), axis=1)


# ---------------------------------------------------------------- risk adjustment on uneven sub-periods
def drift_sd(X, days):
    """Per row: mu_hat (USD a day), sigma_hat (USD per sqrt day) of sub-period pnl X with lengths `days`."""
    X = np.atleast_2d(np.asarray(X, dtype=float))
    d = np.asarray(days, dtype=float)
    D = d.sum()
    mu = X.sum(axis=1) / D
    k = X.shape[1]
    resid = (X - mu[:, None] * d[None, :]) / np.sqrt(d)[None, :]
    sd = np.sqrt((resid ** 2).sum(axis=1) / (k - 1))
    return mu, sd


def sharpe(X, days):
    """Annualized Sharpe of each row: mu_hat / sigma_hat * sqrt(365); 0 for a row with no variation."""
    mu, sd = drift_sd(X, days)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > SIGMA_EPS, mu / sd * math.sqrt(YEAR_DAYS), 0.0)


def drift_t(X, days):
    """t of each row's drift: mu_hat / sigma_hat * sqrt(sum d); 0 for a row with no variation."""
    mu, sd = drift_sd(X, days)
    D = float(np.sum(days))
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > SIGMA_EPS, mu / sd * math.sqrt(D), 0.0)


def series_t(s, days):
    """Annualized simple return (sum s / sum d * 365) and drift t of one group series s over uneven sub-periods."""
    s = np.asarray(s, dtype=float)
    mu, sd = drift_sd(s[None, :], days)
    D = float(np.sum(days))
    t = float(mu[0] / sd[0] * math.sqrt(D)) if sd[0] > SIGMA_EPS else float("nan")
    return float(mu[0] * YEAR_DAYS), t


# ---------------------------------------------------------------- formation features, universe, ranking, controls
def formation_features(P, V, A, days, names):
    """Per-address formation features from node matrices (rows = addresses `names`, present at every formation
    node): P cumulative perp pnl, V cumulative perp volume, A account value (USD), sub-period lengths `days`."""
    P, V, A = (np.asarray(m, dtype=float) for m in (P, V, A))
    X = np.diff(P, axis=1)
    vol = np.diff(V, axis=1)
    mu, sd = drift_sd(X, days)
    with np.errstate(divide="ignore", invalid="ignore"):
        sr = np.where(sd > SIGMA_EPS, mu / sd * math.sqrt(YEAR_DAYS), np.nan)
    volume = np.clip(vol, 0.0, None).sum(axis=1)
    cap_scale = np.median(A, axis=1)
    D = float(np.sum(days))
    return pd.DataFrame({"active_sub": (vol > 0).sum(axis=1), "volume": volume, "cap_scale": cap_scale,
                         "pnl": X.sum(axis=1), "sr": sr, "vlm_end": V[:, -1], "av_end": A[:, -1],
                         "turnover": volume / np.maximum(cap_scale, 1.0) / D},
                        index=pd.Index(list(names), name="address"))


def eligible(feat):
    """T1 universe: cumulative volume >= 10M USD at the boundary, >= 4 active formation sub-periods, defined score.
    (Presence at every formation node is the caller's row filter.)"""
    return feat[(feat.vlm_end >= MIN_VLM_BOUNDARY) & (feat.active_sub >= MIN_ACTIVE_SUB) & feat.sr.notna()]


def ranked(feat_el, col="sr"):
    """Eligible addresses by `col`, best first; ties by address."""
    f = feat_el[[col]].rename_axis("address").reset_index()
    return list(f.sort_values([col, "address"], ascending=[False, True]).address)


def match_features(feat):
    return np.column_stack([np.log1p(feat.volume.values), np.log1p(np.clip(feat.cap_scale.values, 0.0, None)),
                            feat.active_sub.values.astype(float)])


def match_controls(feat, top, pool, k=K_MATCH):
    """k nearest pool addresses for each top address (Mahalanobis on log volume, log capital scale and active
    sub-periods, pool covariance; with replacement; ties by pool order, sorted by address)."""
    pool = sorted(pool)
    xp = match_features(feat.loc[pool])
    xt = match_features(feat.loc[list(top)])
    vi = np.linalg.pinv(np.cov(xp, rowvar=False))
    out = {}
    for a, x in zip(top, xt):
        d = xp - x
        dist = np.einsum("ij,jk,ik->i", d, vi, d)
        out[a] = [pool[j] for j in np.argsort(dist, kind="stable")[:k]]
    return out


def smd(feat, top, controls):
    """Standardized mean differences (top minus the mean of each top address's controls) of the three match
    features, scaled by the pooled sd of top and control rows."""
    xt = match_features(feat.loc[list(top)])
    xc = np.vstack([match_features(feat.loc[controls[a]]).mean(axis=0) for a in top])
    sd = np.sqrt((xt.var(axis=0, ddof=1) + xc.var(axis=0, ddof=1)) / 2.0)
    return dict(zip(("log_volume", "log_cap_scale", "active_sub"), ((xt.mean(0) - xc.mean(0)) / sd).round(4)))


# ---------------------------------------------------------------- T1 statistic and inference
def t_group(vals, names, top, controls):
    """Mean of the top group, mean over top addresses of their controls' mean, and the difference."""
    idx = {a: i for i, a in enumerate(names)}
    top_m = float(np.mean([vals[idx[a]] for a in top]))
    ctrl_m = float(np.mean([np.mean([vals[idx[c]] for c in controls[a]]) for a in top]))
    return top_m, ctrl_m, top_m - ctrl_m


def needed(top, controls):
    return sorted(set(top) | {c for a in top for c in controls[a]})


def boot_draws(k, reps=REPS, seed=SEED):
    """iid bootstrap draws of sub-period indices (the same draw for every address, so common market sub-periods
    stay together)."""
    return np.random.default_rng(seed).integers(0, k, size=(reps, k))


def boot_t1(X, days, names, top, controls, reps=REPS, seed=SEED):
    """T1: mean evaluation Sharpe of the top group, of its matched controls and the difference, with bootstrap
    standard errors over sub-periods (resampled jointly for all addresses, each keeping its length), scaled by
    sqrt(K / (K - 1)) for the small number of sub-periods. X rows follow `names`."""
    X = np.asarray(X, dtype=float)
    d = np.asarray(days, dtype=float)
    k = X.shape[1]
    stat = t_group(sharpe(X, d), names, top, controls)
    draws = np.array([t_group(sharpe(X[:, b], d[b]), names, top, controls) for b in boot_draws(k, reps, seed)])
    se = draws.std(axis=0, ddof=1) * math.sqrt(k / (k - 1.0))
    return {"top": stat[0], "ctrl": stat[1], "diff": stat[2], "se_top": float(se[0]), "se_ctrl": float(se[1]),
            "se_diff": float(se[2]), "z_top": stat[0] / se[0] if se[0] > 0 else float("nan"),
            "z_diff": stat[2] / se[2] if se[2] > 0 else float("nan")}


def t1_verdict(top_mean, z_top, d_mean, z_diff, t_pass=T_PASS):
    """Intersection-union rule: PASS needs TOP > 0 with z >= 2 and DIFF > 0 with z >= 2; REVERSAL if z_diff <= -2."""
    if top_mean > 0 and z_top >= t_pass and d_mean > 0 and z_diff >= t_pass:
        return "PASS"
    if z_diff <= -t_pass:
        return "REVERSAL"
    return "NULL"


def t1_decide(primary, worst, absent_top, absent_ctrl_share):
    """Final T1 verdict. With a data gap (more than 5 top addresses, or more than 5% of the distinct controls,
    absent from the end capture) a PASS stands only if the worst-case variant passes too; otherwise NULL."""
    v = t1_verdict(primary["top"], primary["z_top"], primary["diff"], primary["z_diff"])
    gap = absent_top > MAX_ABSENT_TOP or absent_ctrl_share > MAX_ABSENT_CTRL_SHARE
    if v == "PASS" and gap and t1_verdict(worst["top"], worst["z_top"], worst["diff"], worst["z_diff"]) != "PASS":
        return "NULL", True
    return v, gap


def rank_corr(a, b):
    """Spearman rank correlation (average ranks for ties); NaN when either side has no variation."""
    ra = pd.Series(np.asarray(a, dtype=float)).rank().values
    rb = pd.Series(np.asarray(b, dtype=float)).rank().values
    if ra.std() == 0 or rb.std() == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def boot_rank_corr(X, days, score, reps=REPS, seed=SEED):
    """L11: Spearman correlation of the formation score with the evaluation Sharpe over all eligible addresses, with
    the same sub-period bootstrap (scaled by sqrt(K / (K - 1))); a draw with no variation is skipped."""
    X = np.asarray(X, dtype=float)
    d = np.asarray(days, dtype=float)
    k = X.shape[1]
    rho = rank_corr(score, sharpe(X, d))
    draws = np.array([rank_corr(score, sharpe(X[:, b], d[b])) for b in boot_draws(k, reps, seed)])
    draws = draws[np.isfinite(draws)]
    se = float(draws.std(ddof=1) * math.sqrt(k / (k - 1.0)))
    return {"rho": rho, "se": se, "z": rho / se if se > 0 else float("nan")}


def mde80(se, z_pass=T_PASS):
    """Smallest true mean that a one-sided z >= z_pass rule detects with 80% power at standard error se."""
    return (z_pass + Z_POWER80) * se


# ---------------------------------------------------------------- labels
def returns_on_value(X, A_start, r_cap=R_CAP):
    """Sub-period return on the account value at the sub-period's start node; 0 where that value is <= 0;
    clipped to +-r_cap."""
    X = np.asarray(X, dtype=float)
    A = np.asarray(A_start, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(A > 0, X / np.where(A > 0, A, 1.0), 0.0)
    return np.clip(r, -r_cap, r_cap)


def group_series(R, names, top, controls):
    """Equal-weight group series per sub-period: top, controls (mean of each top address's controls, then equal
    weight) and the difference."""
    idx = {a: i for i, a in enumerate(names)}
    top_s = np.mean([R[idx[a]] for a in top], axis=0)
    ctrl_s = np.mean([np.mean([R[idx[c]] for c in controls[a]], axis=0) for a in top], axis=0)
    return top_s, ctrl_s, top_s - ctrl_s


def with_costs(X, vol, mult):
    """Sub-period pnl after an extra 4.5 bp of volume (mult - 1) times (L3); negative volume counts as 0."""
    return np.asarray(X, dtype=float) - (mult - 1.0) * EXTRA_COST * np.clip(np.asarray(vol, dtype=float), 0.0, None)


def beta_uneven(y, x, days):
    """GLS of y_k = alpha d_k + beta x_k + e_k with Var(e_k) proportional to d_k: alpha (a day) annualized, beta and
    their t (K - 2 degrees of freedom)."""
    y, x, d = (np.asarray(v, dtype=float) for v in (y, x, days))
    w = 1.0 / np.sqrt(d)
    Z = np.column_stack([d * w, x * w])
    yy = y * w
    coef, *_ = np.linalg.lstsq(Z, yy, rcond=None)
    e = yy - Z @ coef
    s2 = float(e @ e) / (len(y) - 2)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(Z.T @ Z)))
    return {"alpha_ann": float(coef[0] * YEAR_DAYS), "t_alpha": float(coef[0] / se[0]),
            "beta": float(coef[1]), "t_beta": float(coef[1] / se[1])}


# ---------------------------------------------------------------- T4
def wilson(k, n, z=1.959964):
    """Wilson score interval of k successes in n trials."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1.0 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def t4_outcomes(start, end, top_share=TOP_SHARE):
    """Per start address: present at the end capture, pnl gain G = pnl_cum(end) - pnl_cum(start) (NaN if absent),
    TOP (G among the ceil(top_share x n) largest gains of the addresses present at both, ties by address) and LARGE
    (account value >= 100,000 USD at the end; absent counts as not LARGE). `start` and `end` have address,
    account_value and pnl_cum."""
    s = start.set_index("address")
    e = end.set_index("address")
    out = pd.DataFrame(index=s.index)
    out["av_start"] = s.account_value
    out["present_end"] = out.index.isin(e.index)
    out["gain"] = e.pnl_cum.reindex(out.index) - s.pnl_cum
    both = out[out.present_end & out.gain.notna()].rename_axis("address").reset_index()
    n_top = math.ceil(top_share * len(both))
    top = set(both.sort_values(["gain", "address"], ascending=[False, True]).address.head(n_top))
    out["top"] = out.index.isin(top)
    out["large"] = (e.account_value.reindex(out.index) >= LARGE_AV).fillna(False).astype(bool)
    return out.rename_axis("address"), n_top


def t4_summary(o, small_mask):
    """Base rates (Wilson 95%) of TOP and LARGE among small starts, the survivor-only rate and P(small | TOP)."""
    s = o[small_mask]
    n, n_present = len(s), int(s.present_end.sum())
    k_top, k_large = int(s.top.sum()), int(s.large.sum())
    n_topall = int(o.top.sum())
    return {"n_small": n, "n_small_present_end": n_present,
            "top": k_top, "p_top": k_top / n if n else float("nan"), "p_top_ci": wilson(k_top, n),
            "large": k_large, "p_large": k_large / n if n else float("nan"), "p_large_ci": wilson(k_large, n),
            "p_top_survivor_only": k_top / n_present if n_present else float("nan"),
            "p_large_survivor_only": k_large / n_present if n_present else float("nan"),
            "top_slots": n_topall, "p_small_given_top": k_top / n_topall if n_topall else float("nan")}


def start_band(av):
    """Start-size band of an account value: 0 (<= 1k), 1 (1k-10k], 2 (10k-100k], 3 (100k-1M], 4 (> 1M) USD."""
    return np.searchsorted(np.asarray(START_BANDS), np.asarray(av, dtype=float), side="left")


def activity_strata(month_vlm):
    """Behaved-alike strata of small starts by perp volume in the 30 days before the start capture: 0 none,
    1 at or below the median of the positive values, 2 above it."""
    v = np.asarray(month_vlm, dtype=float)
    pos = v[v > 0]
    m = float(np.median(pos)) if len(pos) else 0.0
    return np.where(v > 0, np.where(v <= m, 1, 2), 0), m
