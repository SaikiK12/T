"""Run lane e_tsmom_long (R800): vol-targeted TSMOM on long crypto history. See experiments/e_tsmom_long/PREREG.md.

Usage: python scripts/run_e_tsmom_long.py   (reads data/e_longhist and data/allvenue_funding; a few seconds)
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import prereg, registry  # noqa: E402
from lab.e_tsmom import book, coin_inputs, eligible, max_drawdown, nw_ols_alpha, raw_weights  # noqa: E402
from lab.inference import expected_max_sr, psr  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402

LANE = ROOT / "experiments" / "e_tsmom_long"
DATA = ROOT / "data" / "e_longhist"
FUND = ROOT / "data" / "allvenue_funding" / "panel_funding_hourly.parquet"
END = "2026-12-21"
ALTS = ["BNB", "XRP", "ADA", "DOGE", "TRX", "LINK", "BCH", "XLM", "LTC", "HBAR", "ETC", "ATOM", "ALGO", "VET", "XTZ",
        "NEO", "ZEC", "DASH"]
FILES = {"BTC": "bitstamp_BTCUSD", "ETH": "coinbase_ETHUSD", **{c: f"binance_{c}USDT" for c in ALTS}}
CELLS = [f"{h}_{s}" for s in ("LF", "LS") for h in ("BLEND", "L20", "L60", "L120")]
CONTROLS = ["VTBH_LF", "EWH_LF"]
WINDOWS = {"W1": ("2013-01-01", "2019-12-31"), "W2": ("2021-01-01", "2026-09-30"), "W3": ("2026-10-01", END)}
SPOT_COST = {"0x": 0.0, "1x": 0.0012, "2x": 0.0024, "3x": 0.0036}
PERP_COST = {"0x": 0.0, "1x": 0.0006, "2x": 0.0012, "3x": 0.0018}
LAG = 10
CASH_BP, BAR_BP = 1.13, 1.52


def load_closes() -> pd.DataFrame:
    cols = {}
    for c, f in FILES.items():
        df = pd.read_parquet(DATA / f"{f}.parquet")
        cols[c] = df.set_index("day")["close"].astype(float)
    close = pd.DataFrame(cols)
    close.index = pd.to_datetime(close.index)
    close = close.reindex(pd.date_range(close.index.min(), END, freq="D"))
    close.loc[close.index.year == 2020] = np.nan  # reserved 2020 sample: dropped before anything is computed
    assert close.loc[close.index.year == 2020].isna().all().all()
    return close


def load_funding(index) -> pd.DataFrame:
    assets = [f"{c}USDT" for c in FILES]
    h = pd.read_parquet(FUND, columns=["asset", "venue", "hour", "rate_per_hour", "guard"],
                        filters=[("venue", "==", "binance"), ("asset", "in", assets)])
    h = h[(h["guard"] == "ref") & (h["hour"] >= int(pd.Timestamp("2021-01-01", tz="UTC").timestamp() * 1000))]
    h["day"] = pd.to_datetime(h["hour"], unit="ms").dt.normalize()
    daily = h.groupby(["day", "asset"])["rate_per_hour"].agg(["sum", "count"]).reset_index()
    f = daily.pivot(index="day", columns="asset", values="sum").reindex(index)
    hours = daily.pivot(index="day", columns="asset", values="count").reindex(index)
    f.columns = [c[:-4] for c in f.columns]
    hours.columns = [c[:-4] for c in hours.columns]
    return f, hours


def stats(b: pd.DataFrame, ctrl: dict, lo: str, hi: str) -> dict:
    m = (b.index >= lo) & (b.index <= hi) & (b["n"] > 0)
    x = b.loc[m, "net"]
    out = {"days": int(m.sum())}
    if out["days"] < 20:
        return out
    n, mu, t = newey_west_t(x.values, LAG)
    sd = float(x.std(ddof=1))
    out.update(gross_bp=1e4 * b.loc[m, "gross"].mean(), cost_bp=1e4 * b.loc[m, "cost"].mean(),
               funding_bp=1e4 * b.loc[m, "funding"].mean(), net_bp=1e4 * mu, ann_ret=365 * mu,
               ann_vol=np.sqrt(365) * sd, sharpe=np.sqrt(365) * mu / sd if sd > 0 else np.nan, nw_t=t,
               maxdd=max_drawdown(x.values), turnover_yr=365 * b.loc[m, "turnover"].mean(),
               exposure=b.loc[m, "exposure"].mean(), first=str(x.index.min().date()), last=str(x.index.max().date()))
    for name, cb in ctrl.items():
        y = cb.loc[m, "net"].values
        a, ta, beta = nw_ols_alpha(x.values, y, LAG)
        out.update({f"alpha_{name}_bp": 1e4 * a, f"alpha_{name}_t": ta, f"beta_{name}": beta})
    return out


def dsr(x: np.ndarray, n_trials: int) -> dict:
    T = len(x)
    sr = x.mean() / x.std(ddof=1)
    sr0 = float(expected_max_sr(n_trials, 1.0 / T))
    return {"sr_daily": float(sr), "sr0_daily": sr0, "n_trials": int(n_trials),
            "dsr": float(psr(sr, sr0, T, sps.skew(x), sps.kurtosis(x, fisher=False)))}


def main():
    sha = prereg.verify(LANE / "PREREG.md")
    out = LANE / "results"
    out.mkdir(exist_ok=True)
    close = load_closes()
    r, sig, v = coin_inputs(close)
    elig_all = eligible(r, sig, v)
    fund, fund_hours = load_funding(close.index)
    universes = {"ALL": list(FILES), "EXBTC": [c for c in FILES if c != "BTC"], "BTC": ["BTC"]}
    rows, books = [], {}
    for uname, coins in universes.items():
        el = elig_all[coins]
        for impl, costs in (("spot", SPOT_COST), ("perp", PERP_COST)):
            fn = fund[coins] if impl == "perp" else None
            for lvl, c in costs.items():
                bk = {cell: book(r[coins], raw_weights(sig, v, cell)[coins], el, c, fn) for cell in CELLS + CONTROLS}
                books[(uname, impl, lvl)] = bk
                ctrl = {"vtbh": bk["VTBH_LF"], "ewh": bk["EWH_LF"]}
                for wname, (lo, hi) in WINDOWS.items():
                    if impl == "perp" and wname == "W1":
                        continue  # no perps before 2019; W1 long/short is the spot diagnostic
                    for cell in CELLS + CONTROLS:
                        s = stats(bk[cell], ctrl, lo, hi)
                        rows.append({"window": wname, "universe": uname, "impl": impl, "cell": cell, "cost": lvl,
                                     **s})
    cells = pd.DataFrame(rows)
    cells.to_csv(out / "cells.csv", index=False, float_format="%.6g")

    # per-year table, ALL universe, spot, P and controls
    yrs = []
    for lvl in ("0x", "1x", "2x", "3x"):
        bk = books[("ALL", "spot", lvl)]
        for cell in ("BLEND_LF", "BLEND_LS", "VTBH_LF", "EWH_LF"):
            b = bk[cell][bk[cell]["n"] > 0]
            b = b[(b.index >= "2013-01-01")]
            for y, g in b.groupby(b.index.year):
                yrs.append({"year": y, "cell": cell, "cost": lvl, "days": len(g), "net_bp": 1e4 * g["net"].mean(),
                            "maxdd": max_drawdown(g["net"].values), "coins": g["n"].mean()})
    pd.DataFrame(yrs).to_csv(out / "years.csv", index=False, float_format="%.6g")

    # daily series kept for reproduction: ALL spot 2x and perp 2x
    keep = {}
    for key in (("ALL", "spot", "2x"), ("ALL", "perp", "2x"), ("ALL", "spot", "0x")):
        for cell in ("BLEND_LF", "BLEND_LS", "VTBH_LF", "EWH_LF"):
            keep[f"{key[1]}_{key[2]}_{cell}"] = books[key][cell]["net"]
    daily = pd.DataFrame(keep)
    daily["n_all"] = books[("ALL", "spot", "2x")]["BLEND_LF"]["n"]
    daily = daily[(daily.index >= "2013-01-01") & (daily["n_all"] > 0)]
    daily.to_csv(out / "daily.csv", float_format="%.8g", index_label="day")

    # gates (W1, ALL spot, P = BLEND_LF)
    def g(window, universe, cell, lvl, impl="spot"):
        q = cells[(cells.window == window) & (cells.universe == universe) & (cells.cell == cell) &
                  (cells.cost == lvl) & (cells.impl == impl)]
        return q.iloc[0].to_dict()

    p2, p3, b2 = g("W1", "ALL", "BLEND_LF", "2x"), g("W1", "ALL", "BLEND_LF", "3x"), g("W1", "EXBTC", "BLEND_LF", "2x")
    checks = {"1_alpha_t_2x": bool(p2["alpha_vtbh_bp"] > 0 and p2["alpha_vtbh_t"] >= 2.0),
              "2_alpha_pos_3x": bool(p3["alpha_vtbh_bp"] > 0),
              "3_mean_over_bar_2x": bool(p2["net_bp"] > BAR_BP),
              "4_breadth_alpha_pos_2x": bool(b2["alpha_vtbh_bp"] > 0)}
    if all(checks.values()):
        verdict = "CONFIRMED"
    elif p2["alpha_vtbh_t"] >= 1.0 and checks["2_alpha_pos_3x"] and checks["3_mean_over_bar_2x"] and \
            checks["4_breadth_alpha_pos_2x"]:
        verdict = "PARTIAL"
    else:
        verdict = "NULL"
    trials_before = registry.program_trials(ROOT / "registry" / "rounds.csv")
    bk2, m = books[("ALL", "spot", "2x")], None
    lo, hi = WINDOWS["W1"]
    m = (bk2["BLEND_LF"].index >= lo) & (bk2["BLEND_LF"].index <= hi) & (bk2["BLEND_LF"]["n"] > 0)
    x = bk2["BLEND_LF"].loc[m, "net"].values
    y = bk2["VTBH_LF"].loc[m, "net"].values
    a, ta, beta = nw_ols_alpha(x, y, LAG)
    hedged = x - beta * y
    deflated = {"P_net_2x": {"N8": dsr(x, 8), "Nprogram": dsr(x, trials_before + 8)},
                "P_minus_beta_VTBH_2x": {"N8": dsr(hedged, 8), "Nprogram": dsr(hedged, trials_before + 8)}}
    fh = fund_hours.loc["2021-01-01":"2026-11-30"]
    fcov = {c: int((fh[c].fillna(0) >= 24).sum()) for c in fh.columns}
    data_hash = hashlib.sha256((ROOT / "docs" / "provenance" / "e_longhist.json").read_bytes()).hexdigest()
    res = {"lane": "e_tsmom_long", "round": "R800", "prereg_sha256": sha, "verdict": verdict, "checks": checks,
           "P_W1_2x": p2, "P_W1_3x": p3, "breadth_W1_2x": b2, "deflated_sharpe": deflated,
           "program_trials_before": trials_before, "trials": 8, "cash_bp": CASH_BP, "bar_bp": BAR_BP,
           "funding_full_days_2021_2026_11": fcov, "provenance_json_sha256": data_hash}
    (out / "verdict.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    print(json.dumps({"verdict": verdict, "checks": checks}, indent=1))


if __name__ == "__main__":
    main()
