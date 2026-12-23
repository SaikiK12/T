#!/usr/bin/env python3
"""Post hoc reads for x_segment_v1 (R883), written after the frozen read; labeled post hoc, never deciding.

Seen data only (funding rows t < 2026-10-01 filtered in pyarrow by run_x_segment's readers). Writes
experiments/x_segment_v1/results/posthoc.json:
- P1: the gap's EU-hours contrast without covered hours 23 and 0 (Kraken's 00:00 UTC settlement dip) in the off block;
- P2: the contrast by half (2025-12-17..2026-04-30, 2026-05-01..2026-09-30);
- P3: monthly cross-coin mean of the signed gap, of |gap| (what R275's two-direction rule earns before costs) and of
  Kraken's level, plus the share of coin-days with Kraken above HL.
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("run_x_segment", ROOT / "scripts" / "run_x_segment.py")
seg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seg)


def contrast(panel, drop_off_hours=()):
    fr = panel[~(panel.hod.isin(drop_off_hours))].rename(columns={"g": "y"})[["coin", "day", "hod", "y"]]
    cd = seg.eu_contrast(fr) if not drop_off_hours else _contrast_relaxed(fr, len(drop_off_hours))
    dd = seg.daily_cross_section(cd, "d")
    m, se, t, n = seg.nw_t(dd.to_numpy())
    return {"mean_bp_day": round(m, 4), "nw_se": round(se, 4), "t": round(t, 3), "days": n}, dd


def _contrast_relaxed(fr, dropped):
    f = fr.assign(eu=fr.hod.isin(seg.EU_HOURS))
    g = f.groupby(["coin", "day", "eu"]).y.agg(["mean", "count"]).unstack("eu").dropna()
    g = g[(g[("count", True)] >= seg.MIN_EU) & (g[("count", False)] >= seg.MIN_OFF - dropped)]
    return pd.DataFrame({"d": g[("mean", True)] - g[("mean", False)]}).reset_index()


def main():
    panel, used = seg.hourly_panel()
    out = {"label": "post hoc (after the frozen read; not deciding)", "coins": len(used)}
    out["P1_without_hours_23_0"], _ = contrast(panel, drop_off_hours=(23, 0))
    _, dd = contrast(panel)
    cut = seg.day_of("2026-05-01")
    for name, part in (("P2_first_half", dd[dd.index < cut]), ("P2_second_half", dd[dd.index >= cut])):
        m, se, t, n = seg.nw_t(part.to_numpy())
        out[name] = {"mean_bp_day": round(m, 4), "nw_se": round(se, 4), "t": round(t, 3), "days": n}
    lev = seg.daily_levels(panel)
    lev = lev.assign(month=[seg.iso(d)[:7] for d in lev.day], absg=lev.g.abs(), k_above=(lev.g > 0).astype(float))
    by_day = lev.groupby(["month", "day"]).agg(g=("g", "mean"), absg=("absg", "mean"), k=("k", "mean"),
                                               share=("k_above", "mean"))
    mon = by_day.groupby(level=0).mean()
    out["P3_monthly"] = {m: {c: round(float(v), 3) for c, v in r.items()} for m, r in mon.iterrows()}
    x = np.arange(len(mon), dtype=float)
    for col in ("g", "absg", "k", "share"):
        b = np.polyfit(x, mon[col].to_numpy(), 1)[0]
        out[f"P3_slope_per_month_{col}"] = round(float(b), 4)
    path = seg.RES / "posthoc.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
