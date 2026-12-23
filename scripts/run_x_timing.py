"""R810 x_timing_v1: do state-variable gauges time the Kraken-long / Hyperliquid-short design-gap carry (CARRY_KHL)?

Specification: experiments/x_timing_v1/PREREG.md (frozen before this file was written). On seen data (rows before
2026-10-01, filtered at read time):
  T1  M1230  HL below-floor share of month m -> KHL gap change m -> m+1, coin-month panel, month FE, CR1 by month (KHL)
  T2  M1231  cocarry (mean pairwise correlation of the held coins' signed gaps) -> next-month carry (G10; KHL reported)
  T3  M1238  volatility-managed book with a real-time constant (Cederburg et al. 2020) minus static at 2x (G10; KHL)
  allocator forms: slope of the KHL book's next-30-day net on each expanding-z gauge (Newey-West, 30 lags)
Reuses scripts/run_x_dynscreen.py (R630: universe, gaps, the v3 engine) with a reader that applies the date filter
inside pyarrow, and R630's published R275 books for G10.

usage: python scripts/run_x_timing.py run   (once; writes experiments/x_timing_v1/results/)
       python scripts/run_x_timing.py dry   (synthetic universe; writes nothing)
"""
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab import xfund_v3 as v3  # noqa: E402
from lab.events import clustered_t  # noqa: E402

_spec = importlib.util.spec_from_file_location("run_x_dynscreen", ROOT / "scripts" / "run_x_dynscreen.py")
dyn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dyn)

LANE = ROOT / "experiments" / "x_timing_v1"
PREREG = LANE / "PREREG.md"
R630 = ROOT / "experiments" / "x_dynscreen_v1" / "results"
POOL, END_MS, DAY, K, COSTS = dyn.POOL, dyn.END_MS, dyn.DAY, dyn.K, dyn.COSTS
FLOOR_H, TOL = 1e-4 / 8.0, 1e-12            # HL interest floor per hour (0.01%/8h); classify_hl_hours tolerance
MIN_HOURS, MIN_DAYS = 600, 20
CO_WIN, CO_MIN_COINS, CO_MIN_OBS, CO_MIN_JOINT = 30, 5, 20, 15
RV_MIN, C_MIN, W_CAP = 15, 40, 2.0
Z_MIN, HORIZON, NW_LAG = 20, 30, 30
ALPHA, T_MIN = 0.05, 2.0
T1_MONTHS = [str(p) for p in pd.period_range("2026-01", "2026-08", freq="M")]
READS = []


def read_rows(path, cols):
    """Rows with t < 2026-10-01 only, filtered inside the parquet reader (no reserved row is loaded)."""
    x = pd.read_parquet(path, columns=cols, filters=[("t", "<", END_MS)])
    READS.append({"path": str(path), "rows": int(len(x)), "last_t": int(x.t.max()) if len(x) else None})
    return x


dyn.read_rows = read_rows                   # load_universe reads through this name


# ---------------------------------------------------------------- statistics (tests/test_x_timing.py)
def ols(y, X, groups=None, nw_lag=None):
    """OLS (b, se, df). CR1 clustered by `groups` (df = G - 1); Newey-West with Bartlett weights for a time-ordered
    sample when nw_lag is given (df = n - k); HC1 otherwise (df = n - k)."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    n, k = X.shape
    A = np.linalg.pinv(X.T @ X)
    b = A @ X.T @ y
    e = y - X @ b
    u = X * e[:, None]
    if groups is not None:
        idx = pd.Series(np.arange(n)).groupby(np.asarray(groups)).indices
        meat = np.zeros((k, k))
        for ix in idx.values():
            s = u[ix].sum(axis=0)
            meat += np.outer(s, s)
        G = len(idx)
        V = A @ meat @ A * (G / (G - 1)) * ((n - 1) / (n - k))
        df = G - 1
    elif nw_lag is not None:
        S = u.T @ u
        for lag in range(1, min(nw_lag, n - 1) + 1):
            g = u[lag:].T @ u[:-lag]
            S += (1.0 - lag / (nw_lag + 1.0)) * (g + g.T)
        V = A @ S @ A
        df = n - k
    else:
        V = A @ (u.T @ u) @ A * n / (n - k)
        df = n - k
    return b, np.sqrt(np.maximum(np.diag(V), 0.0)), df


def p_two(t, df):
    return float(2 * stats.t.sf(abs(t), df)) if np.isfinite(t) and df > 0 else math.nan


def holm(p, alpha=ALPHA):
    """Holm-adjusted p-values and rejections (step-down)."""
    p = np.asarray(p, float)
    m, adj, run = len(p), np.empty(len(p)), 0.0
    for j, i in enumerate(np.argsort(p)):
        run = max(run, min(1.0, (m - j) * p[i]))
        adj[i] = run
    return adj, adj <= alpha


def expanding_z(x, min_n=Z_MIN):
    """(x_i - mean(x_<=i)) / sd(x_<=i, ddof 1) over the finite values up to i; NaN under min_n values or at NaN x."""
    s = pd.Series(np.asarray(x, float))
    m, sd = s.expanding(min_periods=min_n).mean(), s.expanding(min_periods=min_n).std()
    z = (s - m) / sd
    return z.where(s.notna()).to_numpy()


def below_floor(rate_per_hour, tol=TOL):
    """True when an hourly HL settlement is strictly below the 0.01%/8h floor (scripts/atlas_econ_checks.py rule)."""
    return np.asarray(rate_per_hour, float) < FLOOR_H - tol


def mean_pair_corr(W, min_obs=CO_MIN_OBS, min_coins=CO_MIN_COINS, min_joint=CO_MIN_JOINT):
    """Mean pairwise Pearson correlation of the columns of W (days x coins) that have >= min_obs finite values; pairs
    need >= min_joint joint observations. NaN under min_coins usable columns or without a valid pair."""
    W = np.asarray(W, float)
    keep = np.isfinite(W).sum(axis=0) >= min_obs
    if keep.sum() < min_coins:
        return math.nan
    c = pd.DataFrame(W[:, keep]).corr(min_periods=min_joint).to_numpy()
    v = c[np.triu_indices_from(c, 1)]
    v = v[np.isfinite(v)]
    return float(v.mean()) if len(v) else math.nan


def cocarry(y, held, signs=None, win=CO_WIN):
    """cocarry[d] for d in held (dict day -> list of coin columns): mean pairwise correlation of the held coins'
    gaps over days d - win + 1 .. d, each gap signed by its held direction (signs: dict day -> list, default +1)."""
    out = {}
    for d, cols in held.items():
        if len(cols) < CO_MIN_COINS or d + 1 < win:
            out[d] = math.nan
            continue
        W = y[d + 1 - win: d + 1][:, cols]
        if signs is not None:
            W = W * np.asarray(signs[d], float)[None, :]
        out[d] = mean_pair_corr(W)
    return out


def held_sets(trades, days, key_index, first_venue=None):
    """{day: ([coin columns], [signs])} of positions open after day d's entries (entry_day <= d < exit_day). A sign
    is +1 when the long leg is `first_venue` (the position earns vset[1] - vset[0]) and -1 otherwise."""
    out = {int(d): ([], []) for d in days}
    for r in trades.itertuples(index=False):
        c = key_index[r.coin]
        s = 1.0 if first_venue is None or r.long == first_venue else -1.0
        for d in range(int(r.entry_day), int(r.exit_day)):
            if d in out:
                out[d][0].append(c)
                out[d][1].append(s)
    return out


def managed(book, k_slots=K, costs=COSTS):
    """Volatility-managed version of a static book (date-indexed rows gross, held, net_<k> as fractions).
    r = gross / (2K); RV[m] = var(r in month m, ddof 1) with >= RV_MIN days; c[m] = sd(r, d <= end m) /
    sd(r / RV[prev month], d <= end m), defined from C_MIN such days; w[m+1] = min(c[m] / RV[m], W_CAP); w = 1 while
    undefined. Managed net_k = w net_k - cost_k |w - w_prev| 2 held_prev / (2K). Returns (w, defined, {k: managed})."""
    r = book.gross / (2 * k_slots)
    mon = book.index.to_period("M")
    rv = {}
    for m, s in r.groupby(mon):
        v = s.var(ddof=1) if s.count() >= RV_MIN else math.nan
        rv[m] = v if np.isfinite(v) and v > 0 else math.nan
    prev = np.array([rv.get(m - 1, math.nan) for m in mon])
    q = r.to_numpy() / prev
    wm = {}
    for m in sorted(rv):
        sel = np.asarray(mon <= m)
        qq = q[sel]
        qq = qq[np.isfinite(qq)]
        c = r[sel].std(ddof=1) / np.std(qq, ddof=1) if len(qq) >= C_MIN else math.nan
        wm[m + 1] = min(c / rv[m], W_CAP) if np.isfinite(c) and np.isfinite(rv[m]) else math.nan
    w = pd.Series([wm.get(m, math.nan) for m in mon], index=book.index)
    defined = w.notna()
    w = w.fillna(1.0)
    dw = (w - w.shift(1).fillna(1.0)).abs()
    held_prev = book.held.shift(1).fillna(0.0)
    out = {k: w * book[f"net_{k}"] - c * dw * 2.0 * held_prev / (2 * k_slots) for k, c in costs.items()}
    return w, defined, out


# ---------------------------------------------------------------- the static CARRY_KHL book
class KhlBook(v3.Book):
    """R275's rule (lab.xfund_v3.Book(vset, 14, 0.05, 20)) with entries restricted to long vset[0] (Kraken), short
    vset[1] (Hyperliquid): a candidate whose long leg is vset[1] is skipped."""

    def entries(self, u, d):
        if len(self.open) >= self.slots:
            return []
        held, cs = {p.coin for p in self.open}, []
        for c in range(len(u.keys)):
            if c in held:
                continue
            x = u.candidate(c, self.vset, d, self.lookback)
            if x is None or x.spread < self.threshold or x.lo != self.vset[0]:
                continue
            if dyn.prices_ok(u, c, x.lo, x.hi, d):
                cs.append((c, x))
        cs.sort(key=lambda z: (-z[1].spread, z[0]))
        new = []
        for c, x in cs[: self.slots - len(self.open)]:
            a, h = u.series[c][x.lo], u.series[c][x.hi]
            new.append(v3.Position(c, x.lo, x.hi, d, x.spread, pl_e=float(a.val[d]), ph_e=float(h.val[d])))
        self.open.extend(new)
        return new


def khl_book(u, vset=(0, 1)):
    """(rows by date with gross, held, legs, net_<k> fractions and day; trades) of the static book from d0."""
    vset = list(vset)
    d0 = v3.window_start(u, vset, 14)
    rows, trades = v3.replay(u, KhlBook(vset, 14, 0.05, K), d0)
    for k, c in COSTS.items():
        rows[f"net_{k}"] = v3.net(rows, K, c)
    rows["date"] = pd.to_datetime(u.t0 + rows.day.to_numpy() * DAY, unit="ms")
    return rows.set_index("date"), pd.DataFrame(trades)


def day_month(t0, days, settle=False):
    """Calendar month of day indices; settle=True gives the month of the settlements in (d - 1, d] (gaps)."""
    shift = 1 if settle else 0
    return pd.to_datetime(t0 + (np.asarray(days) - shift) * DAY, unit="ms").to_period("M")


# ---------------------------------------------------------------- T1 panel
def monthly_gap(y, t0, min_days=MIN_DAYS):
    """DataFrame month x coin: mean of the daily gap over the days whose settlements fall in the month."""
    df = pd.DataFrame(y, index=day_month(t0, np.arange(y.shape[0]), settle=True))
    cnt = df.notna().groupby(level=0).sum()
    return df.groupby(level=0).mean().where(cnt >= min_days)


def monthly_share(t_ms, below):
    """Series month -> (hours, share below the floor)."""
    m = pd.to_datetime(np.asarray(t_ms), unit="ms").to_period("M")
    g = pd.DataFrame({"m": m, "b": np.asarray(below, float)}).groupby("m").b
    return pd.DataFrame({"hours": g.size(), "share": g.mean()})


def pooled_z(shares, min_hours=MIN_HOURS):
    """shares: long table (coin, month, hours, share). z of each coin-month against all coin-month shares in months
    <= its month (pooled expanding window)."""
    s = shares[shares.hours >= min_hours].copy()
    months = sorted(s.month.unique())
    mu, sd = {}, {}
    for m in months:
        v = s.share[s.month <= m]
        mu[m], sd[m] = v.mean(), v.std(ddof=1)
    s["z"] = [(x - mu[m]) / sd[m] if sd[m] > 0 else math.nan for x, m in zip(s.share, s.month)]
    return s


def t1_panel(shares_z, gaps_m, months=T1_MONTHS):
    """Coin-month rows (coin, month, z, gap, gap_next, dgap) for predictor months in `months`."""
    rows = []
    for r in shares_z.itertuples(index=False):
        m = r.month
        if str(m) not in months or r.coin not in gaps_m.columns:
            continue
        g0 = gaps_m[r.coin].get(m, math.nan)
        g1 = gaps_m[r.coin].get(m + 1, math.nan)
        if np.isfinite(r.z) and np.isfinite(g0) and np.isfinite(g1):
            rows.append({"coin": r.coin, "month": str(m), "s": r.share, "z": r.z, "gap": g0, "gap_next": g1,
                         "dgap": g1 - g0})
    return pd.DataFrame(rows)


def t1_fit(p, control=True):
    months = sorted(p.month.unique())
    fe = (p.month.to_numpy()[:, None] == np.array(months)[None, :]).astype(float)
    X = np.column_stack([p.z, p.gap, fe] if control else [p.z, fe])
    b, se, df = ols(p.dgap.to_numpy(), X, groups=p.month.to_numpy())
    t = b[0] / se[0] if se[0] > 0 else math.nan
    return {"slope_bp_day_per_sd": float(b[0]), "se": float(se[0]), "t": float(t), "df": int(df),
            "p_two": p_two(t, df), "coin_months": int(len(p)), "months": len(months), "coins": int(p.coin.nunique()),
            "gap_coef": float(b[1]) if control else None}


# ---------------------------------------------------------------- T2 and the allocator forms
def monthly_predict(x_daily, y_daily):
    """x[m] = the gauge on the last date of month m with a value; y[m+1] = mean of y_daily over month m+1. OLS with
    HC1, p from t(n - 2). Inputs are date-indexed Series (y in bp/day)."""
    x = x_daily.dropna()
    xm = x.groupby(x.index.to_period("M")).last()
    ym = y_daily.dropna().groupby(y_daily.dropna().index.to_period("M")).mean()
    pairs = [(m, xm[m], ym[m + 1]) for m in xm.index if (m + 1) in ym.index]
    if len(pairs) < 4:
        return {"n": len(pairs)}
    xv, yv = np.array([p[1] for p in pairs]), np.array([p[2] for p in pairs])
    b, se, df = ols(yv, np.column_stack([np.ones(len(xv)), xv]))
    t = b[1] / se[1] if se[1] > 0 else math.nan
    return {"n": len(pairs), "first": str(pairs[0][0]), "last": str(pairs[-1][0]), "slope_bp_day_per_sd": float(b[1]),
            "se": float(se[1]), "t": float(t), "df": int(df), "p_two": p_two(t, df), "mean_y": float(yv.mean()),
            "sd_y": float(yv.std(ddof=1))}


def forward_mean(x, h=HORIZON):
    """F[i] = mean of x[i+1 .. i+h] (NaN when the window runs past the end)."""
    x = np.asarray(x, float)
    c = np.concatenate([[0.0], np.cumsum(x)])
    out = np.full(len(x), np.nan)
    i = np.arange(len(x) - h)
    out[i] = (c[i + 1 + h] - c[i + 1]) / h
    return out


def allocator_slope(z, F, lag=NW_LAG):
    ok = np.isfinite(z) & np.isfinite(F)
    if ok.sum() < 3 * lag:
        return {"n": int(ok.sum())}
    b, se, df = ols(F[ok], np.column_stack([np.ones(ok.sum()), z[ok]]), nw_lag=lag)
    return {"n": int(ok.sum()), "bp_day_per_sd": float(b[1]), "se": float(se[1]), "t": float(b[1] / se[1]),
            "mean_F": float(F[ok].mean())}


def rolling_var_log(r, win=30, min_n=20):
    v = pd.Series(r).rolling(win, min_periods=min_n).var()
    return np.log(v.where(v > 0)).to_numpy()


# ---------------------------------------------------------------- T3 read
def book_contrast(books):
    """books: {name: date-indexed rows}. Daily mean over books present of managed minus static (bp/day) per cost, the
    managed and static own nets, and the read days (any book with w defined)."""
    D, own_m, own_s, dfd, ws = {k: {} for k in COSTS}, {k: {} for k in COSTS}, {k: {} for k in COSTS}, {}, {}
    for n, b in books.items():
        w, defined, man = managed(b)
        dfd[n], ws[n] = defined, w
        for k in COSTS:
            D[k][n] = (man[k] - b[f"net_{k}"]) * 1e4
            own_m[k][n] = man[k] * 1e4
            own_s[k][n] = b[f"net_{k}"] * 1e4
    anyd = pd.concat(dfd, axis=1).fillna(False).any(axis=1)
    days = anyd[anyd].index
    out = {}
    for k in COSTS:
        d = pd.concat(D[k], axis=1).mean(axis=1, skipna=True).reindex(days)
        mon = (d.index.year * 12 + d.index.month).to_numpy()
        n_, mu, t = clustered_t(d.to_numpy(), mon)
        G = len(np.unique(mon))
        out[k] = {"days": int(n_), "months": int(G), "bp_day": float(mu), "t": float(t), "p_two": p_two(t, G - 1),
                  "own_managed": float(pd.concat(own_m[k], axis=1).mean(axis=1).reindex(days).mean()),
                  "own_static": float(pd.concat(own_s[k], axis=1).mean(axis=1).reindex(days).mean())}
    wall = pd.concat(ws, axis=1).reindex(days)
    mask = pd.concat(dfd, axis=1).reindex(days).fillna(False).astype(bool)
    out["weights"] = {"mean": float(np.nanmean(wall.where(mask).to_numpy(float))),
                      "share_at_cap": float(np.nanmean((wall >= W_CAP - 1e-12).astype(float).where(mask).to_numpy())),
                      "first_day": str(days[0].date()) if len(days) else None}
    out["bill_bp_day"] = float(dyn.bill(days).mean()) if len(days) else math.nan
    return out


# ---------------------------------------------------------------- data
def g10_gaps(pair):
    """(pair name, keys, gaps days x coins, t0, reads) of one G10 pair, rows before 2026-10-01 only."""
    a, b = pair
    READS.clear()
    u = dyn.load_universe([a, b])
    return "+".join(pair), u.keys, dyn.gaps(u, [0, 1]), u.t0, list(READS)


def hl_hourly(keys):
    """Long table (coin, month, hours, share) and per-coin day counts (days x coins: hours, below) for HL main dex."""
    hmap = dyn.contract_map("hyperliquid", set(keys))
    nd = (dyn.LAST - dyn.T0) // DAY + 1
    n_day, b_day, parts = np.zeros((nd, len(keys))), np.zeros((nd, len(keys))), []
    for j, k in enumerate(keys):
        sym = hmap.get(k)
        p = POOL / "hyperliquid" / "funding" / f"{sym}.parquet" if sym else None
        if p is None or not p.exists():
            continue
        x = read_rows(p, ["t", "rate_per_hour", "interval_h"])
        x = x[x.interval_h == 1.0]
        if not len(x):
            continue
        t = x.t.to_numpy(np.int64)
        bl = below_floor(x.rate_per_hour.to_numpy())
        ms = monthly_share(t, bl)
        parts.append(pd.DataFrame({"coin": k, "month": ms.index, "hours": ms.hours.to_numpy(),
                                   "share": ms.share.to_numpy()}))
        e = np.ceil((t - dyn.T0) / DAY).astype(int)                 # settlement in (e - 1, e]
        ok = (e >= 0) & (e < nd)
        np.add.at(n_day[:, j], e[ok], 1.0)
        np.add.at(b_day[:, j], e[ok], bl[ok].astype(float))
    return pd.concat(parts, ignore_index=True), n_day, b_day


def run():
    from concurrent.futures import ProcessPoolExecutor
    sha = prereg.verify(PREREG)
    out = LANE / "results"
    out.mkdir(parents=True, exist_ok=True)
    try:
        (out / ".read_started").touch(exist_ok=False)
    except FileExistsError:
        sys.exit("already started once: this lane is read one time")
    res = {"prereg_sha256": sha, "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "gates_sha256": hashlib.sha256((ROOT / "docs" / "GATES.md").read_bytes()).hexdigest(),
           "pool_manifest_sha256": hashlib.sha256((POOL / "manifest.json").read_bytes()).hexdigest()}
    # KHL universe and the static book
    u = dyn.load_universe(["kraken", "hyperliquid"])
    khl_keys = [k for c, k in enumerate(u.keys) if u.series[c][0] is not None and u.series[c][1] is not None]
    book, trades = khl_book(u)
    y = dyn.gaps(u, [0, 1])
    kidx = {k: i for i, k in enumerate(u.keys)}
    res["khl"] = {"coins_with_both": len(khl_keys), "d0": str(book.index[0].date()), "last": str(book.index[-1].date()),
                  "trades": int(len(trades)), "long_venue": trades.long.value_counts().to_dict() if len(trades) else {},
                  "own_bp_day": {k: float(book[f"net_{k}"].mean() * 1e4) for k in COSTS},
                  "held_mean": float(book.held.mean()), "legs_per_day": float(book.legs.mean()),
                  "bill_bp_day": float(dyn.bill(book.index).mean())}
    # T1 panel (HL hourly shares of the KHL coins, pooled expanding z)
    hl_keys = [k for k in khl_keys]
    shares, n_day, b_day = hl_hourly(hl_keys)
    sz = pooled_z(shares)
    gm = monthly_gap(y, u.t0)
    gm.columns = list(u.keys)
    panel = t1_panel(sz, gm)
    panel.to_csv(out / "t1_panel.csv", index=False, float_format="%.7g", lineterminator="\n")
    t1 = t1_fit(panel, True)
    t1_nc = t1_fit(panel, False)
    rt = {k: 4 * c * 1e4 / HORIZON for k, c in COSTS.items()}       # round trip of both legs over 30 days, bp/day
    t1["next_month_carry_level"] = {k: float(panel.gap_next.mean() - rt[k]) for k in COSTS}
    t1["share_by_month"] = panel.groupby("month").s.mean().round(4).to_dict()
    res["T1"], res["T1_no_control"] = t1, t1_nc
    # KHL held sets, cocarry, book-level gauges, allocator forms
    days = book.day.to_numpy()
    hk = held_sets(trades, days, kidx) if len(trades) else {int(d): ([], []) for d in days}
    co_khl = cocarry(y, {d: v[0] for d, v in hk.items()})
    cs_n = np.cumsum(np.vstack([np.zeros((1, n_day.shape[1])), n_day]), axis=0)
    cs_b = np.cumsum(np.vstack([np.zeros((1, b_day.shape[1])), b_day]), axis=0)
    hl_col = {k: j for j, k in enumerate(hl_keys)}
    share_book = []
    for d in days:
        cols = [hl_col[u.keys[c]] for c in hk[int(d)][0] if u.keys[c] in hl_col]
        lo = max(int(d) - HORIZON + 1, 0)
        nn = (cs_n[int(d) + 1, cols] - cs_n[lo, cols]).sum() if cols else 0.0
        bb = (cs_b[int(d) + 1, cols] - cs_b[lo, cols]).sum() if cols else 0.0
        share_book.append(bb / nn if nn > 0 else math.nan)
    r_book = (book.gross / (2 * K)).to_numpy()
    g = pd.DataFrame({"share_held": share_book, "cocarry": [co_khl[int(d)] for d in days],
                      "log_rv30": rolling_var_log(r_book)}, index=book.index)
    for c in list(g.columns):
        g[f"z_{c}"] = expanding_z(g[c].to_numpy())
    alloc = {}
    for gname, m in (("share_held", "M1230"), ("cocarry", "M1231"), ("log_rv30", "M1238")):
        alloc[m] = {k: allocator_slope(g[f"z_{gname}"].to_numpy(), forward_mean(book[f"net_{k}"].to_numpy() * 1e4))
                    for k in COSTS}
    res["allocator_forms_khl"] = alloc
    # T2 on G10 (R630's R275 books and held coins) and on KHL
    d630 = pd.read_csv(R630 / "daily.csv.gz", parse_dates=["date"])
    t630 = pd.read_csv(R630 / "trades.csv.gz")
    t630 = t630[t630.book == "R275"]
    g10 = ["+".join(p) for p in dyn.G10]
    with ProcessPoolExecutor(3) as ex:
        got = list(ex.map(g10_gaps, dyn.G10))
    reads_g10 = []
    co_g10 = {}
    for (name, keys, yy, t0, rd), pair in zip(got, dyn.G10):
        reads_g10 += rd
        dp = d630[d630.pair == name]
        ki = {k: i for i, k in enumerate(keys)}
        hs = held_sets(t630[t630.pair == name], dp.day.to_numpy(), ki, first_venue=pair[0])
        cc = cocarry(yy, {d: v[0] for d, v in hs.items()}, {d: v[1] for d, v in hs.items()})
        co_g10[name] = pd.Series({pd.Timestamp(t0 + d * DAY, unit="ms"): v for d, v in cc.items()})
    co10 = pd.concat(co_g10, axis=1).sort_index().mean(axis=1, skipna=True)
    z2 = pd.Series(expanding_z(co10.to_numpy()), index=co10.index)
    y10 = d630[d630.pair.isin(g10)].groupby("date").R275_net_2x.mean() * 1e4
    res["T2"] = monthly_predict(z2, y10)
    res["T2"]["cocarry_mean"] = float(co10.mean())
    res["T2_khl"] = monthly_predict(g.z_cocarry, book.net_2x * 1e4)
    res["T2_khl"]["cocarry_mean"] = float(g.cocarry.mean())
    # T3 on G10 (R630's published R275 rows) and on KHL
    books10 = {}
    for n in g10:
        b = d630[d630.pair == n].set_index("date").sort_index()
        books10[n] = b.rename(columns={f"R275_{c}": c for c in ("gross", "held", "net_1x", "net_2x", "net_3x")})
    res["T3"] = book_contrast(books10)
    res["T3_khl"] = book_contrast({"khl": book})
    # gate 0
    p = [res["T1"]["p_two"], res["T2"].get("p_two", math.nan), res["T3"]["2x"]["p_two"]]
    adj, rej = holm(np.nan_to_num(p, nan=1.0))
    est = [res["T1"]["slope_bp_day_per_sd"], res["T2"].get("slope_bp_day_per_sd", math.nan), res["T3"]["2x"]["bp_day"]]
    tt = [res["T1"]["t"], res["T2"].get("t", math.nan), res["T3"]["2x"]["t"]]
    want = [-1.0, -1.0, 1.0]
    khl_sign = [True, np.sign(res["T2_khl"].get("slope_bp_day_per_sd", math.nan)) == -1.0,
                np.sign(res["T3_khl"]["2x"]["bp_day"]) == 1.0]
    cash = [True, True, res["T3"]["2x"]["own_managed"] > res["T3"]["bill_bp_day"] and
            res["T3_khl"]["2x"]["own_managed"] > res["T3_khl"]["bill_bp_day"]]
    gate = {}
    for i, name in enumerate(["T1 M1230", "T2 M1231", "T3 M1238"]):
        right = np.sign(est[i]) == want[i]
        ok = bool(rej[i] and right and abs(tt[i]) >= T_MIN and khl_sign[i] and cash[i])
        gate[name] = {"p_two": p[i], "holm_p": float(adj[i]), "estimate": est[i], "t": tt[i],
                      "verdict": "PASS0" if ok else ("NULL0 (REVERSED noted)" if rej[i] and not right else "NULL0")}
    res["gate0"] = gate
    reads = READS + reads_g10
    pd.DataFrame(reads).drop_duplicates("path").to_csv(out / "inputs.csv", index=False, lineterminator="\n")
    res["inputs"] = {"files": len({r["path"] for r in reads}), "max_last_t": max(r["last_t"] or 0 for r in reads)}
    assert res["inputs"]["max_last_t"] < END_MS
    daily = book[["day", "gross", "held", "legs"] + [f"net_{k}" for k in COSTS]].join(g)
    daily.to_csv(out / "daily_khl.csv.gz", float_format="%.7g", lineterminator="\n",
                 compression={"method": "gzip", "mtime": 0})
    trades.to_csv(out / "trades_khl.csv", index=False, float_format="%.7g", lineterminator="\n")
    pd.DataFrame({"cocarry_g10": co10, "z": z2}).to_csv(out / "cocarry_g10.csv.gz", float_format="%.6g",
                                                        lineterminator="\n", compression={"method": "gzip", "mtime": 0})
    (out / "decision.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(json.dumps({"gate0": gate, "khl": res["khl"]}, indent=1, default=str))


# ---------------------------------------------------------------- synthetic dry run
def dry():
    u = dyn.synthetic(nd=400, n=10)
    book, trades = khl_book(u)
    print(f"{len(book)} days, {len(trades)} trades, long venues {trades.long.value_counts().to_dict()}")
    w, defined, man = managed(book)
    print(f"weights defined on {int(defined.sum())} days, mean {w[defined].mean():.3f}")


def main(argv):
    if argv and argv[0] == "run":
        run()
    elif argv and argv[0] == "dry":
        dry()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
