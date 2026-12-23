"""R930 x_revtop_v1 power and design checks from formation rows only (REV-PREREG, before the freeze).

Reads data/rev_gmx_20261223 frame/weekly_formation.parquet (windows 2024-10-01..2025-10-01, pyarrow-filtered),
frame/boundary_20251001.parquet (unrealized state at the end of formation), frame/monthly_pre.parquet (counts only),
formation/weekly_mtm.parquet (consistency), sample.csv and account_code.csv. No evaluation-window row is opened, and
no statistic links a formation feature to later pnl: only dispersions, counts and design checks are written.

    python scripts/x_revtop_power.py          # writes experiments/x_revtop_v1/power.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import revtop as rt  # noqa: E402

D = ROOT / "data" / "rev_gmx_20261223"
OUT = ROOT / "experiments" / "x_revtop_v1" / "power.json"
FORM = (1727740800, 1759276800)       # 2024-10-01 .. 2025-10-01 (exclusive)
PRE_END = 1727740800


def main():
    frame = pq.read_table(D / "frame" / "weekly_formation.parquet",
                          filters=[("from", ">=", FORM[0]), ("to", "<=", FORM[1])]).to_pandas()
    assert frame["to"].max() <= FORM[1] and frame["from"].min() >= FORM[0]
    bnd = pq.read_table(D / "frame" / "boundary_20251001.parquet").to_pandas()
    u_end = dict(zip(bnd.account, bnd.u_net_20251001))
    p = rt.panel(frame, rt.FORMATION_WINDOWS, u_end=u_end)
    assert p["mtm"].shape[1] == rt.FORMATION_WINDOWS

    # consistency with REV-DATA's weekly_mtm (same definition, computed independently)
    wm = pq.read_table(D / "formation" / "weekly_mtm.parquet", columns=["account", "week", "mtm_pnl"]).to_pandas()
    idx = {a: i for i, a in enumerate(p["accounts"])}
    mine = p["mtm"][wm.account.map(idx).values, wm.week.values]
    mtm_check = {"rows": int(len(wm)), "max_abs_diff_usd": float(np.max(np.abs(mine - wm.mtm_pnl.values))),
                 "nonzero_mtm_in_cells_without_row": int(np.abs(p["mtm"]).sum() - np.abs(mine).sum() > 1e-6)}

    feat = rt.formation_features(p)
    el = rt.eligible(feat)
    order = rt.ranked(el)
    top = order[:rt.TOP_N]
    pool = sorted(set(el.index) - set(order[:rt.CONTROL_EXCLUDE]))
    ctrl = rt.match_controls(feat, top, pool)

    sample = pd.read_csv(D / "sample.csv")
    code = pd.read_csv(D / "account_code.csv")
    t250 = set(sample.account[sample.in_top_t250])
    in_sample = {n: int(len(set(order[:n]) & set(sample.account))) for n in rt.TOP_SIZES}
    plain = set(code.account[(code.code_bytes.fillna(0) > 0) & ~code.eip7702.astype(bool)])
    d7702 = set(code.account[code.eip7702.astype(bool)])

    # matching balance (formation features only; no pnl): standardized mean differences top vs controls
    cflat = [c for a in top for c in ctrl[a]]
    bal = {}
    for c in ("volume", "cap_scale", "active_weeks"):
        xt, xc = feat.loc[top, c], feat.loc[cflat, c]
        if c != "active_weeks":
            xt, xc = np.log1p(xt), np.log1p(xc)
        bal[c] = float((xt.mean() - xc.mean()) / np.sqrt((xt.var() + xc.var()) / 2))

    # dispersion of the weekly series (formation weeks 0..51, the evaluation's scored length)
    r = rt.weekly_returns(p["mtm"], p["cap"])[:, :rt.EVAL_SCORED]
    act = ((p["volume"] > 0) | (p["closed"] > 0))[:, :rt.EVAL_SCORED]
    el_rows = [idx[a] for a in el.index]
    cap_hits = float(np.mean(np.abs(r[el_rows][act[el_rows]]) >= rt.R_CAP))
    _, top_lrsd, _ = rt.nw_t(rt.group_series(r, p["accounts"], top, ctrl)[0])
    _, d_lrsd_in, _ = rt.nw_t(rt.group_series(r, p["accounts"], top, ctrl)[2])
    rng = np.random.default_rng(rt.SEED)
    rand_top, rand_d = [], []
    for _ in range(20):
        g = list(rng.choice(pool, size=rt.TOP_N, replace=False))
        gc = rt.match_controls(feat, g, sorted(set(pool) - set(g)))
        tw, _, dw = rt.group_series(r, p["accounts"], g, gc)
        rand_top.append(rt.nw_t(tw)[1])
        rand_d.append(rt.nw_t(dw)[1])
    lrsd_top = max(top_lrsd, float(np.median(rand_top)))
    lrsd_d = max(d_lrsd_in, float(np.median(rand_d)))
    n = rt.EVAL_SCORED

    # primary statistic (mean account t, week-block bootstrap): standard errors on formation weeks 0..51
    mtm52 = p["mtm"][:, :n]
    se_in = rt.boot_t1(mtm52, p["accounts"], top, ctrl, reps=1000)
    rng2 = np.random.default_rng(rt.SEED + 1)
    se_rand_top, se_rand_d = [], []
    for _ in range(10):
        g = list(rng2.choice(pool, size=rt.TOP_N, replace=False))
        gc = rt.match_controls(feat, g, sorted(set(pool) - set(g)))
        b = rt.boot_t1(mtm52, p["accounts"], g, gc, reps=1000)
        se_rand_top.append(b["se_top"])
        se_rand_d.append(b["se_diff"])
    se_top = max(se_in["se_top"], float(np.median(se_rand_top)))
    se_d = max(se_in["se_diff"], float(np.median(se_rand_d)))
    primary = {"se_top_in_sample": se_in["se_top"], "se_diff_in_sample": se_in["se_diff"],
               "se_top_random100_median": float(np.median(se_rand_top)),
               "se_diff_random100_median": float(np.median(se_rand_d)), "se_top_used": se_top, "se_diff_used": se_d,
               "mde80_mean_t_top": 2.801585 * se_top, "mde80_mean_t_diff": 2.801585 * se_d,
               "note": "mean account t over 52 weeks = mean annualized Sharpe of weekly pnl; MDE80 = (1.96+0.84) se"}

    # T4 counts (no outcome): cohort of accounts whose first pre month is <= 2024-07 and small at the start
    pre = pq.read_table(D / "frame" / "monthly_pre.parquet",
                        filters=[("to", "<=", PRE_END)]).to_pandas()
    early = rt.early_features(pre)
    cohort = early[early.first_from <= 1719792000]       # first month 2024-07 or earlier: 3 months inside pre
    small = cohort[cohort.early_cap <= rt.SMALL_CAP_USD]
    n_form = int(len(feat))

    out = {
        "written_by": "scripts/x_revtop_power.py (formation rows only; no evaluation row opened)",
        "formation_windows": rt.FORMATION_WINDOWS, "evaluation_scored_weeks": n,
        "mtm_consistency_vs_weekly_mtm": mtm_check,
        "formation_accounts": n_form, "eligible_accounts": int(len(el)),
        "top_n": rt.TOP_N, "control_pool": len(pool), "k_match": rt.K_MATCH,
        "top_in_sample_csv": in_sample, "top250_equals_rev_data_top_t250": set(order[:250]) == t250,
        "top100_plain_contracts": len(set(top) & plain), "top100_eip7702": len(set(top) & d7702),
        "matching_std_mean_diff": bal,
        "share_active_weeks_at_return_cap": cap_hits,
        "lrsd_top_week": {"in_sample_top100": top_lrsd, "random100_median": float(np.median(rand_top)),
                          "used": lrsd_top},
        "lrsd_diff_week": {"in_sample_top100": d_lrsd_in, "random100_median": float(np.median(rand_d)),
                           "used": lrsd_d},
        "primary_mean_t": primary,
        "mde80_top_week": rt.mde80(lrsd_top, n), "mde80_diff_week": rt.mde80(lrsd_d, n),
        "mde80_top_year_simple": rt.mde80(lrsd_top, n) * 52, "mde80_diff_year_simple": rt.mde80(lrsd_d, n) * 52,
        "t4": {"pre_accounts": int(len(early)), "cohort_first_month_le_2024_07": int(len(cohort)),
               "small_start": int(len(small)), "top_share": rt.TOP_SHARE,
               "top_count_formation": int(round(rt.TOP_SHARE * n_form)),
               "small_start_with_formation_row": int(len(set(small.index) & set(feat.index)))},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
