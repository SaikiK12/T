"""R933 x_revdyn_v1 gate 0 (REV3-READ, 2026-12-24), per the frozen PREREG (sha256 f0b8d8c8) and lab/revdyn.py.

`gate0` verifies the PREREG (lab.prereg.verify) and its sha256 table (12 rows), checks the held inputs against
docs/provenance/rev3_gmx_20261224.json (scripts/rev3_fwd.check_held), refuses if results/.gate0_started exists,
creates it, then runs every variant and benchmark on pre (weeks 26-60), formation (61-112) and evaluation (113-164)
at 1x, 2x and 3x costs, the GMX-fee label (6 bp per side, c = 4/3), the +POLICY label (evaluation; R932's T4 weekly
returns as a 13th expert), the key contrast (best TID against best SM, pooled weeks 26-164 at 2x), and the frozen
selection rule. Writes results/gate0.json (keys `selected` and `best_static_forward` for the forward read) and
results/gate0_weekly.csv, and prints the choice. Nothing of the forward window is read.

usage: cd /projects/sandbox/wt-reverse3 && OMP_NUM_THREADS=1 nice -n 10 .venv/bin/python scripts/run_x_revdyn.py gate0
"""
import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg  # noqa: E402
from lab import rev3data as r3  # noqa: E402
from lab import revdyn as rd  # noqa: E402
import rev3_fwd as fwd  # noqa: E402  (frozen: check_pins, check_held)

LANE = ROOT / "experiments" / "x_revdyn_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
MARK = RES / ".gate0_started"
HELD = ROOT / "data" / "rev3_gmx_20261224"
POLICY = ROOT / "experiments" / "x_revclimb_v1" / "results" / "t4_weekly.csv"
POLICY_SHA = ROOT / "experiments" / "x_revclimb_v1" / "results" / "policy_model.sha256"
WINDOWS = {"pre": (26, 60), "formation": (61, 112), "evaluation": (113, 164)}
BEST_FROM = {"formation": (26, 60), "evaluation": (26, 112)}       # BEST_STATIC chosen on earlier gate-0 weeks
POOLED = (rd.SCORE_FROM, r3.N_WEEKS - 1)                           # 26..164
STAKE_BP_DAY = 1.52
COSTS = {"1x": 1.0, "2x": 2.0, "3x": 3.0, "gmx6": 6.0 / rd.COST_BP}


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return clean(o.tolist())
    if isinstance(o, (float, np.floating)):
        return float(o) if math.isfinite(o) else None
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


# ------------------------------------------------------------------------------------------------ pure helpers
def net_at(net1, cost1, c):
    """Weekly net at c times the 1x cost: the experts' cost is linear in c (same positions), so net_c = net_1 -
    (c - 1) cost_1."""
    return np.asarray(net1, dtype=float) - (c - 1.0) * np.asarray(cost1, dtype=float)


def turnover_year(sw, c):
    """Switching turnover per year (sum over non-cash experts of |dW|, x 52 / weeks) from the switching costs."""
    sw = np.asarray(sw, dtype=float)
    return float(sw.sum() / (c * rd.COST_BP * 1e-4) * 52.0 / len(sw)) if len(sw) else 0.0


def ols_beta(y, x):
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    xm = x[ok] - x[ok].mean()
    return float((xm * (y[ok] - y[ok].mean())).sum() / (xm @ xm)) if ok.sum() > 2 and (xm @ xm) > 0 else float("nan")


def metrics(x, days, btc, refs):
    """Annualized net Sharpe, simple and after-tax %/yr, against Livret A, cash and the stake bar, NW t of each
    difference with the reference series `refs` {name: weekly series}, BTC beta."""
    x = np.asarray(x, dtype=float)
    m = float(x.mean())
    cash = rd.CASH_BP_DAY * 1e-4 * np.asarray(days, dtype=float)
    stake = STAKE_BP_DAY * 1e-4 * np.asarray(days, dtype=float)
    out = {"n_weeks": len(x), "sharpe": rd.sharpe(x), "mean_week": m, "annual_simple": 52.0 * m,
           "after_tax": rd.after_tax_year(m), "after_tax_minus_livret_a": rd.after_tax_year(m) - rd.LIVRET_A,
           "minus_cash_annual": 52.0 * float((x - cash).mean()), "minus_stake_annual": 52.0 * float((x - stake).mean()),
           "btc_beta": ols_beta(x, btc), "vs": {}}
    for k, r in refs.items():
        if r is None:
            continue
        mm, t = rd.nw_t(x - np.asarray(r, dtype=float))
        out["vs"][k] = {"mean_week": mm, "annual": 52.0 * mm, "nw_t": t}
    return out


def selection(runs2, G2, pooled=POOLED):
    """The frozen choice on pooled gate-0 weeks at 2x: (selected variant, scores, best static expert), as
    lab/revdyn.decide computes it on the same weeks."""
    gate = list(range(pooled[0], pooled[1] + 1))
    scores = {v: rd.sharpe(runs2[v][1][gate]) for v in rd.VARIANTS}
    return rd.select_variant(scores), scores, rd.best_static(G2, gate)


# ------------------------------------------------------------------------------------------------ inputs
def load_inputs():
    ex = pq.read_table(HELD / "experts" / "weekly_expert_returns.parquet").to_pandas()
    assert ex["to"].max() <= rd.CUT_S and ex.week.max() == r3.N_WEEKS - 1

    def piv(c, col):
        return ex[ex.cost_mult == c].pivot(index="week", columns="expert", values=col).reindex(
            columns=list(rd.EXPERTS)).values

    net1, cost1 = piv(1, "net"), piv(1, "cost")
    lin = max(float(np.nanmax(np.abs(piv(c, "net") - net_at(net1, cost1, c)))) for c in (2, 3))
    G = {k: (piv(int(c), "net") if c in (1.0, 2.0, 3.0) else net_at(net1, cost1, c)) for k, c in COSTS.items()}
    F1 = piv(1, "gross")
    grid = r3.week_grid()
    days = grid.days.values.astype(float)
    mem = pq.read_table(HELD / "cohorts" / "top1pct_membership.parquet").to_pandas()
    pan = pq.read_table(HELD / "panel" / "weekly_accounts.parquet", columns=["account", "week", "ret_on_max_capital"],
                        filters=[("week", "<=", r3.N_WEEKS - 1), ("account", "in", sorted(set(mem.account)))]).to_pandas()
    accounts = np.sort(pan.account.unique())
    ret = np.full((len(accounts), r3.N_WEEKS), np.nan)
    ret[pd.Index(accounts).get_indexer(pan.account), pan.week.values] = pan.ret_on_max_capital.astype(float).values
    idx = pd.Index(accounts)
    members = {int(w): idx.get_indexer(g.account.values) for w, g in mem.groupby("week")}
    assert all((v >= 0).all() for v in members.values())
    coh = rd.cohort_returns(members, ret, range(1, r3.N_WEEKS))
    st = pq.read_table(HELD / "market" / "state_hourly.parquet", columns=["symbol", "bar_close", "close"],
                       filters=[("symbol", "=", "BTCUSDT"), ("bar_open", "<", rd.CUT_S)]).to_pandas()
    b = st.set_index("bar_close").close
    btc = np.array([b.get(t, np.nan) / b.get(f, np.nan) - 1.0 for f, t in zip(grid["from"].values, grid["to"].values)])
    return {"G": G, "F1": F1, "days": days, "coh": coh, "btc": btc, "linearity_max_abs": lin,
            "cohort_weeks_with_returns": int(sum(1 for t, r in coh.items() if np.isfinite(r[-1]))),
            "cohort_accounts": int(len(accounts))}


# ------------------------------------------------------------------------------------------------ gate 0
def window_table(runs, G, c, days, btc, win, extra=None):
    a, b = WINDOWS[win]
    sl = slice(a, b + 1)
    best = rd.best_static(G, list(range(*BEST_FROM[win][:1], BEST_FROM[win][1] + 1))) if win in BEST_FROM else None
    ser = {"EW": np.asarray(G)[sl].mean(axis=1), "CASH": np.asarray(G)[sl, rd.CASH]}
    if best is not None:
        ser["BEST_STATIC"] = np.asarray(G)[sl, rd.EXPERTS.index(best)]
    refs = {"BEST_STATIC": ser.get("BEST_STATIC"), "EW": ser["EW"], "CASH": ser["CASH"]}
    out = {"weeks": [a, b], "best_static": best, "variants": {}, "benchmarks": {}}
    for v, (W, r, sw) in runs.items():
        m = metrics(r[sl], days[sl], btc[sl], refs)
        m["switching_turnover_per_year"] = turnover_year(sw[sl], c)
        m["switching_cost_annual"] = float(sw[sl].mean() * 52)
        out["variants"][v] = m
    for k, x in ser.items():
        out["benchmarks"][k] = metrics(x, days[sl], btc[sl], {kk: vv for kk, vv in refs.items() if kk != k})
    return out


def cmd_gate0():
    sha = prereg.verify(PREREG)
    bad = fwd.check_pins(PREREG, ROOT)
    n_rows = sum(1 for ln in PREREG.read_text().splitlines() if ln.startswith("| ") and len(ln.split("|")) == 4
                 and len(ln.split("|")[2].strip()) == 64)
    if bad or n_rows != 12:
        raise SystemExit(f"REFUSE: PREREG table rows {n_rows} (expected 12), mismatches {bad}")
    badh = fwd.check_held()
    if badh:
        raise SystemExit(f"REFUSE: held files differ from their provenance: {badh}")
    if MARK.exists():
        raise SystemExit(f"REFUSE: {MARK.relative_to(ROOT)} exists; gate 0 runs once")
    if not POLICY.exists():
        raise SystemExit("REFUSE: R932's T4 weekly returns are missing (run R932's read first)")
    RES.mkdir(parents=True, exist_ok=True)
    MARK.write_text(json.dumps({"started_utc": now(), "prereg_sha256": sha}) + "\n")
    I = load_inputs()
    G, F1, days, coh, btc = I["G"], I["F1"], I["days"], I["coh"], I["btc"]
    out = {"lane": "x_revdyn_v1", "rid": "R933", "run_utc": now(), "prereg_sha256": sha,
           "inputs": {"held_files_checked": list(fwd.HELD_FILES), "pins": n_rows,
                      "cost_linearity_max_abs": I["linearity_max_abs"], "cohort_accounts": I["cohort_accounts"],
                      "cohort_decision_weeks_with_last_week_return": I["cohort_weeks_with_returns"]},
           "windows": {}, "pooled": {}}
    runs = {k: rd.run_variants(G[k], F1, coh, c) for k, c in COSTS.items()}
    for k, c in COSTS.items():
        out["windows"][k] = {w: window_table(runs[k], G[k], c, days, btc, w) for w in WINDOWS}
        a, b = POOLED
        sl = slice(a, b + 1)
        out["pooled"][k] = {v: {"sharpe": rd.sharpe(r[sl]), "annual_simple": float(r[sl].mean() * 52),
                                "after_tax": rd.after_tax_year(float(r[sl].mean()))} for v, (W, r, sw) in runs[k].items()}
        out["pooled"][k]["EW"] = {"sharpe": rd.sharpe(G[k][sl].mean(axis=1)),
                                  "annual_simple": float(G[k][sl].mean(axis=1).mean() * 52)}
        out["pooled"][k]["CASH"] = {"annual_simple": float(G[k][sl, rd.CASH].mean() * 52)}
        for e in rd.EXPERTS:
            out["pooled"][k][f"expert:{e}"] = {"sharpe": rd.sharpe(G[k][sl, rd.EXPERTS.index(e)]),
                                               "annual_simple": float(G[k][sl, rd.EXPERTS.index(e)].mean() * 52)}
    sel, scores, best = selection(runs["2x"], G["2x"])
    out["selected"] = sel
    out["best_static_forward"] = best
    out["selection_scores_sharpe_2x_pooled"] = scores
    # key contrast: best TID against best SM, pooled weeks 26-164 at 2x
    sl = slice(POOLED[0], POOLED[1] + 1)
    bt = rd.select_variant({v: scores[v] for v in ("TID13", "TID26")}, order=("TID13", "TID26"))
    bs = rd.select_variant({v: scores[v] for v in ("SM4", "SM13")}, order=("SM4", "SM13"))
    mm, t = rd.nw_t(runs["2x"][bt][1][sl] - runs["2x"][bs][1][sl])
    out["key_contrast"] = {"best_tid": bt, "best_sm": bs, "sharpe_tid": scores[bt], "sharpe_sm": scores[bs],
                           "mean_week_diff": mm, "annual_diff": 52 * mm, "nw_t": t, "n_weeks": POOLED[1] - POOLED[0] + 1}
    # selected against evaluation's BEST_STATIC at 2x (forecast F994)
    ev = out["windows"]["2x"]["evaluation"]
    out["selected_vs_eval_best_static_2x"] = {"best_static": ev["best_static"],
                                              **ev["variants"][sel]["vs"]["BEST_STATIC"]}
    # +POLICY label (evaluation): R932's T4 policy as a 13th expert, 0 before week 113 (cold start)
    pol = pd.read_csv(POLICY)
    assert len(pol) == r3.N_WEEKS
    out["policy_label"] = {"model_sha256": POLICY_SHA.read_text().split()[0], "rule": "13th expert = R932 T4 weekly "
                           "net at the run's cost (gross 1x for TID), set to 0 before week 113: it enters only in "
                           "evaluation, the window after its training data", "by_cost": {}}
    a, b = WINDOWS["evaluation"]
    esl = slice(a, b + 1)
    for k, col in (("1x", "net_1x"), ("2x", "net_2x"), ("3x", "net_3x")):
        p = pol[col].values.copy()
        p[:a] = 0.0
        pg = pol["gross_1x"].values.copy()
        pg[:a] = 0.0
        G13 = np.column_stack([G[k], p])
        F13 = np.column_stack([F1, pg])
        r13 = rd.run_variants(G13, F13, coh, COSTS[k])
        bse = out["windows"][k]["evaluation"]["best_static"]
        refs = {"BEST_STATIC": G[k][esl, rd.EXPERTS.index(bse)], "CASH": G[k][esl, rd.CASH]}
        tab = {}
        for v, (W, r, sw) in r13.items():
            m = metrics(r[esl], days[esl], btc[esl], refs)
            d, td = rd.nw_t(r[esl] - runs[k][v][1][esl])
            m["vs_without_policy"] = {"mean_week": d, "annual": 52 * d, "nw_t": td}
            m["mean_policy_weight"] = float(np.nanmean(W[esl, 12]))
            tab[v] = m
        tab["POLICY_alone"] = metrics(p[esl], days[esl], btc[esl], refs)
        out["policy_label"]["by_cost"][k] = tab
    out["trials"] = {"gate0_variants_windows_costs": 6 * 3 * 3, "policy_label": 6 * 3, "gmx6_label": 6 * 3,
                     "note": "the GMX-fee label (6 variants x 3 windows) was listed in the PREREG but not counted in "
                             "its 90 planned trials; it is counted here"}
    (RES / "gate0.json").write_text(json.dumps(clean(out), indent=1, sort_keys=True) + "\n")
    rows = []
    for k in COSTS:
        for v, (W, r, sw) in runs[k].items():
            rows.append(pd.DataFrame({"cost": k, "series": v, "week": np.arange(r3.N_WEEKS), "net": r, "switch_cost": sw}))
        rows.append(pd.DataFrame({"cost": k, "series": "EW", "week": np.arange(r3.N_WEEKS), "net": G[k].mean(axis=1),
                                  "switch_cost": 0.0}))
    pd.concat(rows).to_csv(RES / "gate0_weekly.csv", index=False)
    print(f"R933 gate 0: selected {sel} (pooled 2x Sharpe {scores[sel]:.3f}), best static forward {best}; "
          f"key contrast {bt} - {bs}: {52 * mm:+.4f}/yr, NW t {t:.2f}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("gate0",))
    ap.parse_args(argv)
    return cmd_gate0()


if __name__ == "__main__":
    sys.exit(main())
