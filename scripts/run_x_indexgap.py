"""INDEXGAP lane experiments/x_indexgap_v1 (R894 T1, R895 T2, R896 T4; T3 only if T1's index share >= 0.5).

    $PY scripts/run_x_indexgap.py power        # Kraken-only and funding-only statistics, before the freeze -> power.json
    $PY scripts/run_x_indexgap.py power_diag   # mark premium vs Kraken's funding (second source) -> power_diag.json
    $PY scripts/run_x_indexgap.py run     # verify() the frozen PREREG first, then T1/T2/T4 -> results/

Data, all filtered at read time to rows before 2026-10-01 (Kraken and Hyperliquid reserved from that date by R569):
- data/index_gap_20261223/kraken_{spot,mark}_1h: Kraken charts v1 index (tick type spot) and mark, 1h, 2025-12-17..2026-09-30;
- data/kraken_impact_20261223/hl_candles (Hyperliquid 1d), data/tail_evt_20261222/hl_1h (Hyperliquid 1h 2026-06..09);
- data/allvenue_funding/binance_spot/bars (<KEY>USDT 1d), kraken_spot/bars USDTZUSD and USDCUSD (1d, dollar rates);
- data/allvenue_funding/panel_funding_hourly.parquet (venue kraken, guard pass);
- data/kraken_impact_20261223/candles (Kraken perp daily trade candles: the thin-coin proxy);
- data/index_gap_20261223/docs: Kraken's index-constituents pages (Wayback 2026-07-18 EEA page, 2025-10-08 page, live).
"""
from __future__ import annotations

import argparse
import csv
import html as htmlmod
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import indexgap as ig  # noqa: E402
from lab import prereg  # noqa: E402

LANE = ROOT / "experiments" / "x_indexgap_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
DATA = ROOT / "data" / "index_gap_20261223"
FUND = ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet"
BARS = ROOT / "data" / "allvenue_funding"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
START_MS = int(pd.Timestamp("2025-12-17", tz="UTC").timestamp() * 1000)
CUT_MS = int(pd.Timestamp("2026-10-01", tz="UTC").timestamp() * 1000)
H = 3_600_000
DAY = 86_400_000
MIN_SNAP = 150           # common daily snapshots a coin needs
MIN_MONTH = 15           # snapshots a coin-month needs
ID_TOL_BP = 200.0        # |median ln(index/G)| above this after the power-of-10 factor: identity failure, coin dropped
OUT_BP = 500.0           # |ln(index/G)| above this on a snapshot: stale or broken print, snapshot dropped
N_BOOT = 2000
SEED = 894
USD_FIAT = {"Bitstamp", "Coinbase", "Gemini", "Itbit", "Kraken", "Lmax", "Bullish"}


def symbols():
    with open(SYMBOLS, newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- readers (all cut before 2026-10-01)
def kraken_1h(tick, sym):
    p = DATA / f"kraken_{tick}_1h" / f"{sym}.json"
    if not p.exists():
        return pd.Series(dtype=float)
    c = json.loads(p.read_text())["candles"]
    s = pd.Series([float(x["close"]) for x in c], index=[int(x["time"]) for x in c], dtype=float)
    s = s[(s.index >= START_MS) & (s.index < CUT_MS)]
    return s[~s.index.duplicated()].sort_index()


def daily_from_1h(s):
    """Close of the 23:00 candle = last value of the UTC day; keyed by the day's start (ms)."""
    s = s[(s.index % DAY) == 23 * H]
    s.index = s.index - 23 * H
    return s


def hl_daily(hl, key):
    for name in (hl, key):
        p = ROOT / "data" / "kraken_impact_20261223" / "hl_candles" / f"{name}.json"
        if p.exists():
            c = json.loads(p.read_text())["candles"]
            s = pd.Series([float(x["c"]) for x in c], index=[int(x["t"]) for x in c], dtype=float)
            return s[(s.index >= START_MS) & (s.index < CUT_MS)].sort_index()
    return pd.Series(dtype=float)


def hl_hourly(hl):
    p = ROOT / "data" / "tail_evt_20261222" / "hl_1h" / f"{hl}.parquet"
    if not p.exists():
        return pd.Series(dtype=float)
    t = pq.read_table(p, columns=["t", "close"], filters=[("t", "<", CUT_MS)]).to_pandas()
    return pd.Series(t.close.values, index=t.t.astype("int64").values, dtype=float).sort_index()


def bars(folder, name):
    p = BARS / folder / "bars" / f"{name}.parquet"
    if not p.exists():
        return pd.Series(dtype=float)
    t = pq.read_table(p, columns=["t", "close"], filters=[("t", ">=", START_MS), ("t", "<", CUT_MS)]).to_pandas()
    return pd.Series(t.close.values, index=t.t.astype("int64").values, dtype=float).sort_index()


def kraken_funding():
    """Kraken hourly rates (guard pass), hour in [2025-12-17, 2026-10-01) -> DataFrame symbol, hour, bp_day."""
    t = ds.dataset(FUND).to_table(
        filter=(pc.field("venue") == "kraken") & (pc.field("hour") >= START_MS) & (pc.field("hour") < CUT_MS)
        & (pc.field("guard") == "pass"), columns=["symbol", "hour", "rate_per_hour"]).to_pandas()
    t["bp_day"] = t.rate_per_hour * 24 * 1e4
    t["month"] = pd.to_datetime(t.hour, unit="ms", utc=True).dt.strftime("%Y-%m")
    return t


def month_of(ms):
    return pd.to_datetime(pd.Index(ms), unit="ms", utc=True).strftime("%Y-%m")


def ar1_se(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 10:
        return float("nan"), float("nan")
    r = float(np.corrcoef(x[:-1], x[1:])[0, 1])
    r = min(max(r, 0.0), 0.95)
    return float(x.std(ddof=1) / np.sqrt(n) * np.sqrt((1 + r) / (1 - r))), r


# ---------------------------------------------------------------- power (Kraken-only and funding-only)
def power():
    fund = kraken_funding()
    fmean = fund.groupby("symbol").bp_day.mean()
    rows = []
    for s in symbols():
        mark, index = kraken_1h("mark", s["kraken"]), kraken_1h("spot", s["kraken"])
        j = pd.concat([mark.rename("m"), index.rename("i")], axis=1).dropna()
        if len(j) == 0:
            continue
        ph = 1e4 * np.log(j.m / j.i)
        d = daily_from_1h(ph.copy())
        se, r = ar1_se(d.values)
        rows.append({"key": s["key"], "symbol": s["kraken"], "n_hours": len(ph), "n_snap": len(d),
                     "p_hour_bp": float(ph.mean()), "p_snap_bp": float(d.mean()), "p_snap_sd": float(d.std()),
                     "p_snap_se": se, "ar1": r, "fund_bp_day": float(fmean.get(s["kraken"], np.nan))})
    c = pd.DataFrame(rows)
    ok = c[c.n_snap >= MIN_SNAP].dropna(subset=["fund_bp_day"])
    n = len(ok)
    sd_p = float(ok.p_snap_bp.std())
    slope = float(np.polyfit(3 * ok.p_hour_bp, ok.fund_bp_day, 1)[0])
    corr = float(np.corrcoef(3 * ok.p_hour_bp, ok.fund_bp_day)[0, 1])
    corr_snap = float(np.corrcoef(ok.p_snap_bp, ok.p_hour_bp)[0, 1])
    # discount coin-months: Kraken's monthly mean funding < 0 on coins with >= MIN_MONTH snapshot days
    fm = fund.groupby(["symbol", "month"]).bp_day.mean()
    snaps = {}
    for s in ok.symbol:
        d = daily_from_1h(kraken_1h("spot", s))
        snaps.update({(s, m): k for m, k in pd.Series(month_of(d.index)).value_counts().items()})
    disc = [(k, v) for k, v in fm.items() if k[0] in set(ok.symbol) and v < 0 and snaps.get(k, 0) >= MIN_MONTH]
    mde = {f"k{k}": {"se": k / np.sqrt(n - 2), "mde80_two_sided_5pct": 2.80 * k / np.sqrt(n - 2)} for k in (0.5, 1, 2)}
    out = {
        "computed_before_freeze": True,
        "what": "Kraken-only (mark, index) and Kraken-funding-only statistics; no reference price G is read",
        "coins_total": int(len(c)), "coins_ok": n, "min_snap": MIN_SNAP,
        "sd_coin_mean_premium_snap_bp": sd_p, "mean_coin_premium_snap_bp": float(ok.p_snap_bp.mean()),
        "mean_coin_premium_hour_bp": float(ok.p_hour_bp.mean()),
        "median_se_coin_mean_snap_bp": float(ok.p_snap_se.median()),
        "noise_share_of_var_snap": float((ok.p_snap_se ** 2).mean() / sd_p ** 2),
        "corr_snap_vs_hour_coin_means": corr_snap,
        "second_source_funding_vs_3x_hour_premium": {"slope": slope, "corr": corr,
                                                      "mean_fund_bp_day": float(ok.fund_bp_day.mean()),
                                                      "mean_3p_hour_bp_day": float(3 * ok.p_hour_bp.mean())},
        "discount_coin_months": len(disc),
        "mde_var_share": mde,
        "note": ("var_share = Cov(pbar, cbar)/Var(pbar) is the OLS slope of cbar on pbar; with cbar = S pbar + e and "
                 "sd(e) = k sd(pbar), SE(S) ~ k / sqrt(N - 2). k is unknown before G is read; k = 1 is the planning case."),
    }
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1))
    c.to_csv(LANE / "power_coins.csv", index=False)
    print(json.dumps(out, indent=1))


def power_diag():
    """Second-source check of Kraken's mark premium against Kraken's own funding (power_coins.csv, no G read)."""
    pc_ = pd.read_csv(LANE / "power_coins.csv").dropna(subset=["fund_bp_day"])
    pc_ = pc_[pc_.n_snap >= MIN_SNAP]
    pc_["p3"] = 3 * pc_.p_hour_bp
    q = pc_[pc_.p_snap_sd < pc_.p_snap_sd.median()]
    w = pc_[pc_.p_snap_sd >= pc_.p_snap_sd.median()]
    out = {"coins": len(pc_), "sd_coin_mean_funding_bp_day": float(pc_.fund_bp_day.std()),
           "mean_coin_funding_bp_day": float(pc_.fund_bp_day.mean()), "mean_3p_mark_bp_day": float(pc_.p3.mean()),
           "corr_all": float(np.corrcoef(pc_.p3, pc_.fund_bp_day)[0, 1]),
           "spearman_all": float(pc_.p3.corr(pc_.fund_bp_day, method="spearman")),
           "corr_low_noise_half": float(np.corrcoef(q.p3, q.fund_bp_day)[0, 1]), "n_low_noise": len(q),
           "corr_high_noise_half": float(np.corrcoef(w.p3, w.fund_bp_day)[0, 1]),
           "largest_mark_minus_funding": pc_.assign(r=pc_.p3 - pc_.fund_bp_day).nsmallest(6, "r")[["key", "p3", "fund_bp_day"]].round(1).to_dict("records")}
    (LANE / "power_diag.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


# ---------------------------------------------------------------- composition (Kraken index-constituents pages)
def parse_constituents(path):
    """{PF_symbol: [exchanges]} from a Kraken index-constituents page (table: contract | index | constituents)."""
    txt = Path(path).read_text(encoding="utf-8", errors="replace")
    toks = [htmlmod.unescape(t).strip() for t in re.split(r"<[^>]+>", txt)]
    toks = [t for t in toks if t]
    out = {}
    for k, t in enumerate(toks):
        if re.fullmatch(r"PF_[A-Z0-9]+USD", t) and k + 2 < len(toks) and toks[k + 1].endswith("_RTI"):
            out[t] = [x.strip() for x in toks[k + 2].split(",") if x.strip()]
    return out


def composition():
    docs = DATA / "docs"
    prim = parse_constituents(docs / "wb_20260718113951.html")
    old = parse_constituents(docs / "wb_20251008122434.html")
    live = parse_constituents(docs / "eea_live.html")
    rows = []
    for s in symbols():
        sym = s["kraken"]
        src, ex = ("2026-07-18", prim.get(sym)) if sym in prim else ("2025-10-08", old.get(sym))
        if ex is None:
            continue
        rows.append({"symbol": sym, "comp_source": src, "n_const": len(ex), "has_kraken": int("Kraken" in ex),
                     "has_binance": int("Binance" in ex), "usd_fiat_share": sum(e in USD_FIAT for e in ex) / len(ex),
                     "n_const_2025_10": len(old.get(sym, [])) or np.nan, "n_const_live": len(live.get(sym, [])) or np.nan,
                     "constituents": ";".join(ex)})
    return pd.DataFrame(rows), {"2026-07-18": len(prim), "2025-10-08": len(old), "live": len(live)}


def thin_proxy(sym):
    p = ROOT / "data" / "kraken_impact_20261223" / "candles" / f"{sym}.json"
    if not p.exists():
        return np.nan
    c = [x for x in json.loads(p.read_text())["candles"] if START_MS <= int(x["time"]) < CUT_MS]
    v = [float(x["volume"]) * float(x["close"]) for x in c]
    return float(np.log10(max(np.median(v), 1.0))) if v else np.nan


def ols_hc1(y, X, names):
    X = np.column_stack([np.ones(len(y)), X])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    n, k = X.shape
    XtXi = np.linalg.pinv(X.T @ X)
    V = XtXi @ (X.T * e ** 2) @ X @ XtXi * n / (n - k)
    se = np.sqrt(np.diag(V))
    r2 = 1 - (e ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return {nm: {"b": float(b[i + 1]), "t": float(b[i + 1] / se[i + 1])} for i, nm in enumerate(names)} | {"r2": float(r2), "n": int(n)}


# ---------------------------------------------------------------- run (after the freeze)
def snapshots(s, gname, usdt, usdc):
    """Daily common snapshots for one coin and one reference: DataFrame day, mark, index, g (USD), or None."""
    mark = daily_from_1h(kraken_1h("mark", s["kraken"]))
    index = daily_from_1h(kraken_1h("spot", s["kraken"]))
    if gname == "BN":
        g = bars("binance_spot", f"{s['key']}USDT") * usdt.reindex(bars("binance_spot", f"{s['key']}USDT").index)
    else:
        g0 = hl_daily(s["hyperliquid"], s["key"])
        g = g0 * usdc.reindex(g0.index)
    j = pd.concat([mark.rename("mark"), index.rename("index"), g.rename("g")], axis=1).dropna()
    if len(j) < MIN_SNAP:
        return None, "short"
    j["g"] = j.g * ig.pow10_factor(j["index"], j.g)
    lr = 1e4 * np.log(j["index"] / j.g)
    if abs(float(lr.median())) > ID_TOL_BP:
        return None, "identity"
    j = j[(lr - 0.0).abs() <= OUT_BP]
    if len(j) < MIN_SNAP:
        return None, "short"
    return j, "ok"


def run():
    sha = prereg.verify(PREREG)
    RES.mkdir(parents=True, exist_ok=True)
    usdt, usdc = bars("kraken_spot", "USDTZUSD"), bars("kraken_spot", "USDCUSD")
    fund = kraken_funding()
    fund["day"] = fund.hour // DAY * DAY
    g_ = fund.groupby(["symbol", "day"]).bp_day.agg(["mean", "size"])
    g_ = g_[g_["size"] >= 20]["mean"] / 3.0
    fday = {sym: v.droplevel(0) for sym, v in g_.groupby(level=0)}
    comp, comp_n = composition()
    out = {"prereg_sha256": sha, "composition_pages_rows": comp_n}
    coin_rows, cm_rows, drops = [], [], {}
    for s in symbols():
        for gname in ("BN", "HL"):
            j, why = snapshots(s, gname, usdt, usdc)
            if j is None:
                drops.setdefault(gname, {}).setdefault(why, []).append(s["key"])
                continue
            fdd = fday.get(s["kraken"])
            if fdd is None:
                drops.setdefault(gname, {}).setdefault("no_funding", []).append(s["key"])
                continue
            j = j.join(fdd.rename("P"), how="inner")          # P: the day's funding premium, bp (funding / 3)
            if len(j) < MIN_SNAP:
                drops.setdefault(gname, {}).setdefault("short", []).append(s["key"])
                continue
            p, a, c = ig.terms(j["mark"], j["index"], j.g)
            P = j.P.values
            coin_rows.append({"key": s["key"], "symbol": s["kraken"], "G": gname, "n": len(j), "Pbar": P.mean(),
                              "fbar": (P - c).mean(), "pbar": p.mean(), "abar": a.mean(), "cbar": c.mean(),
                              "fund_bp_day": 3 * P.mean()})
            mm = pd.DataFrame({"month": month_of(j.index), "P": P, "p": p, "a": a, "c": c})
            for m, g in mm.groupby("month"):
                if len(g) >= MIN_MONTH:
                    f = 3 * g.P.mean()
                    cm_rows.append({"key": s["key"], "symbol": s["kraken"], "G": gname, "month": m, "n": len(g),
                                    "P": g.P.mean(), "c": g.c.mean(), "f": g.P.mean() - g.c.mean(), "p": g.p.mean(),
                                    "a": g.a.mean(), "fund_bp_day": f, "discount": bool(f < 0),
                                    "cls": ig.classify(g.P.mean(), g.c.mean()) if f < 0 else "",
                                    "cls_mark": ig.classify(g.p.mean(), g.c.mean()) if f < 0 else ""})
    coin = pd.DataFrame(coin_rows)
    cm = pd.DataFrame(cm_rows)
    coin.to_csv(RES / "coin.csv", index=False)
    cm.to_csv(RES / "coin_month.csv", index=False)
    out["drops"] = drops
    # T1
    t1 = {}
    for gname, d in coin.groupby("G"):
        sv = ig.var_share(d.Pbar, d.cbar)
        lo, hi, sd = ig.boot(d.Pbar.values, d.cbar.values, n=N_BOOT, seed=SEED)
        svm = ig.var_share(d.pbar, d.cbar)
        mlo, mhi, msd = ig.boot(d.pbar.values, d.cbar.values, n=N_BOOT, seed=SEED)
        disc = cm[(cm.G == gname) & cm.discount]
        ls = ig.level_share(disc.P, disc.c)
        sums = disc.groupby("key")[["P", "c"]].sum()          # mean(c)/mean(P) over rows = sum(c)/sum(P)
        rng = np.random.default_rng(SEED)
        pick = rng.integers(0, len(sums), size=(N_BOOT, len(sums)))
        lvals = sums.c.values[pick].sum(1) / sums.P.values[pick].sum(1)
        cls = disc.cls.value_counts().to_dict()
        clm = disc.cls_mark.value_counts().to_dict()
        t1[gname] = {"coins": len(d), "var_share_index": sv, "ci95": [lo, hi], "boot_sd": sd,
                     "var_share_index_mark": svm, "ci95_mark": [mlo, mhi],
                     "level_share_index_discount_months": ls, "level_ci95": [float(np.percentile(lvals, 2.5)), float(np.percentile(lvals, 97.5))],
                     "mean_Pbar_bp": float(d.Pbar.mean()), "mean_cbar_bp": float(d.cbar.mean()), "mean_fbar_bp": float(d.fbar.mean()),
                     "mean_pbar_mark_bp": float(d.pbar.mean()), "mean_abar_mark_bp": float(d.abar.mean()),
                     "sd_Pbar": float(d.Pbar.std()), "sd_cbar": float(d.cbar.std()), "sd_fbar": float(d.fbar.std()),
                     "corr_Pbar_cbar": float(np.corrcoef(d.Pbar, d.cbar)[0, 1]),
                     "discount_coin_months": int(len(disc)), "classes": {k: int(v) for k, v in cls.items()},
                     "classes_mark": {k: int(v) for k, v in clm.items()},
                     "index_driven_share_of_classified": float(cls.get("index", 0) / max(cls.get("index", 0) + cls.get("flow", 0), 1)),
                     "discount_months_mean_P_c_f_bp": [float(disc.P.mean()), float(disc.c.mean()), float(disc.f.mean())]}
    both = coin.pivot_table(index="key", columns="G", values=["Pbar", "cbar"]).dropna()
    t1["common_coins"] = int(len(both))
    for gname in ("BN", "HL"):
        if len(both):
            t1[f"{gname}_on_common"] = ig.var_share(both[("Pbar", gname)], both[("cbar", gname)])
    t1["corr_cbar_BN_HL_common"] = float(np.corrcoef(both[("cbar", "BN")], both[("cbar", "HL")])[0, 1]) if len(both) > 2 else None
    agree = cm[cm.discount].pivot_table(index=["key", "month"], columns="G", values="cls", aggfunc="first").dropna()
    t1["class_agreement_BN_HL"] = float((agree.get("BN") == agree.get("HL")).mean()) if len(agree) else None
    # hourly HL sensitivity, 2026-06..09
    hrows = []
    for s in symbols():
        mark, index, g = kraken_1h("mark", s["kraken"]), kraken_1h("spot", s["kraken"]), hl_hourly(s["hyperliquid"])
        j = pd.concat([mark.rename("mark"), index.rename("index"), g.rename("g")], axis=1).dropna()
        if len(j) < 24 * MIN_SNAP // 2:
            continue
        j["g"] = j.g * ig.pow10_factor(j["index"], j.g)
        lr = 1e4 * np.log(j["index"] / j.g)
        if abs(float(lr.median())) > ID_TOL_BP:
            continue
        j = j[lr.abs() <= OUT_BP]
        p, a, c = ig.terms(j["mark"], j["index"], j.g)
        hrows.append({"key": s["key"], "n": len(j), "pbar": p.mean(), "abar": a.mean(), "cbar": c.mean()})
    hd = pd.DataFrame(hrows)
    if len(hd) > 10:
        lo, hi, sd = ig.boot(hd.pbar.values, hd.cbar.values, n=N_BOOT, seed=SEED)
        t1["HL_hourly_2026_06_09"] = {"coins": len(hd), "var_share_index": ig.var_share(hd.pbar, hd.cbar),
                                      "ci95": [lo, hi], "level_share_index": ig.level_share(hd.pbar, hd.cbar),
                                      "mean_pbar_bp": float(hd.pbar.mean()), "mean_cbar_bp": float(hd.cbar.mean())}
    hd.to_csv(RES / "coin_hl_hourly.csv", index=False)
    sv = {g: t1[g]["var_share_index"] for g in ("BN", "HL") if g in t1}
    lo = {g: t1[g]["ci95"][0] for g in sv}
    hi = {g: t1[g]["ci95"][1] for g in sv}
    if len(sv) == 2 and all(v >= 0.5 for v in sv.values()) and all(v > 0 for v in lo.values()):
        verdict = "INDEX"
    elif len(sv) == 2 and all(v < 0.5 for v in hi.values()):
        verdict = "FLOW"
    else:
        verdict = "MIXED"
    t1["verdict"] = verdict
    t1["t3_runs"] = bool(len(sv) == 2 and all(v >= 0.5 for v in sv.values()))
    out["T1"] = t1
    (RES / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float), flush=True)
    # T2: index bias (bp of index above G = -cbar) on composition
    thin = {s["kraken"]: thin_proxy(s["kraken"]) for s in symbols()}
    t2 = {}
    names = ["n_const", "usd_fiat_share", "has_kraken", "has_binance", "log10_vol_usd"]
    for gname, d in coin.groupby("G"):
        m = d.merge(comp, on="symbol").assign(log10_vol_usd=lambda x: x.symbol.map(thin)).dropna(subset=names)
        print("T2", gname, len(m), m[names].std().round(3).to_dict(), flush=True)
        r = ols_hc1((-m.cbar).values, m[names].values.astype(float), names)
        rho = float(pd.Series(-m.cbar.values).corr(pd.Series(m.n_const.values), method="spearman"))
        t2[gname] = r | {"spearman_bias_n_const": rho}
    from math import erfc, sqrt
    pv = {nm: max(erfc(abs(t2[g][nm]["t"]) / sqrt(2)) for g in t2) for nm in names}
    same = {nm: len({np.sign(t2[g][nm]["b"]) for g in t2}) == 1 for nm in names}
    order = sorted(names, key=lambda k: pv[k])
    holm, run_max = {}, 0.0
    for r_, nm in enumerate(order):
        run_max = max(run_max, min(1.0, (len(names) - r_) * pv[nm]))
        holm[nm] = run_max
    t2["holm_p_max_over_G"] = holm
    t2["pass_vars"] = [nm for nm in names if holm[nm] < 0.05 and same[nm]]
    comp.to_csv(RES / "composition.csv", index=False)
    out["T2"] = t2
    # T4: monthly decomposition, funding-equivalent bp/day (x3), all coins and discount coin-months
    t4 = []
    for (gname, m), g in cm.groupby(["G", "month"]):
        dd = g[g.discount]
        t4.append({"G": gname, "month": m, "coins": len(g), "fund_bp_day": 3 * g.P.mean(), "index_bp_day": 3 * g.c.mean(),
                   "flow_bp_day": 3 * g.f.mean(), "disc_coins": len(dd),
                   "disc_fund_bp_day": 3 * dd.P.mean() if len(dd) else np.nan,
                   "disc_index_bp_day": 3 * dd.c.mean() if len(dd) else np.nan,
                   "disc_flow_bp_day": 3 * dd.f.mean() if len(dd) else np.nan,
                   "xsd_fund": 3 * g.P.std(), "xsd_index": 3 * g.c.std(), "xsd_flow": 3 * g.f.std(),
                   "var_share_index": ig.var_share(g.P, g.c) if len(g) > 5 else np.nan})
    pd.DataFrame(t4).to_csv(RES / "monthly.csv", index=False)
    out["T4_rows"] = len(t4)
    (RES / "summary.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["power", "power_diag", "run"])
    a = ap.parse_args(argv)
    {"power": power, "power_diag": power_diag, "run": run}[a.cmd]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
