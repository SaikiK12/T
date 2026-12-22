"""Who pays Kraken's perp longs? Positioning against funding on seen history (KRAKENWHY unit, 2026-12-22).

Descriptive study on 2026-01-01..2026-09-30 (seen data; nothing at or after 2026-10-01 is read):
- Kraken Futures public analytics (data/kraken_analytics_20261222, scripts/fetch_kraken_analytics.py): daily
  open interest, long/short account counts, the top-20% accounts' counts and OI, buy/sell taker volume (CVD),
  liquidation volume; hourly long/short counts for a daily-mean robustness check.
- Funding from data/allvenue_funding (read-only, pyarrow filter t < 2026-10-01): Kraken PF_ hourly settlements
  (rate > 0 means longs pay; no interest term) and Hyperliquid main-dex hourly settlements (floor 0.01%/8h).
  Kraken daily close (kraken/bars) prices OI and volume in USD.

Per coin and day:
  k_long_bp     Kraken funding paid to longs, bp/day of notional = -1e4 * sum of the day's Kraken rates
  hl_short_bp   Hyperliquid funding paid to shorts, bp/day = +1e4 * sum of the day's HL rates
  gap_bp        k_long_bp + hl_short_bp, the pre-cost carry of long Kraken / short Hyperliquid
  hl_floor      share of HL hours paying exactly the floor (premium inside the clamp band, so not identified)
  hl_prem_bp8   HL premium per 8 h, identified outside the band (8r -/+ 0.05%), imputed 1 bp inside it
  net_short     (short - long) / (short + long) accounts, end-of-day bucket; net_short_h the mean of the hourly ones
  top_net       the same among the top-20% accounts; top_oi_share their share of OI
  oi_usd, log_oi_vol, ofi, liq_rate, log_vol, log_age, long_acc (see build_panel)

Outputs docs/reviews/kraken_who_pays_20261222/: monthly.csv (coin-month means), fm.csv, leadlag.csv, shrink.csv,
market_month.csv, filter.csv, checks.json, summary.json.

usage: python scripts/kraken_who_pays.py [--out DIR]
"""
import argparse
import csv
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
from lab import power  # noqa: E402

ANA = ROOT / "data" / "kraken_analytics_20261222"
FUND = ROOT / "data" / "allvenue_funding"
OUT = ROOT / "docs" / "reviews" / "kraken_who_pays_20261222"

DAY_S = 86400
DAY_MS = DAY_S * 1000
CUT_MS = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp()) * 1000
START_MS = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp()) * 1000
HL_FLOOR_8H = 1e-4
HL_CLAMP = 5e-4
MIN_SETTLE = 20          # hourly settlements needed for a funding day
MIN_DAYS_MONTH = 15      # coin-days needed for a coin-month
CASH_BP = 1.13
BAR_BP = 1.52


# ---------------------------------------------------------------- arithmetic
def net_short_share(long_count, short_count):
    """(short - long) / (short + long); NaN when there are no accounts."""
    lo = np.asarray(long_count, float)
    sh = np.asarray(short_count, float)
    tot = lo + sh
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(tot > 0, (sh - lo) / np.where(tot > 0, tot, 1.0), np.nan)


def hl_premium_8h(rate_hour):
    """Hyperliquid premium per 8 h from an hourly settled rate r = (P + clamp(I - P, +-c)) / 8.

    Outside the band the rate identifies P (8r - c below the floor, 8r + c above it); inside it the rate is the floor
    and P is only known to lie in [I - c, I + c], so it is imputed at the band's centre I. Returns (P, at_floor)."""
    r8 = 8.0 * np.asarray(rate_hour, float)
    below = r8 < HL_FLOOR_8H - 1e-9
    above = r8 > HL_FLOOR_8H + 1e-9
    p = np.where(below, r8 - HL_CLAMP, np.where(above, r8 + HL_CLAMP, HL_FLOOR_8H))
    return p, ~(below | above)


# ---------------------------------------------------------------- regressions
def ols_cluster(y, X, groups):
    """OLS with a cluster-robust (by `groups`) covariance, CR1 small-sample factor. Returns b, V, resid."""
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    n, k = X.shape
    xtx_inv = np.linalg.pinv(X.T @ X)
    b = xtx_inv @ X.T @ y
    u = y - X @ b
    scores = pd.DataFrame(X * u[:, None]).groupby(np.asarray(groups)).sum().to_numpy()
    g = scores.shape[0]
    meat = scores.T @ scores
    c = g / max(g - 1, 1) * (n - 1) / max(n - k, 1)
    return b, c * xtx_inv @ meat @ xtx_inv, u


def demean(df, cols, by, iters=200, tol=1e-10):
    """Within transformation by one key or, with a list of keys, by alternating projections (unbalanced two-way)."""
    keys = [by] if isinstance(by, str) else list(by)
    out = df[cols].astype(float).copy()
    for _ in range(iters if len(keys) > 1 else 1):
        before = out.to_numpy().copy()
        for k in keys:
            out = out - out.groupby(df[k]).transform("mean")
        if len(keys) == 1 or np.nanmax(np.abs(out.to_numpy() - before)) < tol:
            break
    return out


def fama_macbeth(df, y, xs, period, min_n=None, standardize=True):
    """Cross-sectional OLS of y on xs (with intercept) in each period, regressors z-scored within the period when
    `standardize`; returns (table, betas): the time-series mean of each slope, its sd, t = mean / (sd / sqrt(T)),
    the count of positive slopes, and the per-period slopes."""
    rows = []
    min_n = min_n or len(xs) + 5
    for per, g in df.groupby(period):
        g = g[[y] + xs].replace([np.inf, -np.inf], np.nan).dropna()
        if len(g) < min_n:
            continue
        X = g[xs].to_numpy(float)
        if standardize:
            sd = X.std(axis=0, ddof=1)
            if np.any(sd == 0):
                continue
            X = (X - X.mean(axis=0)) / sd
        X = np.column_stack([np.ones(len(g)), X])
        yy = g[y].to_numpy(float)
        b = np.linalg.lstsq(X, yy, rcond=None)[0]
        resid = yy - X @ b
        r2 = 1 - resid.var() / yy.var() if yy.var() > 0 else np.nan
        rows.append({"period": per, "n": len(g), "r2": r2, **{x: b[i + 1] for i, x in enumerate(xs)}})
    betas = pd.DataFrame(rows)
    tab = []
    for x in xs:
        if betas.empty:
            break
        s = betas[x].to_numpy(float)
        t_n = len(s)
        sd = s.std(ddof=1) if t_n > 1 else np.nan
        t = s.mean() / (sd / math.sqrt(t_n)) if t_n > 1 and sd > 0 else np.nan
        tab.append({"x": x, "coef": s.mean(), "sd": sd, "t": t, "months": t_n, "positive": int((s > 0).sum()),
                    "mean_n": betas["n"].mean(), "mean_r2": betas["r2"].mean()})
    return pd.DataFrame(tab), betas


def wald(b, V, idx):
    bb = b[idx]
    vv = V[np.ix_(idx, idx)]
    stat = float(bb @ np.linalg.pinv(vv) @ bb)
    return stat, float(stats.chi2.sf(stat, len(idx)))


# ---------------------------------------------------------------- loading
def _json(path):
    return json.loads(Path(path).read_text())


def analytics_daily(sym, ana=ANA):
    """One coin's daily analytics frame indexed by day number (UTC days since epoch)."""
    d = ana / "daily"
    frames = []
    oi = _json(d / "open-interest" / f"{sym}.json")
    if oi["timestamp"]:
        frames.append(pd.DataFrame({"oi": [float(v[3]) for v in oi["data"]]},
                                   index=np.array(oi["timestamp"]) // DAY_S))
    ls = _json(d / "long-short-info" / f"{sym}.json")
    if ls["timestamp"]:
        frames.append(pd.DataFrame({"long_acc": ls["data"]["longCount"], "short_acc": ls["data"]["shortCount"]},
                                   index=np.array(ls["timestamp"]) // DAY_S))
    tt = _json(d / "top-traders" / f"{sym}.json")
    if tt["timestamp"]:
        t20 = tt["data"]["top20Percent"]
        frames.append(pd.DataFrame({"top_long": t20["longCount"], "top_short": t20["shortCount"],
                                    "top_oi": [float(v) for v in t20["openInterest"]]},
                                   index=np.array(tt["timestamp"]) // DAY_S))
    cv = _json(d / "cvd" / f"{sym}.json")
    if cv["timestamp"]:
        frames.append(pd.DataFrame({"buy": [float(v) for v in cv["data"]["buy_volume"]],
                                    "sell": [float(v) for v in cv["data"]["sell_volume"]]},
                                   index=np.array(cv["timestamp"]) // DAY_S))
    lq = _json(d / "liquidation-volume" / f"{sym}.json")
    if lq["timestamp"]:
        frames.append(pd.DataFrame({"liq": [float(v) for v in lq["data"]]}, index=np.array(lq["timestamp"]) // DAY_S))
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, axis=1)
    hp = ana / "hourly" / "long-short-info" / f"{sym}.json"
    if hp.exists():
        h = _json(hp)
        if h["timestamp"]:
            ns = net_short_share(h["data"]["longCount"], h["data"]["shortCount"])
            hs = pd.Series(ns, index=np.array(h["timestamp"]) // DAY_S)
            out["net_short_h"] = hs.groupby(level=0).mean()
            last = pd.Series(ns, index=np.array(h["timestamp"])).groupby(np.array(h["timestamp"]) // DAY_S).last()
            out["net_short_hlast"] = last
    return out


def funding_daily(path, start_ms=START_MS, cut_ms=CUT_MS):
    """Daily sum and count of hourly settlements, rows t < cut only (filter applied at read time)."""
    t = pq.read_table(path, columns=["t", "rate"], filters=[("t", ">=", start_ms), ("t", "<", cut_ms)]).to_pandas()
    if t.empty:
        return t
    t["day"] = t["t"] // DAY_MS
    return t


def kraken_close(sym, start_ms=START_MS, cut_ms=CUT_MS):
    p = FUND / "kraken" / "bars" / f"{sym}.parquet"
    if not p.exists():
        return pd.Series(dtype=float)
    b = pq.read_table(p, columns=["t", "close", "volume"],
                      filters=[("t", ">=", start_ms), ("t", "<", cut_ms)]).to_pandas()
    b["day"] = b["t"] // DAY_MS
    return b.set_index("day")[["close", "volume"]]


def hl_map():
    with open(FUND / "hyperliquid" / "contracts.csv") as f:
        return {r["asset"]: r["symbol"] for r in csv.DictReader(f) if not r["dex"]}


def build_panel(ana=ANA):
    with open(ana / "universe.csv") as f:
        uni = list(csv.DictReader(f))
    hl = hl_map()
    frames, checks = [], {"volume_vs_bars": [], "daily_vs_hourly_last": [0, 0]}
    for r in uni:
        sym = r["symbol"]
        a = analytics_daily(sym, ana)
        kp = FUND / "kraken" / "funding" / f"{sym}.parquet"
        hp = FUND / "hyperliquid" / "funding" / f"{hl.get(r['asset'], '')}.parquet"
        if a.empty or not kp.exists() or not hp.exists():
            continue
        k = funding_daily(kp)
        h = funding_daily(hp)
        if k.empty or h.empty:
            continue
        kd = k.groupby("day")["rate"].agg(["sum", "count"])
        p, floor = hl_premium_8h(h["rate"].to_numpy())
        h = h.assign(prem=p, floor=floor.astype(float))
        hd = h.groupby("day").agg(hsum=("rate", "sum"), hcount=("rate", "count"), prem=("prem", "mean"),
                                  floor=("floor", "mean"))
        f = pd.DataFrame({"k_long_bp": -1e4 * kd["sum"], "k_n": kd["count"]}).join(
            pd.DataFrame({"hl_short_bp": 1e4 * hd["hsum"], "h_n": hd["hcount"], "hl_prem_bp8": 1e4 * hd["prem"],
                          "hl_floor": hd["floor"]}), how="inner")
        f = f[(f["k_n"] >= MIN_SETTLE) & (f["h_n"] >= MIN_SETTLE)]
        px = kraken_close(sym)
        df = f.join(a, how="inner").join(px, how="left")
        if df.empty:
            continue
        df["coin"] = sym
        df["day"] = df.index.astype(int)
        df["listed_day"] = int(r["listed_ms"]) // DAY_MS
        frames.append(df.reset_index(drop=True))
        vol_c = df["buy"] + df["sell"]
        ok = (df["volume"] > 0) & (vol_c > 0)
        if ok.any():
            checks["volume_vs_bars"].append(float(np.median(vol_c[ok] / df.loc[ok, "volume"])))
        if "net_short_hlast" in df:
            ns_d = net_short_share(df["long_acc"], df["short_acc"])
            m = ~np.isnan(ns_d) & df["net_short_hlast"].notna().to_numpy()
            checks["daily_vs_hourly_last"][0] += int(np.sum(np.abs(ns_d[m] - df["net_short_hlast"].to_numpy()[m]) < 1e-12))
            checks["daily_vs_hourly_last"][1] += int(m.sum())
    pan = pd.concat(frames, ignore_index=True)
    pan["gap_bp"] = pan["k_long_bp"] + pan["hl_short_bp"]
    pan["net_short"] = net_short_share(pan["long_acc"], pan["short_acc"])
    pan["top_net"] = net_short_share(pan["top_long"], pan["top_short"])
    pan["accounts"] = pan["long_acc"] + pan["short_acc"]
    with np.errstate(divide="ignore", invalid="ignore"):
        pan["top_oi_share"] = pan["top_oi"] / pan["oi"]
        pan["vol_c"] = pan["buy"] + pan["sell"]
        pan["oi_usd"] = pan["oi"] * pan["close"]
        pan["vol_usd"] = pan["vol_c"] * pan["close"]
        pan["log_oi"] = np.log(pan["oi_usd"].where(pan["oi_usd"] > 0))
        pan["log_oi_c"] = np.log(pan["oi"].where(pan["oi"] > 0))
        pan["log_vol"] = np.log(pan["vol_usd"].where(pan["vol_usd"] > 0))
        pan["log_oi_vol"] = np.log((pan["oi"] / pan["vol_c"]).where((pan["oi"] > 0) & (pan["vol_c"] > 0)))
        pan["ofi"] = (pan["buy"] - pan["sell"]) / pan["vol_c"].where(pan["vol_c"] > 0)
        pan["liq_rate"] = pan["liq"] / pan["oi"].where(pan["oi"] > 0)
        pan["log_long"] = np.log(pan["long_acc"].where(pan["long_acc"] > 0))
    pan["age"] = (pan["day"] - pan["listed_day"]).where(pan["day"] >= pan["listed_day"])
    pan["log_age"] = np.log1p(pan["age"])
    pan["month"] = pd.to_datetime(pan["day"] * DAY_S, unit="s", utc=True).dt.strftime("%Y-%m")
    pan["mnum"] = (pan["day"] - START_MS // DAY_MS) / 30.4375
    return pan.sort_values(["coin", "day"]).reset_index(drop=True), checks


def monthly(pan):
    g = pan.groupby(["coin", "month"])
    m = g.agg(days=("day", "size"), k_long_bp=("k_long_bp", "mean"), gap_bp=("gap_bp", "mean"),
              hl_short_bp=("hl_short_bp", "mean"), hl_floor=("hl_floor", "mean"), hl_prem_bp8=("hl_prem_bp8", "mean"),
              net_short=("net_short", "mean"), net_short_h=("net_short_h", "mean"), top_net=("top_net", "mean"),
              top_oi_share=("top_oi_share", "mean"), oi=("oi", "mean"), vol_c=("vol_c", "mean"),
              oi_usd=("oi_usd", "mean"), vol_usd=("vol_usd", "mean"), flow=("buy", "sum"), sell=("sell", "sum"),
              liq=("liq", "sum"), oi_sum=("oi", "sum"), age=("age", "mean"), long_acc=("long_acc", "mean"),
              accounts=("accounts", "mean")).reset_index()
    m["ofi"] = (m["flow"] - m["sell"]) / (m["flow"] + m["sell"])
    m["liq_rate"] = m["liq"] / m["oi_sum"]
    with np.errstate(divide="ignore", invalid="ignore"):
        m["log_oi"] = np.log(m["oi_usd"].where(m["oi_usd"] > 0))
        m["log_vol"] = np.log(m["vol_usd"].where(m["vol_usd"] > 0))
        m["log_oi_vol"] = np.log((m["oi"] / m["vol_c"]).where((m["oi"] > 0) & (m["vol_c"] > 0)))
    m["log_age"] = np.log1p(m["age"])
    m = m.drop(columns=["flow", "sell", "liq", "oi_sum"])
    return m[m["days"] >= MIN_DAYS_MONTH].reset_index(drop=True)


# ---------------------------------------------------------------- analyses
FULL = ["net_short", "top_net", "log_oi_vol", "ofi", "liq_rate", "log_vol", "log_age"]


def cross_section(m):
    rows, betas = [], []
    for y in ["k_long_bp", "gap_bp"]:
        for spec, xs in [("net_short", ["net_short"]), ("top_net", ["top_net"]), ("both", ["net_short", "top_net"]),
                         ("concentration", ["top_oi_share"]), ("ofi", ["ofi"]),
                         ("full", FULL), ("full_hourly", ["net_short_h"] + FULL[1:])]:
            tab, b = fama_macbeth(m, y, xs, "month")
            for _, r in tab.iterrows():
                rows.append({"y": y, "spec": spec, **r.to_dict()})
            b = b.assign(y=y, spec=spec)
            betas.append(b)
    return pd.DataFrame(rows), pd.concat(betas, ignore_index=True)


def _lags(pan, cols, lags):
    """Calendar-day lags within coin (missing days stay missing)."""
    full = []
    for coin, g in pan.groupby("coin"):
        g = g.set_index("day").reindex(range(int(g["day"].min()), int(g["day"].max()) + 1))
        g["coin"] = coin
        for c in cols:
            g[f"d_{c}"] = g[c].diff()
            for k in range(1, lags + 1):
                g[f"d_{c}_l{k}"] = g[f"d_{c}"].shift(k)
        full.append(g.reset_index().rename(columns={"index": "day"}))
    return pd.concat(full, ignore_index=True)


def lead_lag(pan, ys=("k_long_bp", "gap_bp"), xs=("net_short", "top_net", "log_oi", "log_long"), lags=7):
    """Pooled Granger test in daily changes: d(dep)_t on d(cause)_{t-1..t-7}, d(dep)_{t-1..t-7} and the Kraken
    log-price change d(logpx)_{t..t-7} as a control, coin fixed effects, covariance clustered by day."""
    pan = pan.assign(logpx=np.log(pan["close"].where(pan["close"] > 0)))
    L = _lags(pan, list(ys) + list(xs) + ["logpx"], lags)
    L["d_logpx_l0"] = L["d_logpx"]
    ctrl = [f"d_logpx_l{k}" for k in range(0, lags + 1)]
    rows = []
    for y in ys:
        for x in xs:
            for direction, dep, cause in [("x_leads_y", y, x), ("y_leads_x", x, y)]:
                regs = [f"d_{cause}_l{k}" for k in range(1, lags + 1)] + [f"d_{dep}_l{k}" for k in range(1, lags + 1)]
                regs += ctrl
                d = L[["coin", "day", f"d_{dep}"] + regs].replace([np.inf, -np.inf], np.nan).dropna()
                if len(d) < 200:
                    continue
                dm = demean(d, [f"d_{dep}"] + regs, "coin")
                b, V, _ = ols_cluster(dm[f"d_{dep}"].to_numpy(), dm[regs].to_numpy(), d["day"].to_numpy())
                idx = list(range(lags))
                w, p = wald(b, V, idx)
                ssum = float(np.sum(b[idx]))
                ones = np.zeros(len(b))
                ones[idx] = 1
                se_sum = float(math.sqrt(ones @ V @ ones))
                c0 = float(np.corrcoef(L[f"d_{y}"].where(L[f"d_{x}"].notna()).dropna(),
                                       L[f"d_{x}"].where(L[f"d_{y}"].notna()).dropna())[0, 1])
                rows.append({"y": y, "x": x, "direction": direction, "n": len(d), "days": d["day"].nunique(),
                             "wald": w, "p": p, "sum_coef": ssum, "t_sum": ssum / se_sum if se_sum > 0 else np.nan,
                             "lag1": b[0], "t_lag1": b[0] / math.sqrt(V[0, 0]), "corr_contemp": c0})
    return pd.DataFrame(rows)


def shrinkage(pan):
    rows = []
    base = pan[["coin", "day", "mnum", "gap_bp", "k_long_bp", "log_oi", "log_oi_c", "log_long", "net_short",
                "top_net"]].replace([np.inf, -np.inf], np.nan).dropna()
    for y in ["gap_bp", "k_long_bp"]:
        for spec, xs, fe in [("trend", ["mnum"], "coin"),
                             ("trend+oi", ["mnum", "log_oi"], "coin"),
                             ("trend+oi_contracts", ["mnum", "log_oi_c"], "coin"),
                             ("trend+long_acc", ["mnum", "log_long"], "coin"),
                             ("trend+oi+long_acc+net_short", ["mnum", "log_oi", "log_long", "net_short"], "coin"),
                             ("twoway_oi", ["log_oi"], ["coin", "day"]),
                             ("twoway_oi_contracts", ["log_oi_c"], ["coin", "day"]),
                             ("twoway_long_acc", ["log_long"], ["coin", "day"]),
                             ("twoway_net_short", ["net_short"], ["coin", "day"])]:
            dm = demean(base, [y] + xs, fe)
            b, V, _ = ols_cluster(dm[y].to_numpy(), dm[xs].to_numpy(), base["day"].to_numpy())
            mean_y = float(base[y].mean())
            for i, x in enumerate(xs):
                se = math.sqrt(V[i, i])
                rows.append({"y": y, "spec": spec, "x": x, "coef": b[i], "se": se, "t": b[i] / se,
                             "elasticity_at_mean": b[i] / mean_y if x.startswith("log_") else np.nan,
                             "mean_y": mean_y, "n": len(base), "days": base["day"].nunique()})
    return pd.DataFrame(rows)


def held_flags(pan, lookback=14, thresh_bp=1.37, slots=20, min_obs=10):
    """A proxy of the carry's selection (not R275's exact rule): on day t hold the `slots` coins with the highest
    trailing mean gap over days t-lookback..t-1 (at least `min_obs` days), when that mean exceeds `thresh_bp`
    (5%/yr). Uses only days before t."""
    tr = []
    for coin, g in pan.groupby("coin"):
        g = g.set_index("day").reindex(range(int(g["day"].min()), int(g["day"].max()) + 1))
        t = g["gap_bp"].shift(1).rolling(lookback, min_periods=min_obs).mean()
        tr.append(pd.DataFrame({"coin": coin, "day": t.index, "trail": t.to_numpy(),
                                "net_short_l1": g["net_short"].shift(1).to_numpy(),
                                "top_net_l1": g["top_net"].shift(1).to_numpy()}))
    tr = pd.concat(tr, ignore_index=True)
    p = pan.merge(tr, on=["coin", "day"], how="left")
    p["rank"] = p[p["trail"] > thresh_bp].groupby("day")["trail"].rank(ascending=False, method="first")
    p["held"] = p["rank"] <= slots
    return p


def held_book(pan):
    p = held_flags(pan)
    h = p[p["held"]].copy()
    tot = pan.groupby("day").agg(all_long=("long_acc", "sum"), all_short=("short_acc", "sum"),
                                 all_oi=("oi_usd", "sum"))
    day = h.groupby("day").agg(gap_bp=("gap_bp", "mean"), k_long_bp=("k_long_bp", "mean"),
                               net_short=("net_short", "mean"), top_net=("top_net", "mean"),
                               long_acc=("long_acc", "sum"), short_acc=("short_acc", "sum"), oi_usd=("oi_usd", "sum"),
                               coins=("coin", "size")).join(tot)
    day["month"] = pd.to_datetime(day.index * DAY_S, unit="s", utc=True).strftime("%Y-%m")
    mon = day.groupby("month").mean(numeric_only=True).reset_index()
    rows = []
    base = h[["coin", "day", "mnum", "gap_bp", "k_long_bp", "log_oi", "log_oi_c", "log_long", "net_short",
              "top_net"]].replace([np.inf, -np.inf], np.nan).dropna()
    for y in ["gap_bp", "k_long_bp"]:
        for spec, xs in [("trend", ["mnum"]), ("trend+oi", ["mnum", "log_oi"]), ("trend+oi_contracts", ["mnum", "log_oi_c"]),
                         ("trend+long_acc", ["mnum", "log_long"]), ("trend+net_short", ["mnum", "net_short"]),
                         ("trend+all", ["mnum", "log_oi", "log_long", "net_short", "top_net"]),
                         ("oi_only", ["log_oi"]), ("long_acc_only", ["log_long"])]:
            dm = demean(base, [y] + xs, "coin")
            b, V, _ = ols_cluster(dm[y].to_numpy(), dm[xs].to_numpy(), base["day"].to_numpy())
            mean_y = float(base[y].mean())
            for i, x in enumerate(xs):
                se = math.sqrt(V[i, i])
                rows.append({"y": y, "spec": spec, "x": x, "coef": b[i], "se": se, "t": b[i] / se,
                             "elasticity_at_mean": b[i] / mean_y if x.startswith("log_") else np.nan,
                             "mean_y": mean_y, "n": len(base), "days": base["day"].nunique()})
    # market-wide long-side growth against the held gap, daily series, NW-free OLS slope on 30-day changes
    d30 = day[["gap_bp", "all_long", "all_oi", "long_acc", "oi_usd"]].copy()
    d30["log_all_long"] = np.log(d30["all_long"])
    d30["log_all_oi"] = np.log(d30["all_oi"])
    agg = {"corr_daily_gap_vs_log_all_long": float(d30[["gap_bp", "log_all_long"]].corr().iloc[0, 1]),
           "corr_daily_gap_vs_log_all_oi": float(d30[["gap_bp", "log_all_oi"]].corr().iloc[0, 1]),
           "corr_month_gap_vs_all_long": float(mon[["gap_bp", "all_long"]].corr().iloc[0, 1]),
           "corr_month_gap_vs_all_oi": float(mon[["gap_bp", "all_oi"]].corr().iloc[0, 1]),
           "held_mean_gap": float(day["gap_bp"].mean()), "held_days": int(len(day))}
    return p, day, mon, pd.DataFrame(rows), agg


def held_sort(p, var):
    """Among the coins held on day t, the realized gap of those above the day's median of `var` (known at the end
    of day t-1) minus those below; returns the daily difference series and the two legs' means."""
    h = p[p["held"]].dropna(subset=[var])
    h = h[h.groupby("day")["coin"].transform("size") >= 4]
    h = h.assign(hi=h.groupby("day")[var].transform(lambda s: s > s.median()))
    d = h.groupby(["day", "hi"])["gap_bp"].mean().unstack().dropna()
    return (d[True] - d[False]).rename(f"hi_minus_lo_{var}"), float(d[True].mean()), float(d[False].mean())


def convergence(m):
    """Coin-level H2 test: change from Q1 (Jan-Mar) to Q3 (Jul-Sep) 2026 of the coin's mean funding to longs (and
    gap) against the change in its log OI (USD and contracts), log long accounts and net-short share. OLS with HC1
    errors, on all coins and on the coins at a Q1 discount (mean Kraken funding to longs > 0)."""
    q = m.assign(q=m["month"].map(lambda s: "Q1" if s <= "2026-03" else ("Q3" if s >= "2026-07" else None)))
    q = q.dropna(subset=["q"])
    agg = q.groupby(["coin", "q"]).agg(k_long_bp=("k_long_bp", "mean"), gap_bp=("gap_bp", "mean"),
                                       oi_usd=("oi_usd", "mean"), oi=("oi", "mean"), long_acc=("long_acc", "mean"),
                                       net_short=("net_short", "mean")).unstack("q").dropna()
    d = pd.DataFrame({"q1_k_long": agg[("k_long_bp", "Q1")], "q1_gap": agg[("gap_bp", "Q1")],
                      "d_k_long": agg[("k_long_bp", "Q3")] - agg[("k_long_bp", "Q1")],
                      "d_gap": agg[("gap_bp", "Q3")] - agg[("gap_bp", "Q1")],
                      "d_log_oi": np.log(agg[("oi_usd", "Q3")] / agg[("oi_usd", "Q1")]),
                      "d_log_oi_c": np.log(agg[("oi", "Q3")] / agg[("oi", "Q1")]),
                      "d_log_long": np.log(agg[("long_acc", "Q3")] / agg[("long_acc", "Q1")]),
                      "d_net_short": agg[("net_short", "Q3")] - agg[("net_short", "Q1")]})
    d = d.replace([np.inf, -np.inf], np.nan).dropna()
    rows = []
    for sample, s in [("all", d), ("q1_discount", d[d["q1_k_long"] > 0])]:
        for y in ["d_k_long", "d_gap"]:
            for xs in [["d_log_oi"], ["d_log_oi_c"], ["d_log_long"], ["d_net_short"],
                       ["d_log_oi", "d_log_long", "d_net_short"]]:
                X = np.column_stack([np.ones(len(s)), s[xs].to_numpy(float)])
                b, V, _ = ols_cluster(s[y].to_numpy(float), X, np.arange(len(s)))
                for i, x in enumerate(xs):
                    rows.append({"sample": sample, "y": y, "xs": "+".join(xs), "x": x, "coef": b[i + 1],
                                 "t": b[i + 1] / math.sqrt(V[i + 1, i + 1]), "n": len(s),
                                 "mean_y": float(s[y].mean()), "mean_x": float(s[x].mean())})
    return pd.DataFrame(rows), d


def winsorized_fm(m, p=0.05):
    w = m.copy()
    for y in ["k_long_bp", "gap_bp"]:
        lo = w.groupby("month")[y].transform(lambda s: s.quantile(p))
        hi = w.groupby("month")[y].transform(lambda s: s.quantile(1 - p))
        w[y] = w[y].clip(lo, hi)
    rows = []
    for y in ["k_long_bp", "gap_bp"]:
        for spec, xs in [("net_short", ["net_short"]), ("top_net", ["top_net"]), ("full", FULL)]:
            tab, _ = fama_macbeth(w, y, xs, "month")
            for _, r in tab.iterrows():
                rows.append({"y": y, "spec": spec + "_wins5", **r.to_dict()})
    return pd.DataFrame(rows)


def market_month(pan):
    g = pan.groupby("month")
    return g.agg(coins=("coin", "nunique"), gap_bp=("gap_bp", "mean"), k_long_bp=("k_long_bp", "mean"),
                 hl_short_bp=("hl_short_bp", "mean"), hl_floor=("hl_floor", "mean"),
                 net_short=("net_short", "mean"), top_net=("top_net", "mean"),
                 long_acc=("long_acc", "sum"), short_acc=("short_acc", "sum"), oi_usd=("oi_usd", "sum"),
                 vol_usd=("vol_usd", "sum")).assign(
        long_acc=lambda d: d["long_acc"] / g["day"].nunique(), short_acc=lambda d: d["short_acc"] / g["day"].nunique(),
        oi_usd=lambda d: d["oi_usd"] / g["day"].nunique(), vol_usd=lambda d: d["vol_usd"] / g["day"].nunique()
    ).reset_index()


def filter_test(pan, m):
    """Does last month's positioning predict this month's gap beyond last month's gap? FM over months, plus a sort
    among coins the carry would hold (last month's gap > 0): high vs low net-short half, daily difference series."""
    mm = m.sort_values(["coin", "month"]).copy()
    mm["mi"] = pd.PeriodIndex(mm["month"], freq="M").astype(int)
    prev = mm[["coin", "mi", "gap_bp", "net_short", "top_net", "k_long_bp"]].copy()
    prev["mi"] += 1
    j = mm.merge(prev, on=["coin", "mi"], suffixes=("", "_prev"))
    rows = []
    for spec, xs in [("gap_prev", ["gap_bp_prev"]), ("gap_prev+net_short_prev", ["gap_bp_prev", "net_short_prev"]),
                     ("gap_prev+top_net_prev", ["gap_bp_prev", "top_net_prev"]),
                     ("gap_prev+both", ["gap_bp_prev", "net_short_prev", "top_net_prev"])]:
        tab, _ = fama_macbeth(j, "gap_bp", xs, "month")
        for _, r in tab.iterrows():
            rows.append({"spec": spec, **r.to_dict()})
    fm = pd.DataFrame(rows)
    # sort: within last-month-gap>0 coins, split at the month's median of last month's net_short
    hold = j[j["gap_bp_prev"] > 0].copy()
    hold["hi"] = hold.groupby("month")["net_short_prev"].transform(lambda s: s > s.median())
    lab = hold[["coin", "month", "hi"]]
    d = pan.merge(lab, on=["coin", "month"])
    daily = d.groupby(["day", "hi"])["gap_bp"].mean().unstack()
    daily = daily.dropna()
    diff = (daily[True] - daily[False]).rename("hi_minus_lo")
    allhold = d.groupby("day")["gap_bp"].mean()
    hi = daily[True]
    return fm, diff, hi, allhold, j


def power_for(diff):
    x = diff.to_numpy(float)
    mu, sd = float(x.mean()), float(x.std(ddof=1))
    phi = float(power.acf(x, 1)[0]) if len(x) > 3 else 0.0
    deff = power.ar1_design_effect(max(phi, 0.0))
    out = {"days": len(x), "mean": mu, "sd": sd, "phi": phi, "deff": deff,
           "t_insample": mu / (sd * math.sqrt(deff / len(x))) if sd > 0 else np.nan}
    for lab_, eff in [("at_insample", mu), ("at_half", mu / 2)]:
        out[f"n80_{lab_}"] = power.sample_size(abs(eff), sd, deff=deff, alpha=0.05, target=0.8) if eff else np.nan
        out[f"power_180d_{lab_}"] = power.power(abs(eff), sd, 180, deff=deff, alpha=0.05)
    out["mde_180d"] = power.mde(sd, 180, deff=deff, alpha=0.05, target=0.8)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pan, checks = build_panel()
    assert pan["day"].max() * DAY_MS < CUT_MS
    m = monthly(pan)
    m.to_csv(out / "monthly.csv", index=False, float_format="%.6g")
    fm, betas = cross_section(m)
    fm.to_csv(out / "fm.csv", index=False, float_format="%.6g")
    betas.to_csv(out / "fm_betas.csv", index=False, float_format="%.6g")
    ll = lead_lag(pan)
    ll.to_csv(out / "leadlag.csv", index=False, float_format="%.6g")
    sh = shrinkage(pan)
    sh.to_csv(out / "shrink.csv", index=False, float_format="%.6g")
    mk = market_month(pan)
    mk.to_csv(out / "market_month.csv", index=False, float_format="%.6g")
    ffm, diff, hi, allhold, _ = filter_test(pan, m)
    ffm.to_csv(out / "filter.csv", index=False, float_format="%.6g")
    pw = power_for(diff)
    p, hday, hmon, hsh, hagg = held_book(pan)
    hmon.to_csv(out / "held_month.csv", index=False, float_format="%.6g")
    hsh.to_csv(out / "held_shrink.csv", index=False, float_format="%.6g")
    sorts = {}
    for var in ["net_short_l1", "top_net_l1"]:
        dser, mhi, mlo = held_sort(p, var)
        sorts[var] = {"hi_mean": mhi, "lo_mean": mlo, **power_for(dser)}
    conv, conv_d = convergence(m)
    conv.to_csv(out / "convergence.csv", index=False, float_format="%.6g")
    winsorized_fm(m).to_csv(out / "fm_winsorized.csv", index=False, float_format="%.6g")
    cs_sd = m.groupby("month")["gap_bp"].std().rename("cs_sd_gap")
    cs_sd.reset_index().to_csv(out / "cs_dispersion.csv", index=False, float_format="%.6g")
    vb = np.array(checks["volume_vs_bars"])
    checks_out = {"coins": int(pan["coin"].nunique()), "coin_days": int(len(pan)),
                  "first_day": str(pd.to_datetime(pan["day"].min() * DAY_S, unit="s").date()),
                  "last_day": str(pd.to_datetime(pan["day"].max() * DAY_S, unit="s").date()),
                  "volume_ratio_analytics_over_bars_median": float(np.median(vb)) if len(vb) else None,
                  "volume_ratio_within_1pct_coins": int(np.sum(np.abs(vb - 1) < 0.01)), "volume_coins": len(vb),
                  "daily_equals_last_hourly": checks["daily_vs_hourly_last"],
                  "corr_net_short_daily_vs_hourly_mean": float(pan[["net_short", "net_short_h"]].corr().iloc[0, 1])}
    (out / "checks.json").write_text(json.dumps(checks_out, indent=1))
    summary = {"checks": checks_out, "power_filter": pw, "held_sorts": sorts, "held_agg": hagg,
               "cs_sd_gap_by_month": cs_sd.round(3).to_dict(),
               "filter_book": {"hold_mean_gap": float(allhold.mean()), "hi_half_mean_gap": float(hi.mean()),
                               "hi_minus_lo_mean": float(diff.mean()), "days": int(len(diff))},
               "means": {"k_long_bp": float(pan["k_long_bp"].mean()), "gap_bp": float(pan["gap_bp"].mean()),
                         "net_short": float(pan["net_short"].mean()), "top_net": float(pan["top_net"].mean()),
                         "hl_floor": float(pan["hl_floor"].mean())}}
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
    pd.set_option("display.width", 200)
    print(json.dumps(checks_out, indent=1))
    print(mk.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(fm[fm["x"].isin(["net_short", "top_net", "net_short_h"]) | (fm["spec"] == "full")].to_string(
        index=False, float_format=lambda v: f"{v:.3g}"))
    print(ll.to_string(index=False, float_format=lambda v: f"{v:.3g}"))
    print(sh.to_string(index=False, float_format=lambda v: f"{v:.3g}"))
    print(ffm.to_string(index=False, float_format=lambda v: f"{v:.3g}"))
    print(json.dumps(summary["power_filter"], indent=1), json.dumps(summary["filter_book"], indent=1))
    print(hmon.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
    print(hsh.to_string(index=False, float_format=lambda v: f"{v:.3g}"))
    print(json.dumps({"held_sorts": sorts, "held_agg": hagg, "cs_sd": summary["cs_sd_gap_by_month"]}, indent=1,
                     default=float))
    print(conv.to_string(index=False, float_format=lambda v: f"{v:.3g}"))
    print(pd.read_csv(out / "fm_winsorized.csv").to_string(index=False, float_format=lambda v: f"{v:.3g}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
