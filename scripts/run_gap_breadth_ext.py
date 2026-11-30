"""R535 gap_breadth_ext_v1: R525's twelve floorless x floor carry books, unchanged, run on to 2026-11-17 (plan Q2).

The question: did the design-gap carry keep paying in the seven weeks after R525's window (2026-10-01..11-16),
before the first sealed forward lane starts (2026-11-19)? Same frozen loader, engine, book, costs and universe as
R525 (`scripts/run_gap_breadth.py`). Binance, Gate and Bitfinex read the extended copies written by
`scripts/fetch_gap_ext.py` (held rows plus the new ones); Kraken, KuCoin, Hyperliquid and Deribit read the held
folders, which already reach 2026-11-17.

- **Reproduction first.** Each pair's daily 1x net on days up to 2026-09-29 must equal R525's saved series
  (`experiments/gap_breadth_v1/results/pair_daily_net_1x.csv`) within 1e-12; the engine closes the book on a window's
  last day, so 2026-09-30 differs by design. On any gap the run writes the gaps and no out-of-sample statistic.
- **Decided window:** 2026-10-01..2026-11-16. 2026-11-17 is the run's last day and carries the engine's forced exit;
  it is reported, not decided.
- **Decided statistic:** the equal-weight portfolio (each day the mean 1x net of the pairs live that day): its mean
  and Newey-West t (lag 10).
- **Verdict:** HOLDS if the mean > 0 and t >= 1.0; FADED if the mean <= 0; WEAK otherwise.

usage: python scripts/run_gap_breadth_ext.py run
"""
import json
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import xfund as v1  # noqa: E402
from lab import xfund_v2 as v2  # noqa: E402
from lab.stats import newey_west_t  # noqa: E402
from scripts import run_carry_v2_audit as loader  # noqa: E402  (frozen R437 loader)
from scripts import run_gap_breadth as g  # noqa: E402  (frozen R525: pair_book, stats, venues, book, costs)
from scripts import run_xfund_bfx as base  # noqa: E402  (frozen R507: check_inputs)

LANE = ROOT / "experiments" / "gap_breadth_ext_v1"
R525_DAILY = ROOT / "experiments" / "gap_breadth_v1" / "results" / "pair_daily_net_1x.csv"
REPRO_LAST = "2026-09-29"
OOS = ("2026-10-01", "2026-11-16")
LAST_DAY = "2026-11-17"
TOL = 1e-12


def reproduction_gaps(nets, ref):
    """Max absolute daily gap per pair on the days both series hold, up to REPRO_LAST."""
    out = {}
    for name, s in nets.items():
        r = ref[name].dropna()[:REPRO_LAST]
        common = s.index.intersection(r.index)
        out[name] = {"days": int(len(common)), "max_gap": float((s[common] - r[common]).abs().max()) if len(common) else None}
    return out


def window_stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 10:
        return {"days": n}
    return {"days": n, "mean_daily_pct": float(x.mean() * 100), "ann_pct": float(x.mean() * 36500),
            "nw_t": float(newey_west_t(x, 10)[2]), "share_pos_days": float((x > 0).mean())}


def verdict(stats_):
    if stats_.get("days", 0) < 10:
        return "UNREADABLE"
    if stats_["ann_pct"] <= 0:
        return "FADED"
    return "HOLDS" if stats_["nw_t"] >= 1.0 else "WEAK"


def portfolio(df):
    return df.mean(axis=1, skipna=True).dropna()


def run(lane=LANE):
    from lab.prereg import verify
    verify(lane / "PREREG.md")
    base.check_inputs(lane / "PREREG.md")
    res = lane / "results"
    if (res / "report.json").exists():
        raise SystemExit("results exist: this lane is read once")
    sp = tomllib.loads((lane / "spec.toml").read_text())
    u = loader.load(sp, v2, set(g.FLOORLESS + g.FLOOR))
    nets = {c: {} for c in g.COSTS}
    for a in g.FLOORLESS:
        for b in g.FLOOR:
            rows, _ = g.pair_book(u, a, b)
            if not len(rows):
                continue
            dates = pd.to_datetime(u.t0 + rows.day * v1.DAY, unit="ms").dt.normalize()
            for c in g.COSTS:
                nets[c][f"{a}+{b}"] = pd.Series(v2.net(rows, g.BOOK[2], c).to_numpy(float), index=dates)
    rep = {"spec_end": sp["end"], "reproduction": reproduction_gaps(nets[g.COSTS[0]], pd.read_csv(
        R525_DAILY, index_col=0, parse_dates=True))}
    bad = {k: v for k, v in rep["reproduction"].items() if v["max_gap"] is None or v["max_gap"] > TOL}
    res.mkdir(parents=True, exist_ok=True)
    if bad or len(rep["reproduction"]) != 12:
        rep["verdict"] = "REPRODUCTION_FAILED"
        (res / "report.json").write_text(json.dumps(rep, indent=1, default=str))
        print(json.dumps(rep, indent=1, default=str))
        return rep
    dfs = {c: pd.concat(nets[c], axis=1, sort=True) for c in g.COSTS}
    lo, hi = OOS
    one = dfs[g.COSTS[0]]
    port = {c: portfolio(dfs[c]) for c in g.COSTS}
    dec = window_stats(port[g.COSTS[0]][lo:hi])
    rep["decided"] = {**dec, "ann_2x_pct": float(port[g.COSTS[1]][lo:hi].mean() * 36500),
                      "ann_3x_pct": float(port[g.COSTS[2]][lo:hi].mean() * 36500),
                      "pairs_live_mean": float(one[lo:hi].notna().sum(axis=1).mean())}
    rep["verdict"] = verdict(dec)
    rep["reported"] = {
        "with_last_day": window_stats(port[g.COSTS[0]][lo:LAST_DAY]),
        "by_month_ann_pct": {str(m): float(x.mean() * 36500)
                             for m, x in port[g.COSTS[0]][lo:hi].groupby(port[g.COSTS[0]][lo:hi].index.to_period("M"))},
        "last_12m_before": window_stats(port[g.COSTS[0]]["2025-10-01":"2026-09-29"]),
        "sleeves": {f: window_stats(portfolio(one[[c for c in one.columns if c.startswith(f + "+")]])[lo:hi])
                    for f in g.FLOORLESS},
        "pairs": {k: {**window_stats(one[k][lo:hi].dropna()),
                      "ann_2x_pct": float(dfs[g.COSTS[1]][k][lo:hi].mean() * 36500),
                      "ann_3x_pct": float(dfs[g.COSTS[2]][k][lo:hi].mean() * 36500)} for k in one.columns},
    }
    one.to_csv(res / "pair_daily_net_1x.csv")
    (res / "report.json").write_text(json.dumps(rep, indent=1, default=str))
    print(json.dumps({"verdict": rep["verdict"], "decided": rep["decided"]}, indent=1, default=str))
    return rep


if __name__ == "__main__":
    if sys.argv[1:] != ["run"]:
        raise SystemExit("usage: python scripts/run_gap_breadth_ext.py run")
    run()
