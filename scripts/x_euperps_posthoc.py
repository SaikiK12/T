"""x_euperps_v1 (R878) post hoc checks after gate 0 (labelled post hoc; nothing here changes a frozen rule).

1. Listing phase: Bitstamp's BTC printed 33 settlements above 0.5% per 8 h in 2025-03 (its first weeks). G and the
   coin means again without each coin's first 30 days on the venue.
2. Consistency with a second price source: the venue's daily price (Bitstamp perp close, One Trading 00:00 mark)
   against Hyperliquid's daily close at the same instant: mean premium in bp and its correlation with the coin-day
   funding gap D. A venue whose funding sits below Hyperliquid's should not trade above it.
3. The frozen retail-launch label, printed.

usage: python scripts/x_euperps_posthoc.py   (writes experiments/x_euperps_v1/results/posthoc.json)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_euperps as R  # noqa: E402

LISTING_DAYS = 30


def main():
    days = pd.to_datetime(R.T0 + np.arange(R.ND) * R.DAY, unit="ms")
    coins_all = sorted(set(R.BS_COINS) | set(R.OT_USD) | set(R.OT_EUR))
    hl = R.panel("hyperliquid", coins_all)
    out = {}
    for venue, coins in (("bitstamp", R.BS_COINS), ("onetrading", sorted(set(R.OT_USD) | set(R.OT_EUR)))):
        pv = R.panel(venue, coins)
        D = {c: R.gap(*pv[c], *hl[c], R.FULL[venue], 24) for c in coins if c in pv and c in hl}
        trimmed = {}
        for c, d in D.items():
            first = np.flatnonzero(pv[c][1] > 0)
            x = d.copy()
            if len(first):
                x[: first[0] + LISTING_DAYS] = np.nan
            trimmed[c] = x
        g = R.gap_stats(trimmed, days)
        res = {"without_first_30_days": {k: g[k] for k in ("coins", "coin_days", "day_mean_bp", "t_nw10",
                                                          "mean_abs_bp", "abs_mean_of_coin_means_bp",
                                                          "mean_run_days", "median_coin_ar1")},
               "coin_means_without_first_30_days": {p["coin"]: round(p["mean_bp"], 2) for p in g["per_coin"]}}
        # premium against Hyperliquid's close at the same instant
        prem = {}
        for c in D:
            hb = R.pool_rows("hyperliquid", c, "bars")
            if hb is None or not len(hb):
                continue
            h = pd.Series(hb.close.to_numpy(), index=pd.to_datetime(hb.t + R.DAY, unit="ms"))   # close at day end
            if venue == "bitstamp":
                b = R.bs_bars(c)
                v = pd.Series(b.close.to_numpy(), index=pd.to_datetime(b.t + R.DAY, unit="ms"))
            else:
                x = R.ot_funding(c, book=True)
                x = x[x.t % R.DAY == 0]
                v = pd.Series(x.mark.to_numpy(), index=pd.to_datetime(x.t, unit="ms"))
            j = pd.concat({"v": v, "h": h}, axis=1).dropna()
            if len(j) < 20:
                continue
            p_bp = (j.v / j.h - 1.0) * 1e4
            dser = pd.Series(D[c], index=days)
            jj = pd.concat({"p": p_bp, "d": dser}, axis=1).dropna()
            prem[c] = {"days": int(len(j)), "mean_premium_bp": float(p_bp.mean()),
                       "median_premium_bp": float(p_bp.median()),
                       "corr_premium_D": float(jj.p.corr(jj.d)) if len(jj) > 20 else float("nan")}
        res["premium_vs_hl_close"] = prem
        res["premium_median_of_coin_means_bp"] = float(np.median([p["mean_premium_bp"] for p in prem.values()]))
        res["premium_median_corr"] = float(np.nanmedian([p["corr_premium_D"] for p in prem.values()]))
        out[venue] = res
    g0 = json.loads((R.RES / "gate0.json").read_text())
    lab = g0["bitstamp"]["label_retail_launch"]
    out["bitstamp_retail_label_frozen"] = {k: {kk: v.get(kk) for kk in ("coins", "coin_days", "day_mean_bp", "t_nw10",
                                                                       "mean_abs_bp", "abs_mean_of_coin_means_bp",
                                                                       "mean_run_days", "median_coin_ar1")}
                                           for k, v in lab.items()}
    out["bitstamp_depth_frozen"] = g0["bitstamp"]["T3_depth_median_usd_day_from_2026-04-09"]
    (R.RES / "posthoc.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
