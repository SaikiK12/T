"""REVERSE-3 power before the freezes (REV3-PREREG, 2026-12-24): R932 T1 and R933 T-FWD.

No outcome statistic. R932: pre rows only (week <= 60, pyarrow filter); the noise of the T1 difference comes from
placebo groups (random accounts drawn outside the top 100 by trailing t, matched with the frozen rule), never from
the top group's later pnl. R933: dispersion (standard deviations) of weekly differences between experts on pre and
formation weeks at 2x costs; no expert mean, Sharpe or ranking is computed or printed.

usage: .venv/bin/python scripts/rev3_power.py      # writes experiments/x_revclimb_v1/power.json and x_revdyn_v1/power.json
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import rev3data as r3  # noqa: E402
from lab import revclimb as rcl  # noqa: E402
from lab import revdyn as rd  # noqa: E402

DATA = ROOT / "data" / "rev3_gmx_20261224"
N_REP = 40
SEED = 20261224


def pre_matrices():
    p = pq.read_table(DATA / "panel" / "weekly_accounts.parquet",
                      columns=["account", "week", "mtm_pnl", "volume", "max_capital", "active"],
                      filters=[("week", "<=", rcl.SEGMENTS["pre"][1])]).to_pandas()
    assert p.week.max() <= 60
    tot = p.groupby("account").volume.sum()
    accounts = np.sort(tot[tot >= rcl.MIN_VOLUME].index.values)
    q = p[p.account.isin(set(accounts))]
    n = rcl.SEGMENTS["pre"][1] + 1
    act = r3.dense(q.assign(a=q.active.astype(float)), accounts, "a", n) > 0
    return accounts, r3.dense(q, accounts, "mtm_pnl", n), act, r3.dense(q, accounts, "volume", n), \
        r3.dense(q, accounts, "max_capital", n)


def mde(se, n):
    return (stats.t.ppf(0.975, n - 1) + stats.t.ppf(0.80, n - 1)) * se


def r932():
    accounts, mtm, act, vol, cap = pre_matrices()
    weeks = rcl.selection_weeks("pre", 1)
    sel = {}
    design = {"eligible": [], "top_n_act": {6: 0, 7: 0, 8: 0}, "top_without_5_controls": 0, "pool_outside_top": [],
              "top_unmatched": 0}
    for w in weeks:
        n_act, v8, c8, _, sd, t = rcl.trailing_stats(mtm, act, vol, cap, w)
        el = rcl.eligible(n_act, v8, sd)
        ranked = rcl.rank_by_t(t, el, accounts)
        sel[w] = (n_act, v8, c8, sd, ranked)
        top = ranked[:rcl.TOP_N]
        ctrl = rcl.match(top, ranked[rcl.EXCLUDE_N:], n_act, v8, c8, sd)
        design["eligible"].append(int(el.sum()))
        design["pool_outside_top"].append(int(max(0, len(ranked) - rcl.EXCLUDE_N)))
        for i in top:
            design["top_n_act"][int(n_act[i])] += 1
            design["top_without_5_controls"] += int(len(ctrl[int(i)]) < rcl.K_CTRL)
            design["top_unmatched"] += int(len(ctrl[int(i)]) == 0)
    rng = np.random.default_rng(SEED)
    out = {}
    for kind, hi in (("random", None), ("near_top", 400)):
        ses = {1: [], 4: []}
        rej = {1: 0, 4: 0}
        passes = 0
        for _ in range(N_REP):
            series = {1: [], 4: []}
            for w in weeks:
                n_act, v8, c8, sd, ranked = sel[w]
                cand = ranked[rcl.EXCLUDE_N:hi] if hi else ranked[rcl.EXCLUDE_N:]
                grp = rng.choice(cand, size=min(rcl.TOP_N, len(cand)), replace=False)
                pool = np.setdiff1d(ranked[rcl.EXCLUDE_N:], grp)
                ctrl = rcl.match(grp, pool, n_act, v8, c8, sd)
                for h in (1, 4):
                    if w + h <= rcl.SEGMENTS["pre"][1]:
                        series[h].append(rcl.cell(mtm, grp, ctrl, sd, w, h)["diff"])
            lags = {h: rcl.nw_lag(h, len(series[h])) for h in (1, 4)}
            for h in (1, 4):
                m, se, t, p = rcl.one_sided(series[h], lags[h])
                ses[h].append(se)
                rej[h] += int(p < 0.05)
            passes += int(rcl.t1_verdict(series, lags)[0] == "PASS")
        out[kind] = {f"h{h}": {"n_weeks": len(rcl.selection_weeks("pre", h)), "nw_lag": rcl.nw_lag(h, len(
            rcl.selection_weeks("pre", h))), "se_median": float(np.median(ses[h])), "se_max": float(np.max(ses[h])),
            "mde80_one_sided_2.5pct": float(mde(np.median(ses[h]), len(rcl.selection_weeks("pre", h)))),
            "mde80_at_se_max": float(mde(np.max(ses[h]), len(rcl.selection_weeks("pre", h)))),
            "placebo_reject_share_p_lt_0.05": rej[h] / N_REP} for h in (1, 4)}
        out[kind]["placebo_t1_pass_share"] = passes / N_REP
    e = np.array(design["eligible"])
    return {"lane": "x_revclimb_v1", "rid": "R932", "what": "T1 noise from placebo groups on pre rows only (no top "
            "group forward statistic): units are the trailing weekly sd of each account (y = forward pnl / (sd "
            "sqrt(h)), clipped +-10)", "accounts_pre_volume_ge_10k": int(len(accounts)),
            "selection_weeks": {h: len(rcl.selection_weeks("pre", h)) for h in rcl.HORIZONS},
            "curve_weeks_pre": len(rcl.curve_weeks("pre")),
            "eligible_per_week": {"min": int(e.min()), "median": float(np.median(e)), "max": int(e.max())},
            "pool_outside_top100": {"min": int(min(design["pool_outside_top"])), "median": float(np.median(design["pool_outside_top"]))},
            "top_slots_unmatched": design["top_unmatched"],
            "top_active_weeks_counts": design["top_n_act"],
            "top_slots_with_fewer_than_5_controls": design["top_without_5_controls"],
            "top_slots_total": len(weeks) * rcl.TOP_N, "placebo_replicates": N_REP, "seed": SEED, "placebo": out}


def r933():
    ex = pq.read_table(DATA / "experts" / "weekly_expert_returns.parquet",
                       columns=["week", "expert", "cost_mult", "net"],
                       filters=[("cost_mult", "=", 2), ("week", "<=", rcl.SEGMENTS["formation"][1])]).to_pandas()
    g = ex.pivot(index="week", columns="expert", values="net").reindex(columns=list(rd.EXPERTS))
    assert g.index.max() <= 112
    names = [x for x in rd.EXPERTS if x != "CASH"]
    sds = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            sds.append(float((g[a] - g[b]).std(ddof=1)))
    ew = g[list(rd.EXPERTS)].mean(axis=1)
    sd_ew = [float((ew - g[a]).std(ddof=1)) for a in names]
    sd_cash = [float((g[a] - g["CASH"]).std(ddof=1)) for a in names]
    n = rd.N_FWD_WEEKS
    k = stats.t.ppf(0.975, n - 1) + stats.t.ppf(0.80, n - 1)

    def yr(sd):
        return float(k * sd / math.sqrt(n) * 52)

    q = lambda v: {"p25": float(np.percentile(v, 25)), "median": float(np.median(v)), "p75": float(np.percentile(v, 75))}
    return {"lane": "x_revdyn_v1", "rid": "R933", "what": "T-FWD noise: sd of weekly differences at 2x costs on pre and "
            "formation weeks 0..112 (dispersion only; no expert mean, Sharpe or ranking)",
            "forward_weeks": n, "nw_lag": rd.NW_LAG,
            "sd_week_pairwise_expert_diff": q(sds), "sd_week_ew_minus_expert": q(sd_ew),
            "sd_week_expert_minus_cash": q(sd_cash),
            "mde80_per_year_simple": {"pairwise_median": yr(np.median(sds)), "ew_minus_expert_median": yr(np.median(sd_ew)),
                                      "expert_minus_cash_median": yr(np.median(sd_cash)),
                                      "ew_minus_expert_p25": yr(np.percentile(sd_ew, 25))},
            "mde80_annualized_sharpe_of_difference": float(k / math.sqrt(n) * math.sqrt(52))}


def main():
    a = r932()
    (ROOT / "experiments" / "x_revclimb_v1").mkdir(parents=True, exist_ok=True)
    (ROOT / "experiments" / "x_revclimb_v1" / "power.json").write_text(json.dumps(a, indent=1, sort_keys=True) + "\n")
    b = r933()
    (ROOT / "experiments" / "x_revdyn_v1").mkdir(parents=True, exist_ok=True)
    (ROOT / "experiments" / "x_revdyn_v1" / "power.json").write_text(json.dumps(b, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"R932": a, "R933": b}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
