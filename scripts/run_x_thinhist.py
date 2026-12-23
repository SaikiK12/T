"""R925 x_thinhist_v1 (THINHIST unit, 2026-12-23): Kraken PF_ funding on thin coin-days rebuilt from charts v1 1h
trade, mark and index candles, then the whole CARRY_KHL book (thin coins included) out of time, 2024-01..2025-12-16.

Specification: experiments/x_thinhist_v1/PREREG.md (frozen with lab.prereg.freeze before any carry P&L and before
any validation-month statistic).

Steps before the freeze (seen data only):
- `calib`: on thin coin-days (trailing 30-day median Kraken USD volume < V* = R920's $250k, the days KRAKENHIST did
  not admit) of the pre-change regime (n = 24), every candidate proxy (lab.thinhist) is scored against the published
  rates on the FIT window 2025-12-17..2026-03-31 only. The validation months 2026-04-01..2026-06-01 are not scored
  here: they are T0, read after the freeze. Writes calibration.json (fit metrics, chosen proxy, tercile cut points).
- `power`: MDE80 of T1 from R508's frozen daily net (a cited result) scaled to the out-of-time book days; T0 sample
  sizes (thin coin-days by tercile in the validation months: counts only, no rate).

Quality gate (fixed in this file before any calibration number was computed), on pooled thin coin-days of the
validation months, coins with >= 20 thin validation days, in each liquidity tercile and pooled:
  G1 corr of daily-mean rates >= 0.90; G2 sign agreement of the daily KHL gap D (Kraken minus HL) >= 0.85;
  G3 |mean error| <= 1.37 bp/day (R275's 5%/yr entry threshold, R920's G3).
Proxy choice rule (fixed before any number): lowest pooled fit-window daily MAE (bp/day) on thin coin-days.

Data rule: panel `hour` in [2025-12-17, 2026-06-02) filtered at read time; trade candles fetched bounded (< 2026-06-02,
scripts/thinhist_fetch.py); INDEXGAP's mark/index files hold rows < 2026-10-01 only and are cut to < 2026-06-02.

usage: python scripts/run_x_thinhist.py calib | power
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import krakenhist as kh  # noqa: E402
from lab import thinhist as th  # noqa: E402
import run_x_krakenhist as rk  # noqa: E402  (read-only reuse: published, usd_volume_trailing, symbols, nw_se)

LANE = ROOT / "experiments" / "x_thinhist_v1"
IG = ROOT / "data" / "index_gap_20261223"
TH = ROOT / "data" / "thin_hist_20261223"
DAY, H = kh.DAY, kh.H
ms = rk.ms
OVL0, FIT1, VAL1 = ms("2025-12-17"), ms("2026-04-01"), ms("2026-06-02")   # fit [OVL0, FIT1), validation [FIT1, VAL1)
V_STAR = 250_000.0                       # R920's admission (experiments/x_krakenhist_v1/calibration.json)
GATE = {"G1_corr_daily": 0.90, "G2_sign_D_daily": 0.85, "G3_abs_me_bp_day": 1.37}
MIN_VAL_DAYS = 20
SPECS = {f"{m}_{k}": (("one", k), m) for k in ("mark", "tclose", "ttyp", "thl2", "gated") for m in ("raw", "affine")}
SPECS["affine_two"] = (("two",), "affine")


def frames(lo=OVL0, hi=VAL1):
    """Per coin: (row, hourly frame indexed by the hour the rate applies to, HL daily bp, trailing volume by day)."""
    assert hi <= VAL1
    out = {}
    for _, r in rk.symbols().iterrows():
        pm, ps = IG / "kraken_mark_1h" / f"{r.kraken}.json", IG / "kraken_spot_1h" / f"{r.kraken}.json"
        pt = TH / "kraken_trade_1h_cal" / f"{r.kraken}.json"
        if not (pm.exists() and ps.exists() and pt.exists()):
            continue
        pub = rk.published("kraken", r.kraken, lo, hi)
        if pub.empty:
            continue
        m, s, t = (th.load_candles_v(p, lo - H, hi - H) for p in (pm, ps, pt))
        f = th.premiums(m, s, t)
        f["t"] = f.t + H                                    # lag 0: the candle starting at t sets the rate from t + 1 h
        f = f.set_index("t").join(pub.rename("pub"), how="inner")
        f = f[(f.index >= lo) & (f.index < hi)]
        if f.empty:
            continue
        hl = rk.published("hyperliquid", r.hyperliquid, lo, hi)
        vol = rk.usd_volume_trailing(r.kraken, lo, hi)
        out[r.key] = (r, f, kh.daily_mean_bp(hl.index.to_numpy(), hl.to_numpy()), vol)
    return out


def thin_days(vol):
    return set(vol.index[vol < V_STAR].tolist())


def fit_spec(fr, name, lo, hi):
    spec, mode = SPECS[name]
    if mode == "raw":
        return (0.0, 1.0)
    X, y = [], []
    for k, (r, f, hl, vol) in fr.items():
        g = f[(f.index >= lo) & (f.index < hi)]
        g = g[np.isin((g.index.to_numpy() // DAY) * DAY, list(thin_days(vol)))]
        ok = np.abs(g.pub.to_numpy()) < 0.0025 * 0.999
        X.append(th.design(g, spec)[ok]); y.append(g.pub.to_numpy()[ok] * 24.0)
    return th.ols(np.concatenate(X), np.concatenate(y))


def score(fr, name, coef, lo, hi, q=None, min_days=1):
    """Pooled daily metrics on thin coin-days in [lo, hi) (optionally one tercile): corr, ME, MAE, sign of D."""
    spec, _ = SPECS[name]
    R, P, GR, GP, rows = [], [], [], [], []
    for k, (r, f, hl, vol) in fr.items():
        g = f[(f.index >= lo) & (f.index < hi)]
        if g.empty:
            continue
        rec = th.rate(g, spec, coef)
        dr = kh.daily_mean_bp(g.index.to_numpy(), rec)
        dp = kh.daily_mean_bp(g.index.to_numpy(), g.pub.to_numpy())
        j = pd.concat([dr.rename("r"), dp.rename("p"), hl.rename("hl"), vol.rename("vol")], axis=1).dropna(
            subset=["r", "p", "vol"])
        j = j[j.vol < V_STAR]
        if q is not None:
            j = j[th.tercile_of(j.vol, *q["cuts"]) == q["t"]]
        if len(j) < min_days:
            continue
        jd = j.dropna(subset=["hl"])
        R.append(j.r.to_numpy()); P.append(j.p.to_numpy())
        GR.append((jd.r - jd.hl).to_numpy()); GP.append((jd.p - jd.hl).to_numpy())
        rows.append({"key": k, "days": len(j), **{f"{a}": b for a, b in kh.metrics(j.r, j.p).items() if a != "n"}})
    cat = lambda x: np.concatenate(x) if x else np.array([])
    return {"coins": len(R), "daily": kh.metrics(cat(R), cat(P)), "sign_D_daily": kh.sign_agree(cat(GR), cat(GP)),
            "D_daily": kh.metrics(cat(GR), cat(GP))}, rows


def gate(p):
    d = p["daily"]
    g = {"G1_corr_daily": d["corr"] is not None and d["corr"] >= GATE["G1_corr_daily"],
         "G2_sign_D_daily": (p["sign_D_daily"] or 0) >= GATE["G2_sign_D_daily"],
         "G3_abs_me_bp_day": d["me"] is not None and abs(d["me"]) <= GATE["G3_abs_me_bp_day"]}
    g["pass"] = all(g.values())
    return g


def calib():
    fr = frames()
    res = {"coins_with_data": len(fr), "v_star": V_STAR, "gate_thresholds": GATE, "fit_window": ["2025-12-17",
           "2026-03-31"], "validation_window_not_scored_before_freeze": ["2026-04-01", "2026-06-01"], "candidates": {}}
    # hours with a trade, thin coin-days of the fit window (a descriptive count)
    gs = [f.g[(f.index < FIT1) & np.isin((f.index.to_numpy() // DAY) * DAY, list(thin_days(v)))].to_numpy()
          for (r, f, hl, v) in fr.values()]
    res["fit_thin_hours"] = int(sum(len(x) for x in gs))
    res["fit_thin_hours_traded_share"] = float(np.mean(np.concatenate(gs))) if gs else None
    best = None
    for name in SPECS:
        coef = fit_spec(fr, name, OVL0, FIT1)
        p, _ = score(fr, name, coef, OVL0, FIT1)
        res["candidates"][name] = {"coef": coef, "fit": p}
        if p["daily"]["mae"] is not None and (best is None or p["daily"]["mae"] < best[0]):
            best = (p["daily"]["mae"], name, coef)
    res["chosen"] = {"name": best[1], "coef": best[2], "rule": "lowest pooled fit-window daily MAE on thin coin-days"}
    # liquidity terciles within thin coin-days (cut points from the fit window's thin coin-days)
    v = np.concatenate([vol[(vol.index >= OVL0) & (vol.index < FIT1) & (vol < V_STAR)].to_numpy()
                        for (r, f, hl, vol) in fr.values()])
    q1, q2 = (float(x) for x in np.quantile(v, [1 / 3, 2 / 3]))
    res["terciles"] = {"cuts_usd_per_day": [q1, q2], "fit_thin_coin_days": int(len(v))}
    res["fit_by_tercile"] = {str(t): score(fr, best[1], best[2], OVL0, FIT1, {"cuts": (q1, q2), "t": t})[0]
                             for t in (1, 2, 3)}
    res["fit_gate_pooled"] = gate(res["candidates"][best[1]]["fit"])
    LANE.mkdir(parents=True, exist_ok=True)
    (LANE / "calibration.json").write_text(json.dumps(res, indent=1, default=float))
    brief = {n: {"mae": round(c["fit"]["daily"]["mae"], 3), "corr": round(c["fit"]["daily"]["corr"] or 0, 3),
                 "me": round(c["fit"]["daily"]["me"], 3), "signD": round(c["fit"]["sign_D_daily"] or 0, 3),
                 "n": c["fit"]["daily"]["n"]} for n, c in res["candidates"].items()}
    print(json.dumps({"chosen": res["chosen"], "cands": brief, "terciles": res["terciles"],
                      "by_tercile": {t: (round(x["daily"]["corr"] or 0, 3), round(x["sign_D_daily"] or 0, 3),
                                         round(x["daily"]["me"] or 0, 3), x["daily"]["n"])
                                     for t, x in res["fit_by_tercile"].items()},
                      "traded_share": res["fit_thin_hours_traded_share"]}, default=float))
    return res


def power():
    """T1 MDE80 from R508's frozen daily net at 2x (cited) scaled to the out-of-time book days; T0 counts."""
    r508 = pd.read_csv(ROOT / "experiments" / "xfund_eea_v1" / "results" / "daily.csv")
    x = r508.net_2x.to_numpy() * 1e4
    se, n = rk.nw_se(x)
    sd_eff = se * math.sqrt(n)
    n_oos = int((rk.OOS1 - ms("2024-01-21")) // DAY)
    out = {"T1": {"r508_net_2x_mean_bp_day": float(x.mean()), "r508_nw_se": se, "r508_days": n,
                  "sd_eff_bp_day": sd_eff, "oos_book_days_planned": n_oos,
                  "mde80_excess_over_cash_bp_day_t2": (2.0 + 0.8416) * sd_eff / math.sqrt(n_oos),
                  "mde80_bp_day_t2_half": (2.0 + 0.8416) * sd_eff / math.sqrt(n_oos / 2),
                  "pass_needs_mean_at_least_bp_day": 1.13 + 2.0 * sd_eff / math.sqrt(n_oos),
                  "note": "R508's all-coin variance (thin coins included), seen 2026 data"}}
    cal = json.loads((LANE / "calibration.json").read_text())
    q = tuple(cal["terciles"]["cuts_usd_per_day"])
    fr = frames(FIT1, VAL1)
    cnt = {1: 0, 2: 0, 3: 0}
    coins = {1: set(), 2: set(), 3: set()}
    for k, (r, f, hl, vol) in fr.items():
        v = vol[vol < V_STAR]
        days = set((f.index.to_numpy() // DAY) * DAY)
        v = v[v.index.isin(days)]
        for t, c in zip(*np.unique(th.tercile_of(v.to_numpy(), *q), return_counts=True)):
            cnt[int(t)] += int(c)
            coins[int(t)].add(k)
    out["T0"] = {"validation_thin_coin_days_by_tercile": cnt, "coins_by_tercile": {t: len(c) for t, c in coins.items()},
                 "se_corr_approx_at_0.9_per_tercile": {t: (1 - 0.81) / math.sqrt(max(c / 7, 1)) for t, c in cnt.items()},
                 "note": "counts only (no rate read); SE of a correlation near 0.9 with an effective n of coin-days/7"}
    (LANE / "power.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"calib": calib, "power": power}[cmd]()
