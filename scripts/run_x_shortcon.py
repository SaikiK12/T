"""x_shortcon_v1 (R895): is Kraken's discount paid by EU-regulated shorts with nowhere else to go? (SHORTCON, 2026-12-23)

Hypothesis H-SHORT (M1214): traders who must stay inside the EU-regulated perimeter can short a small coin only on
Kraken's perp; their shorts concentrate there and push the perp (and its funding) below world prices; arbitrageurs
who can hold the other side earn the gap. Prediction: coins whose only EU-regulated short is Kraken's perp carry a
larger discount.

Treatment (per coin and month 2026-01..09, read from data/short_con_20261223 and the pool; no market row read):
- km: Kraken spot margin short (AssetPairs leverage_sell non-empty on any pair of the base) in the latest full
  AssetPairs snapshot taken on or before the month's 15th (Wayback 2025-11-13, 2026-06-12, 2026-07-25);
- ox: OKX Europe X-Perp listed (first daily bar of the contract, data/allvenue_funding/okx_xperp/bars, read with a
  t < 2026-10-01 filter) on or before the month's 15th;
- ot: One Trading perp (nine coins of R566's PREREG, experiments/eu_carry_v1/PREREG.md:45, from 2026-02);
- cme: CME futures launched on or before the month's 15th (press releases: SOL 2025-03-17, XRP 2025-05-19,
  ADA/LINK/XLM 2026-02-09; BTC 2017-12-17, ETH 2021-02-08);
- N = km + ox + ot + cme (EU-reachable regulated short venues other than Kraken's perp); only_k = 1 when N == 0.
- Robustness only: Bitstamp perps (live list 2026-12-23, undated) added to N.

Outcomes (seen rows only, filtered at read time):
- D = Kraken minus Hyperliquid funding paid by longs, bp/day of notional, from
  data/allvenue_funding/panel_funding_hourly.parquet (hour in [2025-12-01, 2026-10-01), guard pass, HL main dex);
- f = INDEXGAP's flow term (P - c, G = Binance spot), experiments/x_indexgap_v1/results/coin_month.csv (R894);
- lsr = log(long accounts / short accounts) on Kraken (R862 panel_day), = log(average short / average long).
Controls: log Kraken perp volume (R894's thin-coin proxy), log listing age, R862's unlock pressure x_fwd90 (with a
no-map dummy), HL-native dummy; all from data/hedge_demand_20261223/panel_day.csv.gz (days < 2026-10-01).

usage: python scripts/run_x_shortcon.py treat|power|run
"""
import argparse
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

LANE = ROOT / "experiments" / "x_shortcon_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
FUND = ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet"
XPERP = ROOT / "data" / "allvenue_funding" / "okx_xperp"
HD = ROOT / "data" / "hedge_demand_20261223" / "panel_day.csv.gz"
UNI = ROOT / "data" / "kraken_analytics_20261222" / "universe.csv"
SC = ROOT / "data" / "short_con_20261223"
IG = ROOT / "experiments" / "x_indexgap_v1" / "results" / "coin_month.csv"

DAY_MS = 86_400_000
START_MS = 1_764_547_200_000          # 2025-12-01 00:00 UTC (event pre-windows)
CUT_MS = 1_790_812_800_000            # 2026-10-01 00:00 UTC, never read at or after
CUT_DAY = CUT_MS // DAY_MS
MONTHS = [f"2026-{m:02d}" for m in range(1, 10)]
MIN_ROWS = 20                          # hourly rows needed for a funding day
MIN_DAYS = 15                          # days needed for a coin-month
HL_NATIVE = {"HYPE"}                   # Hyperliquid's own token (as R893)
CANON = {"XBT": "BTC", "XDG": "DOGE"}
ONE_TRADING = {"ADA", "BTC", "DOGE", "ETH", "LINK", "SOL", "SUI", "TAO", "XRP"}   # R566 PREREG:45
ONE_TRADING_FROM = "2026-02"           # R566: rates from 2026-01-20 (eight coins in January)
CME = {"BTC": "2017-12-17", "ETH": "2021-02-08", "SOL": "2025-03-17", "XRP": "2025-05-19",
       "ADA": "2026-02-09", "LINK": "2026-02-09", "XLM": "2026-02-09"}
FULL_SNAPSHOT_MIN_PAIRS = 500          # partial Wayback captures (filtered queries) are not snapshots of the list
EVENT_WIN = 60
MIN_SIDE = 30
N_MATCH = 5
N_PLACEBO = 300
SEED = 20261223
WINS = (0.01, 0.99)                     # daily D winsorized at these pooled quantiles (PREREG 4)
BENCH_BP = 2.0                          # effect worth having for a coin selector (> stake bar 1.52 bp/day)
CTRL = ["log_vol", "log_age", "unlock", "no_unlock", "hl_native"]
TRIALS = 22                             # P1 4 + FM 2 + M1214 rule 1 + robustness 9 + P2 3 + P3 2 + P4 1


def canon(b):
    b = str(b).upper()
    return CANON.get(b, b)


def mid_day(month):
    return int(pd.Timestamp(month + "-15", tz="UTC").timestamp() // 86400)


def day_of(date):
    return int(pd.Timestamp(date, tz="UTC").timestamp() // 86400)


def month_of(day):
    if np.isscalar(day):
        return pd.Timestamp(int(day) * 86400, unit="s").strftime("%Y-%m")
    return pd.to_datetime(np.asarray(day) * 86400, unit="s", utc=True).strftime("%Y-%m")


# ---------------------------------------------------------------- treatment (static facts only)
def universe():
    u = pd.read_csv(UNI)
    u["base"] = u["symbol"].str[3:-3].map(canon)
    u["listed_day"] = u["listed_ms"] // DAY_MS
    return u[["symbol", "asset", "base", "listed_day"]]


def margin_snapshots(path=SC / "kraken_margin_pairs.csv"):
    """{snapshot day: set of canonical bases with a Kraken spot margin short} for full snapshots before the cut;
    plus the live list (2026-12-23) for reference."""
    d = pd.read_csv(path, dtype=str).fillna("")
    d["base"] = d["wsname"].str.split("/").str[0].map(canon)
    out, live = {}, set()
    for src, g in d.groupby("source"):
        if len(g) < FULL_SNAPSHOT_MIN_PAIRS:
            continue
        bases = set(g.loc[g["leverage_sell"] != "", "base"])
        if src == "live":
            live = bases
            continue
        ts = src.split(":")[1]
        day = day_of(f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}")
        if day < CUT_DAY:
            out[day] = bases
    return dict(sorted(out.items())), live


def xperp_listings():
    """Canonical base -> first daily bar day of its OKX Europe X-Perp (bars read with t < cut)."""
    c = pd.read_csv(XPERP / "contracts.csv")
    first = {}
    for sym, base in zip(c["symbol"], c["base"]):
        f = XPERP / "bars" / f"{sym}.parquet"
        if not f.exists():
            continue
        t = pq.read_table(f, columns=["t"], filters=[("t", "<", CUT_MS)]).column("t").to_numpy()
        if len(t) == 0:
            continue
        assert t.max() < CUT_MS
        b = canon(base)
        first[b] = min(first.get(b, 10 ** 9), int(t.min() // DAY_MS))
    return first


def bitstamp_perps(path=SC / "raw" / "bitstamp_markets.json"):
    d = json.loads(path.read_text())
    return {canon(x["base_currency"]) for x in d if x.get("market_type") == "PERPETUAL"}


def treatment():
    u = universe()
    snaps, live = margin_snapshots()
    xl = xperp_listings()
    bs = bitstamp_perps()
    rows = []
    for r in u.itertuples():
        for m in MONTHS:
            md = mid_day(m)
            s_days = [d for d in snaps if d <= md]
            km = int(r.base in snaps[max(s_days)]) if s_days else 0
            ox = int(r.base in xl and xl[r.base] <= md)
            ot = int(r.base in ONE_TRADING and m >= ONE_TRADING_FROM)
            cme = int(r.base in CME and day_of(CME[r.base]) <= md)
            n = km + ox + ot + cme
            rows.append({"symbol": r.symbol, "asset": r.asset, "base": r.base, "month": m, "km": km, "ox": ox,
                         "ot": ot, "cme": cme, "N": n, "only_k": int(n == 0), "bs": int(r.base in bs),
                         "N_bs": n + int(r.base in bs), "only_k_bs": int(n + int(r.base in bs) == 0),
                         "no_km": 1 - km, "km_live": int(r.base in live),
                         "xperp_first_day": xl.get(r.base, np.nan), "listed_day": r.listed_day})
    t = pd.DataFrame(rows)
    return t, snaps, xl


# ---------------------------------------------------------------- outcomes and controls
def daily_funding(venues=("kraken", "hyperliquid"), start_ms=START_MS, cut_ms=CUT_MS):
    """Per asset, venue and UTC day: 1e4 * sum of hourly rates (bp/day, paid by longs). Filters at read time."""
    out = []
    for v in venues:
        t = pq.read_table(FUND, columns=["asset", "symbol", "hour", "rate_per_hour"],
                          filters=[("hour", ">=", start_ms), ("hour", "<", cut_ms), ("venue", "=", v),
                                   ("guard", "=", "pass")]).to_pandas()
        assert t["hour"].max() < cut_ms
        if v == "hyperliquid":
            t = t[~t["symbol"].str.contains(":")]
        t["day"] = t["hour"] // DAY_MS
        g = t.groupby(["asset", "symbol", "day"])["rate_per_hour"].agg(["sum", "count"]).reset_index()
        keep = g.groupby(["asset", "symbol"])["count"].sum().reset_index()
        keep = keep.sort_values("count", ascending=False).drop_duplicates("asset")
        g = g.merge(keep[["asset", "symbol"]], on=["asset", "symbol"])
        g = g[g["count"] >= MIN_ROWS]
        g["f_bp"] = 1e4 * g["sum"]
        g["venue"] = v
        out.append(g[["venue", "asset", "day", "f_bp"]])
    return pd.concat(out, ignore_index=True)


def gap_daily(fd):
    """D_i,d = Kraken minus Hyperliquid, bp/day (CARRY_KHL's long-Kraken / short-HL book earns -D)."""
    a = fd[fd["venue"] == "kraken"][["asset", "day", "f_bp"]].rename(columns={"f_bp": "v_bp"})
    h = fd[fd["venue"] == "hyperliquid"][["asset", "day", "f_bp"]].rename(columns={"f_bp": "hl_bp"})
    d = a.merge(h, on=["asset", "day"])
    d["D_raw"] = d["v_bp"] - d["hl_bp"]
    d["month"] = month_of(d["day"])
    lo, hi = wins_bounds(d)
    d["D"] = d["D_raw"].clip(lo, hi)              # primary: winsorized at the pooled 1st / 99th percentiles
    return d


def wins_bounds(d):
    """Pooled 1st and 99th percentiles of daily D over all coin-days of 2026-01..09 (outcome only, no treatment)."""
    x = d.loc[d["month"].isin(MONTHS), "D_raw"]
    return float(x.quantile(WINS[0])), float(x.quantile(WINS[1]))


def controls():
    p = pd.read_csv(HD, usecols=["coin", "day", "kept", "vol_usd", "log_age", "x_fwd90", "long_acc", "short_acc"])
    assert p["day"].max() < CUT_DAY
    u = universe().set_index("symbol")
    p["asset"] = p["coin"].map(u["asset"])
    p["month"] = month_of(p["day"])
    with np.errstate(divide="ignore", invalid="ignore"):
        p["lsr"] = np.log(p["long_acc"] / p["short_acc"]).replace([np.inf, -np.inf], np.nan)
    m = p.groupby(["asset", "month"]).agg(vol=("vol_usd", "mean"), log_age=("log_age", "mean"),
                                         unlock=("x_fwd90", "mean"), kept=("kept", "max"),
                                         lsr=("lsr", "mean")).reset_index()
    m["log_vol"] = np.log(m["vol"].where(m["vol"] > 0))
    m["no_unlock"] = (~m["kept"].astype(bool)).astype(float)
    m["unlock"] = m["unlock"].where(m["kept"].astype(bool), 0.0).fillna(0.0)
    return m[["asset", "month", "log_vol", "log_age", "unlock", "no_unlock", "lsr"]], p


def flow_term(G="BN"):
    """INDEXGAP coin-month flow term f = P - c (R894 results, months < 2026-10)."""
    c = pd.read_csv(IG)
    c = c[(c["G"] == G) & (c["month"] < "2026-10")]
    u = universe().set_index("symbol")
    c["asset"] = c["symbol"].map(u["asset"])
    return c[["asset", "month", "f", "P", "c"]].rename(columns={"f": f"f_{G}", "P": f"P_{G}", "c": f"c_{G}"})


def panel(fd, t):
    d = gap_daily(fd)
    m = d.groupby(["asset", "month"]).agg(D=("D", "mean"), D_raw=("D_raw", "mean"), v_bp=("v_bp", "mean"),
                                         hl_bp=("hl_bp", "mean"), days=("day", "size")).reset_index()
    m = m[(m["days"] >= MIN_DAYS) & m["month"].isin(MONTHS)]
    ctl, _ = controls()
    m = m.merge(ctl, on=["asset", "month"], how="inner").merge(t, on=["asset", "month"], how="inner")
    for G in ("BN", "HL"):
        m = m.merge(flow_term(G), on=["asset", "month"], how="left")
    m["hl_native"] = m["base"].isin(HL_NATIVE).astype(float)
    return m.dropna(subset=["D", "log_vol", "log_age"]).reset_index(drop=True), d


# ---------------------------------------------------------------- estimators
def pooled(m, y, xs, fe="month", cluster="asset"):
    """OLS of y on xs + month dummies, coin-clustered CR1. Returns {x: (b, se, t)}, n, clusters."""
    m = m.dropna(subset=[y] + xs)
    X = m[xs].to_numpy(float)
    if fe:
        X = np.column_stack([X, pd.get_dummies(m[fe], drop_first=True, dtype=float).to_numpy()])
    X = np.column_stack([np.ones(len(m)), X])
    b, V, _ = kw.ols_cluster(m[y].to_numpy(float), X, m[cluster].to_numpy())
    se = np.sqrt(np.diag(V))
    return {x: (float(b[i + 1]), float(se[i + 1]), float(b[i + 1] / se[i + 1])) for i, x in enumerate(xs)}, \
        int(len(m)), int(m[cluster].nunique())


def fm(m, y, xs, x):
    tab, _ = kw.fama_macbeth(m.dropna(subset=[y] + xs), y, xs, "month", standardize=False)
    r = tab[tab["x"] == x].iloc[0].to_dict()
    return {k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v) for k, v in r.items()}


def resid_sd(cm, col, ctrl):
    X = np.column_stack([np.ones(len(cm)), cm[ctrl].to_numpy(float)])
    y = cm[col].to_numpy(float)
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    return float((y - X @ b).std(ddof=len(ctrl) + 1))


def mde(sd_y, sd_x, n, z=stats.norm.ppf(0.975) + stats.norm.ppf(0.80)):
    """Minimum detectable slope at 80% power, two-sided 5%: z * sd(resid y) / (sd(resid x) * sqrt(n))."""
    return float(z * sd_y / (sd_x * math.sqrt(n)))


# ---------------------------------------------------------------- events (P2)
def wide(d):
    w = d.pivot_table(index="day", columns="asset", values="D", aggfunc="first")
    return w.reindex(range(int(w.index.min()), int(w.index.max()) + 1))


def win_means(w, day):
    pre = w.loc[day - EVENT_WIN:day - 1]
    post = w.loc[day:day + EVENT_WIN - 1]
    ok = (pre.notna().sum() >= MIN_SIDE) & (post.notna().sum() >= MIN_SIDE)
    return (post.mean() - pre.mean()).where(ok)


def did(w, vol, asset, day, excluded):
    """Change in mean D (post minus pre, 60-day windows) of the coin minus the mean change of its N_MATCH nearest
    controls by log volume over the 30 days before; controls exclude coins in `excluded` (a change of treatment
    inside the window)."""
    ch = win_means(w, day)
    if asset not in ch.index or np.isnan(ch[asset]):
        return np.nan, []
    v = vol.loc[day - 30:day - 1].mean()
    cand = [a for a in ch.index if a != asset and a not in excluded and not np.isnan(ch[a]) and a in v.index
            and not np.isnan(v[a])]
    if len(cand) < N_MATCH or asset not in v.index or np.isnan(v[asset]):
        return np.nan, []
    near = sorted(cand, key=lambda a: abs(v[a] - v[asset]))[:N_MATCH]
    return float(ch[asset] - ch[near].mean()), near


def changers(t, xl, day, kind="ox"):
    """Assets whose treatment changes within +-EVENT_WIN days of `day` (excluded from that event's controls)."""
    if kind == "ox":
        bases = {b for b, d0 in xl.items() if abs(d0 - day) <= EVENT_WIN}
        return set(t.loc[t["base"].isin(bases), "asset"])
    return set()


def vol_wide(p):
    p = p.dropna(subset=["asset"])
    v = p.pivot_table(index="day", columns="asset", values="vol_usd", aggfunc="first")
    v = np.log(v.where(v > 0))
    return v.reindex(range(int(v.index.min()), int(v.index.max()) + 1))


# ---------------------------------------------------------------- power (no statistic linking D to short access)
def power():
    t, snaps, xl = treatment()
    fd = daily_funding()
    m, d = panel(fd, t)
    out = {"coins": int(m["asset"].nunique()), "coin_months": int(len(m)), "months": sorted(m["month"].unique()),
           "margin_snapshots": [str(pd.Timestamp(k * 86400, unit="s").date()) for k in snaps]}
    cm = m.groupby("asset")[["D", "f_BN", "lsr", "only_k", "N", "no_km"] + CTRL].mean()
    sd_x = {x: resid_sd(cm, x, CTRL) for x in ("only_k", "N", "no_km")}
    out["treatment"] = {"only_k_coins_any_month": int(cm.index[cm["only_k"] > 0].nunique()),
                        "only_k_coins_all_months": int((cm["only_k"] == 1).sum()),
                        "only_k_coin_months": int(m["only_k"].sum()),
                        "mean_N": float(m["N"].mean()), "N_by_month": m.groupby("month")["N"].mean().round(3).to_dict(),
                        "only_k_by_month": m.groupby("month")["only_k"].sum().to_dict(),
                        "no_km_coins": int((cm["no_km"] > 0).sum()),
                        "sd_resid_on_controls_coin_level": sd_x,
                        "corr_only_k_log_vol_coin": float(cm["only_k"].corr(cm["log_vol"]))}
    cm["D_raw"] = m.groupby("asset")["D_raw"].mean()
    mdes = {}
    for y in ("D", "D_raw", "f_BN", "lsr"):
        c = cm.dropna(subset=[y])
        sy = resid_sd(c, y, CTRL)
        mdes[y] = {"coins": int(len(c)), "sd_resid_coin": sy, "sd_raw_coin": float(c[y].std(ddof=1)),
                   **{f"mde80_{x}": mde(sy, resid_sd(c, x, CTRL), len(c)) for x in ("only_k", "N", "no_km")}}
    out["mde80_coin_level"] = mdes
    z = stats.norm.ppf(0.975) + stats.norm.ppf(0.80)
    se_only = mdes["D"]["mde80_only_k"] / z
    out["power_only_k_D"] = {f"at_{e:g}bp": float(stats.norm.cdf(e / se_only - stats.norm.ppf(0.975)))
                             for e in (BENCH_BP, 4.0, float(cm["D"].std(ddof=1)))}
    out["sd_coin_mean_D_wins"] = float(cm["D"].std(ddof=1))
    out["wins_bounds_bp_day"] = list(wins_bounds(d))
    out["mean_D_all_coin_months"] = float(m["D"].mean())
    # P2 events: OKX X-Perp listings on coins Kraken already lists, pre/post windows inside the seen rows
    w = wide(d)
    _, p = controls()
    vol = vol_wide(p)
    ev = []
    for r in t.drop_duplicates("asset").itertuples():
        d0 = xl.get(r.base)
        if d0 is None or d0 - r.listed_day < EVENT_WIN:
            continue
        if r.asset not in w.columns:
            continue
        col = w[r.asset]                     # availability only: counts of non-missing days, no D value used
        n_pre = int(col.loc[d0 - EVENT_WIN:d0 - 1].notna().sum())
        n_post = int(col.loc[d0:d0 + EVENT_WIN - 1].notna().sum())
        if n_pre < MIN_SIDE or n_post < MIN_SIDE:
            continue
        ev.append({"asset": r.asset, "day": int(d0)})
    out["P2_events_usable"] = len(ev)
    out["P2_event_months"] = pd.Series([month_of(e["day"]) for e in ev]).value_counts().sort_index().to_dict() \
        if ev else {}
    # outcome noise of the DiD on random (coin, date) pairs: no treatment information
    rng = np.random.default_rng(SEED)
    assets = [a for a in w.columns if a in vol.columns]
    days = np.arange(w.index.min() + EVENT_WIN, w.index.max() - MIN_SIDE)
    draws = []
    for _ in range(400):
        a, dd = rng.choice(assets), int(rng.choice(days))
        x, _ = did(w, vol, a, dd, set())
        if not np.isnan(x):
            draws.append(x)
    sd_did = float(np.std(draws, ddof=1))
    out["P2_sd_did_random_bp"] = sd_did
    out["P2_mde80_mean_did_bp"] = mde(sd_did, 1.0, max(len(ev), 1))
    out["benchmark_effect_bp_day"] = BENCH_BP
    out["note"] = ("Outcome-only and treatment-only dispersions; no regression of D, f or lsr on short access was run. "
                   "MDE = (z_.975 + z_.80) * sd(resid y | controls) / (sd(resid x | controls) * sqrt(coins)).")
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=float) + "\n")
    t.to_csv(LANE / "treatment.csv", index=False)
    print(json.dumps(out, indent=1, sort_keys=True, default=float))


# ---------------------------------------------------------------- run (after the freeze)
def run():
    sha = prereg.verify(PREREG)
    RES.mkdir(parents=True, exist_ok=True)
    flag = RES / ".read_started"
    if flag.exists():
        sys.exit(f"{flag} exists: the frozen read already ran once")
    flag.write_text(pd.Timestamp.now(tz="UTC").isoformat() + "\n")
    rng = np.random.default_rng(SEED)
    t, snaps, xl = treatment()
    fd = daily_funding()
    m, d = panel(fd, t)
    out = {"prereg_sha256": sha, "coins": int(m["asset"].nunique()), "coin_months": int(len(m)),
           "only_k_coins": sorted(m.loc[m["only_k"] > 0, "asset"].unique())}
    # P1 primary and co-primary cells
    p1 = {}
    for y in ("D", "f_BN"):
        for x in ("only_k", "N"):
            r, n, g = pooled(m, y, [x] + CTRL)
            p1[f"{y}~{x}"] = {"b": r[x][0], "se": r[x][1], "t": r[x][2], "n": n, "clusters": g,
                              "p_two_sided": float(2 * stats.norm.sf(abs(r[x][2]))),
                              "controls": {c: r[c] for c in CTRL}}
    ps = sorted((v["p_two_sided"], k) for k, v in p1.items())
    for i, (p, k) in enumerate(ps):                                      # Holm step-down over the 4 cells
        p1[k]["holm_p"] = float(min(1.0, max(p * (len(ps) - j) for j, (p, _) in enumerate(ps[:i + 1]))))
    out["P1"] = p1
    out["P1_fama_macbeth"] = {f"{y}~only_k": fm(m, y, ["only_k"] + CTRL, "only_k") for y in ("D", "f_BN")}
    r, n, g = pooled(m, "D", ["no_km"] + CTRL)
    out["P1_M1214_rule"] = {"b": r["no_km"][0], "se": r["no_km"][1], "t": r["no_km"][2], "n": n, "clusters": g}
    rob = {}
    rob["N_with_bitstamp"] = pooled(m, "D", ["N_bs"] + CTRL)[0]["N_bs"]
    rob["only_k_with_bitstamp"] = pooled(m, "D", ["only_k_bs"] + CTRL)[0]["only_k_bs"]
    rob["no_controls"] = pooled(m, "D", ["only_k"])[0]["only_k"]
    rob["ex_btc_eth"] = pooled(m[~m["base"].isin(["BTC", "ETH"])], "D", ["only_k"] + CTRL)[0]["only_k"]
    rob["kraken_level"] = pooled(m, "v_bp", ["only_k"] + CTRL)[0]["only_k"]
    rob["hl_level"] = pooled(m, "hl_bp", ["only_k"] + CTRL)[0]["only_k"]
    rob["f_HL"] = pooled(m, "f_HL", ["only_k"] + CTRL)[0]["only_k"]
    rob["within_coin_FE"] = within_fe(m, "D", "N")
    rob["raw_D"] = pooled(m, "D_raw", ["only_k"] + CTRL)[0]["only_k"]
    rob["wins_bounds_bp_day"] = list(wins_bounds(d))
    out["P1_robustness"] = rob
    # P2 events
    w = wide(d)
    _, p = controls()
    vol = vol_wide(p)
    ev = []
    for r_ in t.drop_duplicates("asset").itertuples():
        d0 = xl.get(r_.base)
        if d0 is None or d0 - r_.listed_day < EVENT_WIN:
            continue
        x, near = did(w, vol, r_.asset, int(d0), changers(t, xl, int(d0)))
        if np.isnan(x):
            continue
        # placebo: same coin, dates > EVENT_WIN away from the listing
        cand = [dd for dd in range(int(w.index.min()) + EVENT_WIN, int(w.index.max()) - MIN_SIDE)
                if abs(dd - d0) > EVENT_WIN]
        prev = t[(t["asset"] == r_.asset) & (t["month"] == month_of(int(d0) - 30))]
        ev.append({"asset": r_.asset, "base": r_.base, "day": int(d0), "month": month_of(d0), "did": x,
                   "controls": ";".join(near), "placebo_pool": len(cand),
                   "only_k_before": int(prev["only_k"].iloc[0]) if len(prev) else -1})
    ev = pd.DataFrame(ev)
    p2 = {"n_events": int(len(ev))}
    if len(ev) >= 5:
        ev["week"] = ev["day"] // 7
        b, V, _ = kw.ols_cluster(ev["did"].to_numpy(float), np.ones((len(ev), 1)), ev["week"].to_numpy())
        p2.update({"mean_did": float(b[0]), "se_week_cluster": float(math.sqrt(V[0, 0])),
                   "t": float(b[0] / math.sqrt(V[0, 0])), "median_did": float(ev["did"].median()),
                   "share_positive": float((ev["did"] > 0).mean()), "weeks": int(ev["week"].nunique())})
        plc = []
        for _ in range(N_PLACEBO):
            vals = []
            for e in ev.itertuples():
                cand = [dd for dd in range(int(w.index.min()) + EVENT_WIN, int(w.index.max()) - MIN_SIDE)
                        if abs(dd - e.day) > EVENT_WIN]
                if not cand:
                    continue
                dd = int(rng.choice(cand))
                x, _ = did(w, vol, e.asset, dd, changers(t, xl, dd))
                if not np.isnan(x):
                    vals.append(x)
            if vals:
                plc.append(float(np.mean(vals)))
        plc = np.array(plc)
        p2["placebo_draws"] = int(len(plc))
        p2["placebo_p_one_sided"] = float((np.sum(plc >= p2["mean_did"]) + 1) / (len(plc) + 1))
        p2["placebo_sd"] = float(plc.std(ddof=1))
        sub = ev[ev["only_k_before"] == 1]
        p2["first_regulated_short"] = {"n": int(len(sub)), "mean_did": float(sub["did"].mean()) if len(sub) else None,
                                       "t_iid": float(sub["did"].mean() / (sub["did"].std(ddof=1) / math.sqrt(len(sub))))
                                       if len(sub) > 2 else None}
    ev.to_csv(RES / "events.csv", index=False)
    # Kraken margin additions between full snapshots (descriptive: dates known only to the snapshot interval)
    sd_ = list(snaps)
    adds = []
    for a0, a1 in zip(sd_[:-1], sd_[1:]):
        for b_ in sorted(snaps[a1] - snaps[a0]):
            if b_ in set(t["base"]):
                dd = (a0 + a1) // 2
                asset = t.loc[t["base"] == b_, "asset"].iloc[0]
                x, _ = did(w, vol, asset, dd, set())
                adds.append({"base": b_, "from": str(pd.Timestamp(a0 * 86400, unit="s").date()),
                             "to": str(pd.Timestamp(a1 * 86400, unit="s").date()), "did_mid": x,
                             "interval_days": int(a1 - a0)})
    p2["kraken_margin_adds"] = adds
    out["P2"] = p2
    # P3 positioning
    r3, n3, g3 = pooled(m, "lsr", ["only_k"] + CTRL)
    r3b, _, _ = pooled(m, "lsr", ["N"] + CTRL)
    out["P3"] = {"only_k": r3["only_k"], "N": r3b["N"], "n": n3, "clusters": g3}
    # P4 compression by group (group fixed at its January 2026 state)
    jan = t[t["month"] == "2026-01"].set_index("asset")["only_k"]
    m["only_k_jan"] = m["asset"].map(jan)
    grp = m.groupby(["month", "only_k_jan"])["D"].agg(["mean", "std", "size"]).reset_index()
    out["P4"] = {"by_month_group": grp.to_dict("records")}
    for k in (0, 1):
        gg = grp[grp["only_k_jan"] == k].set_index("month")
        if "2026-01" in gg.index and "2026-09" in gg.index:
            out["P4"][f"only_k={k}"] = {"mean_jan": float(gg.at["2026-01", "mean"]),
                                        "mean_sep": float(gg.at["2026-09", "mean"]),
                                        "sd_jan": float(gg.at["2026-01", "std"]),
                                        "sd_sep": float(gg.at["2026-09", "std"])}
    out["trials"] = TRIALS
    pr = p1["D~only_k"]
    fmr = out["P1_fama_macbeth"]["D~only_k"]
    fl = p1["f_BN~only_k"]
    out["verdict_P1"] = ("SUPPORTED" if (pr["b"] < 0 and pr["t"] <= -2.0 and fmr["t"] <= -2.0 and fl["b"] < 0
                                         and fl["t"] <= -1.645) else
                         "REVERSED" if pr["t"] >= 2.0 else "NULL")
    out["verdict_P2"] = ("SUPPORTED" if p2.get("t", 0) >= 2.0 and p2.get("placebo_p_one_sided", 1) < 0.05 else
                         "REVERSED" if p2.get("t", 0) <= -2.0 else "NULL")
    out["verdict_P3"] = ("SUPPORTED" if r3["only_k"][2] >= 2.0 else "REVERSED" if r3["only_k"][2] <= -2.0
                         else "NULL")
    m.to_csv(RES / "coin_month.csv", index=False)
    (RES / "summary.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=float) + "\n")
    print(json.dumps(out, indent=1, sort_keys=True, default=float))


def within_fe(m, y, x):
    """Coin and month fixed effects (alternating projections), coin-clustered CR1: slope of y on x."""
    mm = m.dropna(subset=[y, x]).reset_index(drop=True)
    dm = kw.demean(mm, [y, x], ["asset", "month"])
    if dm[x].abs().sum() < 1e-9:
        return (float("nan"), float("nan"), float("nan"))
    b, V, _ = kw.ols_cluster(dm[y].to_numpy(float), dm[[x]].to_numpy(float), mm["asset"].to_numpy())
    n_fe = mm["asset"].nunique() + mm["month"].nunique() - 1
    V = V * (len(mm) - 1) / max(len(mm) - 1 - n_fe, 1)
    return (float(b[0]), float(math.sqrt(V[0, 0])), float(b[0] / math.sqrt(V[0, 0])))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["treat", "power", "run"])
    a = ap.parse_args(argv)
    if a.cmd == "treat":
        t, snaps, xl = treatment()
        print(t.groupby("month")[["km", "ox", "ot", "cme", "only_k", "bs"]].sum().to_string())
        print("only_k all months:", sorted(t.groupby("base")["only_k"].min().loc[lambda s: s == 1].index))
    elif a.cmd == "power":
        power()
    else:
        run()


if __name__ == "__main__":
    main()
