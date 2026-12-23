"""Run lane x_convex_v1 (R881): Turtle pyramiding on R800's signals (M931, M939) and the price of trend (M935, M1101).
See experiments/x_convex_v1/PREREG.md. One run: refuses a second read (results/.read_started).

Usage: python scripts/run_x_convex.py   (reads data/e_longhist, data/allvenue_funding, data/convex_dvol_20261223,
experiments/xfund_eea_v1/results/daily.csv; all rows < 2026-10-01; about a minute)
"""
import calendar
import csv
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import convex, prereg, registry  # noqa: E402
from lab.e_tsmom import DELAY, HORIZONS, book, coin_inputs, eligible, nw_ols_alpha, raw_weights  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402

LANE = ROOT / "experiments" / "x_convex_v1"
OUT = LANE / "results"
DATA = ROOT / "data" / "e_longhist"
FUND = ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet"
DVOL = ROOT / "data" / "convex_dvol_20261223" / "dvol_month_start.csv"
KHL = ROOT / "experiments" / "xfund_eea_v1" / "results" / "daily.csv"
CUT = "2026-10-01"
LAST = "2026-09-30"
ALTS = ["BNB", "XRP", "ADA", "DOGE", "TRX", "LINK", "BCH", "XLM", "LTC", "HBAR", "ETC", "ATOM", "ALGO", "VET", "XTZ",
        "NEO", "ZEC", "DASH"]
FILES = {"BTC": "bitstamp_BTCUSD", "ETH": "coinbase_ETHUSD", **{c: f"binance_{c}USDT" for c in ALTS}}
UNIVERSES = {"D": ["BTC", "ETH"], "S": ALTS, "BTC": ["BTC"], "ETH": ["ETH"]}
W1, W2 = ("2013-01-01", "2019-12-31"), ("2021-05-01", LAST)
WINDOWS = {"WHOLE": [W1, W2], "W1": [W1], "W2": [W2]}
SPOT = {"0x": 0.0, "1x": 0.0012, "2x": 0.0024, "3x": 0.0036}
PERP = {"0x": 0.0, "1x": 0.0006, "2x": 0.0012, "3x": 0.0018}
LAG = 10
CASH_BP, BAR_BP, LIVRET_BP, LIVRET_PRETAX_BP = 1.13, 1.52, 0.466, 0.679
R_GSG = 0.04
COMPARATORS = ("F", "T1", "R")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def in_windows(index, spans):
    m = np.zeros(len(index), bool)
    for lo, hi in spans:
        m |= (index >= lo) & (index <= hi)
    return m


def load_ohlc():
    filt = [[("day", "<", "2020-01-01")], [("day", ">=", "2021-01-01"), ("day", "<", CUT)]]
    frames = {k: {} for k in ("close", "high", "low")}
    for c, f in FILES.items():
        df = pd.read_parquet(DATA / f"{f}.parquet", columns=["day", "high", "low", "close"], filters=filt)
        assert df["day"].max() < CUT and not df["day"].str.startswith("2020").any()
        df = df.set_index("day")
        for k in frames:
            frames[k][c] = df[k].astype(float)
    out = {}
    for k, cols in frames.items():
        x = pd.DataFrame(cols)
        x.index = pd.to_datetime(x.index)
        out[k] = x.reindex(pd.date_range(x.index.min(), LAST, freq="D"))
    return out["close"], out["high"], out["low"]


def load_funding(index):
    lo = int(pd.Timestamp("2021-01-01", tz="UTC").timestamp() * 1000)
    hi = int(pd.Timestamp(CUT, tz="UTC").timestamp() * 1000)
    assets = [f"{c}USDT" for c in FILES]
    h = pd.read_parquet(FUND, columns=["asset", "venue", "hour", "rate_per_hour", "guard"],
                        filters=[("venue", "==", "binance"), ("asset", "in", assets), ("hour", ">=", lo),
                                 ("hour", "<", hi)])
    assert h["hour"].max() < hi
    h = h[h["guard"] == "ref"]
    h["day"] = pd.to_datetime(h["hour"], unit="ms").dt.normalize()
    f = h.groupby(["day", "asset"])["rate_per_hour"].sum().unstack().reindex(index)
    f.columns = [c[:-4] for c in f.columns]
    return f


def load_khl() -> pd.Series:
    vals = {}
    with open(KHL, newline="") as fh:
        for row in csv.DictReader(fh):
            if row["date"] >= CUT:  # read filter: Kraken is reserved from 2026-10-01
                continue
            vals[row["date"]] = float(row["net_1x"])
    s = pd.Series(vals)
    s.index = pd.to_datetime(s.index)
    return s.sort_index()


def month_stats(x: pd.Series) -> dict:
    m = convex.month_returns(x)
    return {"month_skew": float(m.skew()) if len(m) > 2 else float("nan"), "months": int(len(m))}


def stats_row(b: pd.DataFrame, mask) -> dict:
    m = mask & (b["n"].values > 0)
    x = b.loc[m, "net"]
    if len(x) < 20:
        return {"days": int(len(x))}
    n, mu, t = newey_west_t(x.values, LAG)
    sd = float(x.std(ddof=1))
    return {"days": int(n), "gross_bp": 1e4 * b.loc[m, "gross"].mean(), "cost_bp": 1e4 * b.loc[m, "cost"].mean(),
            "funding_bp": 1e4 * b.loc[m, "funding"].mean(), "net_bp": 1e4 * mu, "nw_t": t,
            "sharpe": math.sqrt(365) * mu / sd if sd > 0 else float("nan"), "maxdd": convex.max_drawdown(x.values),
            "turnover_yr": 365 * b.loc[m, "turnover"].mean(), "exposure": b.loc[m, "exposure"].mean(),
            **month_stats(x)}


def main():
    sha_pre = prereg.verify(LANE / "PREREG.md")
    OUT.mkdir(exist_ok=True)
    flag = OUT / ".read_started"
    if flag.exists():
        raise SystemExit(f"{flag} exists: R881 has been read once already")
    flag.write_text(datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "\n")
    trials_before = registry.program_trials(ROOT / "registry" / "rounds.csv")

    close, high, low = load_ohlc()
    r, sig, v = coin_inputs(close)
    ntr = pd.DataFrame({c: convex.turtle_n(high[c].values, low[c].values, close[c].values) for c in FILES},
                       index=close.index)
    okn = ntr.notna()
    ok = v.notna() & okn & close.notna()
    for L in HORIZONS:
        ok &= sig[L].notna()
    held = eligible(r, sig, v) & okn.shift(DELAY, fill_value=False)
    held_r800 = eligible(r, sig, v)

    kp = {L: pd.DataFrame({c: convex.pyramid_units(close[c].values, sig[L][c].values, ntr[c].values, ok[c].values)
                           for c in FILES}, index=close.index) for L in HORIZONS}
    k1 = {L: pd.DataFrame({c: convex.pyramid_units(close[c].values, sig[L][c].values, ntr[c].values, ok[c].values,
                                                   max_units=1) for c in FILES}, index=close.index)
          for L in HORIZONS}
    nh = float(len(HORIZONS))
    w_p = (v * sum(kp[L] / 4.0 for L in HORIZONS) / nh).where(ok, 0.0).fillna(0.0)
    w0 = {"F": (v * sum((kp[L] >= 1).astype(float) for L in HORIZONS) / nh).where(ok, 0.0).fillna(0.0),
          "T1": (v * sum((k1[L] >= 1).astype(float) for L in HORIZONS) / nh).where(ok, 0.0).fillna(0.0),
          "R": (v * sum((sig[L] > 0).astype(float) for L in HORIZONS) / nh).where(ok, 0.0).fillna(0.0)}
    w_r800 = raw_weights(sig, v, "BLEND_LF")
    w_vtbh = raw_weights(sig, v, "VTBH_LF")
    fund = load_funding(close.index)

    idx = close.index
    scales, books = {}, {}
    for fam in ("WHOLE", "W2"):
        mask = in_windows(idx, WINDOWS[fam])
        sc = {k: convex.exposure_scale(w_p, w, held, DELAY, mask) for k, w in w0.items()}
        scales[fam] = {k: {c: float(x) for c, x in s.items()} for k, s in sc.items()}
        weights = {"P": (w_p, held), **{k: (w0[k] * sc[k], held) for k in w0},
                   "R800": (w_r800, held_r800), "VTBH": (w_vtbh, held_r800)}
        for uname, coins in UNIVERSES.items():
            for impl, costs in (("spot", SPOT), ("perp", PERP)):
                if impl == "perp" and fam != "W2":
                    continue
                for lvl, cst in costs.items():
                    fn = fund[coins] if impl == "perp" else None
                    for name, (w, hd) in weights.items():
                        books[(fam, uname, impl, lvl, name)] = book(r[coins], w[coins], hd[coins], cst, fn)

    rows, drows = [], []
    for (fam, uname, impl, lvl, name), b in books.items():
        views = ("WHOLE", "W1") if fam == "WHOLE" else ("W2",)
        for wname in views:
            mask = in_windows(idx, WINDOWS[wname])
            rows.append({"window": wname, "universe": uname, "impl": impl, "cost": lvl, "book": name,
                         **stats_row(b, mask)})
            if name != "P":
                continue
            for comp in COMPARATORS:
                bc = books[(fam, uname, impl, lvl, comp)]
                m = mask & (b["n"].values > 0)
                dx = (b["net"] - bc["net"]).loc[m]
                n, mu, t = newey_west_t(dx.values, LAG)
                a, ta, beta = nw_ols_alpha(b.loc[m, "net"].values, bc.loc[m, "net"].values, LAG)
                sp, sc_ = month_stats(b.loc[m, "net"])["month_skew"], month_stats(bc.loc[m, "net"])["month_skew"]
                drows.append({"window": wname, "universe": uname, "impl": impl, "cost": lvl, "comparator": comp,
                              "days": n, "delta_bp": 1e4 * mu, "delta_nw_t": t, "alpha_bp": 1e4 * a, "alpha_t": ta,
                              "beta": beta, "skew_P": sp, "skew_comp": sc_, "skew_diff": sp - sc_})
    cells = pd.DataFrame(rows)
    deltas = pd.DataFrame(drows)
    cells.to_csv(OUT / "cells.csv", index=False, float_format="%.6g")
    deltas.to_csv(OUT / "deltas.csv", index=False, float_format="%.6g")

    def dl(window, comp="F", universe="D", lvl="2x", impl="spot"):
        q = deltas[(deltas.window == window) & (deltas.universe == universe) & (deltas.cost == lvl) &
                   (deltas.impl == impl) & (deltas.comparator == comp)]
        return q.iloc[0].to_dict()

    g_whole, g_w2, g_3x = dl("WHOLE"), dl("W2"), dl("WHOLE", lvl="3x")
    gates = {"G1_whole_delta_t2": bool(g_whole["delta_bp"] > 0 and g_whole["delta_nw_t"] >= 2.0),
             "G2_w2_delta_pos": bool(g_w2["delta_bp"] > 0), "G3_whole_3x_delta_pos": bool(g_3x["delta_bp"] > 0),
             "G4_skew_P_above_F": bool(g_whole["skew_P"] > g_whole["skew_comp"])}
    verdict = "PASS0" if all(gates.values()) else "NULL0"

    # unit occupancy (D, WHOLE): share of in-trade horizon-days at 1..4 units
    occ = {}
    mw = in_windows(idx, WINDOWS["WHOLE"])
    for c in ("BTC", "ETH"):
        ks = np.concatenate([kp[L][c].values[mw] for L in HORIZONS])
        ks = ks[ks > 0]
        occ[c] = {str(u): float((ks == u).mean()) for u in (1, 2, 3, 4)}
        entries = sum(int(((kp[L][c] >= 1) & (kp[L][c].shift(1, fill_value=0) == 0)).values[mw].sum())
                      for L in HORIZONS)
        occ[c]["trades"] = entries

    # owner profiles
    prof = []
    for fam, wname in (("WHOLE", "WHOLE"), ("W2", "W2")):
        mask = in_windows(idx, WINDOWS[wname])
        for name in ("P", "F", "T1", "R", "R800", "VTBH"):
            b = books[(fam, "D", "spot", "2x", name)]
            x = b.loc[mask & (b["n"].values > 0), "net"]
            prof.append({"window": wname, "book": name, **convex.profile(x)})
        b = books[("W2", "D", "perp", "2x", "P")]
        x = b.loc[in_windows(idx, WINDOWS["W2"]) & (b["n"].values > 0), "net"]
        if wname == "W2":
            prof.append({"window": "W2", "book": "P_perp_funding", **convex.profile(x)})
    khl = load_khl()
    prof.append({"window": f"{khl.index.min().date()}..{khl.index.max().date()}", "book": "CARRY_KHL_net_1x",
                 **convex.profile(khl)})
    prof.append({"window": "any", "book": "cash_tbill", "mean_bp": CASH_BP, "maxdd": 0.0, "loss99_1y": 0.0})
    prof.append({"window": "any", "book": "livret_A_after_tax", "mean_bp": LIVRET_BP, "maxdd": 0.0, "loss99_1y": 0.0,
                 "note": f"pre-tax equivalent for a taxed return {LIVRET_PRETAX_BP} bp/day"})
    profiles = pd.DataFrame(prof)
    profiles.to_csv(OUT / "profiles.csv", index=False, float_format="%.6g")

    # M935 / M1101: monthly price of trend
    dv = pd.read_csv(DVOL)
    dv = dv[dv["month_start"] < CUT]
    coin_books = {}
    for c in ("BTC", "ETH"):
        coin_books[(c, "R800")] = book(r[[c]], w_r800[[c]], held_r800[[c]], SPOT["2x"])["net"]
        coin_books[(c, "P")] = book(r[[c]], w_p[[c]], held[[c]], SPOT["2x"])["net"]
    mrows = []
    for _, row in dv.iterrows():
        c, ms = row["coin"], pd.Timestamp(row["month_start"])
        ndays = calendar.monthrange(ms.year, ms.month)[1]
        days = pd.date_range(ms, periods=ndays, freq="D")
        prev = ms - pd.Timedelta(days=1)
        s0 = close.at[prev, c] if prev in close.index else np.nan
        hh, ll = high.loc[days, c], low.loc[days, c]
        lr = np.log(close[c] / close[c].shift(1)).loc[prev - pd.Timedelta(days=29):prev]
        rv30 = float(lr.std(ddof=1) * math.sqrt(365) * 100) if lr.notna().sum() == 30 else np.nan
        pi = convex.lookback_straddle(row["dvol"] / 100.0, ndays / 365.0, r=R_GSG)
        ok_m = np.isfinite(s0) and hh.notna().all() and ll.notna().all()
        rng = (max(s0, hh.max()) - min(s0, ll.min())) / s0 if ok_m else np.nan
        rec = {"coin": c, "month": ms.strftime("%Y-%m"), "days": ndays, "dvol": row["dvol"], "rv30_trailing": rv30,
               "s0": s0, "range": rng, "price": pi, "X": rng - pi, "log_ratio": math.log(rng / pi) if ok_m else np.nan}
        for bk in ("R800", "P"):
            x = coin_books[(c, bk)].loc[days]
            rec[f"ret_{bk}"] = float(np.prod(1 + x.values) - 1) if x.notna().all() else np.nan
        mrows.append(rec)
    mon = pd.DataFrame(mrows).sort_values(["coin", "month"]).reset_index(drop=True)
    mon["Z1"] = np.log(mon["rv30_trailing"] / mon["dvol"])
    mon["Z2"] = mon.groupby("coin")["log_ratio"].transform(lambda s: s.shift(1).rolling(3, min_periods=3).mean())
    mon.to_csv(OUT / "m935_months.csv", index=False, float_format="%.6g")

    meas = []
    for c, g in mon.groupby("coin"):
        x = g["X"].dropna()
        _, mu3, t3 = newey_west_t(x.values, 3)
        meas.append({"coin": c, "months": int(len(x)), "mean_range": g["range"].mean(), "mean_price": g["price"].mean(),
                     "mean_X": x.mean(), "t_iid": x.mean() / (x.std(ddof=1) / math.sqrt(len(x))), "t_nw3": t3,
                     "share_X_pos": float((x > 0).mean()), "mean_ratio": float((g["range"] / g["price"]).mean()),
                     "median_ratio": float((g["range"] / g["price"]).median()),
                     **{f"X_{y}": float(gy["X"].mean()) for y, gy in g.groupby(g["month"].str[:4])}})
    tests = []
    for bk in ("R800", "P"):
        q = mon.dropna(subset=["X", f"ret_{bk}"])
        res = convex.ols_cluster(q[f"ret_{bk}"].values, q["X"].values, q["month"].values)
        tests.append({"test": f"loading_{bk}", "kind": "M935 loading", **res})
    for z in ("Z1", "Z2"):
        for bk in ("R800", "P"):
            q = mon.dropna(subset=[z, f"ret_{bk}"])
            zz = (q[z] - q[z].mean()) / q[z].std(ddof=1)
            res = convex.ols_cluster(q[f"ret_{bk}"].values, zz.values, q["month"].values)
            terc = pd.qcut(q[z], 3, labels=False)
            rho = sps.spearmanr(q[z], q[f"ret_{bk}"])
            tests.append({"test": f"exante_{z}_{bk}", "kind": "M1101 ex ante", **res,
                          "spearman": float(rho.statistic), "spearman_p": float(rho.pvalue),
                          "top_minus_bottom": float(q.loc[terc == 2, f"ret_{bk}"].mean() -
                                                    q.loc[terc == 0, f"ret_{bk}"].mean())})
    tests = pd.DataFrame(tests)
    pd.DataFrame(meas).to_csv(OUT / "m935_measure.csv", index=False, float_format="%.6g")
    tests.to_csv(OUT / "m935_tests.csv", index=False, float_format="%.6g")
    ex = tests[tests.kind == "M1101 ex ante"]
    m1101 = "CHEAP_PREDICTS" if bool(((ex["b"] > 0) & (ex["t_b"] >= 2.50)).any()) else "NULL"
    lr800 = tests[tests.test == "loading_R800"].iloc[0]
    m935_loading = "LOADS" if (lr800["b"] > 0 and lr800["t_b"] >= 2.0) else "FALSIFIED"

    dec = {"lane": "x_convex_v1", "round": "R881", "prereg_sha256": sha_pre, "verdict_M931": verdict, "gates": gates,
           "primary_whole_2x": g_whole, "w2_2x": g_w2, "whole_3x": g_3x, "M1101": m1101,
           "M935_loading_R800": m935_loading, "trials": 12, "program_trials_before": trials_before,
           "scales": scales, "unit_occupancy_D_whole": occ,
           "runner_sha256": sha(Path(__file__)), "lab_convex_sha256": sha(ROOT / "lab" / "convex.py"),
           "e_longhist_provenance_sha256": sha(ROOT / "docs" / "provenance" / "e_longhist.json"),
           "dvol_sha256": sha(DVOL), "khl_days": int(len(khl)), "khl_last": str(khl.index.max().date()),
           "funding_last_day": str(fund.dropna(how="all").index.max().date()),
           "price_last_day": str(close.dropna(how="all").index.max().date())}
    (OUT / "decision.json").write_text(json.dumps(dec, indent=1, default=float) + "\n")
    print(json.dumps({"verdict_M931": verdict, "gates": gates, "M1101": m1101, "M935_loading": m935_loading},
                     indent=1))


if __name__ == "__main__":
    main()
