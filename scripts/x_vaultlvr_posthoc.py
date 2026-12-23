"""R891 post hoc (descriptive, not a test, no trial): HLP / LLP return level and tails by market-variance tercile,
read from the frozen run's panels (experiments/x_vaultlvr_v1/results/panel_*.csv). VAULTLVR unit, 2026-12-23.

    python scripts/x_vaultlvr_posthoc.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "experiments" / "x_vaultlvr_v1" / "results"


def terciles(f):
    f = f.copy()
    f["tercile"] = pd.qcut(f["rv_mkt"], 3, labels=["low", "mid", "high"])
    total = float((f["ret_day"] * f["days"]).sum())
    out = {}
    for name, g in f.groupby("tercile", observed=True):
        r = g["ret_day"] * 1e4
        out[str(name)] = {"n": int(len(g)), "sigma_mkt_day_pct": float(np.sqrt(g["rv_mkt"].mean()) * 100),
                          "mean_bp_day": float(np.average(r, weights=g["days"])), "sd_bp_day": float(r.std()),
                          "p01_bp_day": float(r.quantile(0.01)), "worst_bp_day": float(r.min()),
                          "share_of_total_return": float((g["ret_day"] * g["days"]).sum() / total)}
    lo, hi = out["low"]["sd_bp_day"], out["high"]["sd_bp_day"]
    return {"terciles": out, "sd_ratio_high_over_low": hi / lo,
            "sd_ratio_over_sigma_ratio": (hi / lo) / (out["high"]["sigma_mkt_day_pct"] / out["low"]["sigma_mkt_day_pct"])}


def main():
    res = {}
    for vault in ("llp", "hlp"):
        f = pd.read_csv(RES / f"panel_{vault}.csv")
        res[vault.upper()] = terciles(f)
        if vault == "llp":
            f["year"] = pd.to_datetime(f["t1"], unit="ms").dt.year
            res["LLP_by_year"] = {int(y): terciles(g)["terciles"] for y, g in f.groupby("year")}
    (RES / "posthoc.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
