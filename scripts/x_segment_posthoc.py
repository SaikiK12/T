#!/usr/bin/env python3
"""Post hoc reads for x_segment_v1 (R883), written after the frozen read; labeled post hoc, never deciding.

Seen data only (funding rows t < 2026-10-01 filtered in pyarrow by run_x_segment's readers). Writes
experiments/x_segment_v1/results/posthoc.json:
- P1: the gap's EU-hours contrast without covered hours 23 and 0 (Kraken's 00:00 UTC settlement dip) in the off block;
- P2: the contrast by half (2025-12-17..2026-04-30, 2026-05-01..2026-09-30);
- P3: monthly cross-coin mean of the signed gap, of |gap| (what R275's two-direction rule earns before costs) and of
  Kraken's level, plus the share of coin-days with Kraken above HL;
- P4: R508's committed two-direction book net (experiments/xfund_eea_v1/results/daily.csv, streamed, stopped at the
  cut) by month at 1x/2x and its log-linear half-life;
- P5: the persistent gap the book selects (per coin |trailing 14-day mean gap|, all coins and the top 20) by month and
  its log-linear half-life.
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


def r508_monthly():
    """P4: R508's committed two-direction R275 book (experiments/xfund_eea_v1/results/daily.csv), net per day of total
    two-leg capital at 1x/2x (fraction -> bp/day), monthly means over days with 20 held pairs. Streamed in date order and
    stopped at the first row on or after 2026-10-01 (as scripts/run_x_sizing.py:54-66), so no reserved row is parsed."""
    import csv
    rows = []
    with open(ROOT / "experiments" / "xfund_eea_v1" / "results" / "daily.csv", newline="") as fh:
        r = csv.reader(fh)
        h = next(r)
        ix = {k: h.index(k) for k in ("date", "net_1x", "net_2x", "held")}
        for row in r:
            if row[ix["date"]] >= "2026-10-01":
                break
            rows.append((row[ix["date"]][:7], float(row[ix["net_1x"]]), float(row[ix["net_2x"]]), int(row[ix["held"]])))
    df = pd.DataFrame(rows, columns=["month", "net_1x", "net_2x", "held"])
    df = df[df.held >= 20]
    mon = (df.groupby("month")[["net_1x", "net_2x"]].mean() * 1e4).round(3)
    x = np.arange(len(mon), dtype=float)
    out = {m: r.to_dict() for m, r in mon.iterrows()}
    out["slope_per_month_net_2x"] = round(float(np.polyfit(x, mon.net_2x.to_numpy(), 1)[0]), 4)
    out["days"] = int(len(df))
    out["last_date_parsed"] = rows[-1][0] if rows else None
    return out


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
    out["P4_r508_book_monthly_bp_day"] = r508_monthly()
    # P5: the persistent part the book selects: per coin the trailing 14-day mean gap, |.|, then per day the mean over
    # all coins and over the top 20 by |14-day gap| (R275 holds 20 pairs), monthly means and log-linear half-life.
    piv = lev.pivot(index="day", columns="coin", values="g").sort_index()
    roll = piv.rolling(14, min_periods=10).mean().abs()
    top = roll.apply(lambda r: r.dropna().nlargest(20).mean() if r.notna().sum() >= 20 else np.nan, axis=1)
    p5 = pd.DataFrame({"all": roll.mean(axis=1), "top20": top}).dropna()
    p5["month"] = [seg.iso(d)[:7] for d in p5.index]
    pm = p5.groupby("month")[["all", "top20"]].mean()
    out["P5_persistent_abs_gap_monthly"] = {m: {c: round(float(v), 3) for c, v in r.items()} for m, r in pm.iterrows()}
    xm = np.arange(len(pm), dtype=float)
    for col in ("all", "top20"):
        b = np.polyfit(xm, np.log(pm[col].to_numpy()), 1)[0]
        out[f"P5_halflife_months_{col}"] = round(float(np.log(0.5) / b), 2) if b < 0 else None
    bk = {k: v for k, v in out["P4_r508_book_monthly_bp_day"].items() if k[:2] == "20"}
    yb = np.array([bk[k]["net_2x"] for k in sorted(bk)])
    if (yb > 0).all():
        b = np.polyfit(np.arange(len(yb), dtype=float), np.log(yb), 1)[0]
        out["P4_halflife_months_net_2x"] = round(float(np.log(0.5) / b), 2) if b < 0 else None
    path = seg.RES / "posthoc.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
