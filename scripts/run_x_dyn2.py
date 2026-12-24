"""R941 x_dyn2_v1 (DYN2LANE, 2026-12-24): a dynamic strategy against a well-executed fixed trend, TID13 out of time.

Commands (experiments/x_dyn2_v1/PREREG.md is the authority):
- prefreeze: coverage counts of the GMX v1 cohort on the backward grid (TID13's first valid week), the v1/v2 cohort
  scale ratio and the power from R933's power.json. No expert, book or policy statistic. Writes prefreeze.json,
  which the PREREG pins.
- backward (one shot, after the freeze): window B (2021-02-02..2023-07-31, decisive T1-T3 and the forward pick) and
  window S (R933's grid weeks 26-164, labels), every policy x RAW/NET/EXEC x 1x/2x/3x/maker. Marker
  results/.read_started; writes results/backward.json and results/backward_weekly.csv.
- forward (one shot, on or after 2027-06-30T01:00Z, after R933's fetch `scripts/rev3_fwd.py fetch`): window F
  2026-10-01..2027-06-29, T-FWD of the frozen pick. Marker results/.fwd_read_started; writes results/forward.json.

Data bounds at read time (pyarrow filters): backward rows with bar_open in [2021-02-02, 2023-08-01) (no 2020 row,
docs/GATES.md); S rows with bar_open < 2026-09-30T00:00Z; forward rows only through scripts/rev3_fwd.py's bounded
loaders after the date guard.

usage:
  .venv/bin/python scripts/run_x_dyn2.py prefreeze
  .venv/bin/python scripts/run_x_dyn2.py backward
  .venv/bin/python scripts/run_x_dyn2.py forward
"""
import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import dyn2  # noqa: E402
from lab import dyn2lane as dl  # noqa: E402
from lab import dyn2pol as pol  # noqa: E402
from lab import prereg  # noqa: E402
from lab import revdyn as rd  # noqa: E402

LANE = ROOT / "experiments" / "x_dyn2_v1"
PREREG = LANE / "PREREG.md"
PREFREEZE = LANE / "prefreeze.json"
R933_POWER = ROOT / "experiments" / "x_revdyn_v1" / "power.json"
R933_FWD = ROOT / "experiments" / "x_revdyn_v1" / "results" / "forward.json"
MARKER = LANE / "results" / ".read_started"
FWD_MARKER = LANE / "results" / ".fwd_read_started"
DX = ROOT / "data" / "dyn2_experts_20261224"
V1 = ROOT / "data" / "gmxv1_20261224"
HELD = ROOT / "data" / "rev3_gmx_20261224"
B_START_S = 1612224000                     # 2021-02-02T00:00Z, backward grid week 0
B_END_S = 1690848000                       # 2023-08-01T00:00Z (exclusive)
S_END_S = 1790726400                       # 2026-09-30T00:00Z, end of R933's grid
S_SCORE = (26, 164)                        # R933's pooled gate-0 weeks
PREFLIGHT_EXIT = 3
DATA_FILES = (
    "data/dyn2_experts_20261224/grid/backward_weeks.parquet",
    "data/dyn2_experts_20261224/experts/weekly_expert_returns_backward.parquet",
    "data/dyn2_experts_20261224/positions/backward_hourly.parquet",
    "data/dyn2_experts_20261224/market/state_hourly_backward.parquet",
    "data/dyn2_experts_20261224/positions/r933_hourly.parquet",
    "data/gmxv1_20261224/panel/weekly_accounts.parquet",
    "data/gmxv1_20261224/panel/weeks.parquet",
    "data/gmxv1_20261224/cohorts/top1pct_membership.parquet",
    "data/rev3_gmx_20261224/experts/weekly_expert_returns.parquet",
    "data/rev3_gmx_20261224/market/state_hourly.parquet",
    "data/rev3_gmx_20261224/panel/weekly_accounts.parquet",
    "data/rev3_gmx_20261224/cohorts/top1pct_membership.parquet",
)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def check_pins(prereg_path=PREREG, root=ROOT):
    """Every `| path | sha256 |` row of the PREREG table against the file now; returns the mismatches."""
    bad = []
    for m in re.finditer(r"^\| `?([^|`]+?)`? \| ([0-9a-f]{64}) \|", Path(prereg_path).read_text(), re.M):
        p = Path(root) / m.group(1).strip()
        if not p.exists() or sha256(p) != m.group(2):
            bad.append(m.group(1).strip())
    return bad


# ---------------------------------------------------------------- loaders (bounded at read time)
def _pq(path, **kw):
    import pyarrow.parquet as pq
    return pq.read_table(path, **kw).to_pandas()


def expert_mats(ex):
    def piv(c, col):
        return ex[ex.cost_mult == c].pivot(index="week", columns="expert", values=col).reindex(
            columns=list(rd.EXPERTS)).values.astype(float)
    net = {float(c): piv(c, "net") for c in (1, 2, 3)}
    cost = {float(c): piv(c, "cost") for c in (1, 2, 3)}
    return net, cost, piv(1, "gross")


def btc_weekly(state, gfrom, gto):
    b = state[state.symbol == "BTCUSDT"].set_index("bar_close").close
    return np.array([b.get(t, np.nan) / b.get(f, np.nan) - 1.0 for f, t in zip(gfrom, gto)])


def v1_cohort(n_weeks, gfrom):
    mem = _pq(V1 / "cohorts" / "top1pct_membership.parquet")
    pan = _pq(V1 / "panel" / "weekly_accounts.parquet", columns=["account", "week", "ret_on_max_capital"],
              filters=[("account", "in", sorted(set(mem.account)))])
    wk1 = _pq(V1 / "panel" / "weeks.parquet")
    assert wk1["to"].max() <= B_END_S
    wmap = pol.week_map_by_from(wk1["from"].values, gfrom)
    return pol.cohort_from_panel(pan, mem, n_weeks, wmap)


def v2_cohort(n_weeks):
    mem = _pq(HELD / "cohorts" / "top1pct_membership.parquet")
    pan = _pq(HELD / "panel" / "weekly_accounts.parquet", columns=["account", "week", "ret_on_max_capital"],
              filters=[("week", "<=", n_weeks - 1), ("account", "in", sorted(set(mem.account)))])
    return pol.cohort_from_panel(pan, mem, n_weeks)


def load_window(name, with_cohort=True):
    """Arrays of window B (backward grid) or S (R933's grid), rows bounded at read time."""
    if name == "B":
        grid = _pq(DX / "grid" / "backward_weeks.parquet")
        ex = _pq(DX / "experts" / "weekly_expert_returns_backward.parquet", filters=[("to", "<=", B_END_S)])
        pos_path, lo, hi = DX / "positions" / "backward_hourly.parquet", B_START_S, B_END_S
        st = _pq(DX / "market" / "state_hourly_backward.parquet", columns=["symbol", "bar_open", "bar_close", "close"],
                 filters=[("symbol", "=", "BTCUSDT"), ("bar_open", ">=", lo - 3600), ("bar_open", "<", hi)])
    else:
        ex = _pq(HELD / "experts" / "weekly_expert_returns.parquet", filters=[("to", "<=", S_END_S)])
        grid = ex.drop_duplicates("week").sort_values("week")[["week", "from", "to", "days"]].reset_index(drop=True)
        pos_path, lo, hi = DX / "positions" / "r933_hourly.parquet", int(grid["from"].iloc[0]), S_END_S
        st = _pq(HELD / "market" / "state_hourly.parquet", columns=["symbol", "bar_open", "bar_close", "close"],
                 filters=[("symbol", "=", "BTCUSDT"), ("bar_open", ">=", lo - 3600), ("bar_open", "<", hi)])
    assert int(grid["from"].iloc[0]) == lo and int(grid["to"].iloc[-1]) == hi and lo >= 1609459200 and hi < dl.CUT_S
    n = len(grid)
    gfrom, gto = grid["from"].values.astype(np.int64), grid["to"].values.astype(np.int64)
    df = dyn2.load_hourly(pos_path, lo, hi)
    P, ret, fund, opens, wk_file = dyn2.panel_arrays(df)
    wk = dyn2.hour_week(opens, gfrom, gto)
    assert (wk == wk_file).all() and (wk >= 0).all()
    net, cost, F1 = expert_mats(ex)
    assert net[1.0].shape == (n, len(rd.EXPERTS))
    ctx = {"name": name, "n": n, "gfrom": gfrom, "gto": gto, "days": grid["days"].values.astype(float), "P": P,
           "ret": ret, "fund": fund, "opens": opens, "wk": wk, "net": net, "cost": cost, "F1": F1,
           "btc": btc_weekly(st, gfrom, gto), "Z": pol.end_of_week_positions(P, wk, n)}
    if with_cohort:
        ctx["cohort"] = v1_cohort(n, gfrom) if name == "B" else v2_cohort(n)
    return ctx


# ---------------------------------------------------------------- prefreeze (no outcome)
def cmd_prefreeze():
    grid = _pq(DX / "grid" / "backward_weeks.parquet")
    n = len(grid)
    coh_v1 = v1_cohort(n, grid["from"].values.astype(np.int64))
    cov = dl.tid_coverage(coh_v1, n)
    t0 = dl.first_valid_week(cov)
    later_short = [t for t, v in cov.items() if t >= t0 and v < dl.TID_MIN_VALID]
    ex = _pq(HELD / "experts" / "weekly_expert_returns.parquet", columns=["week"], filters=[("to", "<=", S_END_S)])
    coh_v2 = v2_cohort(int(ex.week.max()) + 1)
    ratio, med_v2, med_v1 = dl.scale_ratio(coh_v2, coh_v1)
    pw = json.loads(R933_POWER.read_text())
    sd = {k: pw[k]["median"] for k in ("sd_week_pairwise_expert_diff", "sd_week_ew_minus_expert",
                                         "sd_week_expert_minus_cash")}
    n_t, n_all = n - t0, n - dl.SCORE_ALL
    sizes = {"B_all_130": n, "B_scored_all": n_all, "B_tid": n_t, "F_39": rd.N_FWD_WEEKS}
    out = {"lane": "x_dyn2_v1", "rid": dl.RID, "what": "coverage counts, cohort scale ratio and power from R933's "
           "dispersions only: no expert, book or policy statistic", "utc": datetime.now(timezone.utc).isoformat(),
           "tid13_coverage_valid_weeks": {str(t): v for t, v in cov.items()},
           "tid13_first_valid_week": t0, "tid13_first_valid_from": int(grid["from"].iloc[t0]),
           "tid13_first_valid_from_utc": datetime.fromtimestamp(int(grid["from"].iloc[t0]), timezone.utc).isoformat(),
           "tid13_scored_weeks": [t0, n - 1], "tid13_n_weeks": n_t,
           "tid13_weeks_after_t0_below_min": later_short,
           "cohort_v1_decision_weeks": len(coh_v1), "cohort_v2_decision_weeks": len(coh_v2),
           "scale": {"median_abs_weekly_cohort_return_v2": med_v2, "median_abs_weekly_cohort_return_v1": med_v1,
                     "ratio_v2_over_v1": ratio},
           "power": {"source": "experiments/x_revdyn_v1/power.json (sd of weekly differences at 2x, R933 weeks 0-112)",
                     "sd_week_median": sd, "nw_lag": dl.NW_LAG,
                     "mde80_annual_sharpe_of_difference": {k: dl.mde80_sharpe(v) for k, v in sizes.items()},
                     "mde80_pct_yr_pairwise_median": {k: dl.mde80_pct_yr(sd["sd_week_pairwise_expert_diff"], v)
                                                      for k, v in sizes.items()},
                     "mde80_pct_yr_expert_minus_cash_median": {k: dl.mde80_pct_yr(sd["sd_week_expert_minus_cash"], v)
                                                               for k, v in sizes.items()}},
           "data_sha256": {f: sha256(ROOT / f) for f in DATA_FILES}}
    PREFREEZE.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: out[k] for k in ("tid13_first_valid_week", "tid13_first_valid_from_utc", "tid13_n_weeks",
                                          "tid13_weeks_after_t0_below_min", "scale")}, indent=1))
    print(json.dumps(out["power"], indent=1))
    return 0


# ---------------------------------------------------------------- cells
def window_cells(ctx, policies, extra_cohorts=None):
    """{(policy, mode, cost): weekly dict} and {(policy, cost): W} for every cost level of dl.COSTS."""
    cells, Ws = {}, {}
    extra_cohorts = extra_cohorts or {}
    for ck, mult in dl.COSTS.items():
        G = dl.g_at(ctx["net"][1.0], ctx["cost"][1.0], mult, ctx["net"])
        Gc = ctx["cost"][float(mult)] if float(mult) in ctx["cost"] else mult * ctx["cost"][1.0]
        c = dict(ctx, G=G, Gc=Gc)
        for p in list(policies) + list(extra_cohorts):
            base = p if p in policies else "TID13"
            coh = extra_cohorts.get(p, ctx.get("cohort"))
            W = dl.weights(base, G, ctx["F1"], cohort=coh, Z=ctx["Z"])
            Ws[(p, ck)] = W
            for mode in dl.MODES:
                cells[(p, mode, ck)] = dl.run_cell(W, mode, mult, c)
    return cells, Ws


def summarize(ctx, cells, Ws, weeks_of, bench="BETA_LONG"):
    out = {}
    for (p, mode, ck), cell in cells.items():
        wk = weeks_of(p)
        x = cell["net"][wk]
        lab = dl.labels(x, ctx["btc"][wk], turnover=cell["turnover"][wk])
        ref = cells[(bench, "EXEC", ck)]["net"][wk]
        lab["vs_beta_long_exec"] = dl.diff_cell(x, ref)
        lab["after_tax_minus_beta_long_exec_pct_yr"] = lab["after_tax_pct_yr"] - dl.labels(ref)["after_tax_pct_yr"]
        if mode == "NET":
            dec = dl.net_minus_raw(cells[(p, "RAW", ck)], cell, Ws[(p, ck)], ctx["days"])
            lab["net_minus_raw_pct_yr"] = {k: float(5200 * v[wk].mean()) for k, v in dec.items()}
        out[f"{p}|{mode}|{ck}"] = lab
    return out


def cmd_backward():
    prereg.verify(PREREG)
    bad = check_pins()
    if bad:
        raise SystemExit(f"refused: pinned inputs differ from the PREREG table: {bad}")
    if Path(MARKER).exists():
        raise dl.AlreadyRead(f"refused: {MARKER} exists, R941's backward read already started once")
    t_start = time.time()
    pf = json.loads(PREFREEZE.read_text())
    t0 = int(pf["tid13_first_valid_week"])
    ratio = float(pf["scale"]["ratio_v2_over_v1"])
    B, S = load_window("B"), load_window("S")            # inputs only (no statistic) before the one-shot marker
    assert dl.first_valid_week(dl.tid_coverage(B["cohort"], B["n"])) == t0
    dl.claim_once(MARKER)
    res = {"lane": "x_dyn2_v1", "rid": dl.RID, "read_utc": datetime.now(timezone.utc).isoformat(),
           "tid13_first_valid_week": t0, "scale_ratio": ratio}
    rows = []
    # ---- window B
    cellsB, WsB = window_cells(B, pol.POLICIES, {"TID13_SCALED": dl.scaled_cohort(B["cohort"], ratio)})
    WA = np.arange(dl.SCORE_ALL, B["n"])
    WT = np.arange(t0, B["n"])
    tid = lambda p: p.startswith("TID13")
    res["B_weeks"] = {"all": [int(WA[0]), int(WA[-1])], "tid": [int(WT[0]), int(WT[-1])],
                      "from_utc": datetime.fromtimestamp(int(B["gfrom"][0]), timezone.utc).isoformat(),
                      "to_utc": datetime.fromtimestamp(int(B["gto"][-1]), timezone.utc).isoformat()}
    res["B"] = summarize(B, cellsB, WsB, lambda p: WT if tid(p) else WA)
    res["B_on_tid_weeks"] = summarize(B, cellsB, WsB, lambda p: WT)
    s = lambda p, m, c="2x": cellsB[(p, m, c)]["net"]
    t1a = dl.diff_cell(s("TID13", "RAW")[WT], s("SM13", "RAW")[WT])
    t1b = dl.diff_cell(s("TID13", "NET")[WT], s("TREND13", "NET")[WT])
    t2a = dl.sharpe_diff_test(s("TREND_ENS", "EXEC")[WA], s("TREND_ENS", "NET")[WA])
    t2b = dl.sharpe_diff_test(s("TID13", "EXEC")[WT], s("TID13", "NET")[WT])
    t3a = dl.diff_cell(s("DMA", "EXEC")[WA], s("TREND_ENS", "EXEC")[WA])
    t3b = dl.diff_cell(s("TID13", "EXEC")[WT], s("TREND_ENS", "EXEC")[WT])
    pv = {"T1": max(t1a["p_one_sided"], t1b["p_one_sided"]), "T2_TREND_ENS": t2a["p_one_sided"],
          "T2_TID13": t2b["p_one_sided"], "T3_DMA": t3a["p_one_sided"], "T3_TID13": t3b["p_one_sided"]}
    h = dl.holm(pv)
    stat = {"T1": min(t1a["nw_t"], t1b["nw_t"]), "T2_TREND_ENS": t2a["z"], "T2_TID13": t2b["z"],
            "T3_DMA": t3a["nw_t"], "T3_TID13": t3b["nw_t"]}
    pos = {"T1": t1a["mean_week"] > 0 and t1b["mean_week"] > 0, "T2_TREND_ENS": t2a["diff_week"] > 0,
           "T2_TID13": t2b["diff_week"] > 0, "T3_DMA": t3a["mean_week"] > 0, "T3_TID13": t3b["mean_week"] > 0}
    verdict = {k: ("PASS" if (h[k] and pos[k] and stat[k] >= dl.T_PASS) else "NULL") for k in pv}
    res["tests"] = {"T1a_TID13_minus_SM13_RAW_2x": t1a, "T1b_TID13_minus_TREND13_NET_2x": t1b,
                    "T2_TREND_ENS_EXEC_vs_NET_sharpe_2x": t2a, "T2_TID13_EXEC_vs_NET_sharpe_2x": t2b,
                    "T3_DMA_minus_TREND_ENS_EXEC_2x": t3a, "T3_TID13_minus_TREND_ENS_EXEC_2x": t3b,
                    "p_holm_inputs": pv, "holm_rejected": h, "statistic": stat, "verdict": verdict}
    # labels of the decisive contrasts at 1x/3x/maker and with the rescaled cohort
    lab = {}
    for ck in dl.COSTS:
        for nm, (a, b, m, wks) in {"T1a": ("TID13", "SM13", "RAW", WT), "T1b": ("TID13", "TREND13", "NET", WT),
                                   "T3_DMA": ("DMA", "TREND_ENS", "EXEC", WA),
                                   "T3_TID13": ("TID13", "TREND_ENS", "EXEC", WT),
                                   "T1a_SCALED": ("TID13_SCALED", "SM13", "RAW", WT),
                                   "T1b_SCALED": ("TID13_SCALED", "TREND13", "NET", WT),
                                   "T3_TID13_SCALED": ("TID13_SCALED", "TREND_ENS", "EXEC", WT)}.items():
            lab[f"{nm}|{ck}"] = dl.diff_cell(s(a, m, ck)[wks], s(b, m, ck)[wks])
        for p, wks in (("TREND_ENS", WA), ("TID13", WT), ("TID13_SCALED", WT), ("DMA", WA), ("TSMOM_30d", WA)):
            lab[f"T2_{p}|{ck}"] = dl.sharpe_diff_test(s(p, "EXEC", ck)[wks], s(p, "NET", ck)[wks])
    res["test_labels"] = lab
    # forward pick: highest B net Sharpe at 2x EXEC on the common weeks WT among the 8 non-cash policies
    scores = {p: dl.sharpe(s(p, "EXEC")[WT]) for p in dl.NONCASH_POLICIES}
    res["pick_scores_2x_exec_tid_weeks"] = scores
    res["forward_pick"] = dl.pick(scores)
    for (p, m, ck), cell in cellsB.items():
        rows += [("B", p, m, ck, int(w), float(v)) for w, v in enumerate(cell["net"])]
    # ---- window S (labels; contaminated: TID13 was selected there)
    cellsS, WsS = window_cells(S, pol.POLICIES)
    WS = np.arange(S_SCORE[0], S_SCORE[1] + 1)
    res["S"] = summarize(S, cellsS, WsS, lambda p: WS)
    res["S_check_R933_TID13_RAW_2x"] = {"sharpe": dl.sharpe(cellsS[("TID13", "RAW", "2x")]["net"][WS]),
                                        "pct_yr": float(5200 * cellsS[("TID13", "RAW", "2x")]["net"][WS].mean()),
                                        "r933_gate0": {"sharpe": 0.997, "pct_yr": 50.8}}
    res["S_TID13_minus_SM13_RAW_2x"] = dl.diff_cell(cellsS[("TID13", "RAW", "2x")]["net"][WS],
                                                    cellsS[("SM13", "RAW", "2x")]["net"][WS])
    for (p, m, ck), cell in cellsS.items():
        rows += [("S", p, m, ck, int(w), float(v)) for w, v in enumerate(cell["net"])]
    res["runtime_s"] = time.time() - t_start
    (LANE / "results").mkdir(parents=True, exist_ok=True)
    (LANE / "results" / "backward.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
    pd.DataFrame(rows, columns=["window", "policy", "mode", "cost", "week", "net"]).to_csv(
        LANE / "results" / "backward_weekly.csv", index=False, float_format="%.10g")
    print(json.dumps({"verdict": verdict, "statistic": stat, "forward_pick": res["forward_pick"],
                      "S_check": res["S_check_R933_TID13_RAW_2x"]}, indent=1, default=float))
    return 0


# ---------------------------------------------------------------- forward (one shot, from 2027-06-30T01:00Z)
def forward_compute(st, held_net, held_F1, held_grid, fwd_weeks, fnet, fgross, cohort, pick_name):
    """Pure part of the forward read: the S history (held weekly experts and grid) followed by the forward weeks, every
    policy at 2x in RAW/NET/EXEC on the hourly book built from `st` (held state + forward hours), the pick at 1x/3x,
    and T-FWD. held_net/fnet: {cost float: weeks x 12}; held_F1/fgross: gross 1x."""
    P, ret, fund, opens = dyn2.positions_from_state(st)
    n_gate = len(held_grid)
    gfrom = np.concatenate([np.asarray(held_grid["from"], dtype=np.int64), [a for a, _ in fwd_weeks]])
    gto = np.concatenate([np.asarray(held_grid["to"], dtype=np.int64), [b for _, b in fwd_weeks]])
    n = len(gfrom)
    wk = dyn2.hour_week(opens, gfrom, gto)
    net = {c: np.vstack([held_net[c], fnet[c]]) for c in (1.0, 2.0, 3.0)}
    F1 = np.vstack([held_F1, fgross])
    Z = pol.end_of_week_positions(P, wk, n)
    fw = np.arange(n_gate, n)
    out, ser = {}, {}
    for c in (1.0, 2.0, 3.0):
        G = net[c]
        ctx = {"n": n, "P": P, "ret": ret, "fund": fund, "opens": opens, "wk": wk, "G": G}
        names = pol.POLICIES if c == 2.0 else ("CASH", "TSMOM_30d", pick_name)
        for p in names:
            W = dl.weights(p, G, F1, cohort=cohort, Z=Z)
            for mode in (dl.MODES if c == 2.0 else ("EXEC",)):
                if mode == "RAW":
                    r, _ = rd.meta_returns(W, G, c)
                    x = r
                else:
                    x = dl.run_cell(W, mode, c, ctx)["net"]
                ser[(p, mode, c)] = x[fw]
                out[f"{p}|{mode}|{int(c)}x"] = dl.labels(x[fw])
    verdict, cells = dl.tfwd_verdict(ser[(pick_name, "EXEC", 2.0)], ser[("CASH", "EXEC", 2.0)],
                                     ser[("TSMOM_30d", "EXEC", 2.0)], pick_is_tsmom=pick_name == "TSMOM_30d")
    return {"verdict": verdict, "pick": pick_name, **cells, "labels": out,
            "pick_exec_2x": ser[(pick_name, "EXEC", 2.0)].tolist(), "cash_exec_2x": ser[("CASH", "EXEC", 2.0)].tolist(),
            "tsmom30d_exec_2x": ser[("TSMOM_30d", "EXEC", 2.0)].tolist(),
            "tid13_raw_2x": ser[("TID13", "RAW", 2.0)].tolist()}


def cmd_forward(now_s=None, marker=FWD_MARKER):
    dl.refuse_before(time.time() if now_s is None else now_s)
    if Path(marker).exists():
        raise dl.AlreadyRead(f"refused: {marker} exists, R941's forward read already started once")
    prereg.verify(PREREG)
    bad = check_pins()
    if bad:
        raise SystemExit(f"refused: pinned inputs differ from the PREREG table: {bad}")
    bj = LANE / "results" / "backward.json"
    if not bj.exists():
        raise SystemExit("refused: results/backward.json missing (the backward read fixes the forward pick)")
    pick_name = json.loads(bj.read_text())["forward_pick"]
    sys.path.insert(0, str(ROOT / "scripts"))
    import rev3_fwd as rf                     # R933's frozen fetch folder, loaders and builders (read-only)
    need = [rf.FWD / "binance" / f"{k}.zip" for k, _ in rf.binance_paths()]
    need += [rf.FWD / "gmx" / f"frame_{f}_{t}.json.gz" for f, t in rd.forward_weeks() + [(rd.FWD_END_S,
                                                                                         rd.FWD_END_S + 86400)]]
    miss = [str(p) for p in need if not p.exists()]
    if miss:
        print(f"PREFLIGHT: {len(miss)} files of R933's fetch missing (run scripts/rev3_fwd.py fetch): {miss[:3]}",
              file=sys.stderr)
        return PREFLIGHT_EXIT
    state = _pq(HELD / "market" / "state_hourly.parquet", filters=[("bar_open", "<", dl.CUT_S)])
    bars_all, fund_all = rf.load_fetched()
    a = int(datetime(2026, 9, 1, tzinfo=timezone.utc).timestamp())
    cb, cf = rf.bound(bars_all, fund_all, a, dl.CUT_S)
    good, chk = rf.check_month(state, None, cb, cf)
    if not good:
        print(f"PREFLIGHT: check month 2026-09 differs from the held state: {chk}", file=sys.stderr)
        return PREFLIGHT_EXIT
    dl.claim_once(marker)                      # one shot: no forward row was used before this line
    fb, ff = rf.bound(bars_all, fund_all, dl.CUT_S, rd.FWD_END_S)
    st = rf.forward_state(state, fb, ff)
    fnet, fgross = rf.expert_weeks(st, rd.forward_weeks())
    ex = _pq(HELD / "experts" / "weekly_expert_returns.parquet", filters=[("to", "<=", S_END_S)])
    held_net, _, held_F1 = expert_mats(ex)
    grid = ex.drop_duplicates("week").sort_values("week")[["week", "from", "to"]].reset_index(drop=True)
    members, ret, _ = rf.cohort_inputs(len(grid))
    coh = rd.cohort_returns(members, ret, range(1, len(grid) + rd.N_FWD_WEEKS))
    res = forward_compute(st, held_net, held_F1, grid, rd.forward_weeks(), {float(c): v for c, v in fnet.items()},
                          fgross, coh, pick_name)
    if R933_FWD.exists():                      # label: the pick against R933's frozen TID13 RAW forward series
        r933 = np.asarray(json.loads(R933_FWD.read_text()).get("meta_forward_2x", []), dtype=float)
        if len(r933) == rd.N_FWD_WEEKS:
            res["label_pick_minus_r933_tid13_raw_2x"] = dl.diff_cell(np.asarray(res["pick_exec_2x"]), r933)
    else:
        res["label_pick_minus_r933_tid13_raw_2x"] = "R933 forward.json absent at this read"
    res.update({"lane": "x_dyn2_v1", "rid": dl.RID, "read_utc": datetime.now(timezone.utc).isoformat(),
                "check_month": chk, "forward_weeks": rd.forward_weeks()})
    (LANE / "results" / "forward.json").write_text(json.dumps(res, indent=1, sort_keys=True, default=float) + "\n")
    print(f"R941 T-FWD {res['verdict']}: pick {pick_name}, vs cash t {res['vs_cash']['nw_t']:.2f}, "
          f"vs TSMOM_30d EXEC t {res['vs_tsmom30d_exec']['nw_t']:.2f}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("prefreeze", "backward", "forward"))
    a = ap.parse_args(argv)
    try:
        return {"prefreeze": cmd_prefreeze, "backward": cmd_backward, "forward": cmd_forward}[a.cmd]()
    except (dl.TooEarly, dl.AlreadyRead) as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
