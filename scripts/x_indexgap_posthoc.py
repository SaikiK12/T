"""Post hoc checks for x_indexgap_v1 (labelled post hoc in FINDINGS; no verdict changes).

1. Month-demeaned classification: the frozen coin-month rule (c / P >= 0.5) depends on the level of c, which carries
   a common USD-conversion error (Kraken USDT/USD sat 0 to -11 bp from par by month). Here P and c are demeaned by
   month across coins before the rule, on coin-months whose demeaned P is negative.
2. Common-level sensitivity: c's cross-coin mean if Binance USDT prices are converted at par instead of USDTZUSD.
3. Cov(c, f): does Kraken's perp follow its own index (corr of coin means of c and f)?
4. Constituent counts 2026-07-18 vs the live page (2026-12-23).
5. Hyperliquid's own perp premium over Binance spot, h = c_HL - c_BN = ln(G_HL/G_BN), against Kraken's P across the
   common coins: a perp-wide discount shared by both perps shows up as 'index' when G is Hyperliquid's perp.

    $PY scripts/x_indexgap_posthoc.py   -> experiments/x_indexgap_v1/results/posthoc.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "experiments" / "x_indexgap_v1" / "results"
START_MS = int(pd.Timestamp("2025-12-17", tz="UTC").timestamp() * 1000)
CUT_MS = int(pd.Timestamp("2026-10-01", tz="UTC").timestamp() * 1000)


def main():
    cm = pd.read_csv(RES / "coin_month.csv")
    coin = pd.read_csv(RES / "coin.csv")
    comp = pd.read_csv(RES / "composition.csv")
    out = {}
    for g, d in cm.groupby("G"):
        d = d.copy()
        d["Pd"] = d.P - d.groupby("month").P.transform("mean")
        d["cd"] = d.c - d.groupby("month").c.transform("mean")
        neg = d[d.Pd < 0]
        cls = np.where(neg.cd / neg.Pd >= 0.5, "index", "flow")
        disc = d[d.discount]
        dcls = np.where((disc.Pd < 0) & (disc.cd / disc.Pd >= 0.5), "index", np.where(disc.Pd < 0, "flow", "unclassified"))
        k = coin[coin.G == g]
        out[g] = {"demeaned_negative_coin_months": int(len(neg)),
                  "demeaned_index_share_of_months": float((cls == "index").mean()),
                  "discount_months_demeaned_classes": pd.Series(dcls).value_counts().to_dict(),
                  "corr_coin_cbar_fbar": float(np.corrcoef(k.cbar, k.fbar)[0, 1]),
                  "cov_P_c_over_var_P": float(np.cov(k.Pbar, k.cbar)[0, 1] / k.Pbar.var()),
                  "cov_P_f_over_var_P": float(np.cov(k.Pbar, k.fbar)[0, 1] / k.Pbar.var())}
    u = pq.read_table(ROOT / "data/allvenue_funding/kraken_spot/bars/USDTZUSD.parquet", columns=["t", "close"],
                      filters=[("t", ">=", START_MS), ("t", "<", CUT_MS)]).to_pandas()
    shift = float(-1e4 * np.log(u.close).mean())
    bn = coin[coin.G == "BN"]
    out["BN_level_if_usdt_at_par"] = {"mean_usdtzusd_log_bp": -shift, "mean_cbar_bp_as_run": float(bn.cbar.mean()),
                                      "mean_cbar_bp_at_par": float(bn.cbar.mean() + shift)}
    out["constituents_2026_07_18_vs_live"] = {
        "coins": int(len(comp)), "changed_count": int((comp.n_const != comp.n_const_live).sum()),
        "mean_change": float((comp.n_const_live - comp.n_const).mean())}
    w = coin.pivot_table(index="key", columns="G", values=["Pbar", "cbar"]).dropna()
    h = w[("cbar", "HL")] - w[("cbar", "BN")]
    P = w[("Pbar", "BN")]
    out["HL_own_premium_vs_kraken_P"] = {"coins": int(len(w)), "corr": float(np.corrcoef(P, h)[0, 1]),
                                         "slope_h_on_P": float(np.polyfit(P, h, 1)[0]),
                                         "sd_h_bp": float(h.std()), "mean_h_bp": float(h.mean())}
    (RES / "posthoc.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
