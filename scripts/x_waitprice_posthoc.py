#!/usr/bin/env python3
"""Post hoc for x_waitprice_v1 (labelled post hoc; no verdict changes). Reads only the lane's results files.

1. Sign fix: scripts/run_x_waitprice.py:236 wrote the Curve buy-quote discount as -1e4 (q_buy - 1); the PREREG's
   definition is d = 1e4 (1 - P/V) ~ +1e4 (q_buy - 1). T2 used -d (correct capture); the T1 robustness fit and the
   second-source check used the wrong sign. Recomputed here with the PREREG sign.
2. T2 split: discount capture vs funding received by the short, per capital-day.
3. Curve capture by exit-wait bin; coingecko outliers; rsETH/ezETH 7-day medians at the end of the seen sample.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import waitprice as wp  # noqa: E402

RES = ROOT / "experiments/x_waitprice_v1/results"
K, NW = 1.5, 30


def main():
    d = pd.read_csv(RES / "daily_discounts.csv", parse_dates=["date"]).set_index("date")
    d["CURVE_D"] = -d.STETH_CURVE_BUY                  # PREREG sign: discount net of the pool fee
    out = {"label": "post hoc, after the single read; no verdict changes"}
    both = d[["STETH", "CURVE_D", "WSTETH"]].dropna()
    out["check_cg_vs_curve_fixed"] = {"n": len(both), "corr": float(both.STETH.corr(both.CURVE_D)),
                                      "median_abs_diff_bp": float((both.STETH - both.CURVE_D).abs().median()),
                                      "cg_abs_gt_50bp_days": int((both.STETH.abs() > 50).sum()),
                                      "curve_abs_gt_50bp_days": int((both.CURVE_D.abs() > 50).sum()),
                                      "cg_sd": float(both.STETH.std()), "curve_sd": float(both.CURVE_D.std())}
    z = d[["CURVE_D", "W"]].dropna()
    r = wp.newey_west_ols(z.CURVE_D.values, z.W.values, NW)
    r["annual_pct"] = r["b"] * 365 / 100
    out["T1_curve_fixed"] = r
    # robustness of the primary: coingecko series with |d| > 100 bp days dropped (stamp-mismatch outliers)
    zc = d[["STETH", "W"]].dropna()
    zc = zc[zc.STETH.abs() <= 100]
    rc = wp.newey_west_ols(zc.STETH.values, zc.W.values, NW)
    out["T1_cg_trim100"] = rc
    bins = (("0", -1, 0.5), ("0.5-5", 0.5, 5), ("5-20", 5, 20), ("20+", 20, 99))
    out["curve_d_by_exit_wait"] = {lab: {"n": int(((d.exit_wait >= lo) & (d.exit_wait < hi)).sum()),
                                         "mean_bp": float(d.CURVE_D[(d.exit_wait >= lo) & (d.exit_wait < hi)].mean()),
                                         "mean_W": float(d.W[(d.exit_wait >= lo) & (d.exit_wait < hi)].mean())}
                                   for lab, lo, hi in bins}
    tr = pd.read_csv(RES / "t2_trades.csv")
    sp = {}
    for wtag, g in tr.groupby("wait"):
        sp[wtag] = {"capture_bp_capital_day": float((g.capture / (K * g.W)).mean()),
                    "funding_bp_capital_day": float((g.funding_sum / (K * g.W)).mean()),
                    "net_2x_bp_capital_day": float(g.cd_2x.mean()), "n": int(len(g))}
    out["T2_split"] = sp
    tail = {}
    for a in ("RSETH", "EZETH", "WEETH", "STETH", "WSTETH", "SUSDE", "USDF"):
        x = d[a].dropna()
        x = x[x.index >= "2026-06-01"]
        if len(x):
            tail[a] = {"n": int(len(x)), "median_jun_sep_bp": float(x.median()),
                       "median_last7_bp": float(x.iloc[-7:].median()), "last_date": x.index[-1].date().isoformat()}
    out["late_2026_medians"] = tail
    (RES / "posthoc.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
