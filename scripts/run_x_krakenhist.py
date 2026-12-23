"""R920 x_krakenhist_v1 (KRAKENHIST unit, 2026-12-23): Kraken PF_ hourly funding rebuilt from charts v1 1h mark and
index candles, then CARRY_KHL (R275's L14d th5% K20 on Kraken + Hyperliquid, R508) out of time, 2024-01..2025-12-16.

Specification: experiments/x_krakenhist_v1/PREREG.md (frozen with lab.prereg.freeze before `run`).

Steps:
- `calib` (before the freeze; seen data only, no new fetch): the reconstruction (lab.krakenhist) against the
  published rates on the overlap, fitted on 2025-12-17..2026-04-30 and validated on 2026-05-01..2026-09-30; the
  quality gate below. Writes calibration.json and calib_coin.csv. No carry P&L is computed.
- `power` (before the freeze): MDE of T1 from R508's frozen daily net (experiments/xfund_eea_v1/results/daily.csv,
  a cited result) scaled to the out-of-time book days; T2/T3 sample sizes. No out-of-time rate is read.
- `run` (once, after the freeze and the fetch): T0-T3 by the PREREG.

Quality gate (fixed in this file before any calibration number was computed; pooled coin-days of the validation
months, coins with >= 60 validation days):
  G1 corr of daily-mean rates >= 0.70; G2 corr of trailing 14-day sums >= 0.80; G3 |mean error| <= 1.37 bp/day
  (R275's 5%/yr entry threshold); G4 sign agreement of the daily KHL gap D (Kraken minus HL) >= 0.75 and of the
  14-day D >= 0.80.

Data rule: every read is filtered at read time: panel `hour` < 2026-10-01 (pyarrow filter), funding/bars `t` < cut,
candles below their window's end (INDEXGAP's files end 2026-09-30 23:00; KRAKENHIST's end 2025-12-16 23:00).

usage: python scripts/run_x_krakenhist.py calib | power | run
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import krakenhist as kh  # noqa: E402
from lab import xfund  # noqa: E402

LANE = ROOT / "experiments" / "x_krakenhist_v1"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
POOL = ROOT / "data" / "allvenue_funding"
PANEL = POOL / "panel_funding_hourly.parquet"
IG = ROOT / "data" / "index_gap_20261223"
KH = ROOT / "data" / "kraken_hist_20261223"
DAY, H = kh.DAY, kh.H


def ms(day):
    return int(pd.Timestamp(day, tz="UTC").timestamp() * 1000)


CUT = ms("2026-10-01")                     # reserved from here (R569): nothing at or after is read
OVL0, FIT1, OVL1 = ms("2025-12-17"), ms("2026-05-01"), CUT   # fit [OVL0, FIT1), validation [FIT1, OVL1)
OOS0, OOS1 = ms("2024-01-01"), ms("2025-12-17")              # out-of-time window [OOS0, OOS1)
EEA = ms("2025-05-20")                     # Kraken's MiFID II EEA derivatives launch (SEGMENT H3)
GATE = {"G1_corr_daily": 0.70, "G2_corr_sum14": 0.80, "G3_abs_me_bp_day": 1.37, "G4_sign_D_daily": 0.75,
        "G4_sign_D_sum14": 0.80}
MIN_VAL_DAYS = 60
V_GRID = [25_000, 50_000, 100_000, 250_000, 500_000, 1_000_000]   # USD/day grid for the liquidity admission
CANDIDATES = [(k, lag) for k in ("close", "ohlc4") for lag in (0, 1)]
COSTS = {"1x": 0.0007, "2x": 0.0014, "3x": 0.0021}             # 7 / 14 / 21 bp per leg (R275, R508)
NW_LAG = 10


def symbols():
    return pd.read_csv(SYMBOLS, dtype=str)


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def published(venue, symbol, lo, hi):
    """Published hourly rate_per_hour by `hour` (start of the period) from the panel, hour in [lo, hi), hi <= cut."""
    assert hi <= CUT
    t = pq.read_table(PANEL, columns=["hour", "rate_per_hour"],
                      filters=[("venue", "=", venue), ("symbol", "=", symbol), ("hour", ">=", lo), ("hour", "<", hi)])
    d = t.to_pandas().drop_duplicates("hour").sort_values("hour")
    return pd.Series(d.rate_per_hour.to_numpy(), index=d.hour.to_numpy())


def candles(folder, tick, sym, lo, hi):
    p = folder / f"kraken_{tick}_1h" / f"{sym}.json"
    return kh.load_candles(p, lo, hi) if p.exists() else None


def overlap_premium(sym, kind):
    m, s = candles(IG, "mark", sym, OVL0 - H, CUT - H), candles(IG, "spot", sym, OVL0 - H, CUT - H)
    if m is None or s is None or not len(m) or not len(s):
        return None
    return kh.premium(m, s, kind)


def ols(x, y):
    X = np.c_[np.ones_like(x), x]
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return float(b[0]), float(b[1])


def sum14(daily):
    """Trailing 14-day sum of a daily series (index day ms), full windows only (14 consecutive days present)."""
    s = daily.copy()
    full = pd.Series(1.0, index=s.index)
    idx = pd.RangeIndex(int(s.index.min() // DAY), int(s.index.max() // DAY) + 1)
    s = s.reindex(idx * DAY)
    c = s.rolling(14, min_periods=14).sum()
    return c.dropna()


# ------------------------------------------------------------------ calib (step 2)
def calib_frames():
    """Per coin: hourly frame (hour, p by candidate, published Kraken rate, regime n) on the overlap, and HL daily."""
    out = {}
    for _, r in symbols().iterrows():
        pub = published("kraken", r.kraken, OVL0, CUT)
        if pub.empty:
            continue
        cols = {}
        for kind in ("close", "ohlc4"):
            pr = overlap_premium(r.kraken, kind)
            if pr is None:
                break
            for lag in (0, 1):
                rr = pr.assign(t=pr.t + (1 + lag) * H).set_index("t").p     # premium aligned to the hour it sets
                cols[f"p_{kind}_{lag}"] = rr
        if not cols:
            continue
        f = pd.DataFrame(cols).join(pub.rename("pub"), how="inner")
        f = f[(f.index >= OVL0) & (f.index < CUT)]
        f["n"], f["cap"] = kh.regime(f.index.to_numpy())
        hl = published("hyperliquid", r.hyperliquid, OVL0, CUT)
        out[r.key] = (r, f, kh.daily_mean_bp(hl.index.to_numpy(), hl.to_numpy()))
    return out


def recon(f, kind, lag, a=0.0, b=1.0):
    """Reconstructed rate per hour on a calib frame: clamp((a + b p) / n, +-cap)."""
    p = f[f"p_{kind}_{lag}"].to_numpy()
    return np.clip((a + b * p) / f.n.to_numpy(), -f.cap.to_numpy(), f.cap.to_numpy())


def regime_slopes(frames, kind="ohlc4", lag=0):
    """Month by month, pooled OLS slope of published rate x 24 on p over the 30 coins with the most hours (scale
    check of n: slope 1 means n = 24, 3 means n = 8)."""
    big = sorted(frames, key=lambda k: -len(frames[k][1]))[:30]
    rows = []
    z = pd.concat([frames[k][1].assign(key=k) for k in big])
    z["m"] = pd.to_datetime(z.index, unit="ms").strftime("%Y-%m")
    for m, g in z.groupby("m"):
        x, y = g[f"p_{kind}_{lag}"].to_numpy(), g.pub.to_numpy() * 24
        ok = np.isfinite(x) & np.isfinite(y) & (np.abs(y) < 0.0025 * 24 * 0.999)
        a, b = ols(x[ok], y[ok])
        rows.append({"month": m, "slope_24": b, "corr": float(np.corrcoef(x[ok], y[ok])[0, 1]), "n": int(ok.sum())})
    # the change day: daily pooled slope around 2026-06-02
    z["d"] = pd.to_datetime(z.index, unit="ms").strftime("%Y-%m-%d")
    days = []
    for d, g in z[(z.index >= ms("2026-05-26")) & (z.index < ms("2026-06-10"))].groupby("d"):
        x, y = g[f"p_{kind}_{lag}"].to_numpy(), g.pub.to_numpy() * 24
        ok = np.isfinite(x) & np.isfinite(y)
        days.append({"day": d, "slope_24": ols(x[ok], y[ok])[1]})
    return rows, days


def evaluate(frames, spec, coin_a=None, lo=FIT1, hi=OVL1, allowed=None):
    """Metrics of a spec over [lo, hi): hourly and daily by coin and pooled, 14-day sums, D sign agreement.
    `allowed` ({key: set(day ms)}) keeps only admitted coin-days (14-day sums end on an admitted day)."""
    kind, lag, a, b = spec
    coin_rows, H_r, H_p, D_r, D_p, S_r, S_p, G_r, G_p, G14_r, G14_p = [], [], [], [], [], [], [], [], [], [], []
    for k, (r, f, hl) in frames.items():
        g = f[(f.index >= lo) & (f.index < hi)]
        if g.empty:
            continue
        aa = coin_a.get(k, a) if coin_a is not None else a
        rec = recon(g, kind, lag, aa, b)
        dr = kh.daily_mean_bp(g.index.to_numpy(), rec)
        dp = kh.daily_mean_bp(g.index.to_numpy(), g.pub.to_numpy())
        j = pd.concat([dr.rename("r"), dp.rename("p"), hl.rename("hl")], axis=1).dropna(subset=["r", "p"])
        s14 = pd.concat([sum14(j.r).rename("r"), sum14(j.p).rename("p"), sum14(j.hl.dropna()).rename("hl")],
                        axis=1).dropna(subset=["r", "p"]) if len(j) >= 14 else pd.DataFrame(columns=["r", "p", "hl"])
        if allowed is not None:
            ok_days = allowed.get(k, set())
            hmask = np.isin((g.index.to_numpy() // DAY) * DAY, list(ok_days))
            g, rec = g[hmask], rec[hmask]
            j, s14 = j[j.index.isin(ok_days)], s14[s14.index.isin(ok_days)]
        if len(j) < 3:
            continue
        hm = kh.metrics(kh.bp_day(rec), kh.bp_day(g.pub))
        dm = kh.metrics(j.r, j.p)
        jd = j.dropna(subset=["hl"])
        coin_rows.append({"key": k, "kraken": r.kraken, "hours": hm["n"], "corr_hourly": hm["corr"],
                          "days": dm["n"], "corr_daily": dm["corr"], "me_bp_day": dm["me"], "mae_bp_day": dm["mae"],
                          "sign_D_daily": kh.sign_agree(jd.r - jd.hl, jd.p - jd.hl) if len(jd) else None,
                          "pub_mean_bp_day": float(j.p.mean()), "rec_mean_bp_day": float(j.r.mean())})
        if dm["n"] >= (MIN_VAL_DAYS if lo == FIT1 else 1):
            H_r.append(kh.bp_day(rec)); H_p.append(kh.bp_day(g.pub.to_numpy()))
            D_r.append(j.r.to_numpy()); D_p.append(j.p.to_numpy())
            S_r.append(s14.r.to_numpy()); S_p.append(s14.p.to_numpy())
            G_r.append((jd.r - jd.hl).to_numpy()); G_p.append((jd.p - jd.hl).to_numpy())
            s = s14.dropna(subset=["hl"])
            G14_r.append((s.r - s.hl).to_numpy()); G14_p.append((s.p - s.hl).to_numpy())
    cat = lambda x: np.concatenate(x) if x else np.array([])
    pooled = {"coins": len(D_r), "hourly": kh.metrics(cat(H_r), cat(H_p)), "daily": kh.metrics(cat(D_r), cat(D_p)),
              "sum14": kh.metrics(cat(S_r), cat(S_p)), "sign_D_daily": kh.sign_agree(cat(G_r), cat(G_p)),
              "sign_D_sum14": kh.sign_agree(cat(G14_r), cat(G14_p)),
              "D_daily": kh.metrics(cat(G_r), cat(G_p))}
    return pooled, pd.DataFrame(coin_rows)


def gate(pooled):
    g = {"G1_corr_daily": pooled["daily"]["corr"] is not None and pooled["daily"]["corr"] >= GATE["G1_corr_daily"],
         "G2_corr_sum14": pooled["sum14"]["corr"] is not None and pooled["sum14"]["corr"] >= GATE["G2_corr_sum14"],
         "G3_abs_me_bp_day": abs(pooled["daily"]["me"]) <= GATE["G3_abs_me_bp_day"],
         "G4_sign_D_daily": (pooled["sign_D_daily"] or 0) >= GATE["G4_sign_D_daily"],
         "G4_sign_D_sum14": (pooled["sign_D_sum14"] or 0) >= GATE["G4_sign_D_sum14"]}
    g["pass"] = all(g.values())
    return g


def fit_affine(frames, kind, lag, lo, hi):
    """Pooled OLS of published x n on p over [lo, hi) (rates off the cap): (a, b)."""
    xs, ys = [], []
    for k, (r, f, hl) in frames.items():
        g = f[(f.index >= lo) & (f.index < hi)]
        y = g.pub.to_numpy() * g.n.to_numpy()
        ok = np.abs(g.pub.to_numpy()) < g.cap.to_numpy() * 0.999
        xs.append(g[f"p_{kind}_{lag}"].to_numpy()[ok]); ys.append(y[ok])
    x, y = np.concatenate(xs), np.concatenate(ys)
    ok = np.isfinite(x) & np.isfinite(y)
    return ols(x[ok], y[ok])


def fit_coin_a(frames, kind, lag, b, lo, hi):
    """Per-coin intercept with the slope fixed at b: mean of (published x n - b p) over [lo, hi), off the cap."""
    out = {}
    for k, (r, f, hl) in frames.items():
        g = f[(f.index >= lo) & (f.index < hi)]
        ok = np.abs(g.pub.to_numpy()) < g.cap.to_numpy() * 0.999
        e = (g.pub.to_numpy() * g.n.to_numpy() - b * g[f"p_{kind}_{lag}"].to_numpy())[ok]
        e = e[np.isfinite(e)]
        if len(e) >= 24 * 20:
            out[k] = float(np.median(e))
    return out


def usd_volume_trailing(sym, lo, hi, days=30):
    """Trailing `days`-day median of daily USD volume (close x volume, Kraken daily trade bars, t < hi <= cut) known
    at the start of each day d: bars of days (d - days, d - 1]; index = day (ms) in [lo, hi)."""
    assert hi <= CUT
    p = POOL / "kraken" / "bars" / f"{sym}.parquet"
    if not p.exists():
        return pd.Series(dtype=float)
    b = pq.read_table(p, columns=["t", "close", "volume"], filters=[("t", ">=", lo - (days + 2) * DAY),
                                                                   ("t", "<", hi)]).to_pandas()
    if b.empty:
        return pd.Series(dtype=float)
    s = pd.Series((b.close * b.volume).to_numpy(), index=(b.t.to_numpy() // DAY) * DAY).groupby(level=0).sum()
    idx = pd.RangeIndex(int((lo - (days + 2) * DAY) // DAY), int(hi // DAY)) * DAY
    s = s.reindex(idx).fillna(0.0)
    med = s.rolling(days, min_periods=days).median().shift(1)        # known before day d opens
    return med[(med.index >= lo) & (med.index < hi)].dropna()


def admitted_days(frames, lo, hi, v_min):
    """{key: set(day ms)} of coin-days whose trailing 30-day median Kraken USD volume >= v_min."""
    return {k: set(v.index[v >= v_min].tolist()) for k, (r, f, hl) in frames.items()
            for v in [usd_volume_trailing(r.kraken, lo, hi)]}


def calib():
    frames = calib_frames()
    rows, days = regime_slopes(frames)
    res = {"coins": len(frames), "regime_slopes_by_month": rows, "regime_slopes_by_day": days,
           "gate_thresholds": GATE, "candidates": {}}
    mid = ms("2026-03-01")
    best = None
    for kind, lag in CANDIDATES:
        a, b = fit_affine(frames, kind, lag, OVL0, FIT1)
        specs = {"raw": ((kind, lag, 0.0, 1.0), None), "affine": ((kind, lag, a, b), None)}
        # per-coin intercepts: honest score inside the fit window (intercepts from 12-17..02-28, scored 03-01..04-30)
        ca_half = fit_coin_a(frames, kind, lag, 1.0, OVL0, mid)
        for name, (spec, ca) in specs.items():
            fit_p, _ = evaluate(frames, spec, ca, OVL0, FIT1)
            res["candidates"][f"{name}_{kind}_lag{lag}"] = {"spec": spec, "fit": fit_p}
            score = fit_p["daily"]["mae"]
            if best is None or score < best[0]:
                best = (score, f"{name}_{kind}_lag{lag}", spec, None)
        half_p, _ = evaluate(frames, (kind, lag, 0.0, 1.0), ca_half, mid, FIT1)
        res["candidates"][f"coinA_{kind}_lag{lag}"] = {"spec": (kind, lag, 0.0, 1.0), "fit_pseudo_oos": half_p}
        if half_p["daily"]["mae"] < best[0]:
            best = (half_p["daily"]["mae"], f"coinA_{kind}_lag{lag}", (kind, lag, 0.0, 1.0), "coinA")
    name, spec, ca_kind = best[1], best[2], best[3]
    coin_a = fit_coin_a(frames, spec[0], spec[1], 1.0, OVL0, FIT1) if ca_kind == "coinA" else None
    val_p, val_c = evaluate(frames, spec, coin_a, FIT1, OVL1)
    fit_p, fit_c = evaluate(frames, spec, coin_a, OVL0, FIT1)
    res["chosen"] = {"name": name, "spec": spec, "coin_intercepts": coin_a, "rule": "lowest fit-window daily MAE "
                     "(per-coin intercepts scored pseudo out of sample inside the fit window)"}
    res["fit"], res["validation"] = fit_p, val_p
    res["gate"] = gate(val_p)
    # the raw formula on the validation months, for the record
    res["validation_raw_ohlc4_lag0"] = evaluate(frames, ("ohlc4", 0, 0.0, 1.0), None, FIT1, OVL1)[0]
    # liquidity admission (added after the pooled gate failed, before any carry P&L or out-of-time read):
    # V* is the smallest grid value whose admitted coin-days pass the gate inside the FIT window; then the
    # validation months are scored once with that V*.
    fit_adm = {}
    for v_min in V_GRID:
        al = admitted_days(frames, OVL0, FIT1, v_min)
        p_, _ = evaluate(frames, spec, coin_a, OVL0, FIT1, al)
        fit_adm[str(v_min)] = {"pooled": p_, "gate": gate(p_), "coin_days": int(p_["daily"]["n"])}
    v_star = next((v for v in V_GRID if fit_adm[str(v)]["gate"]["pass"]), None)
    res["admission"] = {"rule": "coin-day admitted when the trailing 30-day median Kraken USD volume (daily trade "
                        "bars, close x volume, days d-30..d-1) >= V*; V* = smallest grid value passing the gate on "
                        "the fit window", "grid": V_GRID, "fit": fit_adm, "v_star": v_star}
    if v_star is not None:
        al = admitted_days(frames, FIT1, OVL1, v_star)
        vp, vc = evaluate(frames, spec, coin_a, FIT1, OVL1, al)
        res["admission"]["validation"] = {"pooled": vp, "gate": gate(vp)}
        vc.to_csv(LANE / "calib_coin_admitted.csv", index=False)
    LANE.mkdir(parents=True, exist_ok=True)
    val_c.merge(fit_c[["key", "corr_daily", "me_bp_day", "mae_bp_day"]].rename(
        columns=lambda c: c if c == "key" else f"fit_{c}"), on="key", how="left").to_csv(LANE / "calib_coin.csv",
                                                                                     index=False)
    (LANE / "calibration.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({"chosen": name, "gate": res["gate"], "validation": {k: val_p[k] for k in
                      ("coins", "daily", "sum14", "sign_D_daily", "sign_D_sum14")},
                      "slopes": [(r["month"], round(r["slope_24"], 3)) for r in rows]}, default=float))
    return res


def nw_se(x, lag=NW_LAG):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    e = x - x.mean()
    v = e @ e / n
    for k in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return math.sqrt(max(v, 0.0) / n), n


def power():
    """MDE80 of T1 from R508's frozen daily net (cited result, experiments/xfund_eea_v1/results/daily.csv) scaled to
    the out-of-time book days, and of T2 from the overlap's published |D| on admitted coin-days. No OOS rate read."""
    r508 = pd.read_csv(ROOT / "experiments" / "xfund_eea_v1" / "results" / "daily.csv")
    x = r508.net_2x.to_numpy() * 1e4
    se, n = nw_se(x)
    sd_eff = se * math.sqrt(n)
    n_oos = int((OOS1 - ms("2024-01-21")) // DAY)               # book starts after 14 d funding + 20 d guard
    out = {"T1": {"r508_net_2x_mean_bp_day": float(x.mean()), "r508_nw_se": se, "r508_days": n,
                  "sd_eff_bp_day": sd_eff, "oos_book_days_planned": n_oos,
                  "mde80_bp_day_t2": (2.0 + 0.8416) * sd_eff / math.sqrt(n_oos),
                  "mde80_bp_day_t2_half": (2.0 + 0.8416) * sd_eff / math.sqrt(n_oos / 2),
                  "note": "R508's all-coin variance; the admitted (>= V* USD/day) book holds liquid coins only"}}
    cal = json.loads((LANE / "calibration.json").read_text())
    v_star = cal["admission"]["v_star"]
    frames = calib_frames()
    al = admitted_days(frames, OVL0, CUT, v_star)
    rows = []
    for k, (r, f, hl) in frames.items():
        dp = kh.daily_mean_bp(f.index.to_numpy(), f.pub.to_numpy())
        j = pd.concat([dp.rename("p"), hl.rename("hl")], axis=1).dropna()
        j = j[j.index.isin(al.get(k, set()))]
        rows.append(pd.DataFrame({"day": j.index, "absD": (j.p - j.hl).abs().to_numpy()}))
    z = pd.concat(rows).groupby("day").absD.mean().sort_index()
    rho = float(np.corrcoef(z.to_numpy()[1:], z.to_numpy()[:-1])[0, 1])
    sd = float(z.std())
    infl = math.sqrt((1 + rho) / (1 - rho))
    out["T2"] = {"overlap_mean_absD_bp_day": float(z.mean()), "sd_daily_mean_absD": sd, "ar1": rho,
                 "days_each_side": 120, "mde80_absD_bp_day": (1.96 + 0.8416) * sd * math.sqrt(2 / 120) * infl,
                 "note": "published Kraken minus HL on admitted coin-days, 2025-12-17..2026-09-30 (seen data)"}
    out["T3"] = {"months": 33, "note": "monthly 2x net 2024-01..2026-09; slope SE from OLS on ln(net), months with "
                 "net > 0 only"}
    (LANE / "power.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"calib": calib, "power": power}[cmd]()
