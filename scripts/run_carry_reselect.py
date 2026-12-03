"""R541 carry_reselect_v1: rung i of docs/methods/carry.md. Choose R275's carry book from past data only, each year,
and measure what the choice keeps out of sample, as set out in experiments/carry_reselect_v1/PREREG.md.

Steps:
1. Replay R275's frozen spec with the engine (`engine/target/release/qx spread`), keeping daily rows for all 560 books.
2. Reproduce R275 on the three sets without a MEXC leg (240 books): each book's own statistics (annual nets, t,
   NW t, halves, recent mean, trades) must match R275's frozen strategies.csv; pass flags are reported.
3. Walk-forward: at 2023-01-01, 2024-01-01, 2025-01-01 and 2026-01-01, rank the books with at least 180 days of history
   by their trailing Newey-West t (lag 20) at 2x cost over all their rows up to the decision date, and hold the best
   book (pick1), the best ten at equal weight (top10) and all eligible books at equal weight (ew) to the next date
   (the last to 2026-10-01).
4. Decide T1 (the pick pays, every hold year) and the selection verdict (pick1 or top10 against ew, 2024-2026 only, one
   universe of 240 books); report the realized shrink, empirical-Bayes predictions, a random-pick placebo, the 3x
   line, the iid-t ranking and CSCV's PBO.

usage: python scripts/run_carry_reselect.py [--skip-engine]
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab.inference import cscv_pbo, eb_shrink  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402
from scripts.run_clockflow import check_inputs  # noqa: E402

LANE = ROOT / "experiments" / "carry_reselect_v1"
ENGINE_OUT = LANE / "cache" / "engine"
R275 = ROOT / "experiments" / "xfund_v1" / "results" / "strategies.csv"
COST_M = 2                      # cost multiple for the decision: 14 bp per leg-side
COST_M_REPORT = 3               # reported: 21 bp per leg-side
DATES = ["2023-01-01", "2024-01-01", "2025-01-01", "2026-01-01"]
END = "2026-10-01"              # the last row's label (the interval ending 2026-10-01 00:00 UTC)
SEL_FROM = "2024-01-01"         # the selection trials read hold rows after this date: one universe (240 books)
MIN_HIST = 180                  # days of history a book needs at a decision date
TOPK = 10
NW_LAG = 20                     # about the top books' holding period (15-20 days)
T1_BAR = 2.0                    # one-sided p about 0.023
T2_BAR = 2.24                   # one-sided p about 0.0125 each; four one-sided selection tests, family alpha <= 0.05
N_BLOCKS = 16
N_RANDOM = 500
SEED = 541
REPRO_TOL = {"ann_1x_pct": 0.01, "ann_2x_pct": 0.01, "t_1x": 0.01, "t_nw_1x": 0.01, "half1_bp": 0.01,
             "half2_bp": 0.01, "recent_bp": 0.01, "trades": 0}
# The venue sets whose data in this checkout reproduce R275 (no MEXC leg). The MEXC history was refetched after R275
# and its API no longer serves the early months, so the four sets with a MEXC leg are left out (PREREG, "Universe").
KEEP_SETS = ("binance+gate", "binance+hyperliquid", "gate+hyperliquid")


def run_engine():
    env = dict(os.environ, QX_DATA="data")
    subprocess.run([str(ROOT / "engine/target/release/qx"), "spread", str(LANE / "spec.toml")], cwd=ROOT, env=env,
                   check=True)


def reproduce(new, old, sets=KEEP_SETS):
    """Compare the replay's strategies table with R275's frozen one on the kept sets.
    Returns (ok, max differences, pass mismatches)."""
    a = new[new["set"].isin(sets)].set_index("label")
    b = old[old["set"].isin(sets)].set_index("label")
    if set(a.index) != set(b.index):
        return False, {"labels": len(set(a.index) ^ set(b.index))}, -1
    a = a.loc[b.index]
    diffs = {c: float(np.nanmax(np.abs(a[c].astype(float).values - b[c].astype(float).values))) for c in REPRO_TOL}
    # pass flags are reported, not required: R275's reality check takes the max t over the whole family, MEXC books
    # included, so a kept book's p_rc can move while every one of its own statistics is equal
    pass_mis = int((a["pass"].astype(str).str.lower() != b["pass"].astype(str).str.lower()).sum())
    ok = all(diffs[c] <= REPRO_TOL[c] for c in REPRO_TOL)
    return ok, diffs, pass_mis


def load_net(daily_csv, labels, m=COST_M):
    """Daily net per kept book at cost multiple m: rows are interval-end dates (YYYY-MM-DD), columns are books.
    The engine writes a row for every day of a book's window (a day with no position is 0.0), so a book is NaN only
    before its window starts; check_window() asserts it."""
    d = pd.read_csv(daily_csv, usecols=["strategy", "date", "cost_multiple", "net"])
    d = d[(d.cost_multiple == m) & d.strategy.isin(set(labels))]
    return d.pivot(index="date", columns="strategy", values="net").sort_index()


def check_window(net):
    """Raise if any book has a NaN after its first row (the engine's convention is 0.0 on flat days)."""
    for c in net.columns:
        x = net[c]
        first = x.first_valid_index()
        if first is not None and x.loc[first:].isna().any():
            raise ValueError(f"{c}: NaN inside its window")


def nw(x, lag=None):
    n, mu, t = newey_west_t(np.asarray(x, dtype=float), NW_LAG if lag is None else lag)
    return n, mu, t


def trailing_t(x, min_hist=MIN_HIST, kind="nw"):
    """t of the mean over the book's rows (its window); NaN below min_hist rows or with no variance.
    kind "nw": Newey-West with NW_LAG (the decided selection statistic); kind "iid": mean / (sd / sqrt(n))."""
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    n = len(x)
    if n < min_hist or not x.std(ddof=1) > 0:
        return float("nan")
    if kind == "iid":
        return float(x.mean() / (x.std(ddof=1) / np.sqrt(n)))
    t = nw(x)[2]
    return float(t) if np.isfinite(t) else float("nan")


def rank_books(past, min_hist=MIN_HIST, kind="nw"):
    """Eligible books ranked by trailing t, best first; ties broken by label."""
    t = pd.Series({c: trailing_t(past[c].values, min_hist, kind) for c in past.columns}, dtype=float).dropna()
    order = sorted(t.index, key=lambda c: (-t[c], c))
    return t, order


def walk_forward(net, dates=DATES, end=END, min_hist=MIN_HIST, topk=TOPK, kind="nw", net_eval=None, rng=None,
                 n_random=0):
    """One record per decision date, and the out-of-sample daily series of pick1, top10 and ew.
    net_eval (default net) is the matrix the hold periods are read from, so picks made at 2x can be read at 3x.
    With n_random > 0, also the out-of-sample series of n_random uniformly random eligible picks (a placebo)."""
    net_eval = net if net_eval is None else net_eval
    recs, series = [], {"pick1": [], "top10": [], "ew": [], "date": []}
    rand = [[] for _ in range(n_random)]
    bounds = list(dates) + [end]
    for k, D in enumerate(dates):
        past = net[net.index <= D]
        hold = net_eval[(net_eval.index > D) & (net_eval.index <= bounds[k + 1])]
        t, order = rank_books(past, min_hist, kind)
        if not order:
            continue
        p1, top = order[0], order[:topk]
        elig = list(t.index)
        h_p1 = hold[p1].fillna(0.0).values
        h_top = hold[top].fillna(0.0).mean(axis=1).values
        h_ew = hold[elig].fillna(0.0).mean(axis=1).values
        for r in range(n_random):
            rand[r].extend(hold[elig[rng.integers(len(elig))]].fillna(0.0).values)
        # empirical-Bayes posterior (normal prior: the James-Stein form) of every eligible book's daily mean
        m = past[elig].mean()
        se = []
        for c in elig:
            _, mu, tc = nw(past[c].dropna().values)
            se.append(abs(mu / tc) if np.isfinite(tc) and tc != 0 else np.nan)
        se = np.asarray(se)
        okse = np.isfinite(se)
        post = pd.Series(np.nan, index=elig)
        mu0 = tau2 = float("nan")
        if okse.sum() >= 3:
            pv, _, mu0, tau2 = eb_shrink(m.values[okse], se[okse])
            post[np.array(elig)[okse]] = pv
        oos_means = hold[elig].fillna(0.0).mean()
        recs.append({
            "date": D, "hold_to": bounds[k + 1], "hold_days": int(len(hold)), "eligible": len(elig), "pick1": p1,
            "top10": list(top), "pick1_trailing_t": float(t[p1]),
            "is_ann_pick1_pct": float(past[p1].mean() * 365 * 100),
            "oos_ann_pick1_pct": float(h_p1.mean() * 365 * 100),
            "oos_ann_top10_pct": float(h_top.mean() * 365 * 100),
            "oos_ann_ew_pct": float(h_ew.mean() * 365 * 100),
            "is_ann_top10_pct": float(past[top].mean().mean() * 365 * 100),
            "is_ann_ew_pct": float(past[elig].mean().mean() * 365 * 100),
            "eb_pred_ann_pick1_pct": float(post[p1] * 365 * 100) if np.isfinite(post[p1]) else float("nan"),
            "eb_mu0_ann_pct": float(mu0 * 365 * 100), "eb_tau_ann_pct": float(np.sqrt(tau2) * 365 * 100),
            "pick1_oos_rank_pct": float((oos_means < oos_means[p1]).mean() * 100),
            "pick1_oos_t_nw": nw(h_p1)[2],
        })
        series["pick1"].extend(h_p1)
        series["top10"].extend(h_top)
        series["ew"].extend(h_ew)
        series["date"].extend(hold.index)
    out = {k: np.asarray(v) for k, v in series.items()}
    if n_random:
        out["random"] = np.asarray(rand)
    return recs, out


def window(s, start):
    k = np.asarray(s["date"]) > start
    return {c: (v[k] if c != "random" else v[:, k]) for c, v in s.items()}


def decide(s, sel_from=SEL_FROM):
    """T1 on every hold year: the pick pays. T2/T2b on hold rows after sel_from (one universe of books): choosing
    beats ew (ADDS) or loses to it (HURTS), whatever T1 says. Returns (t1 word, selection word, t values)."""
    t1 = nw(s["pick1"])
    w = window(s, sel_from)
    t2 = nw(w["pick1"] - w["ew"])
    t2b = nw(w["top10"] - w["ew"])
    T1 = bool(np.isfinite(t1[2]) and t1[2] >= T1_BAR and t1[1] > 0)
    adds = bool((np.isfinite(t2[2]) and t2[2] >= T2_BAR) or (np.isfinite(t2b[2]) and t2b[2] >= T2_BAR))
    hurts = bool((np.isfinite(t2[2]) and t2[2] <= -T2_BAR) or (np.isfinite(t2b[2]) and t2b[2] <= -T2_BAR))
    sel = ("SELECTION_MIXED" if adds and hurts else "SELECTION_ADDS" if adds else "SELECTION_HURTS" if hurts
           else "SELECTION_NEUTRAL")
    return ("PICK_PAYS" if T1 else "PICK_FAILS"), sel, {
        "t_pick1": t1[2], "mean_pick1": t1[1], "t_pick1_minus_ew": t2[2], "t_top10_minus_ew": t2b[2],
        "days_t1": t1[0], "days_selection": t2[0]}


def realized_shrink(recs):
    """Pooled out-of-sample annual net of pick1 over its day-weighted in-sample annual net at selection."""
    w = np.array([r["hold_days"] for r in recs], dtype=float)
    oos = np.array([r["oos_ann_pick1_pct"] for r in recs])
    isa = np.array([r["is_ann_pick1_pct"] for r in recs])
    return float((w * oos).sum() / (w * isa).sum())


def predictor_errors(recs):
    """Mean absolute error (annual %, day-weighted) of three predictions of pick1's out-of-sample net."""
    w = np.array([r["hold_days"] for r in recs], dtype=float)
    real = np.array([r["oos_ann_pick1_pct"] for r in recs])
    preds = {"in_sample": np.array([r["is_ann_pick1_pct"] for r in recs]),
             "half": 0.5 * np.array([r["is_ann_pick1_pct"] for r in recs]),
             "eb_posterior": np.array([r["eb_pred_ann_pick1_pct"] for r in recs])}
    return {k: float((w * np.abs(v - real)).sum() / w.sum()) for k, v in preds.items()}


def placebo(s, sel_from=SEL_FROM):
    """Where pick1 and top10 sit among the random picks: the share of random picks whose pooled mean is at or above
    each, over every hold year and over the selection window."""
    out = {}
    for name, w in (("all_years", s), ("selection_window", window(s, sel_from))):
        r = w["random"].mean(axis=1)
        out[name] = {"random_mean_ann_pct_p5_p50_p95": [float(np.percentile(r, q) * 365 * 100) for q in (5, 50, 95)],
                     "share_random_ge_pick1": float((r >= w["pick1"].mean()).mean()),
                     "share_random_ge_top10": float((r >= w["top10"].mean()).mean())}
    return out


def cscv(net, n_blocks=N_BLOCKS, started_before=None):
    """CSCV probability of backtest overfitting (it ranks by in-sample Sharpe) on the days where every chosen book has
    a row. With started_before, only the books whose first row is dated before it."""
    cols = list(net.columns)
    if started_before is not None:
        first = {c: net[c].first_valid_index() for c in net.columns}
        cols = [c for c in net.columns if first[c] is not None and first[c] < started_before]
    common = net[cols].dropna(how="any")
    pbo = cscv_pbo(common.values, n_blocks=n_blocks)
    return {"pbo": float(pbo["pbo"]), "days": int(len(common)), "books": int(common.shape[1]),
            "from": str(common.index[0]), "to": str(common.index[-1])}


def by_year(s):
    out = {}
    dates = pd.to_datetime(pd.Series(s["date"]))
    for y in sorted(dates.dt.year.unique()):
        k = (dates.dt.year == y).values
        row = {c: {"ann_pct": float(s[c][k].mean() * 365 * 100), "t_nw": nw(s[c][k])[2]}
               for c in ("pick1", "top10", "ew")}
        for a in ("pick1", "top10"):
            d = s[a][k] - s["ew"][k]
            row[f"{a}_minus_ew"] = {"ann_pct": float(d.mean() * 365 * 100), "t_nw": nw(d)[2]}
        out[int(y)] = row
    return out


def pooled(s):
    out = {}
    for c in ("pick1", "top10", "ew"):
        n, mu, t = nw(s[c])
        out[c] = {"n": n, "ann_pct": mu * 365 * 100, "t_nw": t,
                  "t_nw_lag10": nw(s[c], 10)[2], "t_nw_lag40": nw(s[c], 40)[2]}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-engine", action="store_true", help="reuse cache/engine (only after a full run)")
    a = ap.parse_args(argv)
    prereg.verify(LANE / "PREREG.md")
    shas = check_inputs(LANE / "PREREG.md")
    print(f"inputs: {len(shas)} matched")
    if not a.skip_engine:
        run_engine()
    old = pd.read_csv(R275)
    ok, diffs, pass_mis = reproduce(pd.read_csv(ENGINE_OUT / "strategies.csv"), old)
    print(f"reproduction of R275 (240 books): ok={ok} max diffs={diffs} pass flags differing={pass_mis}")
    out = {"reproduction": {"ok": ok, "max_diffs": diffs, "pass_flags_differing": pass_mis}}
    if not ok:
        out["verdict"] = "NO_REPRO"
    else:
        labels = old.loc[old["set"].isin(KEEP_SETS), "label"]
        net = load_net(ENGINE_OUT / "daily.csv", labels)
        net3 = load_net(ENGINE_OUT / "daily.csv", labels, COST_M_REPORT)
        check_window(net)
        check_window(net3)
        recs, s = walk_forward(net, rng=np.random.default_rng(SEED), n_random=N_RANDOM)
        t1_word, sel_word, tests = decide(s)
        _, s3 = walk_forward(net, net_eval=net3)
        recs_iid, s_iid = walk_forward(net, kind="iid")
        out.update({
            "verdict": f"{t1_word} / {sel_word}", "t1": t1_word, "selection": sel_word, "tests": tests,
            "pooled_2x": pooled(s), "pooled_3x": pooled(s3),
            "selection_window_2x": pooled(window(s, SEL_FROM)),
            "decisions": recs, "realized_shrink_pick1": realized_shrink(recs),
            "predictor_mae_ann_pct": predictor_errors(recs), "by_year": by_year(s), "placebo": placebo(s),
            "iid_ranking": {"picks": [r["pick1"] for r in recs_iid], "verdict": " / ".join(decide(s_iid)[:2]),
                            "pooled_2x": pooled(s_iid), "realized_shrink_pick1": realized_shrink(recs_iid)},
            "cscv": cscv(net), "cscv_bg_2021": cscv(net, started_before="2022-01-01"), "books": int(net.shape[1])})
        for r in recs:
            print(f"{r['date']}: eligible {r['eligible']}, pick1 {r['pick1']} (NW t {r['pick1_trailing_t']:.2f}); "
                  f"IS {r['is_ann_pick1_pct']:+.2f}%/yr -> OOS {r['oos_ann_pick1_pct']:+.2f}; top10 "
                  f"{r['oos_ann_top10_pct']:+.2f}; ew {r['oos_ann_ew_pct']:+.2f}; EB pred "
                  f"{r['eb_pred_ann_pick1_pct']:+.2f}; rank {r['pick1_oos_rank_pct']:.0f}%")
        print(f"verdict {out['verdict']}; {tests}; shrink {out['realized_shrink_pick1']:.3f}; "
              f"PBO {out['cscv']['pbo']:.3f} (240 books), {out['cscv_bg_2021']['pbo']:.3f} (binance+gate, from 2021)")
    res = LANE / "results"
    res.mkdir(exist_ok=True)
    (res / "summary.json").write_text(json.dumps(out, indent=2, default=float) + "\n")
    return out


if __name__ == "__main__":
    main()
