"""gex_close_v1 (R539): does the S&P 500 close continue the day's move when dealers are short gamma, measured with
SqueezeMetrics' own GEX (the original quantity, on its own market)? M451, rung d of docs/methods/gex.md. As set out
in experiments/gex_close_v1/PREREG.md.

Baltussen, Da, Lammers and Martens (JFE 2021, Table 7; research/intake/idea_wave8_20261112.md:56-63): on S&P 500
futures, the last half hour's return on the rest of the day has slope 6.63 (t 4.78) when the previous day's net gamma
exposure is negative, and 0.82 (t 1.03) when it is positive. Short-gamma dealers must buy late after a rise and sell
after a fall. R528 found the unconditional version NULL on ES (2018-2026); the gamma split was never computed, because
M451 was written before the lab held SqueezeMetrics' GEX.

Per New York trading day d (R528's loader and filters, scripts/run_closing_momentum.py, unchanged):
  x = ln(C15 / C16_prev)   the day's move to 15:00 New York (percent)
  y = ln(C16 / C15)        the last hour (bp)
  neg = SqueezeMetrics GEX of the previous trading day < 0 (data/squeezemetrics; published after each close)
Windows: replication 2011-05-03..2020-05-29 (inside Baltussen's sample; a baseline, decides nothing) and
post-publication 2020-06-01..2026-11-06 (decides).
usage: python scripts/run_gex_close.py --run
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import prereg  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402
from scripts import run_closing_momentum as CM  # noqa: E402
from scripts.run_clockflow import check_inputs  # noqa: E402

LANE = ROOT / "experiments" / "gex_close_v1"
GEX = ROOT / "data" / "squeezemetrics" / "DIX_20261106.csv"
REPL = ("2011-05-03", "2020-06-01")
POST = ("2020-06-01", "2026-11-07")
COSTS = CM.COSTS                           # 1/2/3 bp round trip on notional (MES), R528's
LAG = 5
T_MECH = 2.0
T_MONEY = CM.T_MIN                         # 2.8


def gex_prev(path=GEX):
    """Previous trading day's GEX for each SqueezeMetrics date (index: date)."""
    g = pd.read_csv(path, parse_dates=["date"]).sort_values("date")
    return pd.Series(g.gex.shift(1).to_numpy(), index=pd.DatetimeIndex(g.date))


def days(wide, gp):
    """One row per scored day: x (percent), y (bp), the rule's net at each cost, gex_prev and neg."""
    t = CM.trades(wide, COSTS[0])
    w = wide.copy()
    w.index = pd.DatetimeIndex(pd.to_datetime(w.index.astype(str)))
    x = np.log(w.close15 / w.close16.shift(1)).reindex(t.index) * 100
    d = pd.DataFrame({"x": x, "y": t.target * 1e4, "s": t.sB})
    d["gex_prev"] = gp.reindex(d.index)
    d = d.dropna(subset=["gex_prev"])
    d["neg"] = d.gex_prev < 0
    for c in COSTS:
        d[f"net{round(c * 1e4)}"] = d.s * d.y - c * 1e4 * (d.s != 0)
    return d


def nw_ols(y, x, lag=LAG):
    """Slope of y on x with an intercept; Newey-West t on the slope; Pearson correlation and its Fisher 95% interval."""
    y, x = np.asarray(y, float), np.asarray(x, float)
    X = np.column_stack([np.ones(len(x)), x])
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    u = y - X @ b
    g = X * u[:, None]
    S = g.T @ g
    for k in range(1, lag + 1):
        G = g[k:].T @ g[:-k]
        S += (1 - k / (lag + 1)) * (G + G.T)
    V = XtXi @ S @ XtXi
    r = float(np.corrcoef(x, y)[0, 1])
    z, se = math.atanh(r), 1 / math.sqrt(len(x) - 3)
    return {"n": int(len(x)), "slope": float(b[1]), "t": float(b[1] / math.sqrt(V[1, 1])), "corr": r,
            "corr_lo": math.tanh(z - 1.96 * se), "corr_hi": math.tanh(z + 1.96 * se)}


def window(d, a, b):
    return d[(d.index >= pd.Timestamp(a)) & (d.index < pd.Timestamp(b))]


def money(d):
    """The rule on neg days: hold sign(x) from 15:00 to 16:00. Mean, NW t, halves and by year at each cost."""
    out = {}
    for c in COSTS:
        k = f"net{round(c * 1e4)}"
        s = d[k].to_numpy()
        n, mu, t = newey_west_t(s, LAG)
        out[k] = {"n": int(n), "mean_bp": float(mu), "nw_t": float(t)}
    h = len(d) // 2
    out["halves_1bp"] = [float(d.net1.iloc[:h].mean()), float(d.net1.iloc[h:].mean())]
    out["by_year_1bp"] = {int(y): {"n": int(len(g)), "sum_bp": float(g.net1.sum()), "mean_bp": float(g.net1.mean())}
                          for y, g in d.groupby(d.index.year)}
    tot = float(d.net1.sum())
    best = max(out["by_year_1bp"].items(), key=lambda kv: kv[1]["sum_bp"])
    out["best_year"] = {"year": best[0], "share_of_total": best[1]["sum_bp"] / tot if tot else float("nan")}
    return out


def decide(post_neg, post_pos, repl_neg, mon):
    t1 = "NULL"
    if post_neg["t"] >= T_MECH and post_neg["slope"] > post_pos["slope"]:
        t1 = "CONFIRMED"
    elif post_neg["t"] <= -T_MECH:
        t1 = "REVERSED"
    t2 = "PASS" if (mon["net1"]["nw_t"] >= T_MONEY and mon["net2"]["mean_bp"] > 0 and min(mon["halves_1bp"]) > 0) \
        else "FAIL"
    if repl_neg["corr"] <= 0:
        t1m = "NO_BASELINE"
    elif post_neg["corr_hi"] < 0.5 * repl_neg["corr"]:
        t1m = "DECAYED"
    elif post_neg["corr_lo"] > 0.5 * repl_neg["corr"]:
        t1m = "HOLDS"
    else:
        t1m = "UNDECIDED"
    return {"T1": t1, "T2": t2, "T1m": t1m}


def report(d):
    rep = {}
    for name, (a, b) in (("replication", REPL), ("post", POST)):
        w = window(d, a, b)
        rep[name] = {"neg": nw_ols(w[w.neg].y, w[w.neg].x), "pos": nw_ols(w[~w.neg].y, w[~w.neg].x),
                     "all": nw_ols(w.y, w.x), "money_neg": money(w[w.neg])}
        q = w.gex_prev.quantile(0.1)
        lo = w[w.gex_prev <= q]
        rep[name]["bottom_decile_gex"] = nw_ols(lo.y, lo.x)
    p = rep["post"]
    rep["verdict"] = decide(p["neg"], p["pos"], rep["replication"]["neg"], p["money_neg"])
    rep["replication_reproduced"] = bool(rep["replication"]["neg"]["t"] >= T_MECH
                                         and rep["replication"]["neg"]["slope"] > rep["replication"]["pos"]["slope"])
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if not a.run:
        ap.error("use --run")
    prereg.verify(LANE / "PREREG.md")
    shas = check_inputs(LANE / "PREREG.md")
    print(f"inputs: {len(shas)} matched")
    res = LANE / "results"
    if (res / "report.json").exists():
        raise SystemExit("results exist: this lane is read once")
    d = days(CM.closes(CM.load()), gex_prev())
    rep = report(d)
    res.mkdir(parents=True, exist_ok=True)
    d.to_csv(res / "days.csv")
    (res / "report.json").write_text(json.dumps(rep, indent=1, default=float))
    for name in ("replication", "post"):
        r = rep[name]
        print(f"{name}: neg slope {r['neg']['slope']:+.2f} (t {r['neg']['t']:+.2f}, corr {r['neg']['corr']:+.3f} "
              f"[{r['neg']['corr_lo']:+.3f}, {r['neg']['corr_hi']:+.3f}], n {r['neg']['n']}) | pos slope "
              f"{r['pos']['slope']:+.2f} (t {r['pos']['t']:+.2f}, n {r['pos']['n']}) | all {r['all']['slope']:+.2f} "
              f"(t {r['all']['t']:+.2f})")
        m = r["money_neg"]
        print(f"   rule on neg days: 1bp {m['net1']['mean_bp']:+.2f} bp (t {m['net1']['nw_t']:+.2f}, n {m['net1']['n']}),"
              f" 2bp {m['net2']['mean_bp']:+.2f}, 3bp {m['net3']['mean_bp']:+.2f}; halves {m['halves_1bp']};"
              f" best year {m['best_year']}")
        print("   by year:", {y: (v['n'], round(v['mean_bp'], 1)) for y, v in m["by_year_1bp"].items()})
    print("replication reproduced:", rep["replication_reproduced"], "| verdict:", rep["verdict"])


if __name__ == "__main__":
    main()
