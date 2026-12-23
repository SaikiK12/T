"""x_position_v1 (R926) post hoc labels, run after the gate-0 read (not in the frozen PREREG; counted as trials):
- P1: T1d's z with D's recent path (c7, c1) as extra controls, and with week FE: is z more than a proxy of D's last days?
- P2: on R275's own seen entries, the size of the move positioning predicts (T1d slope x z) against the entry gap
  (D14 at entry), and the realized change side x (mean D over days 0-6 minus D14) for flagged vs unflagged entries.
Reads only results/panel.csv, results/trades.csv and the seen funding panel (both filters). Writes results/posthoc.json.

usage: python scripts/x_position_posthoc.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_position as x  # noqa: E402

RES = x.RES


def main():
    panel = pd.read_csv(RES / "panel.csv")
    s = json.loads((RES / "summary.json").read_text())
    out = {"note": "post hoc, after the gate-0 read; labels only"}
    cells = {"P1a_z_recent_D": x.fe_ols(panel, "y", ["z", "c14", "c7", "c1"]),
             "P1b_z_week_fe": x.fe_ols(panel, "y", ["z", "c14"], fe=("coin", "week")),
             "P1c_z_recent_D_week_fe": x.fe_ols(panel, "y", ["z", "c14", "c7", "c1"], fe=("coin", "week")),
             "P1d_z_coin_cluster": x.fe_ols(panel, "y", ["z", "c14"], cluster="coin")}
    out["P1"] = {k: {"coef": c, "n": n, "clusters": g} for k, (c, n, g) in cells.items()}
    # P2: R275's entries
    tr = pd.read_csv(RES / "trades.csv")
    t0 = tr[tr["book"] == "r275"].copy()
    table = pd.read_csv(x.SYMBOLS)
    dd = x.daily_D(x.read_panel(), table)
    D = dd.set_index(["key", "day"])["D_raw"]
    b_z = s["T1"]["T1d_z"]["coef"]["z"][0]
    rows = []
    for _, r in t0.iterrows():
        e = x.T0 // x.DAY + int(r["entry_day"])
        nxt = np.array([D.get((r["coin"], e + j), np.nan) for j in range(7)], float)
        prv = np.array([D.get((r["coin"], e - 14 + j), np.nan) for j in range(14)], float)
        rows.append({"flag": bool(r["flag"]), "side": int(r["side"]), "z": float(r["z"]),
                     "d14_side_bp": float(r["side"] * np.nanmean(prv)), "next7_side_bp": float(r["side"] * np.nanmean(nxt)),
                     "pred_move_side_bp": float(r["side"] * b_z * r["z"]), "entry_date": r["entry_date"]})
    m = pd.DataFrame(rows)
    m["change_side_bp"] = m["next7_side_bp"] - m["d14_side_bp"]
    p2 = {}
    for lab, g in (("flagged", m[m["flag"]]), ("unflagged", m[~m["flag"]])):
        p2[lab] = {"trades": int(len(g)), "d14_side_bp_mean": float(g["d14_side_bp"].mean()),
                   "d14_side_bp_median": float(g["d14_side_bp"].median()),
                   "pred_move_side_bp_mean": float(g["pred_move_side_bp"].mean()),
                   "next7_side_bp_mean": float(g["next7_side_bp"].mean()),
                   "change_side_bp": x.mean_t(g["change_side_bp"].dropna(), g.loc[g["change_side_bp"].notna(), "entry_date"]),
                   "share_pred_move_exceeds_gap": float((g["pred_move_side_bp"].abs() > g["d14_side_bp"].abs()).mean())}
    out["P2"] = p2
    out["P2"]["b_z_T1d"] = b_z
    out["trials_posthoc"] = 6
    (RES / "posthoc.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
