"""Post hoc checks for x_stakehedge_v1 (R893), written after the frozen read; not part of the PREREG.

1. P5 Binance: the frozen filter guard == "pass" drops every Binance row, because Binance is the identity guard's
   reference venue (guard "ref"). Rerun P5's spec for Binance with guard in ("pass", "ref").
2. The HL-level slope (frozen robustness `hl_level_only`, t -3.36): leave one staked coin out at a time.

usage: python scripts/x_stakehedge_posthoc.py   -> experiments/x_stakehedge_v1/results/posthoc.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_stakehedge as x  # noqa: E402


def binance_daily():
    t = pq.read_table(x.FUND, columns=["asset", "symbol", "hour", "rate_per_hour"],
                      filters=[("hour", ">=", x.START_MS), ("hour", "<", x.CUT_MS), ("venue", "=", "binance"),
                               ("guard", "in", ["pass", "ref"])]).to_pandas()
    assert t["hour"].max() < x.CUT_MS
    t["day"] = t["hour"] // x.DAY_MS
    g = t.groupby(["asset", "symbol", "day"])["rate_per_hour"].agg(["sum", "count"]).reset_index()
    keep = g.groupby(["asset", "symbol"])["count"].sum().reset_index().sort_values("count", ascending=False)
    g = g.merge(keep.drop_duplicates("asset")[["asset", "symbol"]], on=["asset", "symbol"])
    g = g[g["count"] >= x.MIN_ROWS]
    g["f_bp"] = 1e4 * g["sum"]
    g["venue"] = "binance"
    return g[["venue", "asset", "symbol", "day", "f_bp", "count"]]


def main():
    stk = x.staking_table()
    fd = x.daily_funding(["kraken", "hyperliquid"])
    out = {}
    fb = pd.concat([fd, binance_daily()], ignore_index=True)
    mv = x.coin_month(x.gap_daily(fb, "binance")).merge(x.controls(), on=["asset", "month"], how="inner")
    mv = mv.merge(stk[["asset", "month", "s_best"]], on=["asset", "month"], how="left")
    mv["s_best"] = mv["s_best"].fillna(0.0)
    mv["hl_native"] = mv["asset"].isin(x.HL_NATIVE).astype(float)
    mv = mv.dropna(subset=["D", "log_oi", "log_vol", "log_age"])
    r, n, g = x.pooled(mv, "D", ["s_best"] + x.CTRL)
    out["P5_binance_pass_or_ref"] = {"b": r["s_best"][0], "se": r["s_best"][1], "t": r["s_best"][2], "n": n,
                                     "clusters": g}
    m = x.panel(fd, stk)
    loo = {}
    for a in sorted(m.loc[m["staked"] > 0, "asset"].unique()):
        rr, _, _ = x.pooled(m[m["asset"] != a], "hl_bp", ["s_best"] + x.CTRL)
        loo[a] = rr["s_best"]
    b = np.array([v[0] for v in loo.values()])
    t = np.array([v[2] for v in loo.values()])
    out["hl_level_leave_one_out"] = {"by_dropped_coin": loo, "b_range": [float(b.min()), float(b.max())],
                                     "t_range": [float(t.min()), float(t.max())]}
    rk, _, _ = x.pooled(m, "v_bp", ["s_best"] + x.CTRL)
    out["kraken_level_same_spec"] = rk["s_best"]
    path = x.RES / "posthoc.json"
    path.write_text(json.dumps(out, indent=1, sort_keys=True, default=float) + "\n")
    print(json.dumps(out, indent=1, sort_keys=True, default=float))


if __name__ == "__main__":
    main()
