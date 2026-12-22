"""Bug-impact re-audit (REAUDIT, 2026-12-22): do the wave-2 bugs flip past verdicts?

For every round whose verdict used one of the buggy functions, this recomputes the decisive statistic with the fixed
code from the lane's committed results files, or gives an iid BOUND when only summary numbers are committed. It reads
experiments/*/results and writes docs/reviews/bug_impact_20261222/*.csv; it reads no data pool file, no reserved sample
and no forward window. Run: python scripts/bug_impact.py   (about 10 s)

The bugs and their fixes (the frozen originals are unchanged):
1. lab/stats.newey_west_t with Bartlett lag = horizon h on a series of overlapping h-period sums keeps only part of the
   long-run variance of the MA(h-1) overlap (r_overlap). Fix: lab/stats_v2.newey_west_t_overlap (Hansen-Hodrick).
   The engine's factor mode (engine/src/factors.rs, lags = ceil(h / step)) uses the same rule on its IC series.
2. DTB3 is a bank-discount rate; runners accruing DTB3 / 100 / 365 set the cash hurdle about 2.5% too low, relative.
   Fix: lab/tbill.coupon_equivalent. tbill_shift gives the size; no pass-like round uses those runners (the review).
3. lab/screen: the validation window's last return used the first holdout close (fixed in place in 875e03c9a).
4. lab/policy.persistence_ic: argsort ranks gave never-firing strategies tied ranks in a fixed order (fixed in place).
5. lab/levcarry: maintenance charged on the pre-move notional (m - mm for both sides). Fix: lab/liquidation.iso_liq_move,
   (m - mm) / (1 - mm) for a long and (m - mm) / (1 + mm) for a short.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lab import liquidation, stats, stats_v2, tbill  # noqa: E402

OUT = ROOT / "docs" / "reviews" / "bug_impact_20261222"
EXP = ROOT / "experiments"


# ---- bug 1: Newey-West on overlapping sums --------------------------------------------------------------------------

def r_overlap(h, lag=None):
    """E[Bartlett long-run variance] / true long-run variance, large n, for a series whose every observation is the sum
    of the next h iid period returns (autocovariance h - l at lag l < h), Bartlett lag `lag` (default h, the
    FOUNDATION rule). r(1) = 1, r(3) = 7/9, r(7) = 35/49, r -> 2/3 for large h."""
    h = int(h)
    if h < 1:
        raise ValueError("horizon must be at least 1")
    L = h if lag is None else int(lag)
    s = h + 2.0 * sum((1.0 - l / (L + 1.0)) * (h - l) for l in range(1, min(h - 1, L) + 1))
    return s / h ** 2


def r_daily_mean(h, lag, period=24):
    """The same ratio for a daily mean over `period` consecutive start bars of next-h-bar sums of iid bar returns,
    Bartlett lag `lag` in days: the atlas design (hourly bars, h in hours, lag ceil(h / 24) + 2). Every hour of the
    day is assumed to contribute; a cell active on fewer hours overlaps less across days."""
    h, period = int(h), int(period)
    w = np.zeros(period + h - 1)
    for j in range(period):
        w[j:j + h] += 1.0 / period
    g = [float(w[m * period:] @ w[:len(w) - m * period]) for m in range((len(w) - 1) // period + 1)]
    lrv = g[0] + 2.0 * sum(g[1:])
    est = g[0] + 2.0 * sum((1.0 - m / (lag + 1.0)) * g[m] for m in range(1, min(int(lag), len(g) - 1) + 1))
    return est / lrv


def atlas_lag(h):
    """lab/atlas.lag_for, restated so this module needs no numba import."""
    return int(math.ceil(h / 24)) + 2


def bound_t(t, r):
    """The iid bound: the t a size-correct long-run variance would give, t x sqrt(r)."""
    return float(t) * math.sqrt(r)


def nw_pair(x, h):
    """(t of the frozen rule, Bartlett lag h; t of the fix, Hansen-Hodrick to lag h - 1) on the same series."""
    return float(stats.newey_west_t(x, h)[2]), float(stats_v2.newey_west_t_overlap(x, h)[2])


def dvolvrp(root=ROOT):
    """R411 dvolvrp_v1: DVOL minus the next 30 days' realized vol, one row per day, NW lag 30 on the stored rows
    (scripts/run_dvolvrp.py:59, describe() gets the rows as stored, so rows are consecutive)."""
    d = pd.read_csv(root / "experiments" / "dvolvrp_v1" / "results" / "days.csv")
    rows = []
    for coin, g in d.groupby("coin", sort=True):
        g = g.sort_values("day")
        for col in ("gap", "varswap"):
            x = g[col].to_numpy(float)
            old, new = nw_pair(x, 30)
            rows.append({"round": "R411", "lane": "dvolvrp_v1", "series": f"{coin} {col}", "n": len(x), "h": 30,
                         "mean": float(x.mean()), "t_old": old, "t_new": new, "t_bound": bound_t(old, r_overlap(30))})
    return pd.DataFrame(rows)


def factor_lane(lane, rid, root=ROOT):
    """R276 / R282 (engine factor mode): rank-IC t per (factor, horizon) with the frozen lags = ceil(h / step) and with
    the fix, then the frozen decision of scripts/qx_run.factor_passes with rc_pass re-read as |t| > the committed
    bootstrap p95. The engine's null (factors.rs max_abs_t_null) uses an iid t on block-resampled series, not NW, so
    the fix leaves it unchanged."""
    res = root / "experiments" / lane / "results"
    rep = json.loads((res / "report.json").read_text())
    step, p95 = rep["spec"]["step_h"], rep["rc_null_p95"]
    ic = pd.read_csv(res / "ic.csv")
    by = {(r["factor"], r["horizon_h"]): r for r in rep["results"]}
    rows = []
    for (f, h), g in ic.groupby(["factor", "horizon_h"], sort=True):
        x = g.sort_values("t")["rank_ic"].to_numpy(float)
        x = x[np.isfinite(x)]
        k = int(math.ceil(h / step))
        old = float(stats.newey_west_t(x, max(k, 1))[2])
        new = float(stats_v2.newey_west_t_overlap(x, k)[2])
        r = by[(f, h)]
        rows.append({"round": rid, "lane": lane, "factor": f, "h": int(h), "lags_old": max(k, 1), "n": len(x),
                     "t_report": r["rank_ic_t"], "t_old": old, "t_new": new, "p95": p95,
                     "rc_pass_report": bool(r["rc_pass"]), "rc_pass_old": abs(old) > p95, "rc_pass_new": abs(new) > p95})
    df = pd.DataFrame(rows)
    verdict_old = factor_verdict(rep, {(f, h): p for f, h, p in df[["factor", "h", "rc_pass_report"]].itertuples(index=False)})
    verdict_new = factor_verdict(rep, {(f, h): p for f, h, p in df[["factor", "h", "rc_pass_new"]].itertuples(index=False)})
    return df, verdict_old, verdict_new


def factor_verdict(rep, rc_pass):
    """scripts/qx_run.factor_passes / factor_decision, with rc_pass supplied per (factor, horizon)."""
    step = rep["spec"]["step_h"]
    passing = []
    for f in sorted({f for (f, h), p in rc_pass.items() if p}):
        d = next(r for r in rep["results"] if r["factor"] == f and r["horizon_h"] == step)
        if d["rank_ic"] == 0:
            continue
        s = 1.0 if d["rank_ic"] > 0 else -1.0
        paid = max(d["ls_bp"] - d["ls_net_bp"], 0.0)
        if all(s * d["ls_bp"] - m * paid > 0 for m in (1, 2)):
            passing.append(f)
    return ("PARTIAL" if passing else "NULL"), passing


def atlas_replication(root=ROOT):
    """R185 atlas_v1: replication (same sign and |t| >= 2 on validation) per list row, frozen t vs the iid bound
    t x sqrt(r_daily_mean(h, lag_for(h))). Per (tensor, level, kind)."""
    rows = []
    for tensor in ("main+clock", "flow"):
        d = pd.read_csv(root / "experiments" / "atlas_v1" / "results" / f"replication_{tensor}.csv", low_memory=False)
        r = d["h"].map(lambda h: r_daily_mean(h, atlas_lag(h)))
        old = d["same"].astype(bool) & (d["v_t"].abs() >= 2)
        new = d["same"].astype(bool) & (d["v_t"].abs() * np.sqrt(r) >= 2)
        if not bool((old == d["rep"].astype(bool)).all()):
            raise AssertionError(f"replication parity failed for {tensor}")
        for (level, kind), idx in d.groupby(["level", "kind"]).groups.items():
            rows.append({"round": "R185", "tensor": tensor, "level": level, "kind": kind, "rows": len(idx),
                         "rep_old": int(old[idx].sum()), "rate_old": float(old[idx].mean()),
                         "rep_bound": int(new[idx].sum()), "rate_bound": float(new[idx].mean())})
    return pd.DataFrame(rows)


def signal_rule(rep, rate, baseline):
    """R192/R195's frozen SIGNAL rule (atlas_mtf PREREG: >= 20 replicated, rate >= 25% and >= 2x the placebo)."""
    return rep >= 20 and rate >= 0.25 and rate >= 2.0 * baseline


# ---- bug 2: T-bill hurdle ---------------------------------------------------------------------------------------------

def tbill_shift(discount_pct):
    """Investment-basis minus discount-basis rate, %/yr: how much the hurdle was set too low."""
    return tbill.coupon_equivalent(discount_pct) - discount_pct


# ---- bug 5: maintenance on the pre-move notional ------------------------------------------------------------------------

def levcarry_iso(root=ROOT, mms=(0.01, 0.05)):
    """R280 levcarry_v1, iso_daily at L = 1: every committed liquidated leg (results/audit_l1.csv) with the frozen
    threshold m - mm and the documented one. The documented short threshold is lower, so every short leg the frozen
    code liquidated stays liquidated; a long leg's documented threshold is higher."""
    a = pd.read_csv(root / "experiments" / "levcarry_v1" / "results" / "audit_l1.csv")
    rows = []
    for mm in mms:
        th_old = liquidation.flat_liq_move(1.0, mm)
        th_short = liquidation.iso_liq_move(1.0, mm, -1)
        th_long = liquidation.iso_liq_move(1.0, mm, +1)
        for (lane, books), g in a.groupby(["lane", "books"], sort=True):
            rows.append({"round": "R280", "lane": lane, "books": books, "mm": mm, "legs": len(g),
                         "short_legs": int((g.leg == "short").sum()), "long_legs": int((g.leg == "long").sum()),
                         "threshold_old": th_old, "threshold_short_new": th_short, "threshold_long_new": th_long,
                         "kept_new": int((g.leg == "short").sum())})
    return pd.DataFrame(rows)


# ---- the table ------------------------------------------------------------------------------------------------------

def classify(old_pass, new_pass, old_stat, new_stat, bound=False):
    if old_pass and not new_pass:
        return "FLIPS_BOUND" if bound else "FLIPS"
    if old_pass and new_pass and abs(new_stat) < abs(old_stat) - 1e-9:
        return "WEAKER"
    return "HOLDS"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    table = []

    dv = dvolvrp()
    dv.to_csv(OUT / "r411_dvolvrp_nw.csv", index=False, float_format="%.4f")
    for _, r in dv.iterrows():
        table.append({"round": "R411 dvolvrp_v1", "bug": 1, "item": r.series, "old": round(r.t_old, 2),
                      "new": round(r.t_new, 2), "gate": "none (gate 0 measurement; reading: premium real if t >= 2)",
                      "class": classify(r.t_old >= 2, r.t_new >= 2, r.t_old, r.t_new), "method": "recompute"})

    for lane, rid in (("xvfac_v1", "R276"), ("pitfac_v1", "R282")):
        df, vo, vn = factor_lane(lane, rid)
        df.to_csv(OUT / f"{rid.lower()}_{lane}_ic_t.csv", index=False, float_format="%.4f")
        if not bool((df.rc_pass_old == df.rc_pass_report).all()):
            raise AssertionError(f"{rid}: rc_pass parity failed")
        lost = df[df.rc_pass_report & ~df.rc_pass_new]
        table.append({"round": f"{rid} {lane}", "bug": 1, "item": f"RC survivors; factors passing {vo[1]}",
                      "old": f"{int(df.rc_pass_report.sum())}/{len(df)}; {vo[0]}",
                      "new": f"{int(df.rc_pass_new.sum())}/{len(df)}; {vn[0]} {vn[1]}",
                      "gate": f"|t| > RC p95 {df.p95.iloc[0]:.2f} and 24h book > 0 at 1x, 2x",
                      "class": "FLIPS" if vo[0] != vn[0] else ("WEAKER" if len(lost) or bool(
                          (df.t_new.abs() < df.t_report.abs() - 1e-9)[df.rc_pass_report].any()) else "HOLDS"),
                      "method": "recompute", "note": "lost: " + ", ".join(f"{a} {b}h" for a, b in
                                                                          lost[["factor", "h"]].itertuples(index=False))})

    at = atlas_replication()
    at.to_csv(OUT / "r185_atlas_replication.csv", index=False, float_format="%.4f")
    for tensor in ("main+clock", "flow"):
        s = at[at.tensor == tensor].set_index(["level", "kind"])
        cr, cp = s.loc[("CGE(all)", "real")], s.loc[("CGE(all)", "placebo")]
        ok_old = signal_rule(cr.rep_old, cr.rate_old, cp.rate_old)
        ok_new = signal_rule(cr.rep_bound, cr.rate_bound, cp.rate_bound)
        table.append({"round": "R185 atlas_v1", "bug": 1, "item": f"{tensor} CGE replication vs placebo",
                      "old": f"{cr.rate_old:.1%} vs {cp.rate_old:.1%}", "new": f"{cr.rate_bound:.1%} vs {cp.rate_bound:.1%}",
                      "gate": "reference: R195 SIGNAL rule (>= 20, >= 25%, >= 2x placebo)",
                      "class": classify(ok_old, ok_new, cr.rate_old, cr.rate_bound, bound=True), "method": "bound per cell"})

    rr = [{"h": h, "lag": atlas_lag(h), "r_atlas": r_daily_mean(h, atlas_lag(h)),
           "t_factor_atlas": 1 / math.sqrt(r_daily_mean(h, atlas_lag(h)))} for h in (1, 4, 12, 24, 72)]
    rr += [{"h": h, "lag": h, "r_overlap": r_overlap(h), "t_factor_overlap": 1 / math.sqrt(r_overlap(h))}
           for h in (1, 3, 7, 10, 30)]
    pd.DataFrame(rr).to_csv(OUT / "r_ratios.csv", index=False, float_format="%.5f")

    lv = levcarry_iso()
    lv.to_csv(OUT / "r280_levcarry_iso.csv", index=False, float_format="%.5f")
    for mm, g in lv.groupby("mm"):
        table.append({"round": "R280 levcarry_v1", "bug": 5, "item": f"iso_daily L=1, mm {mm:.0%}",
                      "old": f"{int(g.legs.sum())} legs ({int(g.short_legs.sum())} short)",
                      "new": f">= {int(g.kept_new.sum())} legs (short threshold {g.threshold_short_new.iloc[0]:.3f} < "
                             f"{g.threshold_old.iloc[0]:.3f})",
                      "gate": "safe L >= 3 needed; action: stay at 1x", "class": "HOLDS",
                      "method": "recompute (monotone)"})

    t = pd.DataFrame(table)
    t.to_csv(OUT / "table.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_colwidth", 80):
        print(t.drop(columns=[c for c in ("note",) if c in t]).to_string(index=False))
        if "note" in t:
            print(t[["round", "note"]].dropna().to_string(index=False))
    return t


if __name__ == "__main__":
    main()
