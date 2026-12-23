"""x_shortcon_v1 (R895) post hoc reads, labelled as such (SHORTCON, 2026-12-23). Not part of the frozen rule.

Reads only the frozen run's outputs (experiments/x_shortcon_v1/results/coin_month.csv, summary.json), so no new
market row is read. Writes results/posthoc.json:
- ph1: P1's primary coefficient against effect sizes H-SHORT could have (-2, -4, -6.45 bp/day): t of b - effect;
- ph2: P3 with the coin-month gap D as an extra control (do short accounts follow funding?);
- ph3: share of discount (D < -1.37 bp/day, 5%/yr) and premium (D > +1.37) coin-months by group;
- ph4: P1 without the coins whose mean raw D is above +15 bp/day (the premium outliers seen in the tail check).

usage: python scripts/x_shortcon_posthoc.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_shortcon as s  # noqa: E402

RES = s.RES
DISC_BP = 1.37


def main():
    m = pd.read_csv(RES / "coin_month.csv")
    summ = json.loads((RES / "summary.json").read_text())
    out = {"label": "post hoc, after the frozen read; not deciding"}
    p = summ["P1"]["D~only_k"]
    out["ph1_effects"] = {f"t_vs_{e:g}": float((p["b"] - e) / p["se"]) for e in (-2.0, -4.0, -6.45)}
    out["ph1_ci95"] = [p["b"] - 1.96 * p["se"], p["b"] + 1.96 * p["se"]]
    r, n, g = s.pooled(m, "lsr", ["only_k", "D"] + s.CTRL)
    out["ph2_lsr_given_D"] = {"only_k": r["only_k"], "D": r["D"], "n": n, "clusters": g}
    grp = {}
    for k, gg in m.groupby("only_k"):
        grp[f"only_k={k}"] = {"coin_months": int(len(gg)), "discount_share": float((gg["D"] < -DISC_BP).mean()),
                              "premium_share": float((gg["D"] > DISC_BP).mean()), "mean_D": float(gg["D"].mean()),
                              "median_D": float(gg["D"].median())}
    out["ph3_shares"] = grp
    cm = m.groupby("asset")["D_raw"].mean()
    hi = sorted(cm.index[cm > 15.0])
    r4, n4, g4 = s.pooled(m[~m["asset"].isin(hi)], "D", ["only_k"] + s.CTRL)
    out["ph4_without_premium_outliers"] = {"dropped": hi, "only_k": r4["only_k"], "n": n4, "clusters": g4}
    (RES / "posthoc.json").write_text(json.dumps(out, indent=1, sort_keys=True, default=float) + "\n")
    print(json.dumps(out, indent=1, sort_keys=True, default=float))


if __name__ == "__main__":
    main()
