"""Does insider unlock supply predict Kraken's perp discount? R862 hd_hedgedemand_v1 (HEDGEDEMAND unit, 2026-12-23).

Gate-0 descriptive round on seen data, 2026-01-01..2026-09-30 (Kraken and Hyperliquid rows before 2026-10-01 only;
the frozen spec is experiments/hd_hedgedemand_v1/PREREG.md and this script verifies it first):
- funding, positioning and prices: scripts/kraken_who_pays.py::build_panel (KRAKENWHY), unchanged;
- unlock calendar: a DefiLlama emissions snapshot (scripts/fetch_unlocks.py) in data/hedge_demand_20261223/unlocks;
  `documentedData` gives each allocation section's cumulative unlocked tokens per day, `categories` its class;
- venue counts: the contracts and funding rows (t < 2026-10-01) of 14 perp venues in data/allvenue_funding.

Tests T1 (weekly Fama-MacBeth, NW t), T2 (event study around R179's insider cliffs, coin and day fixed effects,
two-way clustered, placebo dates), T3 (the 2026 compression), T4 (short concentration before unlocks), power.

Outputs: docs/reviews/hedge_demand_20261223/*.csv, summary.json; panels in data/hedge_demand_20261223/.

usage: python scripts/hedge_demand.py [--placebos 200] [--cache]
"""
import argparse
import gzip
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import power, prereg, registry  # noqa: E402
import kraken_who_pays as kw  # noqa: E402
import unlock_events as ue  # noqa: E402

PREREG = ROOT / "experiments" / "hd_hedgedemand_v1" / "PREREG.md"
DATA = ROOT / "data" / "hedge_demand_20261223"
SNAP = DATA / "unlocks" / "2026-12-23"
OUT = ROOT / "docs" / "reviews" / "hedge_demand_20261223"
FUND = ROOT / "data" / "allvenue_funding"

DAY_S = 86400
DAY_MS = DAY_S * 1000
START_DAY = kw.START_MS // DAY_MS                    # 2026-01-01
END_DAY = kw.CUT_MS // DAY_MS - 1                    # 2026-09-30
CLASSES = ("insider", "treasury", "community", "other")
CATEGORY_CLASS = {"insiders": "insider", "privateSale": "insider", "noncirculating": "treasury",
                  "publicSale": "community", "airdrop": "community", "farming": "community",
                  "staking": "community", "liquidity": "community"}
HORIZONS = (30, 60, 90)
RECENT = 30
PRE, POST = (-60, -1), (0, 30)
BINS = ((-60, -46), (-45, -31), (-30, -16), (-15, -1), (0, 14), (15, 30))
PLACEBO_GAP = 90
SEED = 20261223
MIN_WEEK_DAYS = 4
MIN_WEEK_COINS = 15
NW_LAG = 13
PERP_VENUES = ("binance", "bitfinex", "bitget", "bybit", "deribit", "dydx", "gate", "hyperliquid", "kraken",
               "kucoin", "lighter", "mexc", "okx", "okx_xperp")
TRIALS = 17


# ---------------------------------------------------------------- unlock windowing
def sections(x):
    """[(class, timestamps in s, cumulative unlocked)] from a DefiLlama emissions file's documentedData."""
    label_class = {}
    for cat, labels in (x.get("categories") or {}).items():
        for lab_ in labels or []:
            label_class.setdefault(lab_, CATEGORY_CLASS.get(cat, "other"))
    out = []
    for s in ((x.get("documentedData") or {}).get("data")) or []:
        pts = sorted((int(p["timestamp"]), float(p.get("unlocked") or 0.0)) for p in s.get("data") or [])
        if pts:
            ts, u = map(np.array, zip(*pts))
            out.append((label_class.get(s.get("label"), "other"), ts.astype(np.int64), u.astype(float)))
    return out


def cum_unlocked(secs, days):
    """Cumulative unlocked tokens per class at the start of each UTC day number: the section's last point with
    timestamp <= day x 86400 (0 before its first point, its last value after it ends); circ = sum of all classes."""
    t = np.asarray(days, np.int64) * DAY_S
    out = {c: np.zeros(len(t)) for c in CLASSES}
    for cls, ts, u in secs:
        i = np.searchsorted(ts, t, side="right") - 1
        out[cls] = out[cls] + np.where(i >= 0, u[np.clip(i, 0, None)], 0.0)
    df = pd.DataFrame(out, index=np.asarray(days))
    df["circ"] = df[list(CLASSES)].sum(axis=1)
    return df


def unlock_windows(secs, days, horizons=HORIZONS, recent=RECENT):
    """Per day t: circ(t); tok_k_H = U_k(t+H) - U_k(t) (tokens unlocking in (t, t+H]); fwd_k_H = 100 tok_k_H /
    circ(t) (% of circulating supply); rec_k = 100 (U_k(t) - U_k(t-recent)) / circ(t-recent)."""
    days = np.asarray(days, np.int64)
    base = cum_unlocked(secs, days)
    circ = base["circ"].to_numpy()
    res = {"circ": circ}
    with np.errstate(divide="ignore", invalid="ignore"):
        for h in horizons:
            fut = cum_unlocked(secs, days + h)
            for c in CLASSES:
                d = fut[c].to_numpy() - base[c].to_numpy()
                res[f"tok_{c}_{h}"] = d
                res[f"fwd_{c}_{h}"] = np.where(circ > 0, 100.0 * d / np.where(circ > 0, circ, 1.0), np.nan)
        past = cum_unlocked(secs, days - recent)
        pc = past["circ"].to_numpy()
        for c in CLASSES:
            d = base[c].to_numpy() - past[c].to_numpy()
            res[f"rec_{c}_{recent}"] = np.where(pc > 0, 100.0 * d / np.where(pc > 0, pc, 1.0), np.nan)
    return pd.DataFrame(res, index=days)


def spaced_events(cliffs, min_frac=ue.MIN_FRAC, spacing=ue.SPACING_DAYS):
    """R179's rule on cliff_days output {day_ms: (tokens, fraction of max supply)}: qualifying days >= min_frac, each
    kept when it is at least `spacing` days after the last kept one. Returns UTC day numbers."""
    kept, last = [], None
    for d in sorted(cliffs):
        if cliffs[d][1] < min_frac:
            continue
        day = d // DAY_MS
        if last is None or day - last >= spacing:
            kept.append(day)
            last = day
    return kept


# ---------------------------------------------------------------- gap arithmetic
def kraken_share(k_sum, gap_sum):
    """Kraken's share of the gap per cell from the cell's sums: k_sum / gap_sum where gap_sum > 0, else NaN."""
    k = np.asarray(k_sum, float)
    g = np.asarray(gap_sum, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(g > 0, k / np.where(g > 0, g, 1.0), np.nan)


def gap_split(k_long_bp, hl_short_bp):
    """Kraken-HL gap of long Kraken / short HL and its two parts, bp/day: (gap, Kraken part, HL part, Kraken share).
    The share is the ratio of sums, sum k_long / sum gap, and is NaN unless sum gap > 0."""
    k = np.asarray(k_long_bp, float)
    h = np.asarray(hl_short_bp, float)
    gap = k + h
    return gap, k, h, float(kraken_share(np.nansum(k), np.nansum(gap)))


# ---------------------------------------------------------------- regressions
def newey_west_se(s, lag):
    """Newey-West (Bartlett) standard error of the mean of a series."""
    s = np.asarray(s, float)
    n = len(s)
    e = s - s.mean()
    lrv = e @ e / n
    for j in range(1, min(lag, n - 1) + 1):
        lrv += 2.0 * (1.0 - j / (lag + 1.0)) * (e[j:] @ e[:-j]) / n
    return math.sqrt(max(lrv, 0.0) / n)


def fm_step(g, y, xs, standardize=True):
    """One cross-section: OLS of y on xs (z-scored within the period when `standardize`) with an intercept.
    Returns (slopes, sd of each x, n, r2) or None when the period is too thin or a regressor is constant."""
    g = g[[y] + list(xs)].replace([np.inf, -np.inf], np.nan).dropna()
    if len(g) < max(MIN_WEEK_COINS, len(xs) + 5):
        return None
    X = g[list(xs)].to_numpy(float)
    sd = X.std(axis=0, ddof=1)
    if np.any(sd == 0):
        return None
    if standardize:
        X = (X - X.mean(axis=0)) / sd
    X = np.column_stack([np.ones(len(g)), X])
    yy = g[y].to_numpy(float)
    b = np.linalg.lstsq(X, yy, rcond=None)[0]
    r = yy - X @ b
    return b[1:], sd, len(g), (1 - r.var() / yy.var()) if yy.var() > 0 else np.nan


def fama_macbeth(df, y, xs, period="week", standardize=True, lag=NW_LAG):
    """Per-period slopes, then for each x: mean slope, plain FM t, NW t (Bartlett, `lag` periods), positive count,
    and the slope per unit of x (mean slope / mean within-period sd, when standardized)."""
    rows = []
    for per, g in df.groupby(period):
        r = fm_step(g, y, xs, standardize)
        if r is None:
            continue
        b, sd, n, r2 = r
        rows.append({"period": per, "n": n, "r2": r2, **{x: b[i] for i, x in enumerate(xs)},
                     **{f"sd_{x}": sd[i] for i, x in enumerate(xs)}})
    betas = pd.DataFrame(rows)
    tab = []
    for x in xs:
        if betas.empty:
            break
        s = betas[x].to_numpy(float)
        t_n = len(s)
        sd = s.std(ddof=1) if t_n > 1 else np.nan
        se_nw = newey_west_se(s, lag) if t_n > 2 else np.nan
        unit = 1.0 / betas[f"sd_{x}"].mean() if standardize else 1.0
        tab.append({"x": x, "coef": s.mean(), "se_nw": se_nw, "t_nw": s.mean() / se_nw if se_nw else np.nan,
                    "t_fm": s.mean() / (sd / math.sqrt(t_n)) if t_n > 1 and sd > 0 else np.nan,
                    "weeks": t_n, "positive": int((s > 0).sum()), "per_unit": s.mean() * unit,
                    "se_unit": se_nw * unit, "mean_n": betas["n"].mean(), "mean_r2": betas["r2"].mean()})
    return pd.DataFrame(tab), betas


def demean2(v, g1, g2, iters=2000, tol=1e-11):
    """Two-way within transformation (integer codes g1, g2) by alternating projections, column by column."""
    v = np.array(v, float, copy=True)
    one = v.ndim == 1
    v = v.reshape(len(v), -1)
    n1, n2 = g1.max() + 1, g2.max() + 1
    c1 = np.bincount(g1, minlength=n1).astype(float)
    c2 = np.bincount(g2, minlength=n2).astype(float)
    c1[c1 == 0] = 1.0
    c2[c2 == 0] = 1.0
    for j in range(v.shape[1]):
        col = v[:, j]
        for _ in range(iters):
            m1 = np.bincount(g1, weights=col, minlength=n1) / c1
            col = col - m1[g1]
            m2 = np.bincount(g2, weights=col, minlength=n2) / c2
            col = col - m2[g2]
            if max(np.abs(m1).max(), np.abs(m2).max()) < tol:
                break
        v[:, j] = col
    return v[:, 0] if one else v


def cluster_vcov(X, u, groups):
    """CR1 cluster-robust covariance of OLS coefficients."""
    n, k = X.shape
    xtx_inv = np.linalg.pinv(X.T @ X)
    sc = pd.DataFrame(X * u[:, None]).groupby(np.asarray(groups)).sum().to_numpy()
    g = sc.shape[0]
    c = g / max(g - 1, 1) * (n - 1) / max(n - k, 1)
    return c * xtx_inv @ (sc.T @ sc) @ xtx_inv


def twoway_vcov(X, u, g_a, g_b):
    """Cameron-Gelbach-Miller two-way clustered covariance V_a + V_b - V_ab, negative eigenvalues set to 0."""
    ab = pd.Series(g_a).astype(str).to_numpy() + "|" + pd.Series(g_b).astype(str).to_numpy()
    V = cluster_vcov(X, u, g_a) + cluster_vcov(X, u, g_b) - cluster_vcov(X, u, ab)
    w, Q = np.linalg.eigh((V + V.T) / 2)
    return Q @ np.diag(np.clip(w, 0, None)) @ Q.T


# ---------------------------------------------------------------- event time
def event_time(days, events, lo=PRE[0], hi=POST[1]):
    """tau = t - D of the nearest event D with lo <= t - D <= hi (ties go to the upcoming event); NaN elsewhere."""
    days = np.asarray(days, float)
    tau = np.full(len(days), np.nan)
    ev = np.asarray(sorted(events), float)
    if len(ev) == 0 or len(days) == 0:
        return tau
    diff = days[:, None] - ev[None, :]
    ok = (diff >= lo) & (diff <= hi)
    dist = np.where(ok, np.abs(diff) + np.where(diff > 0, 0.25, 0.0), np.inf)
    j = np.argmin(dist, axis=1)
    rows = np.arange(len(days))
    has = np.isfinite(dist[rows, j])
    tau[has] = diff[rows, j][has]
    return tau


def placebo_same_coin(rng, coin_days, real, gap=PLACEBO_GAP):
    """One placebo date per real event: uniform over the coin's sample days more than `gap` days from every real
    event of the coin. Empty when there is no such day."""
    cd = np.asarray(coin_days)
    real = np.asarray(real)
    if len(real) == 0 or len(cd) == 0:
        return np.array([], int)
    pool = cd[np.all(np.abs(cd[:, None] - real[None, :]) > gap, axis=1)]
    return rng.choice(pool, size=len(real), replace=True) if len(pool) else np.array([], int)


def placebo_same_date(rng, events, coin_span, gap=PLACEBO_GAP, lo=PRE[0], hi=POST[1]):
    """The real dates moved to random other coins: for each (coin, D), a coin != coin with no real event within
    `gap` days of D whose sample span meets [D + lo, D + hi]. Returns {coin: [days]}."""
    real = {}
    for c, d in events:
        real.setdefault(c, []).append(d)
    coins = sorted(coin_span)
    out = {}
    for c, d in events:
        ok = [k for k in coins if k != c and coin_span[k][0] <= d + hi and coin_span[k][1] >= d + lo
              and all(abs(d - r) > gap for r in real.get(k, []))]
        if ok:
            out.setdefault(ok[rng.integers(len(ok))], []).append(d)
    return out


def event_design(df, events_by_coin, bins=(PRE, POST)):
    """Event-bin dummies for a daily coin panel (columns coin, day) given {coin: [event days]}."""
    tau = np.full(len(df), np.nan)
    for coin, idx in df.groupby("coin").indices.items():
        tau[idx] = event_time(df["day"].to_numpy()[idx], events_by_coin.get(coin, []))
    return np.column_stack([((tau >= a) & (tau <= b)).astype(float) for a, b in bins]), tau


def event_fit(y_dm, X, g_coin, g_day, g_week=None):
    """beta of demeaned y on the two-way demeaned dummies; two-way (coin, week) covariance when g_week is given."""
    Xd = demean2(X, g_coin, g_day)
    b = np.linalg.lstsq(Xd, y_dm, rcond=None)[0]
    if g_week is None:
        return b, None
    u = y_dm - Xd @ b
    return b, twoway_vcov(Xd, u, g_coin, g_week)


# ---------------------------------------------------------------- data assembly
def kraken_base(sym):
    b = sym[3:-3]
    return "BTC" if b == "XBT" else b


def coin_map(snap, uni, last_close, ratio_max=3.0):
    """Kraken coin -> DefiLlama schedule by ticker, with the [1/ratio_max, ratio_max] price check (frozen: 3);
    nearest ratio wins."""
    idx = ue.index_rows(snap)
    cand = []
    for f in sorted((snap / "protocols").glob("*.json.gz")):
        x = ue.load(f)
        sym, price, ms_idx = idx.get(x.get("gecko_id"), (None, None, np.nan))
        if not sym or not sections(x):
            continue
        ms_file = (x.get("supplyMetrics") or {}).get("maxSupply")
        cand.append({"slug": f.name[:-8], "ticker": sym, "index_price": price,
                     "max_supply": float(ms_file) if ms_file else ms_idx})
    cand = pd.DataFrame(cand)
    rows = []
    for r in uni:
        base = kraken_base(r["symbol"])
        c = cand[cand["ticker"] == base].copy()
        row = {"coin": r["symbol"], "base": base, "slug": "", "check": "no_schedule", "ratio": np.nan,
               "candidates": len(c), "max_supply": np.nan}
        close = last_close.get(r["symbol"], np.nan)
        if len(c):
            c["ratio"] = close / pd.to_numeric(c["index_price"], errors="coerce")
            c = c[(c["ratio"] >= 1 / ratio_max) & (c["ratio"] <= ratio_max)]
            if len(c):
                best = c.iloc[np.argmin(np.abs(np.log(c["ratio"].to_numpy())))]
                row.update(slug=best["slug"], check="kept", ratio=best["ratio"], max_supply=best["max_supply"])
            else:
                row["check"] = "price_mismatch"
        rows.append(row)
    return pd.DataFrame(rows)


def venue_weeks(uni):
    """(Binance-style asset, week start day) -> number of perp venues with a contract on the asset and a funding row
    in that week (rows t < 2026-10-01 only)."""
    import csv
    have = {}
    assets = {r["asset"] for r in uni}
    lo_ms = (START_DAY - 7) * DAY_MS
    for v in PERP_VENUES:
        p = FUND / v / "contracts.csv"
        if not p.exists():
            continue
        with open(p) as f:
            syms = [(r["asset"], r["symbol"]) for r in csv.DictReader(f) if r.get("asset") in assets]
        seen = {}
        for a, s in syms:
            fp = FUND / v / "funding" / f"{s}.parquet"
            if not fp.exists():
                continue
            try:
                t = pq.read_table(fp, columns=["t"], filters=[("t", ">=", lo_ms), ("t", "<", kw.CUT_MS)]).column(0)
            except (OSError, KeyError, ValueError):
                continue
            days = np.unique(np.asarray(t, np.int64) // DAY_MS)
            seen.setdefault(a, set()).update((days - (days + 3) % 7).tolist())
        for a, wk in seen.items():
            for w in wk:
                have[(a, w)] = have.get((a, w), 0) + 1
    return have


def daily_vol30(sym):
    """sd of daily Kraken log returns over t-30..t-1 (>= 10 returns), per UTC day number."""
    px = kw.kraken_close(sym, start_ms=(START_DAY - 45) * DAY_MS)
    if len(px) == 0:
        return pd.Series(dtype=float)
    c = px["close"].groupby(level=0).last()
    c = c.reindex(range(int(c.index.min()), int(c.index.max()) + 1))
    r = np.log(c).diff()
    return r.shift(1).rolling(30, min_periods=10).std()


def build(snap=SNAP, ratio_max=3.0):
    pan, kchecks = kw.build_panel()
    pan = pan[(pan["day"] >= START_DAY) & (pan["day"] <= END_DAY)].copy()
    import csv
    with open(kw.ANA / "universe.csv") as f:
        uni = list(csv.DictReader(f))
    last_close = pan.dropna(subset=["close"]).groupby("coin")["close"].last().to_dict()
    cmap = coin_map(snap, uni, last_close, ratio_max)
    kept = cmap[cmap["check"] == "kept"]
    asset = {r["symbol"]: r["asset"] for r in uni}
    vw = venue_weeks(uni)
    days_all, events, cons = [], [], []
    for r in kept.itertuples():
        x = ue.load(snap / "protocols" / f"{r.slug}.json.gz")
        secs = sections(x)
        g = pan[pan["coin"] == r.coin]
        if g.empty:
            continue
        w = unlock_windows(secs, g["day"].to_numpy())
        w["coin"] = r.coin
        w["day"] = w.index
        w["vol30"] = daily_vol30(r.coin).reindex(w.index).to_numpy()
        days_all.append(w.reset_index(drop=True))
        if r.max_supply and np.isfinite(r.max_supply) and r.max_supply > 0:
            cl = ue.cliff_days(x, r.max_supply)
            for d in spaced_events(cl):
                if START_DAY - POST[1] <= d <= END_DAY - PRE[0]:
                    cu = cum_unlocked(secs, [d - 1, d + 1])["insider"].to_numpy()
                    jump = cu[1] - cu[0]                  # points in (start of d-1, start of d+1]
                    tok = cl[d * DAY_MS][0]
                    events.append({"coin": r.coin, "slug": r.slug, "day": d, "tokens": tok,
                                   "frac_max_supply": cl[d * DAY_MS][1],
                                   "pct_circ": 100 * tok / max(cum_unlocked(secs, [d])["circ"].iloc[0], 1e-9),
                                   "documented_jump_ratio": jump / tok if tok else np.nan})
    unl = pd.concat(days_all, ignore_index=True)
    day = pan.merge(unl, on=["coin", "day"], how="left")
    day["kept"] = day["coin"].isin(set(kept["coin"]))
    day["week"] = day["day"] - (day["day"] + 3) % 7
    with np.errstate(divide="ignore", invalid="ignore"):
        day["short_size"] = day["oi_usd"] / day["short_acc"].where(day["short_acc"] > 0)
        day["log_short_size"] = np.log(day["short_size"])
        day["x_fwd90"] = np.log1p(day["fwd_insider_90"].clip(lower=0))
        day["mcap"] = day["circ"] * day["close"]
    day["n_venues"] = [vw.get((asset.get(c), w), np.nan) for c, w in zip(day["coin"], day["week"])]
    return day, cmap, pd.DataFrame(events), kchecks


def weekly(day):
    """Coin-week cells (>= MIN_WEEK_DAYS funding days); unlock variables and vol30 at the cell's first day."""
    d = day[day["kept"]].copy()
    first = d.sort_values("day").drop_duplicates(["coin", "week"], keep="first").set_index(["coin", "week"])
    unl_cols = [c for c in d.columns if c.startswith(("fwd_", "tok_", "rec_"))] + ["circ", "vol30"]
    g = d.groupby(["coin", "week"])
    w = g.agg(days=("day", "size"), k_long_bp=("k_long_bp", "mean"), gap_bp=("gap_bp", "mean"),
              hl_short_bp=("hl_short_bp", "mean"), hl_prem_bp8=("hl_prem_bp8", "mean"), top_net=("top_net", "mean"),
              net_short=("net_short", "mean"), oi_usd=("oi_usd", "mean"), short_acc=("short_acc", "mean"),
              vol_usd=("vol_usd", "mean"), log_age=("log_age", "mean"), n_venues=("n_venues", "first"),
              close_first=("close", "first"), k_sum=("k_long_bp", "sum"), gap_sum=("gap_bp", "sum"))
    w = w.join(first[unl_cols], how="left").reset_index()
    w = w[w["days"] >= MIN_WEEK_DAYS].copy()
    with np.errstate(divide="ignore", invalid="ignore"):
        w["kraken_share"] = kraken_share(w["k_sum"], w["gap_sum"])
        w["log_short_size"] = np.log(w["oi_usd"] / w["short_acc"].where(w["short_acc"] > 0))
        w["log_mcap"] = np.log((w["circ"] * w["close_first"]).where(w["circ"] * w["close_first"] > 0))
        w["log_vol"] = np.log(w["vol_usd"].where(w["vol_usd"] > 0))
        for h in HORIZONS:
            w[f"x_fwd{h}"] = np.log1p(w[f"fwd_insider_{h}"].clip(lower=0))
        w["x_treasury90"] = np.log1p(w["fwd_treasury_90"].clip(lower=0))
        w["x_community90"] = np.log1p(w["fwd_community_90"].clip(lower=0))
        w["x_usd90"] = np.log1p((w["tok_insider_90"] * w["close_first"]).clip(lower=0))
        w["x_rec30"] = np.log1p(w["rec_insider_30"].clip(lower=0))
    return w


# ---------------------------------------------------------------- analyses
CONTROLS = ["log_mcap", "log_vol", "vol30", "hl_prem_bp8", "log_age", "n_venues"]


def t1(w):
    specs = [("primary", "k_long_bp", ["x_fwd90"] + CONTROLS, True),
             ("H30", "k_long_bp", ["x_fwd30"] + CONTROLS, True),
             ("H60", "k_long_bp", ["x_fwd60"] + CONTROLS, True),
             ("raw_pct", "k_long_bp", ["fwd_insider_90"] + CONTROLS, True),
             ("usd", "k_long_bp", ["x_usd90"] + CONTROLS, True),
             ("y_gap", "gap_bp", ["x_fwd90"] + CONTROLS, True),
             ("y_share", "kraken_share", ["x_fwd90"] + CONTROLS, True),
             ("classes", "k_long_bp", ["x_fwd90", "x_treasury90", "x_community90"] + CONTROLS, True),
             ("recent30", "k_long_bp", ["x_fwd90", "x_rec30"] + CONTROLS, True),
             ("positioning", "k_long_bp", ["x_fwd90", "top_net", "log_short_size"] + CONTROLS, True),
             ("alone", "k_long_bp", ["x_fwd90"], True)]
    rows, betas = [], []
    for name, y, xs, std in specs:
        tab, b = fama_macbeth(w, y, xs, "week", std)
        tab.insert(0, "spec", name)
        tab.insert(1, "y", y)
        rows.append(tab)
        b.insert(0, "spec", name)
        betas.append(b)
    return pd.concat(rows, ignore_index=True), pd.concat(betas, ignore_index=True)


def codes(s):
    return pd.factorize(s)[0]


def t2(day, events, n_placebo, seed=SEED):
    d = day[day["kept"]].dropna(subset=["k_long_bp"]).reset_index(drop=True)
    gc, gd, gw = codes(d["coin"]), codes(d["day"]), codes(d["week"])
    ev = {}
    for r in events.itertuples():
        ev.setdefault(r.coin, []).append(r.day)
    out = {}
    res = []
    for yname in ["k_long_bp", "gap_bp", "log_short_size", "top_net"]:
        m = d[yname].replace([np.inf, -np.inf], np.nan).notna().to_numpy()
        dd = d[m].reset_index(drop=True)
        c1, c2, c3 = codes(dd["coin"]), codes(dd["day"]), codes(dd["week"])
        y_dm = demean2(dd[yname].to_numpy(float), c1, c2)
        for bins_name, bins in [("two", (PRE, POST)), ("bins15", BINS)]:
            X, tau = event_design(dd, ev, bins)
            b, V = event_fit(y_dm, X, c1, c2, c3)
            se = np.sqrt(np.diag(V))
            for i, (a, z) in enumerate(bins):
                res.append({"y": yname, "design": bins_name, "bin": f"{a}..{z}", "beta": b[i], "se": se[i],
                            "t": b[i] / se[i] if se[i] > 0 else np.nan, "coin_days": int(X[:, i].sum())})
            if bins_name == "two":
                diff = np.array([-1.0, 1.0])
                sd = float(np.sqrt(diff @ V @ diff))
                out[yname] = {"beta_pre": b[0], "se_pre": se[0], "t_pre": b[0] / se[0], "beta_post": b[1],
                              "se_post": se[1], "t_post": b[1] / se[1], "post_minus_pre": b[1] - b[0],
                              "se_diff": sd, "t_diff": (b[1] - b[0]) / sd, "n": len(dd),
                              "events_in_window": int(len({(c, e) for c, es in ev.items() for e in es})),
                              "pre_days": int(X[:, 0].sum()), "post_days": int(X[:, 1].sum())}
    # placebos on the primary outcome
    rng = np.random.default_rng(seed)
    y_dm = demean2(d["k_long_bp"].to_numpy(float), gc, gd)
    coin_days = d.groupby("coin")["day"].apply(lambda s: s.to_numpy()).to_dict()
    span = {c: (int(v.min()), int(v.max())) for c, v in coin_days.items()}
    pairs = [(c, e) for c, es in ev.items() for e in es]
    pl = []
    for kind in ("same_coin", "same_date"):
        for _ in range(n_placebo):
            if kind == "same_coin":
                pe = {c: placebo_same_coin(rng, coin_days.get(c, []), es).tolist() for c, es in ev.items()}
            else:
                pe = placebo_same_date(rng, pairs, span)
            X, _ = event_design(d, pe, (PRE, POST))
            if X[:, 0].sum() == 0:
                continue
            b, _ = event_fit(y_dm, X, gc, gd)
            pl.append({"kind": kind, "beta_pre": b[0], "beta_post": b[1]})
    pl = pd.DataFrame(pl)
    for kind in ("same_coin", "same_date"):
        s = pl.loc[pl["kind"] == kind, "beta_pre"].to_numpy() if len(pl) else np.array([])
        out["k_long_bp"][f"placebo_p_{kind}"] = float((1 + np.sum(s >= out["k_long_bp"]["beta_pre"])) / (len(s) + 1))
        out["k_long_bp"][f"placebo_sd_{kind}"] = float(s.std(ddof=1)) if len(s) > 1 else np.nan
        out["k_long_bp"][f"placebo_n_{kind}"] = int(len(s))
    # T2b: continuous daily exposure, coin and day fixed effects
    m = d["x_fwd90"].notna().to_numpy()
    dd = d[m].reset_index(drop=True)
    c1, c2, c3 = codes(dd["coin"]), codes(dd["day"]), codes(dd["week"])
    yv = demean2(dd["k_long_bp"].to_numpy(float), c1, c2)
    xv = demean2(dd[["x_fwd90"]].to_numpy(float), c1, c2)
    b = np.linalg.lstsq(xv, yv, rcond=None)[0]
    V = twoway_vcov(xv, yv - xv @ b, c1, c3)
    out["t2b"] = {"beta": float(b[0]), "se": float(math.sqrt(V[0, 0])), "t": float(b[0] / math.sqrt(V[0, 0])),
                  "n": len(dd), "sd_x_within": float(xv[:, 0].std())}
    return out, pd.DataFrame(res), pl


def t3(day, fm_tab, t2b):
    """Held proxy (KRAKENWHY held_flags on all coins), monthly: actual k_long and the kept coins' exposure."""
    h = kw.held_flags(day.drop(columns=[c for c in ["held", "rank", "trail"] if c in day.columns]))
    h = h[h["held"]].copy()
    h["month"] = pd.to_datetime(h["day"] * DAY_S, unit="s", utc=True).dt.strftime("%Y-%m")
    mon = h.groupby("month").agg(k_long_bp=("k_long_bp", "mean"), gap_bp=("gap_bp", "mean"),
                                 coin_days=("coin", "size"), kept_share=("kept", "mean"))
    mon["x_held_kept"] = h[h["kept"]].groupby("month")["x_fwd90"].mean()
    mon["fwd90_held_kept"] = h[h["kept"]].groupby("month")["fwd_insider_90"].mean()
    prim = fm_tab[(fm_tab["spec"] == "primary") & (fm_tab["x"] == "x_fwd90")].iloc[0]
    jan, sep = mon.loc["2026-01"], mon.loc["2026-09"]
    dx = sep["x_held_kept"] - jan["x_held_kept"]
    actual = sep["k_long_bp"] - jan["k_long_bp"]
    pred = prim["per_unit"] * dx
    se = abs(prim["se_unit"] * dx)
    pred_w = t2b["beta"] * dx
    res = {"actual_change": actual, "dx_held": dx, "pred_fm": pred, "pred_fm_ci90": [pred - 1.645 * se, pred + 1.645 * se],
           "explained_share_fm": pred / actual if actual else np.nan, "pred_within": pred_w,
           "pred_within_ci90": [pred_w - 1.645 * abs(t2b["se"] * dx), pred_w + 1.645 * abs(t2b["se"] * dx)],
           "explained_share_within": pred_w / actual if actual else np.nan}
    lo, hi = sorted(res["pred_fm_ci90"])
    same_sign = np.sign(pred) == np.sign(actual)
    res["verdict"] = ("EXPLAINS" if same_sign and abs(pred) >= 0.5 * abs(actual) and (lo > 0 or hi < 0)
                      else "DOES_NOT_EXPLAIN")
    # dispersion: coin-month sd of k_long vs sd of the fitted unlock term, kept coins
    k = day[day["kept"]].copy()
    k["month"] = pd.to_datetime(k["day"] * DAY_S, unit="s", utc=True).dt.strftime("%Y-%m")
    cm = k.groupby(["month", "coin"]).agg(k_long_bp=("k_long_bp", "mean"), x=("x_fwd90", "mean")).reset_index()
    disp = cm.groupby("month").agg(sd_k_long=("k_long_bp", "std"), sd_x=("x", "std"), coins=("coin", "size"))
    disp["sd_fitted_unlock"] = abs(prim["per_unit"]) * disp["sd_x"]
    return res, mon.reset_index(), disp.reset_index()


def verdict_h1(row):
    if row["coef"] > 0 and row["t_nw"] >= 2.0:
        return "SUPPORTED"
    if row["coef"] < 0 and row["t_nw"] <= -2.0:
        return "REVERSED"
    return "NOT_SUPPORTED"


def verdict_h2(k):
    if (k["beta_pre"] > 0 and k["t_pre"] >= 2.0 and k["t_diff"] <= -1.645
            and k["placebo_p_same_coin"] <= 0.05 and k["placebo_p_same_date"] <= 0.05):
        return "SUPPORTED"
    if k["beta_pre"] < 0 and k["t_pre"] <= -2.0:
        return "REVERSED"
    return "NOT_SUPPORTED"


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.integer):
        return int(o)
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--placebos", type=int, default=200)
    ap.add_argument("--cache", action="store_true", help="reuse a temporary pickle of the built panels")
    ap.add_argument("--ratio-max", type=float, default=3.0,
                    help="sensitivity only (decides nothing): widen the frozen [1/3, 3] price check; outputs go to "
                         "docs/reviews/hedge_demand_20261223/sens_ratio<x>/ and no panel is written")
    a = ap.parse_args()
    sha = prereg.verify(PREREG)
    sens = a.ratio_max != 3.0
    out = OUT / f"sens_ratio{a.ratio_max:g}" if sens else OUT
    out.mkdir(parents=True, exist_ok=True)
    cache = DATA / f"_cache_build_{a.ratio_max:g}.pkl"                      # temporary; deleted when the run completes
    if a.cache and cache.exists():
        day, cmap, events, kchecks = pd.read_pickle(cache)
    else:
        day, cmap, events, kchecks = build(ratio_max=a.ratio_max)
        if a.cache:
            pd.to_pickle((day, cmap, events, kchecks), cache)
    w = weekly(day)
    fm_tab, fm_betas = t1(w)
    t2out, es, pl = t2(day, events, a.placebos)
    t3res, held_mon, disp = t3(day, fm_tab, t2out["t2b"])
    prim = fm_tab[(fm_tab["spec"] == "primary") & (fm_tab["x"] == "x_fwd90")].iloc[0]
    k = t2out["k_long_bp"]
    ls = t2out["log_short_size"]
    pw = {"t1_mde_per_sd": power.mde(prim["se_nw"], 1), "t1_mde_per_unit": power.mde(prim["se_unit"], 1),
          "t2_mde_pre": power.mde(k["se_pre"], 1), "t2b_mde": power.mde(t2out["t2b"]["se"], 1),
          "t1_power_at_1bp_per_sd": power.power(1.0, prim["se_nw"], 1),
          "t2_power_at_2bp": power.power(2.0, k["se_pre"], 1)}
    verdicts = {"H1": verdict_h1(prim), "H2": verdict_h2(k), "H3": t3res["verdict"],
                "H4": ("SUPPORTED" if ls["beta_pre"] > 0 and ls["t_pre"] >= 2.0 else
                       "REVERSED" if ls["beta_pre"] < 0 and ls["t_pre"] <= -2.0 else "NOT_SUPPORTED")}
    verdicts["registry"] = "PARTIAL" if verdicts["H1"] == verdicts["H2"] == "SUPPORTED" else "NULL"
    ci = lambda b, s, z: [b - z * s, b + z * s]  # noqa: E731
    summary = {
        "prereg_sha256": sha, "trials": TRIALS,
        "program_trials_before": sum(int(r["trials"]) for r in registry.rows(ROOT / "registry" / "rounds.csv")
                                     if r["trials"] and r["id"] != "R862"),   # the program sum without this round
        "coins": {"universe": int(len(cmap)), "kept": int((cmap["check"] == "kept").sum()),
                  "no_schedule": int((cmap["check"] == "no_schedule").sum()),
                  "price_mismatch": int((cmap["check"] == "price_mismatch").sum())},
        "events": {"n": int(len(events)), "coins": int(events["coin"].nunique()) if len(events) else 0,
                   "median_pct_circ": float(events["pct_circ"].median()) if len(events) else None,
                   "documented_jump_ratio_median": float(events["documented_jump_ratio"].median()) if len(events) else None},
        "cells": {"coin_weeks": int(len(w)), "weeks": int(w["week"].nunique()),
                  "kept_coin_days": int(day["kept"].sum())},
        "t1_primary": {**prim.to_dict(), "ci90_per_sd": ci(prim["coef"], prim["se_nw"], 1.645),
                       "ci95_per_sd": ci(prim["coef"], prim["se_nw"], 1.96),
                       "ci90_per_unit": ci(prim["per_unit"], prim["se_unit"], 1.645)},
        "t2": {**t2out, "ci90_pre": ci(k["beta_pre"], k["se_pre"], 1.645), "ci95_pre": ci(k["beta_pre"], k["se_pre"], 1.96),
               "ci90_post": ci(k["beta_post"], k["se_post"], 1.645)},
        "t3": t3res, "power": pw, "verdicts": verdicts, "kraken_panel_checks": kchecks,
    }
    (out / "summary.json").write_text(json.dumps(_clean(summary), indent=1))
    fm_tab.to_csv(out / "fm.csv", index=False, float_format="%.6g")
    fm_betas.to_csv(out / "fm_betas.csv", index=False, float_format="%.6g")
    es.to_csv(out / "event_study.csv", index=False, float_format="%.6g")
    pl.to_csv(out / "placebo.csv", index=False, float_format="%.6g")
    held_mon.to_csv(out / "compression_held.csv", index=False, float_format="%.6g")
    disp.to_csv(out / "dispersion.csv", index=False, float_format="%.6g")
    cmap.to_csv(out / "coin_map.csv", index=False, float_format="%.6g")
    events.assign(date=pd.to_datetime(events["day"] * DAY_S, unit="s").dt.strftime("%Y-%m-%d")).to_csv(
        out / "events.csv", index=False, float_format="%.6g")
    if not sens:
        DATA.mkdir(parents=True, exist_ok=True)
        w.to_csv(DATA / "panel_week.csv.gz", index=False, float_format="%.8g")
        cols = ["coin", "day", "week", "kept", "k_long_bp", "hl_short_bp", "gap_bp", "hl_prem_bp8", "top_net",
                "net_short", "oi_usd", "short_acc", "long_acc", "vol_usd", "close", "log_age", "n_venues", "vol30",
                "circ", "x_fwd90"] + [c for c in day.columns if c.startswith(("fwd_", "rec_"))]
        day[cols].to_csv(DATA / "panel_day.csv.gz", index=False, float_format="%.8g")
    if cache.exists():
        cache.unlink()
    print(json.dumps(_clean({"verdicts": verdicts, "t1": summary["t1_primary"], "t2": k, "t2b": t2out["t2b"],
                             "t3": t3res, "power": pw, "coins": summary["coins"], "events": summary["events"]}),
                     indent=1))


if __name__ == "__main__":
    main()
