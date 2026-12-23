"""Formation-only power and design checks for R931 x_revhl_v1 (REV2-PREREG, 2026-12-23).

Reads only data/rev_hl_20261223/panel/formation_long.parquet (the 2025-01-26 pre snapshot and the formation captures,
pyarrow filter on `ts`) and windows.json. It never opens evaluation/. It writes experiments/x_revhl_v1/power.json with
counts, dispersions and design checks only: no formation mean of any selected group, no in-sample return and no
statistic linking a formation feature to later pnl.

  OMP_NUM_THREADS=1 .venv/bin/python scripts/x_revhl_power.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import revhltop as rt  # noqa: E402

DATA = ROOT / "data" / "rev_hl_20261223"
OUT = ROOT / "experiments" / "x_revhl_v1" / "power.json"
COLS = ["address", "ts", "account_value", "pnl_cum", "vlm_cum", "month_pnl", "allTime_pnl", "perpMonth_vlm"]
N_RANDOM = 10
REPS_POWER = 1000
SIZE_RUNS = 150
SIZE_REPS = 300


def size_simulation(e_days):
    """Null size of the frozen sub-period bootstrap (Sharpe re-estimated in each draw) against a variant that keeps
    each account's full-sample sigma: 100 accounts with zero drift on the evaluation layout, a common t(4) factor
    with N(0, 1) loadings (shares rho of the variance) plus t(4) noise, variance proportional to length."""
    rng = np.random.default_rng(rt.SEED)
    d = np.asarray(e_days, dtype=float)
    k = len(d)
    out = {}
    for rho in (0.0, 0.3, 0.6):
        rej = {"ratio": 0, "fixed_sigma": 0}
        for _ in range(SIZE_RUNS):
            f = rng.standard_t(4, k) * np.sqrt(d)
            beta = rng.normal(0.0, 1.0, 100)
            e = rng.standard_t(4, (100, k)) * np.sqrt(d)[None, :]
            X = math.sqrt(rho) * beta[:, None] * f[None, :] + math.sqrt(1.0 - rho) * e
            stat = rt.sharpe(X, d).mean()
            sd_full = rt.drift_sd(X, d)[1]
            draws = {"ratio": [], "fixed_sigma": []}
            for b in rng.integers(0, k, size=(SIZE_REPS, k)):
                draws["ratio"].append(rt.sharpe(X[:, b], d[b]).mean())
                m = X[:, b].sum(axis=1) / d[b].sum()
                draws["fixed_sigma"].append(np.where(sd_full > 0, m / sd_full * math.sqrt(rt.YEAR_DAYS), 0.0).mean())
            for name, v in draws.items():
                se = np.std(v, ddof=1) * math.sqrt(k / (k - 1.0))
                rej[name] += int(stat / se >= rt.T_PASS)
        out[str(rho)] = {name: round(v / SIZE_RUNS, 4) for name, v in rej.items()}
    return {"runs": SIZE_RUNS, "draws": SIZE_REPS, "accounts": 100, "rule": "one-sided z >= 2.0 (nominal 2.3%)",
            "evaluation_subperiod_days": [round(float(x), 4) for x in d], "rejection_rate_by_factor_share": out}


def main():
    win = json.loads((DATA / "windows.json").read_text())
    f_nodes = win["formation"]["nodes"]
    pre_start = win["pre"]["start"]
    boundary = win["formation"]["end"]
    assert boundary == f_nodes[-1] and boundary < win["evaluation"]["nodes"][1]
    long = pd.read_parquet(DATA / "panel" / "formation_long.parquet", columns=COLS,
                           filters=[("ts", "in", sorted(set(f_nodes) | {pre_start}))])
    assert long.ts.max() <= boundary
    days = rt.node_days(f_nodes)
    P = rt.node_matrix(long, f_nodes, "pnl_cum")
    full = P.dropna().index                                   # present at all 9 formation nodes
    V = rt.node_matrix(long, f_nodes, "vlm_cum").loc[full]
    A = rt.node_matrix(long, f_nodes, "account_value").loc[full]
    P = P.loc[full]
    feat = rt.formation_features(P.values, V.values, A.values, days, full)
    el = rt.eligible(feat)
    order = rt.ranked(el)
    top = order[:rt.TOP_N]
    pool = sorted(set(el.index) - set(order[:rt.CONTROL_EXCLUDE]))
    ctrl = rt.match_controls(feat, top, pool)
    X = np.diff(P.loc[el.index].values, axis=1)
    names = list(el.index)

    def se_of(group, controls, reps=REPS_POWER):
        need = rt.needed(group, controls)
        pos = {a: i for i, a in enumerate(names)}
        sub = X[[pos[a] for a in need]]
        r = rt.boot_t1(sub, days, need, group, controls, reps=reps)
        return r["se_top"], r["se_diff"]

    se_in = se_of(top, ctrl)
    rng = np.random.default_rng(rt.SEED)
    rand = []
    l2 = []
    a_start = A.loc[el.index].values[:, :-1]
    R = rt.returns_on_value(X, a_start)
    for _ in range(N_RANDOM):
        g = sorted(rng.choice(np.array(names, dtype=object), rt.TOP_N, replace=False))
        gpool = sorted(set(pool) - set(g))
        gc = rt.match_controls(feat, g, gpool)
        rand.append(se_of(g, gc))
        ts_, cs_, ds_ = rt.group_series(R, names, g, gc)
        for s in (ts_, ds_):
            mu, sd = rt.drift_sd(s[None, :], days)
            l2.append(float(sd[0]) / math.sqrt(days.sum()) * rt.YEAR_DAYS)
    se_rand = np.median(np.array(rand), axis=0)
    se_top = max(se_in[0], se_rand[0])
    se_diff = max(se_in[1], se_rand[1])

    # labels: the leaderboard views and the turnover cut, formation and boundary information only
    bnd = long[long.ts == boundary].set_index("address")
    el_b = el.join(bnd[["allTime_pnl", "month_pnl"]])
    l9 = rt.ranked(el_b, "pnl")[:rt.TOP_N]
    l9b = rt.ranked(el_b, "allTime_pnl")[:rt.TOP_N]
    l9c = rt.ranked(el_b, "month_pnl")[:rt.TOP_N]
    turn90 = float(el.turnover.quantile(0.9))

    # T4 cohorts: start captures only, no outcome
    pre = long[long.ts == pre_start]
    small = pre[pre.account_value <= rt.SMALL_AV]
    strata, m_med = rt.activity_strata(small.perpMonth_vlm.values)
    bands = rt.start_band(pre.account_value.values)
    rep_small = bnd[bnd.account_value <= rt.SMALL_AV]

    def halfwidths(n):
        return {str(k): [round(x * 100, 4) for x in rt.wilson(k, n)] for k in (0, 1, 5, 10, 20, 50)}

    out = {
        "lane": "x_revhl_v1", "round": "R931", "script": "scripts/x_revhl_power.py",
        "reads": "data/rev_hl_20261223/panel/formation_long.parquet (ts in the pre start and formation nodes) and "
                 "windows.json only; evaluation/ never opened",
        "formation": {"nodes": f_nodes, "subperiod_days": [round(float(x), 4) for x in days],
                      "days": round(float(days.sum()), 4)},
        "universe": {"addresses_in_formation_nodes": int(long[long.ts.isin(f_nodes)].address.nunique()),
                     "present_all_formation_nodes": int(len(full)),
                     "vlm_cum_boundary_ge_10M": int((feat.vlm_end >= rt.MIN_VLM_BOUNDARY).sum()),
                     "active_sub_ge_4": int((feat.active_sub >= rt.MIN_ACTIVE_SUB).sum()),
                     "eligible": int(len(el)), "control_pool": len(pool),
                     "eligible_av_boundary_le_0": int((el.av_end <= 0).sum()),
                     "eligible_negative_volume_subperiods": int((np.diff(V.loc[el.index].values, axis=1) < -1).sum())},
        "matching_balance_smd_top100": rt.smd(feat, top, ctrl),
        "t1_power": {"draws": REPS_POWER, "subperiods": len(days),
                     "se_in_sample_top100": {"top": round(se_in[0], 4), "diff": round(se_in[1], 4)},
                     "se_random_groups_median": {"top": round(float(se_rand[0]), 4),
                                                 "diff": round(float(se_rand[1]), 4)},
                     "se_random_groups": [[round(a, 4), round(b, 4)] for a, b in rand],
                     "mde80_top": round(rt.mde80(se_top), 4), "mde80_diff": round(rt.mde80(se_diff), 4),
                     "mde80_diff_random_se": round(rt.mde80(float(se_rand[1])), 4),
                     "unit": "mean annualized Sharpe of node-to-node pnl (uneven sub-periods)"},
        "l2_power": {"se_annual_return_random_groups_median": round(float(np.median(l2)), 4),
                     "se_note": "median over the 10 random groups' top and difference series",
                     "mde80_annual_return": round(rt.mde80(float(np.median(l2))), 4),
                     "clip_share_eligible_subperiods": round(float((np.abs(np.where(
                         a_start > 0, X / np.where(a_start > 0, a_start, 1.0), 0.0)) >= rt.R_CAP).mean()), 4)},
        "labels": {"l9_overlap_with_top100": len(set(l9) & set(top)),
                   "l9b_overlap_with_top100": len(set(l9b) & set(top)),
                   "l9c_overlap_with_top100": len(set(l9c) & set(top)),
                   "l9_l9b_overlap": len(set(l9) & set(l9b)),
                   "turnover_p90_per_day": round(turn90, 4),
                   "top100_turnover_ge_p90": int((el.loc[top].turnover >= turn90).sum())},
        "t4": {"primary_start": pre_start, "pre_rows": int(len(pre)), "small_start_le_1000usd": int(len(small)),
               "small_activity_strata": {str(k): int((strata == k).sum()) for k in (0, 1, 2)},
               "small_start_median_vlm_cum": round(float(small.vlm_cum.median()), 2),
               "small_activity_median_positive_month_vlm": round(m_med, 2),
               "start_bands_all_pre_rows": {str(k): int((bands == k).sum()) for k in range(5)},
               "replication_start": boundary, "replication_small_le_1000usd": int(len(rep_small)),
               "wilson_95_pct_primary": halfwidths(len(small)),
               "wilson_95_pct_replication": halfwidths(len(rep_small))},
        "size_simulation": size_simulation(rt.node_days(win["evaluation"]["nodes"])),
        "not_printed": "no formation mean or in-sample return of any selected group; no link of a formation feature "
                       "or start-capture feature to any later pnl, presence or account value",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
