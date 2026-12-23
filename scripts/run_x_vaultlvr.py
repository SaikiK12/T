"""R891 x_vaultlvr_v1: do HLP / LLP returns fall with realised variance (LVR, Glosten-Milgrom) and rise with
liquidation volume? Plus a real-time deposit rule against Livret A after tax. VAULTLVR unit, 2026-12-23.

    python scripts/run_x_vaultlvr.py power   # predictors and window stamps only, no vault return is read
    python scripts/run_x_vaultlvr.py run     # verifies the frozen PREREG first, then every statistic

Every source is cut at 2026-10-01 00:00 UTC at read time: parquet through a pyarrow filter, CSV and JSON rows are
skipped before their values are parsed (files are time-ordered; the reader stops at the first row at or after the cut).
"""
import argparse
import csv
import glob
import gzip
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lab import prereg  # noqa: E402
from lab import vault_lvr as vl  # noqa: E402
from lab.vault_nav import pnl_step_returns  # noqa: E402

LANE = ROOT / "experiments" / "x_vaultlvr_v1"
PREREG = LANE / "PREREG.md"
OUT = LANE / "results"
CUT_MS = 1790812800000  # 2026-10-01T00:00:00Z
START_MS = 1672444800000  # 2022-12-31T00:00:00Z (one day before Kraken's first liquidation bucket)
H = 3600000
DAY = 86400000
VAULTS = ROOT / "data" / "vaults_20261222"
KR_LIQ = ROOT / "data" / "kraken_analytics_20261222" / "daily" / "liquidation-volume"
KR_UNIV = ROOT / "data" / "kraken_analytics_20261222" / "universe.csv"
KR_1H = ROOT / "data" / "deepbid_20261223" / "kraken_trade_1h"
BN_1H = ROOT / "data" / "klines_1h"
TARDIS_BN = ROOT / "data" / "tardis_free" / "liquidations" / "binance-futures"
# Cited outcome sd for power only (vaults review, docs/reviews/vaults_repro_20261222/power.csv rows 2-10)
SD_LLP_ALL_BP, SD_LLP_2026_BP, SD_HLP_STEP_BP = 101.907, 8.033, 45.407
NW_LAG = {"LLP": 7, "HLP": 2}
DEFF = {"LLP": 2.0, "HLP": 1.5}
COST_RT_BP = 12.0  # one round trip at 1x: 10 bp EUR->USDC->EUR (vaults review) + two ~1 USD transfers on 10k EUR
MIN_TRAIN = {"LLP": 26, "HLP": 13}
BLOCK_DAYS = 7


# ---------------------------------------------------------------- readers (cut at read time)
def read_csv_before(path, cut_ms=CUT_MS):
    """Rows of a time-ordered CSV whose first field (ms) is below the cut; stops at the first row at or after it."""
    out = []
    with open(path) as f:
        r = csv.reader(f)
        header = next(r)
        for row in r:
            if int(row[0]) >= cut_ms:
                break
            out.append(row)
    return header, out


def read_stamps(path):
    _, rows = read_csv_before(path)
    return np.array([int(r[0]) for r in rows], dtype=np.int64)


def llp_windows(with_returns):
    path = VAULTS / "llp_share_prices.csv"
    if not with_returns:
        ts = read_stamps(path)
        return pd.DataFrame({"t0": ts[:-1], "t1": ts[1:]})
    _, rows = read_csv_before(path)
    ts = np.array([int(r[0]) for r in rows], dtype=np.int64)
    p = np.array([float(r[1]) for r in rows])
    return pd.DataFrame({"t0": ts[:-1], "t1": ts[1:], "ret": p[1:] / p[:-1] - 1.0})


def hlp_windows(with_returns):
    path = VAULTS / "hlp_alltime.csv"
    if not with_returns:
        ts = read_stamps(path)
        return pd.DataFrame({"t0": ts[:-1], "t1": ts[1:]})
    _, rows = read_csv_before(path)
    ts = np.array([int(r[0]) for r in rows], dtype=np.int64)
    av = pd.Series([float(r[1]) for r in rows])
    pnl = pd.Series([float(r[2]) for r in rows])
    st = pnl_step_returns(av, pnl)
    return pd.DataFrame({"t0": ts[:-1], "t1": ts[1:], "ret": st["simple"].to_numpy(), "a0": st["a0"].to_numpy()})


def read_parquet_before(path, tcol, cols):
    return pq.read_table(path, columns=cols, filters=[(tcol, "<", CUT_MS), (tcol, ">=", START_MS)]).to_pandas()


# ---------------------------------------------------------------- hourly panels
HOURS = np.arange(START_MS, CUT_MS, H, dtype=np.int64)  # bar open times
HOUR_END = HOURS + H


def hourly_r2(close_by_open):
    """Squared hourly log returns on the HOURS grid (index = bar open time of the second bar), capped at 0.25."""
    c = pd.Series(close_by_open).reindex(HOURS)
    lr = np.log(c / c.shift(1))
    r2 = np.minimum(lr.to_numpy() ** 2, 0.25)
    return r2  # NaN where either bar is missing


def binance_rv_panel():
    out = {}
    for sym in ("BTCUSDT", "ETHUSDT"):
        df = read_parquet_before(BN_1H / f"{sym}.parquet", "t", ["t", "close"])
        out[sym] = hourly_r2(df.set_index("t")["close"])
    return out


def kraken_panels():
    univ = pd.read_csv(KR_UNIV)
    r2, usdvol, close_day = {}, {}, {}
    for sym in univ["symbol"]:
        f = KR_1H / f"{sym}.parquet"
        if not f.exists():
            continue
        df = read_parquet_before(f, "time", ["time", "close", "volume"]).drop_duplicates("time").set_index("time")
        r2[sym] = hourly_r2(df["close"])
        day = (df.index // DAY) * DAY
        usdvol[sym] = (df["volume"] * df["close"]).groupby(day).sum()
        close_day[sym] = df["close"].groupby(day).mean()
    return r2, pd.DataFrame(usdvol), pd.DataFrame(close_day)


def kraken_liq_usd(close_day):
    """Daily USD liquidation volume summed over the universe: base-unit volume x the day's mean hourly close."""
    tot = {}
    miss = 0
    for f in sorted(KR_LIQ.glob("PF_*.json")):
        sym = f.stem
        d = json.load(open(f))
        ts, vals = d["timestamp"], d["data"]
        for t, v in zip(ts, vals):
            t_ms = int(t) * 1000
            if t_ms + DAY > CUT_MS:
                break
            if v is None or t_ms < START_MS:
                continue
            if sym not in close_day or t_ms not in close_day.index or not np.isfinite(close_day.at[t_ms, sym]):
                miss += float(v) > 0
                continue
            tot[t_ms] = tot.get(t_ms, 0.0) + float(v) * float(close_day.at[t_ms, sym])
    s = pd.Series(tot).sort_index()
    return s, int(miss)


# ---------------------------------------------------------------- window features
def window_sum(arr, t0, t1):
    """Sum and count of finite hourly values whose bar END is in (t0, t1]."""
    a = np.nan_to_num(arr, nan=0.0)
    cs = np.concatenate([[0.0], np.cumsum(a)])
    cn = np.concatenate([[0], np.cumsum(np.isfinite(arr))])
    lo = np.searchsorted(HOUR_END, t0, side="right")
    hi = np.searchsorted(HOUR_END, t1, side="right")
    return cs[hi] - cs[lo], cn[hi] - cn[lo], hi - lo


def features(win, bn, kr_r2, kr_vol, liq):
    t0, t1 = win["t0"].to_numpy(), win["t1"].to_numpy()
    days = (t1 - t0) / DAY
    f = pd.DataFrame({"t0": t0, "t1": t1, "days": days})
    for sym, arr in bn.items():
        s, n, e = window_sum(arr, t0, t1)
        f[f"rv_{sym[:3].lower()}"] = np.where(n >= 0.8 * e, s * e / np.maximum(n, 1), np.nan) / days
    f["rv_mkt"] = (f["rv_btc"] + f["rv_eth"]) / 2.0
    # universe: Kraken USD-volume weighted (30 UTC days before the window's start day), coverage >= 80%
    w30 = kr_vol.sort_index().rolling(30, min_periods=20).sum().shift(1)
    start_day = (t0 // DAY) * DAY
    num = np.zeros(len(win))
    den = np.zeros(len(win))
    ncoin = np.zeros(len(win), dtype=int)
    for sym, arr in kr_r2.items():
        s, n, e = window_sum(arr, t0, t1)
        w = w30[sym].reindex(start_day).to_numpy() if sym in w30 else np.full(len(win), np.nan)
        ok = (n >= 0.8 * e) & np.isfinite(w) & (w > 0)
        rv = np.where(ok, s * e / np.maximum(n, 1), 0.0) / days
        num += np.where(ok, w * rv, 0.0)
        den += np.where(ok, w, 0.0)
        ncoin += ok
    f["rv_univ"] = np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)
    f["n_coins"] = ncoin
    # liquidations: each Kraken UTC day weighted by its overlap with the window
    lt = liq.index.to_numpy(dtype=np.int64)
    lv = liq.to_numpy()
    lw = np.empty(len(win))
    for i in range(len(win)):
        sel = (lt + DAY > t0[i]) & (lt < t1[i])
        frac = vl.overlap_fraction(lt[sel], DAY, t0[i], t1[i])
        lw[i] = float((lv[sel] * frac).sum()) if sel.any() else np.nan
    f["liq_usd_day"] = lw / days
    f["log_liq"] = np.log(np.maximum(f["liq_usd_day"], 1.0))
    end = pd.to_datetime(t1, unit="ms", utc=True)
    f["quarter"] = [f"{d.year}Q{(d.month - 1) // 3 + 1}" for d in end]
    f["half"] = [f"{d.year}H{1 if d.month <= 6 else 2}" for d in end]
    return f


def build_panel(vault, with_returns):
    win = llp_windows(with_returns) if vault == "LLP" else hlp_windows(with_returns)
    return win


def design(f, cols, fe_col):
    X = [f[c].to_numpy(float) for c in cols]
    names = list(cols)
    if fe_col:
        levels = sorted(f[fe_col].unique())
        for lv in levels[1:]:
            X.append((f[fe_col] == lv).to_numpy(float))
            names.append(f"fe_{lv}")
    X = np.column_stack([np.ones(len(f))] + X)
    return X, ["const"] + names


def partial_sd(f, target, others, fe_col):
    X, _ = design(f, others, fe_col)
    y = f[target].to_numpy(float)
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return float(np.std(y - X @ b, ddof=X.shape[1]))


# ---------------------------------------------------------------- shared inputs
def load_inputs():
    bn = binance_rv_panel()
    kr_r2, kr_vol, close_day = kraken_panels()
    liq, miss = kraken_liq_usd(close_day)
    return bn, kr_r2, kr_vol, close_day, liq, miss


def fe_for(vault):
    return "quarter" if vault == "LLP" else "half"


def prepare(vault, with_returns, inputs):
    bn, kr_r2, kr_vol, close_day, liq, _ = inputs
    win = build_panel(vault, with_returns)
    f = features(win, bn, kr_r2, kr_vol, liq)
    keep = np.ones(len(f), dtype=bool)
    if with_returns:
        f["ret"] = win["ret"].to_numpy()
        f["ret_day"] = f["ret"] / f["days"]
        keep = np.isfinite(f["ret"].to_numpy())
    f = f[keep & np.isfinite(f["rv_mkt"]) & np.isfinite(f["rv_univ"]) & np.isfinite(f["liq_usd_day"])
          & (f["liq_usd_day"] > 0)].reset_index(drop=True)
    if vault == "HLP":
        f = f[f["t0"] >= 1683000000000].reset_index(drop=True)  # first allTime point 2023-05-10
    f["zL"] = (f["log_liq"] - f["log_liq"].mean()) / f["log_liq"].std(ddof=1)
    f["lowL"] = f["log_liq"] <= f["log_liq"].median()
    return f


# ---------------------------------------------------------------- power (no vault return read)
def cmd_power():
    inputs = load_inputs()
    res = {"cut_utc": "2026-10-01T00:00:00Z", "liq_days": int(len(inputs[4])), "liq_missing_price_rows": inputs[5]}
    for vault in ("LLP", "HLP"):
        f = prepare(vault, False, inputs)
        fe = fe_for(vault)
        sd_y = [SD_LLP_ALL_BP, SD_LLP_2026_BP] if vault == "LLP" else [SD_HLP_STEP_BP]
        lo = f[f["lowL"]].reset_index(drop=True)
        rows = {"n": int(len(f)), "n_lowL": int(len(lo)), "first_t0": str(pd.to_datetime(f["t0"].iloc[0], unit="ms")),
                "last_t1": str(pd.to_datetime(f["t1"].iloc[-1], unit="ms")), "fe": fe,
                "mean_days": float(f["days"].mean()), "corr_rvmkt_zL": float(np.corrcoef(f["rv_mkt"], f["zL"])[0, 1]),
                "corr_rvmkt_rvuniv": float(np.corrcoef(f["rv_mkt"], f["rv_univ"])[0, 1]),
                "mean_rv_mkt_sigma_day": float(np.sqrt(f["rv_mkt"].mean())),
                "mean_n_coins": float(f["n_coins"].mean())}
        for rvc in ("rv_mkt", "rv_univ"):
            sx_m1 = partial_sd(f, rvc, ["zL"], fe)
            sx_m2 = partial_sd(lo, rvc, [], fe)
            sz = partial_sd(f, "zL", [rvc], fe)
            for sdb in sd_y:
                sdy = sdb / 1e4  # fraction per day (HLP: per-day return of a step, sd of step bp / days handled below)
                if vault == "HLP":
                    sdy = sdb / 1e4 / rows["mean_days"]
                key = f"{rvc}_sd{sdb:.0f}"
                m1 = vl.mde_slope(sdy, sx_m1, len(f), DEFF[vault])
                m2 = vl.mde_slope(sdy, sx_m2, len(lo), DEFF[vault])
                mz = vl.mde_slope(sdy, sz, len(f), DEFF[vault])
                rows[key] = {"partial_sd_rv_M1": sx_m1, "partial_sd_rv_M2_lowL": sx_m2,
                             "mde_bRV_M1": m1, "mde_cpmm_multiple_M1": m1 / 0.125,
                             "mde_bRV_M2_lowL": m2, "mde_cpmm_multiple_M2_lowL": m2 / 0.125,
                             "mde_bL_bp_day_per_sd": mz * 1e4,
                             "lvr_cpmm_bp_day_at_mean_rv": float(vl.lvr_per_day(f[rvc].mean()) * 1e4)}
        res[vault] = rows
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "power.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


# ---------------------------------------------------------------- statistics (after the freeze)
def fit(f, ycol, cols, fe_col, lag, test_col):
    X, names = design(f, cols, fe_col)
    o = vl.ols_robust(f[ycol].to_numpy(float), X, lag)
    j = names.index(test_col)
    se = max(o["se_hc1"][j], o["se_nw"][j])
    t = o["beta"][j] / se
    return {"coef": float(o["beta"][j]), "se_hc1": float(o["se_hc1"][j]), "se_nw": float(o["se_nw"][j]),
            "se_used": float(se), "t": float(t), "p": vl.two_sided_p(t), "n": int(o["n"])}


def regressions(vault, f):
    fe, lag = fe_for(vault), NW_LAG[vault]
    lo = f[f["lowL"]].reset_index(drop=True)
    out = {}
    for rvc in ("rv_mkt", "rv_univ"):
        out[f"M1_{rvc}_bRV"] = fit(f, "ret_day", [rvc, "zL"], fe, lag, rvc)
        out[f"M1_{rvc}_bL"] = fit(f, "ret_day", [rvc, "zL"], fe, lag, "zL")
        out[f"M2_{rvc}_lowL_bRV"] = fit(lo, "ret_day", [rvc], fe, lag, rvc)
    g = f.copy()
    out["R_noFE_bRV"] = fit(g, "ret_day", ["rv_mkt", "zL"], None, lag, "rv_mkt")
    out["R_noFE_bL"] = fit(g, "ret_day", ["rv_mkt", "zL"], None, lag, "zL")
    q1, q99 = g["ret_day"].quantile([0.01, 0.99])
    g["ret_w"] = g["ret_day"].clip(q1, q99)
    out["R_wins_bRV"] = fit(g, "ret_w", ["rv_mkt", "zL"], fe, lag, "rv_mkt")
    out["R_wins_bL"] = fit(g, "ret_w", ["rv_mkt", "zL"], fe, lag, "zL")
    for k, v in out.items():
        if "bRV" in k:
            v["cpmm_multiple"] = float(vl.cpmm_multiple(v["coef"]))
            v["ci95"] = [v["coef"] - 1.96 * v["se_used"], v["coef"] + 1.96 * v["se_used"]]
        else:
            v["bp_day_per_sd"] = v["coef"] * 1e4
    return out


def periods(vault, f):
    """Decision periods: LLP blocks of 7 consecutive daily windows; HLP each 14-day step."""
    if vault == "HLP":
        p = f[["t0", "t1", "days", "rv_mkt", "liq_usd_day", "ret"]].copy()
        p["ret_day_bp"] = p["ret"] / p["days"] * 1e4
        return p.reset_index(drop=True)
    rows = []
    for b in range(len(f) // BLOCK_DAYS):
        s = f.iloc[b * BLOCK_DAYS:(b + 1) * BLOCK_DAYS]
        days = float(s["days"].sum())
        gross = float(np.prod(1.0 + s["ret"].to_numpy()) - 1.0)
        rows.append({"t0": int(s["t0"].iloc[0]), "t1": int(s["t1"].iloc[-1]), "days": days,
                     "rv_mkt": float((s["rv_mkt"] * s["days"]).sum() / days),
                     "liq_usd_day": float((s["liq_usd_day"] * s["days"]).sum() / days),
                     "ret": gross, "ret_day_bp": gross / days * 1e4})
    return pd.DataFrame(rows)


def deposit_rule(vault, f):
    p = periods(vault, f)
    X = np.column_stack([p["rv_mkt"], np.log(p["liq_usd_day"]), p["ret_day_bp"]])
    y_next = np.concatenate([p["ret_day_bp"].to_numpy()[1:], [np.nan]])
    pred = vl.expanding_predictions(X, y_next, MIN_TRAIN[vault])
    thr = vl.pretax_hurdle_bp_day(hazard_bp=vl.HAZARD_BP_DAY)
    # decision at the end of period i sets the state of period i + 1
    dec = np.isfinite(pred[:-1])
    r_next = p["ret_day_bp"].to_numpy()[1:][dec]
    d_next = p["days"].to_numpy()[1:][dec]
    flag = (pred[:-1][dec] > thr).astype(float)
    res = {"threshold_bp_day": thr, "periods": int(dec.sum()),
           "first_scored": str(pd.to_datetime(p["t0"].to_numpy()[1:][dec][0], unit="ms")) if dec.any() else None,
           "share_in": float(flag.mean()) if dec.any() else None}
    lag = 4 if vault == "LLP" else 2
    rows = []
    for mult in (1, 2, 3):
        cost = COST_RT_BP / 2.0 * mult
        s_rule, sw = vl.deposit_scores(r_next, flag, d_next, cost)
        s_all, _ = vl.deposit_scores(r_next, np.ones_like(flag), d_next, cost)
        diff = s_rule - s_all
        w = d_next / d_next.mean()  # calendar-day weights
        mean_d = float(np.average(diff, weights=w))
        X1 = np.ones((len(diff), 1))
        o = vl.ols_robust(diff * w, X1, lag)
        t = mean_d / max(o["se_hc1"][0], o["se_nw"][0]) if len(diff) > 2 else float("nan")
        row = {"cost_mult": mult, "cost_per_switch_bp": cost, "switches": int(sw.sum()),
               "rule_bp_day": float(np.average(s_rule, weights=w)), "always_bp_day": float(np.average(s_all, weights=w)),
               "diff_bp_day": mean_d, "t_diff": float(t)}
        o2 = vl.ols_robust(s_all * w, X1, lag)
        row["t_always"] = float(row["always_bp_day"] / max(o2["se_hc1"][0], o2["se_nw"][0]))
        rows.append(row)
    res["costs"] = rows
    tab = p.iloc[1:][dec].copy()
    tab["pred_bp_day"] = pred[:-1][dec]
    tab["in"] = flag
    return res, tab


def second_source(liq, bn, kr_r2):
    # (a) Kraken universe liquidation USD vs Binance USD-M liquidations (Tardis first-of-month days, USDT symbols)
    pairs = []
    for fpath in sorted(TARDIS_BN.glob("*.csv.gz")):
        day = pd.Timestamp(fpath.name[:10], tz="UTC")
        t_ms = int(day.value // 10**6)
        if t_ms + DAY > CUT_MS or t_ms < START_MS:
            continue
        tot = 0.0
        with gzip.open(fpath, "rt") as fh:
            r = csv.DictReader(fh)
            for row in r:
                if row["symbol"].endswith("USDT"):
                    tot += float(row["price"]) * float(row["amount"])
        if t_ms in liq.index:
            pairs.append((fpath.name[:10], float(liq.at[t_ms]), tot))
    a = pd.DataFrame(pairs, columns=["day", "kraken_usd", "binance_usd"])
    la, lb = np.log(a["kraken_usd"]), np.log(a["binance_usd"])
    out = {"liq_days": int(len(a)), "pearson_log": float(np.corrcoef(la, lb)[0, 1]),
           "spearman": float(a["kraken_usd"].rank().corr(a["binance_usd"].rank())),
           "median_ratio_binance_over_kraken": float((a["binance_usd"] / a["kraken_usd"]).median())}
    # (b) daily RV: Binance BTCUSDT vs Kraken PF_XBTUSD (UTC days)
    days = np.arange(START_MS + DAY, CUT_MS, DAY, dtype=np.int64)
    sb, nb, eb = window_sum(bn["BTCUSDT"], days - DAY, days)
    sk, nk, ek = window_sum(kr_r2["PF_XBTUSD"], days - DAY, days)
    ok = (nb >= 20) & (nk >= 20)
    out["rv_days"] = int(ok.sum())
    out["rv_corr_btc_binance_kraken"] = float(np.corrcoef(sb[ok], sk[ok])[0, 1])
    out["rv_mean_ratio_kraken_over_binance"] = float(sk[ok].mean() / sb[ok].mean())
    return out, a


def cmd_run():
    sha = prereg.verify(PREREG)
    OUT.mkdir(parents=True, exist_ok=True)
    inputs = load_inputs()
    bn, kr_r2, kr_vol, close_day, liq, miss = inputs
    summary = {"prereg_sha256": sha, "cut_utc": "2026-10-01T00:00:00Z", "liq_missing_price_rows": miss}
    log = []
    tests = []
    for vault in ("LLP", "HLP"):
        f = prepare(vault, True, inputs)
        f.to_csv(OUT / f"panel_{vault.lower()}.csv", index=False)
        reg = regressions(vault, f)
        dep, tab = deposit_rule(vault, f)
        tab.to_csv(OUT / f"deposit_{vault.lower()}.csv", index=False)
        desc = {"n": int(len(f)), "n_lowL": int(f["lowL"].sum()),
                "first": str(pd.to_datetime(f["t0"].iloc[0], unit="ms")),
                "last": str(pd.to_datetime(f["t1"].iloc[-1], unit="ms")),
                "mean_ret_bp_day": float(np.average(f["ret_day"], weights=f["days"]) * 1e4),
                "sd_ret_day_bp": float(f["ret_day"].std() * 1e4),
                "mean_rv_mkt_bp2": float(f["rv_mkt"].mean() * 1e4),
                "lvr_cpmm_bp_day_mean_rv_mkt": float(vl.lvr_per_day(f["rv_mkt"].mean()) * 1e4),
                "lvr_cpmm_bp_day_mean_rv_univ": float(vl.lvr_per_day(f["rv_univ"].mean()) * 1e4),
                "corr_ret_rvmkt": float(np.corrcoef(f["ret_day"], f["rv_mkt"])[0, 1]),
                "corr_ret_zL": float(np.corrcoef(f["ret_day"], f["zL"])[0, 1])}
        # five most negative / positive windows with their features
        ext = f.sort_values("ret_day").iloc[np.r_[0:5, -5:0]][["t1", "ret", "rv_mkt", "liq_usd_day", "zL"]].copy()
        ext["t1"] = pd.to_datetime(ext["t1"], unit="ms").astype(str)
        desc["extremes"] = ext.to_dict(orient="records")
        summary[vault] = {"describe": desc, "regressions": reg, "deposit_rule": dep}
        tests.append((f"{vault} H1 M2_rv_mkt_lowL_bRV<0", reg["M2_rv_mkt_lowL_bRV"]))
        tests.append((f"{vault} H2 M1_rv_mkt_bL>0", reg["M1_rv_mkt_bL"]))
    adj = vl.holm([t[1]["p"] for t in tests])
    verdicts = {}
    for (name, v), pa in zip(tests, adj):
        want_neg = "<0" in name
        good = (v["t"] <= -1.96) if want_neg else (v["t"] >= 1.96)
        bad = (v["t"] >= 1.96) if want_neg else (v["t"] <= -1.96)
        verdicts[name] = {"coef": v["coef"], "t": v["t"], "holm_p": float(pa),
                          "result": "SUPPORTED" if (good and pa <= 0.05) else ("REVERSED" if (bad and pa <= 0.05)
                                                                              else "NOT SUPPORTED")}
    summary["primary_tests"] = verdicts
    for vault in ("LLP", "HLP"):
        h1 = verdicts[f"{vault} H1 M2_rv_mkt_lowL_bRV<0"]["result"] == "SUPPORTED"
        h2 = verdicts[f"{vault} H2 M1_rv_mkt_bL>0"]["result"] == "SUPPORTED"
        summary[vault]["verdict"] = "CONFIRMED" if (h1 and h2) else ("PARTIAL" if (h1 or h2) else "NULL")
        c2 = summary[vault]["deposit_rule"]["costs"][1]
        summary[vault]["deposit_verdict"] = "PASS0" if (c2["diff_bp_day"] > 0 and c2["t_diff"] >= 1.96) else "NULL"
    src, pairs = second_source(liq, bn, kr_r2)
    pairs.to_csv(OUT / "second_source_liq.csv", index=False)
    summary["second_source"] = src
    summary["trials"] = 22
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=float) + "\n")
    print(json.dumps(summary, indent=1, default=float))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["power", "run"])
    a = ap.parse_args()
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    cmd_power() if a.cmd == "power" else cmd_run()


if __name__ == "__main__":
    main()
