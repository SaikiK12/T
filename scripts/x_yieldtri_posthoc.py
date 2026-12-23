"""Post hoc diagnostics for R884 x_yieldtri_v1 (after the frozen read; they decide nothing).

P1 the ETH-SOL book by calendar year and in 2026-01..09 against the hurdle; P2 quarterly decay half-life;
P3 the owner profile on 2025-01..2026-09 months only; P4 the staking-only floor (funding set to 0);
P5 the realised LST drift vs DefiLlama apyBase on the same days; P6 Hyperliquid and Lighter below-floor hour shares
by year (ATLAS-E's 17/41/47% claim, tested on ETH, SOL and BTC); P7 the worst S3 month (SOL, 2022-11) by component.
Writes experiments/x_yieldtri_v1/results/posthoc.json. Usage: OMP_NUM_THREADS=1 python scripts/x_yieldtri_posthoc.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("rxy", ROOT / "scripts" / "run_x_yieldtri.py")
rx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rx)
from lab import yieldtri as yt  # noqa: E402

RES = rx.LANE / "results"
FLOOR_H = 0.0001 / 8.0                       # 0.01% per 8 h = 1.25e-5 per hour (lab/funding_math.py I8)


def main():
    out = {"label": "post hoc (after the frozen read; not deciding)"}
    b = pd.read_csv(RES / "t1_book_daily.csv", parse_dates=["date"])
    out["P1_book_by_year"] = {str(y): rx.stats(z) for y, z in b.groupby(b.date.dt.year)}
    out["P1_book_2026_vs_hurdle"] = rx.stats(b, minus=rx.HURDLE, since=pd.Timestamp("2026-01-01"))
    out["P1_book_2026"] = rx.stats(b, since=pd.Timestamp("2026-01-01"))
    q = b.groupby(b.date.dt.to_period("Q")).net.mean()
    qq = q[q > 0]
    tq = np.arange(len(q))[q.to_numpy() > 0]
    slope = np.polyfit(tq, np.log(qq.to_numpy()), 1)[0] if len(qq) > 2 else float("nan")
    out["P2_quarterly_means"] = {str(k): round(float(v), 3) for k, v in q.items()}
    out["P2_half_life_months"] = round(float(-np.log(2) / slope * 3), 2) if slope < 0 else None
    out["P3_profile_2025_on"] = rx.profile(b[b.date >= pd.Timestamp("2025-01-01")])
    out["P3_profile_2026"] = rx.profile(b[b.date >= pd.Timestamp("2026-01-01")])
    for coin in ("ETH", "SOL"):
        s = pd.read_csv(RES / f"s1_{coin.lower()}_daily.csv", parse_dates=["date"])
        s["no_funding"] = s.net - s.funding
        out[f"P4_{coin}_staking_only_floor"] = {"full": rx.stats(s, col="no_funding"),
                                               "from_2025": rx.stats(s, col="no_funding",
                                                                     since=pd.Timestamp("2025-01-01"))}
        out[f"P1_{coin}_2026_components"] = {c: round(float(s[s.date >= "2026-01-01"][c].mean()), 4) for c in
                                             ("stake", "basis", "funding", "liq_pnl", "event_cost", "amort",
                                              "hazard", "net")}
    # P5: drift vs apyBase on the same days
    prices = rx.load_prices()
    y = pd.read_parquet(rx.YTD / "yields.parquet")
    p5 = {}
    for coin in ("ETH", "SOL"):
        for lst in rx.LSTS[coin]:
            r = (prices[lst] / prices[coin]).dropna()
            dr = np.log(r.shift(-1) / r).dropna() * 1e4
            dr.index = pd.to_datetime(dr.index, unit="ms")
            dr = dr[dr.index >= pd.Timestamp("2023-06-20")]
            yy = y[y.symbol == lst].set_index("date").apyBase
            j = pd.concat([dr, yy], axis=1, join="inner").dropna()
            p5[lst] = {"days": int(len(j)), "first": str(j.index.min().date()) if len(j) else None,
                       "ratio_drift_pct_yr": round(float(j.iloc[:, 0].mean() * 365 / 100), 3),
                       "apybase_pct_yr": round(float(j.iloc[:, 1].mean()), 3)}
    out["P5_drift_vs_apybase_same_days"] = p5
    # P6: below-floor hour share by year on floor venues
    t = pq.read_table(rx.FUND, columns=["asset", "venue", "symbol", "hour", "rate_per_hour"],
                      filters=[("venue", "in", ["hyperliquid", "lighter"]), ("hour", "<", rx.CUT_MS)]).to_pandas()
    t = t[~t.symbol.str.contains(":")]
    t["year"] = pd.to_datetime(t.hour, unit="ms").dt.year
    # Lighter publishes the floor rounded to 0.0012%/h (its modal hourly value in the panel is 1.20e-5, HL's 1.25e-5)
    t["below"] = t.rate_per_hour < np.where(t.venue == "lighter", 1.2e-5, FLOOR_H) - 1e-9
    p6 = {}
    for v, g in t.groupby("venue"):
        p6[v] = {"all_coins": {str(k): round(float(x), 3) for k, x in g.groupby("year").below.mean().items()},
                 "coins": int(g.asset.nunique())}
        for a in ("ETHUSDT", "SOLUSDT", "BTCUSDT"):
            ga = g[g.asset == a]
            p6[v][a] = {str(k): round(float(x), 3) for k, x in ga.groupby("year").below.mean().items()}
    out["P6_below_floor_share"] = p6
    # P7: S3 SOL dynamic over all venues, components of the worst month
    fund, bars = rx.load_funding(), rx.load_bars()
    allv = sorted({v for (a, v) in fund if a in (rx.ASSET["ETH"], rx.ASSET["SOL"])} - {"binance_spot"})
    df = rx.coin_frame("SOL", "JITOSOL", prices, fund, bars, allv)
    vs = [v for v in allv if f"f_{v}" in df]
    r = rx.simulate(df, "SOL", vs, hazards=False, gas_bp_rt=4 * 0.01 / rx.STAKE_USD * 1e4)
    m = r.groupby("month")[["stake", "basis", "funding", "liq_pnl", "event_cost", "net"]].sum()
    w = m.net.idxmin()
    out["P7_s3_sol_worst_month"] = {"month": w, **{c: round(float(m.loc[w, c]), 1) for c in m.columns},
                                    "venues": r[r.month == w].venue.value_counts().to_dict(),
                                    "liquidations": int(r[r.month == w].liquidated.sum()),
                                    "worst_days": r[r.month == w].nsmallest(3, "net")[["date", "venue", "stake",
                                                                                       "basis", "net"]]
                                    .astype(str).to_dict("records")}
    (RES / "posthoc.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
