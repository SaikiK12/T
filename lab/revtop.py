"""R930 x_revtop_v1 (REVERSE track, REV-PREREG 2026-12-23): frozen T1 and T4 helpers on GMX v2 account frames.

Data: data/rev_gmx_20261223 (REV-DATA; docs/provenance/rev_gmx_20261223.json). The frame files hold one
periodAccountStats row per account and window, already in USD. Weekly mark-to-market pnl follows lab/revgmx.py (the
GMX interface's leaderboard definition): realized pnl minus fees and swap fees, plus price impact, swap impact and
funding received, plus the change in open positions' unrealized pnl net of unrealized fees.

Every function here is pure. The caller reads the parquet files with pyarrow filters bounded before 2026-10-01 and
passes data frames in. The lane's PREREG (experiments/x_revtop_v1/PREREG.md) fixes every constant below.
"""
import math

import numpy as np
import pandas as pd

FORMATION_WINDOWS = 53     # 52 x 7 days + 1 day, 2024-10-01 .. 2025-10-01 (exclusive)
EVAL_WINDOWS = 53          # same layout, 2025-10-01 .. 2026-10-01 (exclusive)
EVAL_SCORED = 52           # evaluation weeks 0..51, marked at the start of window 52 (2026-09-30 00:00Z)
MIN_ACTIVE_WEEKS = 8
TOP_N = 100
TOP_SIZES = (50, 100, 250)
CONTROL_EXCLUDE = 250      # the control pool leaves out the top 250 by formation score
K_MATCH = 5
R_CAP = 1.0                # weekly return on capital clipped to [-100%, +100%]
NW_LAG = 4
T_PASS = 2.0
SMALL_CAP_USD = 1_000.0    # T4: "small" = peak capital in the first 3 months <= 1,000 USD
LARGE_CAP_USD = 100_000.0  # T4: "large" = a later peak capital >= 100,000 USD
TOP_SHARE = 0.01           # T4: "top" = top 1% of the later window's mtm pnl (USD) among every account with a row
K_LOOKALIKE = 20
SEED = 20261223

REALIZED_PLUS = ("realizedPnl", "realizedPriceImpact", "realizedSwapImpact", "positiveFundingFeesUsd")
REALIZED_MINUS = ("realizedFees", "realizedSwapFees")


def realized_q(frame):
    """Realized qualifying pnl of each frame row, USD (lab/revgmx.qualifying_realized on USD columns)."""
    q = sum(frame[c] for c in REALIZED_PLUS) - sum(frame[c] for c in REALIZED_MINUS)
    return q.astype(float)


def unrealized_start(frame):
    """Net unrealized pnl at each row's window start, USD (lab/revgmx.unrealized_net on USD columns)."""
    return (frame["startUnrealizedPnl"] - frame["startUnrealizedFees"]).astype(float)


def cost_paid(frame):
    """Trading cost of each row, USD: fees and swap fees plus negative price and swap impact (a positive impact is a
    rebate and is not counted as a cost). Used to scale costs to 2x and 3x."""
    imp = (frame["realizedPriceImpact"] + frame["realizedSwapImpact"]).astype(float)
    return (frame["realizedFees"] + frame["realizedSwapFees"]).astype(float) + np.maximum(-imp, 0.0)


def window_index(frame):
    """Window number of each row: rank of its `from` among the frame's distinct window starts."""
    starts = np.sort(frame["from"].unique())
    return frame["from"].map({s: i for i, s in enumerate(starts)}).astype(int), starts


def panel(frame, n_windows, u_end=None, scored=None):
    """Account x window matrices from a frame: mtm pnl, max capital, volume, closed count and cost.

    Week k's mtm = realized q in k + U(start of k+1) - U(start of k), U = 0 where an account has no row (idle holders
    have rows). U(start of n_windows) comes from `u_end` (dict account -> USD), 0 when missing. With `scored` = m < n_windows,
    only weeks 0..m-1 are kept and U(start of m) is read from window m's rows (the last windows are not scored).
    """
    k, _ = window_index(frame)
    f = frame.assign(_k=k.values, _q=realized_q(frame).values, _u=unrealized_start(frame).values,
                     _c=cost_paid(frame).values)
    accounts = np.sort(f["account"].unique())
    idx = {a: i for i, a in enumerate(accounts)}
    rows = f["account"].map(idx).values
    shape = (len(accounts), n_windows)
    mats = {}
    for name, col in (("q", "_q"), ("u", "_u"), ("cap", "maxCapital"), ("volume", "volume"), ("closed", "closedCount"),
                      ("cost", "_c")):
        m = np.zeros(shape)
        np.add.at(m, (rows, f["_k"].values), f[col].astype(float).values)
        mats[name] = m
    present = np.zeros(shape, dtype=bool)
    present[rows, f["_k"].values] = True
    u_next = np.zeros(shape)
    u_next[:, :-1] = mats["u"][:, 1:]
    if u_end is not None:
        u_next[:, -1] = pd.Series(u_end).reindex(accounts).fillna(0.0).values
    mtm = mats["q"] + u_next - mats["u"]
    out = {"accounts": accounts, "mtm": mtm, "cap": mats["cap"], "volume": mats["volume"], "closed": mats["closed"],
           "cost": mats["cost"], "present": present}
    if scored is not None:
        for name in ("mtm", "cap", "volume", "closed", "cost", "present"):
            out[name] = out[name][:, :scored]
    return out


def formation_features(p):
    """Per-account formation features: active weeks, volume, capital scale, total mtm pnl and the weekly t score."""
    active = ((p["volume"] > 0) | (p["closed"] > 0))
    n = p["mtm"].shape[1]
    mean = p["mtm"].mean(axis=1)
    sd = p["mtm"].std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(sd > 0, mean / sd * math.sqrt(n), np.nan)
    cap_act = np.where(active, p["cap"], np.nan)
    has = active.any(axis=1)
    cap_scale = np.zeros(len(cap_act))
    cap_scale[has] = np.nanmedian(cap_act[has], axis=1)
    return pd.DataFrame({"active_weeks": active.sum(axis=1), "volume": p["volume"].sum(axis=1),
                         "cap_scale": np.nan_to_num(cap_scale, nan=0.0), "pnl": p["mtm"].sum(axis=1), "t_w": t},
                        index=pd.Index(p["accounts"], name="account"))


def eligible(feat):
    return feat[(feat.active_weeks >= MIN_ACTIVE_WEEKS) & feat.t_w.notna()]


def ranked(feat_eligible):
    """Eligible accounts by formation score, best first; ties broken by account id."""
    f = feat_eligible.reset_index()
    return list(f.sort_values(["t_w", "account"], ascending=[False, True]).account)


def match_features(feat):
    return np.column_stack([np.log1p(feat.volume.values), np.log1p(feat.cap_scale.values),
                            feat.active_weeks.values.astype(float)])


def match_controls(feat, top, pool, k=K_MATCH):
    """k nearest pool accounts for each top account (Mahalanobis on log volume, log capital scale and active weeks,
    pool covariance; with replacement; ties by pool order, which is sorted by account id)."""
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


def weekly_returns(mtm, cap, r_cap=R_CAP):
    """Weekly return on capital at work: mtm / max capital of that week, 0 when no capital, clipped to +-r_cap."""
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(cap > 0, mtm / np.where(cap > 0, cap, 1.0), 0.0)
    return np.clip(r, -r_cap, r_cap)


def group_series(r, accounts, top, controls):
    """Calendar-week series: equal-weight top group, its matched controls (mean of each top account's k controls,
    then equal weight), and the difference."""
    idx = {a: i for i, a in enumerate(accounts)}
    zero = np.zeros(r.shape[1])

    def row(a):
        return r[idx[a]] if a in idx else zero       # an account with no row in the window earns 0
    top_w = np.mean([row(a) for a in top], axis=0)
    ctrl_w = np.mean([np.mean([row(c) for c in controls[a]], axis=0) for a in top], axis=0)
    return top_w, ctrl_w, top_w - ctrl_w


def nw_t(x, lag=NW_LAG):
    """Mean, Newey-West (Bartlett) long-run sd and t of the mean of a series."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    e = x - x.mean()
    lr = e @ e / n
    for j in range(1, lag + 1):
        lr += 2.0 * (1.0 - j / (lag + 1.0)) * (e[j:] @ e[:-j]) / n
    lrsd = math.sqrt(max(lr, 0.0))
    t = x.mean() / (lrsd / math.sqrt(n)) if lrsd > 0 else float("nan")
    return float(x.mean()), lrsd, float(t)


def account_t(mtm):
    """t of each row's weekly mtm pnl (mean / sd * sqrt(weeks)); 0 for a row with no variation (no activity).
    Over 52 weeks this equals the account's annualized Sharpe ratio of weekly pnl."""
    n = mtm.shape[1]
    mean = mtm.mean(axis=1)
    sd = mtm.std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 1e-9, mean / sd * math.sqrt(n), 0.0)


def t_group(tv, accounts, top, controls):
    """Mean t of the top group, mean over top accounts of their controls' mean t, and the difference."""
    idx = {a: i for i, a in enumerate(accounts)}

    def val(a):
        return tv[idx[a]] if a in idx else 0.0        # no row in the window: no activity, t = 0
    top_m = float(np.mean([val(a) for a in top]))
    ctrl_m = float(np.mean([np.mean([val(c) for c in controls[a]]) for a in top]))
    return top_m, ctrl_m, top_m - ctrl_m


def block_indices(n, block, reps, seed=SEED):
    """Moving-block bootstrap draws of week indices (the same draw is applied to every account)."""
    rng = np.random.default_rng(seed)
    nb = -(-n // block)
    starts = rng.integers(0, n - block + 1, size=(reps, nb))
    return (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(reps, -1)[:, :n]


def boot_t1(mtm, accounts, top, controls, reps=2000, block=4, seed=SEED):
    """T1 primary: mean evaluation t of the top group and its excess over matched controls, with week-block
    bootstrap standard errors (weeks resampled jointly for all accounts, so common market weeks stay together)."""
    need = sorted(set(top) | {c for a in top for c in controls[a]})
    idx = {a: i for i, a in enumerate(accounts)}
    sub = np.vstack([mtm[idx[a]] if a in idx else np.zeros(mtm.shape[1]) for a in need])
    stat = t_group(account_t(sub), need, top, controls)
    draws = np.array([t_group(account_t(sub[:, b]), need, top, controls)
                      for b in block_indices(mtm.shape[1], block, reps, seed)])
    se = draws.std(axis=0, ddof=1)
    return {"top": stat[0], "ctrl": stat[1], "diff": stat[2], "se_top": float(se[0]), "se_ctrl": float(se[1]),
            "se_diff": float(se[2]), "z_top": stat[0] / se[0], "z_diff": stat[2] / se[2]}


def mde80(lrsd, n, z_alpha=1.959964, z_power=0.841621):
    """Smallest true mean a one-sided 2.5% test on n weeks detects with 80% power."""
    return (z_alpha + z_power) * lrsd / math.sqrt(n)


def t1_verdict(top_t, top_mean, d_t, d_mean, t_pass=T_PASS):
    """Intersection-union rule: both the top group against zero and against its matched control must pass."""
    if top_mean > 0 and top_t >= t_pass and d_mean > 0 and d_t >= t_pass:
        return "PASS"
    if d_t <= -t_pass:
        return "REVERSAL"
    return "NULL"


def bh_count(p, q=0.10):
    """Benjamini-Hochberg: number of rejections at FDR q."""
    p = np.sort(np.asarray(p, dtype=float))
    m = len(p)
    ok = np.nonzero(p <= q * np.arange(1, m + 1) / m)[0]
    return int(ok[-1] + 1) if len(ok) else 0


def bsw_shares(t_stats, p_two, lam=0.5, gamma=0.2):
    """Barras-Scaillet-Wermers (2010) shares: zero-alpha pi0 (Storey, lambda), then skilled and unskilled."""
    t = np.asarray(t_stats, dtype=float)
    p = np.asarray(p_two, dtype=float)
    n = len(p)
    pi0 = min(1.0, float(np.sum(p > lam)) / (n * (1.0 - lam)))
    skilled = max(0.0, float(np.sum((p < gamma) & (t > 0))) / n - pi0 * gamma / 2.0)
    unskilled = max(0.0, float(np.sum((p < gamma) & (t < 0))) / n - pi0 * gamma / 2.0)
    return {"pi0": pi0, "skilled": skilled, "unskilled": unskilled}


def _month_no(ts):
    d = pd.DatetimeIndex(pd.to_datetime(np.asarray(ts), unit="s", utc=True))
    return d.year * 12 + d.month - 1


def early_features(monthly, first_k=3):
    """T4 early behaviour over each account's first `first_k` calendar months, counted from its first month with a
    row (monthly frame, USD columns; months without a row add nothing)."""
    f = monthly.sort_values(["account", "from"])
    f = f.assign(_m=_month_no(f["from"]).values, _q=realized_q(f).values)
    first = f.groupby("account")["from"].min()
    m0 = f.groupby("account")["_m"].transform("min")
    e = f[f._m < m0 + first_k]
    g = e.groupby("account")
    cap = g.maxCapital.max()
    closed = g.wins.sum() + g.losses.sum()
    out = pd.DataFrame({"first_from": first, "early_cap": cap, "early_volume": g.volume.sum(),
                        "early_closed": g.closedCount.sum(),
                        "win_share": (g.wins.sum() / closed.where(closed > 0)).fillna(0.5),
                        "leverage": (g.sumMaxSize.max() / cap.where(cap > 0)).clip(upper=100.0).fillna(0.0),
                        "early_ret": (g._q.sum() / cap.where(cap > 0)).clip(-1.0, 10.0).fillna(0.0)})
    return out


def lookalike(early, winners, k=K_LOOKALIKE):
    """For each winner, the share of its k nearest small-start accounts (standardized early features, itself left out)
    that are winners too. Returns the mean share (the lookalike base rate)."""
    cols = ["early_volume", "early_closed", "win_share", "leverage", "early_ret", "early_cap"]
    x = early[cols].astype(float).copy()
    x["early_volume"] = np.log1p(x.early_volume)
    x["early_closed"] = np.log1p(x.early_closed)
    x["early_cap"] = np.log1p(x.early_cap)
    z = ((x - x.mean()) / x.std(ddof=0).replace(0, 1.0)).values
    names = list(early.index)
    is_w = np.isin(names, list(winners))
    shares = []
    for i in np.nonzero(is_w)[0]:
        d = ((z - z[i]) ** 2).sum(axis=1)
        d[i] = np.inf
        nn = np.argsort(d, kind="stable")[:k]
        shares.append(is_w[nn].mean())
    return float(np.mean(shares)) if shares else float("nan")
