"""Post-hoc diagnostics of R810 x_timing_v1 (not pre-registered; they explain the read and decide nothing).

Reads experiments/x_timing_v1/results/ and R630's published R275 rows; writes results/posthoc.json:
  T1  standardized slope (per sd of the outcome) and the gap's own mean reversion
  T2  the G10 cocarry slope with last month's carry as a control, and without 2021
  T3  managed minus static split into timing ((w - 1) x static net) and resizing cost; the monthly relation between a
      book's realized variance and its next-month net (the mechanism inverse-variance scaling bets against)

usage: python scripts/x_timing_posthoc.py
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("run_x_timing", ROOT / "scripts" / "run_x_timing.py")
tm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tm)
RES = tm.LANE / "results"


def monthly_xy(x_daily, y_daily):
    x = x_daily.dropna()
    xm = x.groupby(x.index.to_period("M")).last()
    y = y_daily.dropna()
    ym = y.groupby(y.index.to_period("M")).mean()
    rows = [(m, xm[m], ym[m + 1], ym.get(m, np.nan)) for m in xm.index if (m + 1) in ym.index]
    return pd.DataFrame(rows, columns=["m", "x", "y_next", "y_now"]).set_index("m")


def fit(df, cols):
    d = df.dropna(subset=cols + ["y_next"])
    X = np.column_stack([np.ones(len(d))] + [d[c] for c in cols])
    b, se, dof = tm.ols(d.y_next.to_numpy(), X)
    return {"n": int(len(d)), **{f"b_{c}": float(b[i + 1]) for i, c in enumerate(cols)},
            **{f"t_{c}": float(b[i + 1] / se[i + 1]) for i, c in enumerate(cols)}}


def main():
    out = {}
    p = pd.read_csv(RES / "t1_panel.csv")
    dm = p.dgap - p.groupby("month").dgap.transform("mean")
    out["T1"] = {"sd_dgap_within_month": float(dm.std(ddof=1)), "sd_z": float(p.z.std(ddof=1)),
                 "mean_gap": float(p.gap.mean()), "mean_gap_next": float(p.gap_next.mean())}
    dec = json.loads((RES / "decision.json").read_text())
    out["T1"]["slope_per_sd_outcome"] = dec["T1"]["slope_bp_day_per_sd"] / out["T1"]["sd_dgap_within_month"]
    d630 = pd.read_csv(tm.R630 / "daily.csv.gz", parse_dates=["date"])
    g10 = ["+".join(q) for q in tm.dyn.G10]
    y10 = d630[d630.pair.isin(g10)].groupby("date").R275_net_2x.mean() * 1e4
    co = pd.read_csv(RES / "cocarry_g10.csv.gz", index_col=0, parse_dates=True)
    xy = monthly_xy(co.z, y10)
    out["T2"] = {"as_frozen": fit(xy, ["x"]), "with_last_month_carry": fit(xy, ["x", "y_now"]),
                 "without_2021": fit(xy[xy.index.year > 2021], ["x"]),
                 "corr_x_y_now": float(xy[["x", "y_now"]].corr().iloc[0, 1])}
    split, mech = {}, []
    for n in g10:
        b = d630[d630.pair == n].set_index("date").sort_index()
        b = b.rename(columns={f"R275_{c}": c for c in ("gross", "held", "net_1x", "net_2x", "net_3x")})
        w, defined, man = tm.managed(b)
        timing = ((w - 1.0) * b.net_2x * 1e4)[defined]
        cost = (w * b.net_2x * 1e4 - man["2x"] * 1e4)[defined]
        split[n] = {"timing": float(timing.mean()), "resizing_cost": float(cost.mean()), "days": int(defined.sum())}
        r = b.gross / (2 * tm.K)
        mon = b.index.to_period("M")
        rv = r.groupby(mon).var(ddof=1)
        nm = (b.net_2x * 1e4).groupby(mon).mean()
        for m in rv.index:
            if (m + 1) in nm.index and np.isfinite(rv[m]) and rv[m] > 0:
                mech.append({"pair": n, "m": str(m), "log_rv": float(np.log(rv[m])), "net_next": float(nm[m + 1]),
                             "net_now": float(nm[m])})
    sp = pd.DataFrame(split).T
    w_days = sp.days / sp.days.sum()
    out["T3"] = {"by_pair": split, "timing_weighted": float((sp.timing * w_days).sum()),
                 "resizing_cost_weighted": float((sp.resizing_cost * w_days).sum())}
    mk = pd.DataFrame(mech)
    mk["log_rv_dm"] = mk.log_rv - mk.groupby("pair").log_rv.transform("mean")
    mk["net_next_dm"] = mk.net_next - mk.groupby("pair").net_next.transform("mean")
    b, se, _ = tm.ols(mk.net_next_dm.to_numpy(), np.column_stack([np.ones(len(mk)), mk.log_rv_dm]), groups=mk.m)
    out["T3"]["next_month_net_on_log_rv_pair_demeaned"] = {"n": int(len(mk)), "slope_bp_day_per_log_unit": float(b[1]),
                                                           "t_month_clustered": float(b[1] / se[1])}
    (RES / "posthoc.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
