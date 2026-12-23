"""x_stakehedge_v1 (R893): do stakers' hedges set Kraken's funding discount? (STAKEHEDGE unit, 2026-12-23)

Hypothesis H-STAKE: holders who stake a coin and short its perp to remove price risk accept paying funding up to
their staking yield; if they short on Kraken (where Kraken Earn holds the stake) and not on Hyperliquid (no staking
product), Kraken-minus-HL funding on stakeable coins sits below that of other coins.

Data (all rows before 2026-10-01, filtered at read time):
- data/allvenue_funding/panel_funding_hourly.parquet: pyarrow filters hour in [2026-01-01, 2026-10-01), venues
  kraken / hyperliquid (main dex: symbol without ':') / others for P5, guard == "pass" (identity guard).
  rate_per_hour > 0 means longs pay; a day's funding = sum of its 24 hourly rows (8h venues spread each
  settlement over its hours), kept when >= 20 rows.
- data/hedge_demand_20261223/panel_day.csv.gz (R862 / KRAKENWHY build_panel, same cut): Kraken OI and volume in
  USD, listing age, accounts by side, R862's unlock pressure x_fwd90 (kept coins).
- data/stake_hedge_20261223/staking_snapshots.csv (scripts/stake_hedge_fetch.py): Kraken's posted staking rates
  from monthly Wayback snapshots of kraken.com/features/staking (2025-10..2026-09).
- data/stake_hedge_20261223/defillama/: native LST yields (P2), points before 2026-10-01 only.

Units: D = Kraken-minus-HL funding paid by longs, bp/day of notional = 1e4 * (sum Kraken - sum HL). CARRY_KHL's
long-Kraken / short-HL leg earns -D (KRAKENWHY's gap_bp). s = Kraken staking reward, bp/day = APR % * 100 / 365.
Full pass-through of the staking yield into Kraken's discount is dD/ds = -1.

usage: python scripts/run_x_stakehedge.py table|power|run
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg  # noqa: E402
import kraken_who_pays as kw  # noqa: E402

LANE = ROOT / "experiments" / "x_stakehedge_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
FUND = ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet"
HD = ROOT / "data" / "hedge_demand_20261223" / "panel_day.csv.gz"
UNI = ROOT / "data" / "kraken_analytics_20261222" / "universe.csv"
STK = ROOT / "data" / "stake_hedge_20261223"

DAY_MS = 86_400_000
START_MS = 1_767_225_600_000          # 2026-01-01 00:00 UTC
CUT_MS = 1_790_812_800_000            # 2026-10-01 00:00 UTC, never read at or after
MONTHS = [f"2026-{m:02d}" for m in range(1, 10)]
MIN_ROWS = 20                          # hourly rows needed for a funding day
MIN_DAYS = 15                          # days needed for a coin-month
HL_NATIVE = {"HYPEUSDT"}
P5_VENUES = ("binance", "okx", "bitget", "kucoin", "gate", "dydx", "lighter")
P5_EARN = {"binance", "okx", "bitget", "kucoin", "gate"}
N_PERM = 2000
SEED = 20261223
EVENT_WIN = 60
N_PLACEBO = 500
TRIALS = 33                            # P1 2 + robustness 7 + P2 1 + P3 1 + events 13 + P4 2 + P5 7
DISC_BP = 1.37                         # 5%/yr: a coin-month is a "discount" month when D < -1.37 bp/day


def bp_day(apr_pct):
    """% per year -> bp per day of notional (1% / yr = 100 bp / 365 d)."""
    return np.asarray(apr_pct, float) * 100.0 / 365.0


# ---------------------------------------------------------------- data
def daily_funding(venues, start_ms=START_MS, cut_ms=CUT_MS):
    """Per asset, venue and UTC day: 1e4 * sum of hourly rates (bp/day, paid by longs) and the row count.
    Filters at read time: hour in [start, cut), guard == pass; Hyperliquid main dex only. One venue at a time."""
    out = []
    for v in venues:
        t = pq.read_table(FUND, columns=["asset", "symbol", "hour", "rate_per_hour"],
                          filters=[("hour", ">=", start_ms), ("hour", "<", cut_ms), ("venue", "=", v),
                                   ("guard", "=", "pass")]).to_pandas()
        if t.empty:
            continue
        assert t["hour"].max() < cut_ms
        if v == "hyperliquid":
            t = t[~t["symbol"].str.contains(":")]
        t["day"] = t["hour"] // DAY_MS
        g = t.groupby(["asset", "symbol", "day"])["rate_per_hour"].agg(["sum", "count"]).reset_index()
        # one symbol per asset: the one with most rows (e.g. OKX USDT vs USDC swaps)
        keep = g.groupby(["asset", "symbol"])["count"].sum().reset_index()
        keep = keep.sort_values("count", ascending=False).drop_duplicates("asset")
        g = g.merge(keep[["asset", "symbol"]], on=["asset", "symbol"])
        g = g[g["count"] >= MIN_ROWS]
        g["f_bp"] = 1e4 * g["sum"]
        g["venue"] = v
        out.append(g[["venue", "asset", "symbol", "day", "f_bp", "count"]])
    return pd.concat(out, ignore_index=True)


def month_of(day):
    return pd.to_datetime(np.asarray(day) * 86400, unit="s", utc=True).strftime("%Y-%m")


def gap_daily(fd, venue="kraken"):
    """D_i,d = venue minus Hyperliquid, bp/day."""
    a = fd[fd["venue"] == venue][["asset", "symbol", "day", "f_bp"]].rename(columns={"f_bp": "v_bp"})
    h = fd[fd["venue"] == "hyperliquid"][["asset", "day", "f_bp"]].rename(columns={"f_bp": "hl_bp"})
    d = a.merge(h, on=["asset", "day"])
    d["D"] = d["v_bp"] - d["hl_bp"]
    d["month"] = month_of(d["day"])
    return d


def coin_month(d):
    m = d.groupby(["asset", "month"]).agg(D=("D", "mean"), v_bp=("v_bp", "mean"), hl_bp=("hl_bp", "mean"),
                                         days=("day", "size")).reset_index()
    return m[m["days"] >= MIN_DAYS].reset_index(drop=True)


def staking_table(path=STK / "staking_snapshots.csv"):
    """Kraken's posted staking rate per asset and month 2026-01..09 (the month's own snapshot).

    rate = mid of (low, high); best = max(flexible, bonded) -> s_best (primary), flexible -> s_flex (robustness),
    bp/day. A coin is stakeable in month m when month m's snapshot lists it with a staking rate. Snapshots come from
    different crawler countries (US, CA, IN, LT): a coin missing from month m but listed in m-1 and m+1 carries
    month m-1's rates (geo artifact, flagged `filled`)."""
    s = pd.read_csv(path)
    s = s[(s["staking_type"] == "staking") & s["query"].isin(["staking_only", "v2_all"])].copy()
    s["month"] = s["date"].str[:7]
    s["flex"] = (s["flex_low"] + s["flex_high"]) / 2
    s["bond"] = (s["bonded_low"] + s["bonded_high"]) / 2
    s["best"] = s[["flex", "bond"]].max(axis=1)
    s = s.groupby(["shortcode", "month"]).agg(flex=("flex", "max"), bond=("bond", "max"), best=("best", "max"),
                                             snapshot=("snapshot", "first"), country=("country", "first"))
    s = s.reset_index()
    s = s[s["month"].isin(MONTHS)]
    rows = []
    for code, g in s.groupby("shortcode"):
        g = g.set_index("month")
        for i, m in enumerate(MONTHS):
            if m in g.index:
                r = g.loc[m]
                rows.append({"shortcode": code, "month": m, "flex_pct": r["flex"], "bond_pct": r["bond"],
                             "best_pct": r["best"], "filled": False})
            elif 0 < i < len(MONTHS) - 1 and MONTHS[i - 1] in g.index and MONTHS[i + 1] in g.index:
                r = g.loc[MONTHS[i - 1]]
                rows.append({"shortcode": code, "month": m, "flex_pct": r["flex"], "bond_pct": r["bond"],
                             "best_pct": r["best"], "filled": True})
    t = pd.DataFrame(rows)
    t["asset"] = t["shortcode"] + "USDT"
    t["s_best"] = bp_day(t["best_pct"])
    t["s_flex"] = bp_day(t["flex_pct"].fillna(0.0))
    return t


def controls():
    """Coin-month controls from R862's panel_day (KRAKENWHY build_panel): log mean OI and volume in USD, log age,
    unlock pressure x_fwd90 (0 with a no-data dummy where R862 kept no unlock map), log(long/short accounts) =
    log(average short size / average long size) for P4."""
    p = pd.read_csv(HD, usecols=["coin", "day", "kept", "oi_usd", "vol_usd", "log_age", "x_fwd90", "long_acc",
                                 "short_acc"])
    assert p["day"].max() * DAY_MS < CUT_MS
    with open(UNI) as f:
        sym2asset = {r["symbol"]: r["asset"] for r in csv.DictReader(f)}
    p["asset"] = p["coin"].map(sym2asset)
    p["month"] = month_of(p["day"])
    with np.errstate(divide="ignore", invalid="ignore"):
        p["lsr"] = np.log(p["long_acc"] / p["short_acc"]).replace([np.inf, -np.inf], np.nan)
    m = p.groupby(["asset", "month"]).agg(oi=("oi_usd", "mean"), vol=("vol_usd", "mean"), log_age=("log_age", "mean"),
                                         unlock=("x_fwd90", "mean"), kept=("kept", "max"),
                                         lsr=("lsr", "mean")).reset_index()
    m["log_oi"] = np.log(m["oi"].where(m["oi"] > 0))
    m["log_vol"] = np.log(m["vol"].where(m["vol"] > 0))
    m["no_unlock"] = (~m["kept"].astype(bool)).astype(float)
    m["unlock"] = m["unlock"].where(m["kept"].astype(bool), 0.0).fillna(0.0)
    return m[["asset", "month", "log_oi", "log_vol", "log_age", "unlock", "no_unlock", "lsr"]]


def panel(fd, stk, venue="kraken"):
    m = coin_month(gap_daily(fd, venue)).merge(controls(), on=["asset", "month"], how="inner")
    m = m.merge(stk[["asset", "month", "s_best", "s_flex", "best_pct"]], on=["asset", "month"], how="left")
    m["staked"] = m["s_best"].notna().astype(float)
    m[["s_best", "s_flex"]] = m[["s_best", "s_flex"]].fillna(0.0)
    m["hl_native"] = m["asset"].isin(HL_NATIVE).astype(float)
    return m.dropna(subset=["D", "log_oi", "log_vol", "log_age"]).reset_index(drop=True)


CTRL = ["log_oi", "log_vol", "log_age", "unlock", "no_unlock", "hl_native"]


# ---------------------------------------------------------------- estimators
def pooled(m, y, xs, fe="month", cluster="asset"):
    """OLS of y on xs + fixed effects (dummies), coin-clustered CR1 covariance. Returns {x: (b, se, t)}, n, clusters."""
    X = m[xs].to_numpy(float)
    for col in ([fe] if isinstance(fe, str) else list(fe)):
        dm = pd.get_dummies(m[col], drop_first=True, dtype=float).to_numpy()
        X = np.column_stack([X, dm])
    X = np.column_stack([np.ones(len(m)), X])
    b, V, _ = kw.ols_cluster(m[y].to_numpy(float), X, m[cluster].to_numpy())
    se = np.sqrt(np.diag(V))
    return {x: (float(b[i + 1]), float(se[i + 1]), float(b[i + 1] / se[i + 1])) for i, x in enumerate(xs)}, \
        int(len(m)), int(m[cluster].nunique())


def within(m, y, xs):
    """Coin and month fixed effects by alternating projections, coin-clustered CR1."""
    dm = kw.demean(m, [y] + xs, ["asset", "month"])
    X = dm[xs].to_numpy(float)
    n, k = X.shape
    b, V, _ = kw.ols_cluster(dm[y].to_numpy(float), X, m["asset"].to_numpy())
    g = m["asset"].nunique()
    n_fe = g + m["month"].nunique() - 1
    V = V * (n - k) / max(n - k - n_fe, 1)          # absorbed fixed effects count against the df
    se = np.sqrt(np.diag(V))
    return {x: (float(b[i]), float(se[i]), float(b[i] / se[i])) for i, x in enumerate(xs)}


def coin_perm(m, y, x, ctrl, n=N_PERM, seed=SEED):
    """Randomization p (one-sided, slope < 0): permute coins' whole staking paths across coins (months kept),
    refit the pooled spec, share of permuted slopes <= the actual one."""
    rng = np.random.default_rng(seed)
    coins = m["asset"].unique()
    path = m.pivot_table(index="asset", columns="month", values=x, aggfunc="first")
    actual = pooled(m, y, [x] + ctrl)[0][x][0]
    draws = []
    for _ in range(n):
        perm = dict(zip(coins, rng.permutation(coins)))
        mm = m.copy()
        mm[x] = [path.at[perm[a], mo] if mo in path.columns and not np.isnan(path.at[perm[a], mo]) else 0.0
                 for a, mo in zip(mm["asset"], mm["month"])]
        draws.append(pooled(mm, y, [x] + ctrl)[0][x][0])
    draws = np.array(draws)
    return float(actual), float((np.sum(draws <= actual) + 1) / (n + 1)), float(draws.std())


# ---------------------------------------------------------------- power
def power():
    fd = daily_funding(["kraken", "hyperliquid"])
    stk = staking_table()
    m = panel(fd, stk)
    z = stats.norm.ppf(0.95) + stats.norm.ppf(0.80)
    # outcome-only residual dispersion: coin means of D after the controls (no staking variable anywhere)
    cm = m.groupby("asset")[["D", "s_best", "s_flex", "staked"] + CTRL].mean()
    Xc = np.column_stack([np.ones(len(cm)), cm[CTRL].to_numpy(float)])
    bc = np.linalg.lstsq(Xc, cm["D"].to_numpy(float), rcond=None)[0]
    res_c = cm["D"].to_numpy(float) - Xc @ bc
    sd_res_coin = float(res_c.std(ddof=len(CTRL) + 1))
    sd_raw_coin = float(cm["D"].std(ddof=1))
    # regressor-only dispersion (residual on the controls, as the slope uses it)
    bx = np.linalg.lstsq(Xc, cm["s_best"].to_numpy(float), rcond=None)[0]
    sx_res = float((cm["s_best"].to_numpy(float) - Xc @ bx).std(ddof=1))
    n_coin = len(cm)
    mde_coin = z * sd_res_coin / (sx_res * math.sqrt(n_coin))
    # optimistic bound: coin-months independent after month means
    dm = m[["D", "s_best"]] - m.groupby("month")[["D", "s_best"]].transform("mean")
    mde_cm = z * float(dm["D"].std(ddof=1)) / (float(dm["s_best"].std(ddof=1)) * math.sqrt(len(m)))
    # coin-level persistence of the gap (share of coin-month variance that is between coins)
    between = float(m.groupby("asset")["D"].transform("mean").var() / m["D"].var())
    per_month_sd = m.groupby("month")["D"].std().round(2).to_dict()
    within_sd = float((m["D"] - m.groupby("asset")["D"].transform("mean")
                       - m.groupby("month")["D"].transform("mean") + m["D"].mean()).std(ddof=1))
    chg = m.sort_values(["asset", "month"]).groupby("asset")["s_best"].diff().abs()
    n_chg_coins = int(m.loc[chg > 0.25, "asset"].nunique())
    sd_ds = float(chg[chg > 0].std()) if (chg > 0).any() else float("nan")
    out = {"coins": n_coin, "coin_months": int(len(m)), "months": int(m["month"].nunique()),
           "staked_coins": int(cm.index[cm["staked"] > 0].nunique()),
           "staked_coin_list": sorted(cm.index[cm["staked"] > 0]),
           "sd_D_coin_raw": sd_raw_coin, "sd_D_coin_resid_controls": sd_res_coin,
           "sd_s_coin_resid_controls_bp": sx_res, "mean_s_staked_bp": float(cm.loc[cm["staked"] > 0, "s_best"].mean()),
           "mde80_slope_coin_level": mde_coin, "mde80_slope_coin_months_independent": mde_cm,
           "between_coin_share_of_var": between, "cross_coin_sd_by_month": per_month_sd,
           "within_coin_month_resid_sd": within_sd, "coins_with_rate_change_gt_0.25bp": n_chg_coins,
           "sd_rate_change_bp": sd_ds, "benchmark_full_passthrough": -1.0,
           "z_sum_one_sided_5pct_80pct": z,
           "note": "No statistic relating D to staking was computed: D is regressed on controls only; s on controls "
                   "only; the MDE uses their residual SDs and the coin count."}
    RES.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    stk.to_csv(STK / "staking_table.csv", index=False)
    print(json.dumps(out, indent=1, sort_keys=True))


# ---------------------------------------------------------------- run (after the freeze)
def events(stk):
    """Within-coin events in the panel window: launch (first month listed after an unlisted month), removal, and
    changes of the best rate by >= 1 percentage point; event day = first day of the first month showing the new
    regime (the snapshot date is inside that month; the true date lies between the two snapshots)."""
    ev = []
    for a, g in stk.groupby("asset"):
        g = g.set_index("month").reindex(MONTHS)
        for i in range(1, len(MONTHS)):
            p, c = g.iloc[i - 1], g.iloc[i]
            kind = None
            if np.isnan(p["best_pct"]) and not np.isnan(c["best_pct"]) and c["best_pct"] >= 1.0:
                kind, sign = "launch", -1
            elif not np.isnan(p["best_pct"]) and np.isnan(c["best_pct"]) and p["best_pct"] >= 1.0:
                kind, sign = "removal", +1
            elif (not np.isnan(p["best_pct"]) and not np.isnan(c["best_pct"])
                  and abs(c["best_pct"] - p["best_pct"]) >= 1.0
                  and abs(c["best_pct"] - p["best_pct"]) >= 0.2 * p["best_pct"]):
                kind, sign = ("rate_up", -1) if c["best_pct"] > p["best_pct"] else ("rate_down", +1)
            if kind:
                day = int(pd.Timestamp(MONTHS[i] + "-01", tz="UTC").timestamp() // 86400)
                ev.append({"asset": a, "month": MONTHS[i], "day": day, "kind": kind, "pred_sign_dD": sign,
                           "best_before": p["best_pct"], "best_after": c["best_pct"]})
    return pd.DataFrame(ev)


def event_windows(d, ev, rng):
    rows = []
    for e in ev.itertuples():
        g = d[d["asset"] == e.asset].set_index("day")["D"]
        pre = g[(g.index >= e.day - EVENT_WIN) & (g.index < e.day)]
        post = g[(g.index >= e.day) & (g.index < e.day + EVENT_WIN)]
        if len(pre) < 30 or len(post) < 30:
            rows.append({**e._asdict(), "delta": np.nan, "placebo_share": np.nan, "n_pre": len(pre),
                         "n_post": len(post)})
            continue
        delta = post.mean() - pre.mean()
        days = g.index.to_numpy()
        cand = days[(days >= days.min() + EVENT_WIN) & (days <= days.max() - EVENT_WIN + 1)
                    & (np.abs(days - e.day) > EVENT_WIN)]
        pl = []
        for t0 in rng.choice(cand, size=min(N_PLACEBO, len(cand)), replace=True) if len(cand) else []:
            a_ = g[(g.index >= t0 - EVENT_WIN) & (g.index < t0)]
            b_ = g[(g.index >= t0) & (g.index < t0 + EVENT_WIN)]
            if len(a_) >= 30 and len(b_) >= 30:
                pl.append(b_.mean() - a_.mean())
        pl = np.array(pl)
        share = float(np.mean(e.pred_sign_dD * pl >= e.pred_sign_dD * delta)) if len(pl) else np.nan
        rows.append({**e._asdict(), "delta": float(delta), "placebo_share": share, "n_pre": len(pre),
                     "n_post": len(post), "n_placebo": int(len(pl))})
    return pd.DataFrame(rows)


def native_yields():
    """P2: coin-month mean native LST APY (%/yr) from DefiLlama charts saved by scripts/stake_hedge_fetch.py
    (points before 2026-10-01 only). Returns asset, month, native_pct."""
    p = STK / "defillama" / "pools.json"
    if not p.exists():
        return pd.DataFrame(columns=["asset", "month", "native_pct"])
    rows = []
    for ent in json.loads(p.read_text()):
        ch = json.loads((STK / "defillama" / f"chart_{ent['pool']}.json").read_text())
        for pt in ch.get("data", []):
            ts = pd.Timestamp(pt["timestamp"])
            if ts >= pd.Timestamp("2026-10-01", tz="UTC") or pt.get("apy") is None:
                continue
            rows.append({"asset": ent["asset"], "month": ts.strftime("%Y-%m"), "apy": float(pt["apy"])})
    if not rows:
        return pd.DataFrame(columns=["asset", "month", "native_pct"])
    y = pd.DataFrame(rows)
    return y.groupby(["asset", "month"])["apy"].mean().rename("native_pct").reset_index()


def run():
    sha = prereg.verify(PREREG)
    RES.mkdir(parents=True, exist_ok=True)
    flag = RES / ".read_started"
    if flag.exists():
        sys.exit(f"{flag} exists: the frozen read already ran once")
    flag.write_text(pd.Timestamp.now(tz="UTC").isoformat() + "\n")
    rng = np.random.default_rng(SEED)
    fd = daily_funding(["kraken", "hyperliquid"] + list(P5_VENUES))
    stk = staking_table()
    m = panel(fd, stk)
    out = {"prereg_sha256": sha, "coins": int(m["asset"].nunique()), "coin_months": int(len(m)),
           "staked_coins": sorted(m.loc[m["staked"] > 0, "asset"].unique())}
    # P1 primary: pooled, month FE, coin-clustered, s_best
    r, n, g = pooled(m, "D", ["s_best"] + CTRL)
    out["P1_primary"] = {"b": r["s_best"][0], "se": r["s_best"][1], "t": r["s_best"][2], "n": n, "clusters": g,
                         "p_one_sided": float(stats.norm.cdf(r["s_best"][2])),
                         "ci95": [r["s_best"][0] - 1.96 * r["s_best"][1], r["s_best"][0] + 1.96 * r["s_best"][1]],
                         "t_vs_minus1": (r["s_best"][0] + 1.0) / r["s_best"][1],
                         "controls": {c: r[c] for c in CTRL}}
    b_act, p_perm, sd_perm = coin_perm(m, "D", "s_best", CTRL)
    out["P1_perm"] = {"b": b_act, "p_one_sided": p_perm, "sd_perm": sd_perm, "draws": N_PERM}
    # P1 robustness (non-deciding)
    rob = {}
    r2, _, _ = pooled(m, "D", ["s_flex"] + CTRL)
    rob["flexible_rate"] = r2["s_flex"]
    r3, _, _ = pooled(m, "D", ["staked"] + CTRL)
    rob["stakeable_dummy"] = r3["staked"]
    r4, _, _ = pooled(m, "D", ["s_best"])
    rob["no_controls"] = r4["s_best"]
    mm = m[~m["asset"].isin(["BTCUSDT", "ETHUSDT"])]
    r5, _, _ = pooled(mm, "D", ["s_best"] + CTRL)
    rob["ex_btc_eth"] = r5["s_best"]
    fm_tab, fm_b = kw.fama_macbeth(m, "D", ["s_best"] + CTRL, "month", standardize=False)
    rob["fama_macbeth"] = fm_tab[fm_tab["x"] == "s_best"].iloc[0].to_dict()
    r6, _, _ = pooled(m, "v_bp", ["s_best"] + CTRL)
    rob["kraken_level_only"] = r6["s_best"]
    r7, _, _ = pooled(m, "hl_bp", ["s_best"] + CTRL)
    rob["hl_level_only"] = r7["s_best"]
    out["P1_robustness"] = rob
    # P2 native yield for coins Kraken does not stake that month
    ny = native_yields()
    m2 = m.merge(ny, on=["asset", "month"], how="left")
    m2["s_native"] = bp_day(m2["native_pct"].fillna(0.0))
    sub = m2[m2["staked"] == 0]
    p2 = {"coins_with_native": sorted(sub.loc[sub["native_pct"].notna(), "asset"].unique()),
          "coin_months_with_native": int(sub["native_pct"].notna().sum())}
    # excess D = coin-month D minus that month's mean D over unstaked coins without native data (the comparison set)
    base = sub[sub["native_pct"].isna()].groupby("month")["D"].mean().rename("base_D")
    nat = sub[sub["native_pct"].notna()].merge(base, on="month")
    nat["excess_D"] = nat["D"] - nat["base_D"]
    p2["per_coin"] = nat.groupby("asset").agg(months=("month", "size"), native_pct=("native_pct", "mean"),
                                             s_native_bp=("s_native", "mean"), excess_D_bp=("excess_D", "mean"),
                                             D_bp=("D", "mean")).reset_index().to_dict("records")
    if nat["asset"].nunique() >= 8:
        r8, n8, g8 = pooled(sub, "D", ["s_native"] + CTRL)
        p2["slope"] = r8["s_native"]
        p2["n"], p2["clusters"] = n8, g8
    out["P2"] = p2
    # P3 within-coin
    w = within(m, "D", ["s_best"])
    out["P3_within"] = {"b": w["s_best"][0], "se": w["s_best"][1], "t": w["s_best"][2]}
    ev = events(stk)
    d = gap_daily(fd)
    ev = ev[ev["asset"].isin(m["asset"].unique())]
    evw = event_windows(d, ev, rng) if len(ev) else pd.DataFrame()
    evw.to_csv(RES / "events.csv", index=False)
    ok = evw.dropna(subset=["delta"]) if len(evw) else evw
    out["P3_events"] = {"n_events": int(len(evw)), "n_with_windows": int(len(ok)),
                        "right_sign": int((np.sign(ok["delta"]) == ok["pred_sign_dD"]).sum()) if len(ok) else 0,
                        "placebo_share_le_0.10": int((ok["placebo_share"] <= 0.10).sum()) if len(ok) else 0,
                        "sign_test_p": float(stats.binomtest(int((np.sign(ok["delta"]) == ok["pred_sign_dD"]).sum()),
                                                             len(ok), 0.5, alternative="greater").pvalue)
                        if len(ok) else None}
    # P4 large shorts: log(long accounts / short accounts) = log(avg short / avg long)
    m4 = m.dropna(subset=["lsr"])
    r9, n9, g9 = pooled(m4, "lsr", ["staked"] + CTRL)
    r10, _, _ = pooled(m4, "lsr", ["staked", "D"] + CTRL)
    out["P4"] = {"staked": r9["staked"], "n": n9, "clusters": g9, "staked_given_D": r10["staked"],
                 "D_coef": r10["D"]}
    # P5 other venues: venue-minus-HL on Kraken's staking rate (proxy of the coin's staking yield)
    p5 = {}
    for v in P5_VENUES:
        mv = coin_month(gap_daily(fd, v)).merge(controls(), on=["asset", "month"], how="inner")
        mv = mv.merge(stk[["asset", "month", "s_best"]], on=["asset", "month"], how="left")
        mv["s_best"] = mv["s_best"].fillna(0.0)
        mv["hl_native"] = mv["asset"].isin(HL_NATIVE).astype(float)
        mv = mv.dropna(subset=["D", "log_oi", "log_vol", "log_age"])
        if mv["asset"].nunique() < 20 or (mv["s_best"] > 0).sum() < 10:
            p5[v] = {"skipped": "fewer than 20 coins or 10 staked coin-months"}
            continue
        rv, nv, gv = pooled(mv, "D", ["s_best"] + CTRL)
        p5[v] = {"b": rv["s_best"][0], "se": rv["s_best"][1], "t": rv["s_best"][2], "n": nv, "clusters": gv,
                 "earn_product": v in P5_EARN}
    out["P5"] = p5
    # P0 magnitude bound: at full pass-through staking explains at most mean(s) of the discount
    disc = m[m["D"] < -DISC_BP]
    out["P0_bound"] = {"discount_coin_months": int(len(disc)), "mean_discount_bp": float(-disc["D"].mean()),
                       "mean_s_best_bp": float(disc["s_best"].mean()),
                       "share_explainable_full_passthrough": float(disc["s_best"].mean() / -disc["D"].mean()),
                       "staked_share_of_discount_months": float((disc["staked"] > 0).mean()),
                       "all_months_mean_s_best_bp": float(m["s_best"].mean()),
                       "all_months_mean_D_bp": float(m["D"].mean())}
    out["trials"] = TRIALS
    # verdicts as frozen
    t1, pp = out["P1_primary"]["t"], out["P1_perm"]["p_one_sided"]
    out["verdict_P1"] = ("SUPPORTED_DESCRIPTIVE" if (t1 <= -1.645 and pp < 0.05) else
                         "REVERSED" if t1 >= 2.0 else "NULL")
    m.to_csv(RES / "coin_month.csv", index=False)
    (RES / "summary.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=float) + "\n")
    print(json.dumps(out, indent=1, sort_keys=True, default=float))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["table", "power", "run"])
    a = ap.parse_args(argv)
    if a.cmd == "table":
        t = staking_table()
        t.to_csv(STK / "staking_table.csv", index=False)
        print(t.pivot_table(index="asset", columns="month", values="best_pct").round(2).to_string())
    elif a.cmd == "power":
        power()
    else:
        run()


if __name__ == "__main__":
    main()
