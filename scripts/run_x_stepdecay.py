"""x_stepdecay_v1 (R923): is CARRY_KHL's 2026 compression a step at Kraken's 2026-06-02 PF_ funding formula change,
or a smooth decay? (STEPDECAY, 2026-12-23; H-STEP; methods M1307 break model, M1308 forward read)

Kraken's hourly PF_ funding is the hour's average premium / n, capped: n = 24, cap 0.25%/h before 2026-06-02 and
n = 8, cap 0.5%/h from it (R920's frozen PREREG, Step 1). H-STEP: the compression of the Kraken-minus-HL gap is mainly
a level shift at that date (arbitrage pulls the perps to the index three times harder), so the forward expectation
is the post-change level, not SEGMENT's 6.1-month half-life.

Steps (experiments/x_stepdecay_v1/PREREG.md):
- power: whole-window series statistics only (no statistic split at the event) -> power.json. Before the freeze.
- run (gate 0, seen rows < 2026-10-01 filtered at read time): T1 break model + placebo on the persistent gap S1,
  the premium dispersion S2, the HL control S3 and the daily-|D| label S1b; T2 labels (R275's book before/after the
  event, monthly path, half-life); T3 label (funding-to-premium slope by day) -> results/. Verifies the PREREG.
- forward (T2, decisive): the same book on 2026-10-01..2027-06-29, read on or after 2027-06-30T01:00Z, against the
  post-event seen level x the midpoint of the step and decay shares -> results/forward.json.

Paper only: public data already held; nothing here can place an order or read a key.

usage: python scripts/run_x_stepdecay.py power|run
       python scripts/run_x_stepdecay.py forward --root data/xfund_eea_fwd [--layout carrylane]
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg, stepdecay as sd, xfund  # noqa: E402
import run_x_shortsel as ss  # noqa: E402  (R877's frozen book helpers, imported unchanged)

LANE = ROOT / "experiments" / "x_stepdecay_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
POOL = ROOT / "data" / "allvenue_funding"
FUND = POOL / "panel_funding_hourly.parquet"
CANDLES = ROOT / "data" / "index_gap_20261223"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"

DAY, H = xfund.DAY, xfund.H
ms = ss.ms
CUT_MS = 1_790_812_800_000                 # 2026-10-01 00:00 UTC: no row at or after this is read in power/run
assert CUT_MS == ms("2026-10-01")
E_MS = ms("2026-06-02")                    # Kraken's formula change (R920 Step 1)
E_DAY = E_MS // DAY
FIRST_DAY = ms("2025-12-17") // DAY        # Kraken's published funding starts 2025-12-17 09:00
LAST_DAY = ms("2026-09-30") // DAY
FALL = ("2026-01-15", "2026-09-15")        # the January-to-September fall decomposed by the break model
WINS_BP = ss.WINS_BP                       # R895's frozen 1st/99th percentiles of daily D (-87.76, +159.20)
MIN_ROWS, TRAIL, TRAIL_MIN, MIN_COINS = 20, 14, 10, 30
LAG_SERIES, LAG_BOOK = 21, 10
DONUT = TRAIL - 1                          # days E..E+12: trailing 14-day windows that straddle the event
K, N_COINS = 20, 111                       # R275 / R508: 20 slots on the 111-coin table
COSTS = ss.COSTS                           # 7 / 14 / 21 bp per leg per side
HALF_LIFE_MONTHS = 6.1                     # SEGMENT (R883) on R508's monthly net, experiments/x_segment_v1/FINDINGS.md:65
POST = ("2026-06-02", "2026-09-29")        # post-event book days (decision days) seen
FWD_FIRST, FWD_LAST_DAY = "2026-10-01", "2027-06-30"   # decisions 2026-10-01..2027-06-29, last close 06-30 00:00
FWD_WARM = ss.FWD_WARM
TOP_SLOPE = 30
TBILL, BAR = 1.13, 1.52


def day_str(d):
    return pd.Timestamp(int(d) * DAY, unit="ms").strftime("%Y-%m-%d")


# ---------------------------------------------------------------- data (seen rows only, filtered at read time)
def hourly_funding(cut=CUT_MS):
    """Panel rows for Kraken and HL main dex, guard pass, hour in [2025-12-17, cut) filtered in pyarrow."""
    t = pq.read_table(FUND, columns=["venue", "symbol", "hour", "rate_per_hour", "interval_h"],
                      filters=[("hour", ">=", FIRST_DAY * DAY), ("hour", "<", cut),
                               ("venue", "in", ["kraken", "hyperliquid"]), ("guard", "=", "pass")]).to_pandas()
    assert len(t) and t["hour"].max() < cut
    t = t[~((t["venue"] == "hyperliquid") & t["symbol"].str.contains(":"))]
    assert set(t["interval_h"].unique()) <= {1.0}
    return t


def daily_sums(t):
    """{(venue, symbol): Series day -> bp/day} on days with >= 20 hourly rows."""
    g = t.assign(day=t["hour"] // DAY).groupby(["venue", "symbol", "day"])["rate_per_hour"].agg(["sum", "count"])
    g = g[g["count"] >= MIN_ROWS]["sum"] * 1e4
    return g


def gap_matrix(table, g):
    """(day x pair) frames: D = Kraken minus HL daily funding (bp/day, clipped at R895's bounds) and HL's own."""
    days = np.arange(FIRST_DAY, LAST_DAY + 1)
    D, HLf = {}, {}
    for _, r in table.iterrows():
        try:
            k = g.loc[("kraken", r["kraken"])]
            h = g.loc[("hyperliquid", r["hyperliquid"])]
        except KeyError:
            continue
        x = (k - h).dropna()
        D[r["key"]] = x.clip(*WINS_BP).reindex(days)
        HLf[r["key"]] = h.reindex(days)
    return pd.DataFrame(D, index=days), pd.DataFrame(HLf, index=days)


def trailing_abs(M):
    """Cross-pair mean of |trailing 14-day mean| (>= 10 valid days); NaN on days with < 30 pairs."""
    r = M.rolling(TRAIL, min_periods=TRAIL_MIN).mean().abs()
    n = r.notna().sum(axis=1)
    return r.mean(axis=1).where(n >= MIN_COINS), n


def daily_abs(M):
    n = M.notna().sum(axis=1)
    return M.abs().mean(axis=1).where(n >= MIN_COINS), n


def candles(sym, kind, field="ohlc4"):
    p = CANDLES / f"kraken_{kind}_1h" / f"{sym}.json"
    if not p.exists():
        return None
    c = json.loads(p.read_text()).get("candles") or []
    if not c:
        return None
    df = pd.DataFrame(c)
    t = df["time"].astype(np.int64)
    assert t.max() < CUT_MS                    # INDEXGAP's provenance: 0 rows at or after 2026-10-01
    if field == "ohlc4":
        v = df[["open", "high", "low", "close"]].astype(float).mean(axis=1)
    else:
        v = df[field].astype(float)
    return pd.Series(v.to_numpy(), index=t.to_numpy())


def premium_hourly(table):
    """{pair key: Series candle start ms -> ln(OHLC4 mark / OHLC4 index) in bp} (R920's chosen proxy)."""
    out = {}
    for _, r in table.iterrows():
        m, s = candles(r["kraken"], "mark"), candles(r["kraken"], "spot")
        if m is None or s is None:
            continue
        j = pd.concat([m.rename("m"), s.rename("s")], axis=1).dropna()
        j = j[(j["m"] > 0) & (j["s"] > 0)]
        out[r["key"]] = np.log(j["m"] / j["s"]) * 1e4
    return out


def premium_daily(prem):
    days = np.arange(FIRST_DAY, LAST_DAY + 1)
    P = {}
    for k, s in prem.items():
        g = s.groupby(s.index // DAY).agg(["mean", "count"])
        P[k] = g[g["count"] >= MIN_ROWS]["mean"].reindex(days)
    return pd.DataFrame(P, index=days)


def series_all(table, t=None, prem=None):
    """S1 persistent gap, S1b daily |D|, S2 premium dispersion, S3 HL control (day-indexed Series) + coverage."""
    t = hourly_funding() if t is None else t
    g = daily_sums(t)
    D, HLf = gap_matrix(table, g)
    prem = premium_hourly(table) if prem is None else prem
    P = premium_daily(prem)
    s1, n1 = trailing_abs(D)
    s1b, _ = daily_abs(D)
    s2, n2 = daily_abs(P)
    s3, _ = trailing_abs(HLf)
    S = pd.DataFrame({"S1": s1, "S1b": s1b, "S2": s2, "S3": s3, "pairs_D": n1, "pairs_P": n2})
    return S, D, P, prem, t


SERIES = {"S1": DONUT, "S2": 0, "S3": DONUT, "S1b": 0}      # donut per series (trailing windows only)


def book_seen(t=None):
    """R275's book (lab.xfund via R877's helpers, unchanged) on R508's 111 pairs, K 20, seen rows < 2026-10-01."""
    table = pd.read_csv(SYMBOLS)
    prices = {v: ss.read_prices(table[v].tolist(), v) for v in ss.VENUES}
    funding, _ = ss.read_funding()
    nd = (ss.LAST - ss.T0) // DAY + 1
    u = ss.build_universe(table, prices, funding, ss.T0, nd)
    rows, trades = ss.run_book(u, K, xfund.window_start(u, [0, 1], ss.L))
    return rows, trades, prices


def nw_mean(x, lag=LAG_BOOK):
    x = np.asarray(x, float)
    b, V = sd.nw_ols(x, np.ones((len(x), 1)), lag)
    se = math.sqrt(V[0, 0])
    return {"mean": float(b[0]), "se": se, "t": float(b[0] / se) if se > 0 else float("nan"), "n": int(len(x))}


def post_level(rows, cost=COSTS["2x"]):
    sel = (rows["date"] >= pd.Timestamp(POST[0])) & (rows["date"] <= pd.Timestamp(POST[1]))
    return float(ss.net_bp(rows[sel], K, cost).mean()), int(sel.sum())


def frozen_decay_share():
    post = np.arange(ms(POST[0]) // DAY, ms(POST[1]) // DAY + 1)
    fwd = np.arange(ms(FWD_FIRST) // DAY, ms(FWD_LAST_DAY) // DAY)
    return sd.decay_share(post, fwd, HALF_LIFE_MONTHS * sd.DAYS_PER_MONTH), len(post), len(fwd)


# ---------------------------------------------------------------- power (before the freeze; no split at the event)
def power():
    t0 = time.time()
    table = pd.read_csv(SYMBOLS)
    S, D, P, prem, t = series_all(table)
    out = {"pairs_table": int(len(table)), "pairs_with_D": int(D.shape[1]), "pairs_with_premium": int(P.shape[1]),
           "event_day": day_str(E_DAY), "series": {}}
    for name, donut in SERIES.items():
        y = S[name].dropna()
        day = y.index.to_numpy(np.int64)
        X = np.column_stack([np.ones(len(y)), day - day[0]])
        b = np.linalg.lstsq(X, y.to_numpy(), rcond=None)[0]
        e = y.to_numpy() - X @ b                               # whole-window linear detrend (no split)
        phi = float(np.corrcoef(e[1:], e[:-1])[0, 1])
        sig = float(np.std(e[1:] - phi * e[:-1]))
        e_idx = int(E_DAY - day[0])
        mc = sd.ar1_power(phi, sig, len(y), e_idx, donut=donut, lag=LAG_SERIES)
        out["series"][name] = {"days": int(len(y)), "first": day_str(day[0]), "last": day_str(day[-1]),
                               "whole_window_mean": float(y.mean()), "detrended_sd": float(np.std(e)), **mc}
    # T2: the book's whole-window 2x net (no split): NW SD -> SE of a 272-day forward mean and a 120-day post mean
    rows, trades, prices = book_seen()
    x = ss.net_bp(rows, K, COSTS["2x"]).to_numpy()
    w = nw_mean(x)
    sd_eff = w["se"] * math.sqrt(w["n"])
    s_dec, n_post, n_fwd = frozen_decay_share()
    thr = sd.t2_threshold(s_dec)
    se_f, se_p = sd_eff / math.sqrt(n_fwd), sd_eff / math.sqrt(n_post)
    sdz = math.sqrt(se_f ** 2 + (thr * se_p) ** 2)
    from scipy import stats
    grid = {}
    for mu in (2.0, 3.0, 4.0, 5.0, 6.0):
        gap = (1.0 - thr) * mu                                  # E[Z] under the step model; -gap under the decay
        grid[str(mu)] = {"p_pass_if_step": float(stats.norm.cdf(gap / sdz)),
                         "p_pass_if_decay": float(stats.norm.cdf(-gap / sdz))}
    out["T2"] = {"book_days": int(len(rows)), "first": str(rows["date"].iloc[0].date()),
                 "last": str(rows["date"].iloc[-1].date()), "trades": int(len(trades)),
                 "whole_window_2x": w, "nw_effective_sd": sd_eff, "s_decay": s_dec, "s_step": 1.0, "threshold": thr,
                 "post_days": n_post, "forward_days": n_fwd, "se_forward_mean": se_f, "se_post_mean": se_p,
                 "sd_of_rule_statistic": sdz, "error_rates_by_post_level": grid}
    out["second_source_mark_vs_trade"] = mark_vs_trade(prem, prices["kraken"], table)
    out["seconds"] = round(time.time() - t0, 1)
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "power.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


def mark_vs_trade(prem, kbars, table, lo="2026-01-01", hi="2026-02-01"):
    """Second source for the candles: the close of Kraken's 23:00 mark candle against the pool's daily trade-bar
    close (the same instant, 24:00), January 2026, pairs with daily USD volume >= $100k (thin books trade rarely)."""
    rows = []
    for _, r in table.iterrows():
        m = candles(r["kraken"], "mark", "close")
        b = kbars.get(r["kraken"])
        if m is None or b is None or not len(b):
            continue
        b = b[(b["t"] >= ms(lo)) & (b["t"] < ms(hi))]
        b = b[b["close"] * b["volume"] >= 1e5]
        mk = m[(m.index >= ms(lo)) & (m.index < ms(hi)) & ((m.index % DAY) == 23 * H)]
        j = pd.DataFrame({"t": mk.index - 23 * H, "mark": mk.to_numpy()}).merge(b[["t", "close"]], on="t")
        rows.append(j.assign(pair=r["key"]))
    j = pd.concat(rows)
    rel = (j["mark"] / j["close"] - 1).abs() * 1e4
    return {"pair_days": int(len(j)), "pairs": int(j["pair"].nunique()), "median_abs_diff_bp": float(rel.median()),
            "p90_abs_diff_bp": float(rel.quantile(.9)), "corr_log": float(np.corrcoef(np.log(j["mark"]),
                                                                                    np.log(j["close"]))[0, 1])}


# ---------------------------------------------------------------- run (gate 0; after the freeze)
def se_calibrated(name):
    """The frozen Monte Carlo SDs of b, c, d for a series (power.json, hashed in the PREREG)."""
    m = json.loads((LANE / "power.json").read_text())["series"][name]
    return {"b": m["true_se_b"], "c": m["true_se_c"], "d": m["true_se_d"]}


def t1_series(S, se_cal=None):
    out = {}
    fall_from, fall_to = ms(FALL[0]) // DAY, ms(FALL[1]) // DAY
    for name, donut in SERIES.items():
        y = S[name]
        ok = y.notna()
        day = y.index.to_numpy(np.int64)[ok.to_numpy()]
        v = y.to_numpy()[ok.to_numpy()]
        pl = sd.placebo(v, day, E_DAY, LAG_SERIES, donut)
        fit = pl["event"]
        fall = sd.fall_parts(fit, fall_from, fall_to, E_DAY)
        obs = {"jan15_30d_mean": float(y[(y.index >= fall_from - 15) & (y.index < fall_from + 15)].mean()),
               "sep_mean": float(y[(y.index >= ms("2026-09-01") // DAY)].mean())}
        out[name] = {"donut": donut, "fit": fit, "fall": fall, "observed": obs,
                     "placebo_n": pl["n_placebo"], "placebo_p": pl["p_one_sided"], "placebo_rank": pl["rank_most_negative"],
                     "placebo_c_quantiles": [float(np.quantile([c for _, c in pl["placebo"]], q))
                                             for q in (0.05, 0.10, 0.5, 0.9)],
                     "se_calibrated": (se_cal or {}).get(name),
                     "t_calibrated": sd.calibrated_t(fit, (se_cal or {}).get(name)),
                     "verdict": sd.classify(fit, pl["p_one_sided"], fall, se_cal=(se_cal or {}).get(name)),
                     "verdict_nw_t": sd.classify(fit, pl["p_one_sided"], fall)}
    out["T1"] = sd.t1_verdict(out["S1"]["verdict"], out["S2"]["verdict"], out["S3"]["verdict"])
    return out


def t2_gate0(rows):
    out = {"book_days": int(len(rows)), "first": str(rows["date"].iloc[0].date()),
           "last": str(rows["date"].iloc[-1].date()), "cells": {}}
    post = (rows["date"] >= pd.Timestamp(POST[0])).to_numpy()
    for c, cv in COSTS.items():
        x = ss.net_bp(rows, K, cv).to_numpy()
        b, V = sd.nw_ols(x, np.column_stack([np.ones(len(x)), post.astype(float)]), LAG_BOOK)
        se = math.sqrt(V[1, 1])
        out["cells"][c] = {"pre": nw_mean(x[~post]), "post": nw_mean(x[post]),
                           "post_minus_pre": {"diff": float(b[1]), "se": se, "t": float(b[1] / se)}}
    x2 = ss.net_bp(rows, K, COSTS["2x"])
    mo = rows["date"].dt.strftime("%Y-%m")
    path = x2.groupby(mo).mean()
    out["monthly_2x"] = {k: float(v) for k, v in path.items()}
    out["half_life_rebuilt_2x"] = sd.monthly_half_life(path.to_numpy())
    day = (rows["date"].astype("int64") // 10**6 // DAY).to_numpy(np.int64)
    out["its_book_2x"] = sd.its_fit(x2.to_numpy(), day, E_DAY, LAG_BOOK, 0)
    n_post, n = post_level(rows)
    s_dec, n_p, n_f = frozen_decay_share()
    out["N_post_2x"] = n_post
    out["N_post_days"] = n
    out["s_decay"] = s_dec
    out["threshold_share"] = sd.t2_threshold(s_dec)
    out["threshold_bp_day"] = sd.t2_threshold(s_dec) * n_post
    out["step_forecast_bp_day"] = n_post
    out["decay_forecast_bp_day"] = s_dec * n_post
    out["held_share"] = float(rows["held"].mean() / K)
    return out


def t3_slopes(table, prices, t, prem):
    """Pooled OLS by UTC day of 24 x published Kraken rate (bp/day) on the premium (bp) of the candle one hour before
    the panel hour (R920's lag 0), top 30 pairs by median Kraken daily USD volume; mean slope 30 days each side."""
    vol = {}
    for _, r in table.iterrows():
        b = prices["kraken"].get(r["kraken"])
        if b is not None and len(b):
            x = b[(b["t"] >= FIRST_DAY * DAY) & (b["t"] < CUT_MS)]
            vol[r["key"]] = float((x["close"] * x["volume"]).median()) if len(x) else 0.0
    top = [k for k, _ in sorted(vol.items(), key=lambda z: -z[1]) if k in prem][:TOP_SLOPE]
    sym = table.set_index("key")["kraken"]
    k = t[t["venue"] == "kraken"]
    rows = []
    for key in top:
        f = k[k["symbol"] == sym[key]][["hour", "rate_per_hour"]]
        p = prem[key]
        j = f.assign(x=p.reindex((f["hour"] - H).to_numpy()).to_numpy()).dropna()
        rows.append(j.assign(y=24 * j["rate_per_hour"] * 1e4, day=j["hour"] // DAY))
    j = pd.concat(rows)
    sl = {}
    for d, g in j.groupby("day"):
        if len(g) >= 200 and g["x"].std() > 0:
            sl[int(d)] = float(np.polyfit(g["x"], g["y"], 1)[0])
    s = pd.Series(sl)
    pre = s[(s.index >= E_DAY - 30) & (s.index < E_DAY)]
    post = s[(s.index >= E_DAY) & (s.index < E_DAY + 30)]
    return {"pairs": top, "days": int(len(s)), "mean_slope_pre30": float(pre.mean()), "mean_slope_post30": float(post.mean()),
            "ratio_post_over_pre": float(post.mean() / pre.mean()),
            "about_threefold": bool(2.0 <= post.mean() / pre.mean() <= 4.0),
            "by_day_E_minus7_plus7": {day_str(d): float(s.get(d, np.nan)) for d in range(E_DAY - 7, E_DAY + 8)},
            "monthly_mean_slope": {k2: float(v) for k2, v in
                                   s.groupby(pd.to_datetime(s.index * DAY, unit="ms").strftime("%Y-%m")).mean().items()}}


def run():
    digest = prereg.verify(PREREG)
    RES.mkdir(parents=True, exist_ok=True)
    flag = RES / ".read_started"
    if flag.exists():
        raise SystemExit("results/.read_started exists: the gate-0 read runs once")
    flag.write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + "\n")
    table = pd.read_csv(SYMBOLS)
    S, D, P, prem, t = series_all(table)
    res = {"prereg_sha256": digest, "script_sha256": prereg.sha256_file(__file__)}
    res["T1"] = t1_series(S, {k: se_calibrated(k) for k in SERIES})
    rows, trades, prices = book_seen()
    res["T2_gate0"] = t2_gate0(rows)
    res["T2_gate0"]["trades"] = int(len(trades))
    res["T3"] = t3_slopes(table, prices, t, prem)
    res["trials"] = TRIALS
    out = S.copy()
    out.index = [day_str(d) for d in out.index]
    out.index.name = "date"
    out.round(6).to_csv(RES / "series_daily.csv")
    daily = pd.DataFrame({"date": rows["date"].dt.strftime("%Y-%m-%d"), "held": rows["held"].to_numpy()})
    for c, cv in COSTS.items():
        daily[f"net_{c}"] = ss.net_bp(rows, K, cv).round(6).to_numpy()
    daily.to_csv(RES / "book_daily.csv", index=False)
    (RES / "summary.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps(res, indent=1, default=float)[:12000])


# ---------------------------------------------------------------- forward read (T2, decisive)
def forward(root, layout="carrylane", now_ms=None, arch=None, out_dir=None, table=None, n_post=None, k=K,
            first=FWD_FIRST, last_day=FWD_LAST_DAY, warm=FWD_WARM, cut=CUT_MS, s_decay=None, check_prereg=True):
    """T2: R275's book on R508's table, decisions first..last_day-1, net at 14 bp per leg against the post-event
    seen level (results/summary.json, T2_gate0.N_post_2x) x the frozen midpoint share. Read once, not before."""
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    if check_prereg:
        prereg.verify(PREREG)
    end = ms(last_day)
    if now_ms < end + H:
        raise SystemExit(f"T2 reads on or after {pd.Timestamp(end + H, unit='ms')} UTC; not before")
    out_dir = Path(out_dir or RES)
    out_dir.mkdir(parents=True, exist_ok=True)
    flag = out_dir / ".forward_read_started"
    if flag.exists():
        raise SystemExit(f"{flag} exists: T2 is read once")
    flag.write_text(str(now_ms) + "\n")
    if n_post is None:
        n_post = json.loads((RES / "summary.json").read_text())["T2_gate0"]["N_post_2x"]
    if s_decay is None:
        s_decay = frozen_decay_share()[0]
    table = pd.read_csv(SYMBOLS) if table is None else table
    syms = {v: table[v].tolist() for v in ss.VENUES}
    pa, fa = ss.read_root(arch or POOL, "archive", syms, warm, cut, cut - 1)
    pb, fb = ss.read_root(root, layout, syms, cut, end, end)
    prices, funding = ss.splice(pa, pb), ss.splice(fa, fb)
    nd = (end - warm) // DAY + 1
    u = ss.build_universe(table, prices, funding, warm, nd)
    w0 = (ms(first) - warm) // DAY
    rows, trades = ss.run_book(u, k, w0)
    res = {"first_day": str(rows["date"].iloc[0].date()), "last_day": str(rows["date"].iloc[-1].date()),
           "days": int(len(rows)), "trades": int(len(trades)), "k": k, "N_post_2x": float(n_post),
           "s_decay": float(s_decay), "threshold_share": sd.t2_threshold(s_decay), "cells": {}}
    for c, cv in COSTS.items():
        res["cells"][c] = nw_mean(ss.net_bp(rows, k, cv).to_numpy())
    n_fwd = res["cells"]["2x"]["mean"]
    res["N_fwd_2x"] = n_fwd
    res["threshold_bp_day"] = sd.t2_threshold(s_decay) * n_post
    res["T2"] = sd.t2_decide(n_fwd, n_post, s_decay)
    res["label_full_hold"] = bool(n_fwd >= n_post)                 # the step share alone (1 x N_post)
    res["label_below_decay"] = bool(n_fwd < s_decay * n_post)
    res["share_realised"] = float(n_fwd / n_post) if n_post else float("nan")
    res["vs_cash_and_bar"] = {"tbill": TBILL, "stake_bar": BAR, "above_bar_2x": bool(n_fwd > BAR)}
    (out_dir / "forward.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    return res


TRIALS = 19   # PREREG "Multiplicity": T1 2 decisive + 2 labels + 4 NW-t robustness; T2 gate-0 6; T2 forward 1 + 3; T3 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["power", "run", "forward"])
    ap.add_argument("--root", default=str(ROOT / "data" / "xfund_eea_fwd"))
    ap.add_argument("--layout", default="carrylane", choices=["carrylane", "archive"])
    a = ap.parse_args(argv)
    if a.step == "power":
        power()
    elif a.step == "run":
        run()
    else:
        print(json.dumps(forward(a.root, a.layout), indent=1, default=float))


if __name__ == "__main__":
    main()
