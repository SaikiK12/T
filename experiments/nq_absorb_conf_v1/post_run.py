"""R559 post-run diagnostics, not part of the decision (written after the run, 2026-12-16).

1. Baseline: the frozen wrapper on R558's own week (2026-11-30, already read by R558) must give R558's numbers
   (`experiments/nq_absorb_v1/results/summary.csv:58` and `:74`). A check of the wrapper, not a test of the rule.
2. Per-week dollars on one MNQ, and each week's mean absolute 15-minute move (a volatility proxy), R558's week beside.
usage: python experiments/nq_absorb_conf_v1/post_run.py > experiments/nq_absorb_conf_v1/results/post_run.txt
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("w", ROOT / "scripts" / "run_nq_absorb_weeks.py")
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)
FEE = w.rna.FEE_PTS["MNQ"]

print("== 1. baseline: the wrapper on R558's week 2026-11-30 (R558: 15 min all n 72 net +3.7017; long n 33 +7.2573)")
evs = []
for iid, d in w.load_week("2026-11-30"):
    ev = w.segment_events(d, 10, 99.0)
    ev["week"] = "2026-11-30"
    evs.append(ev)
ev = pd.concat(evs, ignore_index=True)
for h in (1, 5, 15):
    for side in ("all", "long", "short"):
        c = w.measure(ev, h, side)
        print(f"  {h:>2} min {side:<5} n {c['n']:>3} gross {c['gross_bp']:+.4f} net {c['net_bp']:+.4f} "
              f"t {c['net_t']:+.3f} day t {c['net_t_day']:+.3f}")
r558_abs = (ev[ev.ok_15].gross_15 * 1e4 / ev[ev.ok_15].mid_in).abs().mean()

print("\n== 2. R559 primary (W 10 s, 99th pct), 15 min, all, MNQ 1x: by week")
E = ROOT / "experiments" / "nq_absorb_conf_v1" / "results"
p = pd.read_csv(E / "events.csv")
p = p[(p.win_s == 10) & (p.pct == 99.0) & p.ok_15.astype(bool)].copy()
p["gross"] = p.gross_15 * 1e4 / p.mid_in
p["usd"] = (p.touch_15 - FEE) * 2.0                # one MNQ = 2 $ a point
p["day"] = pd.to_datetime(p.entry_ns, utc=True).dt.date
wk = p.groupby("week").agg(n=("gross", "size"), gross_bp=("gross", "mean"), abs_move_bp=("gross", lambda x: x.abs().mean()),
                           usd=("usd", "sum"))
print(wk.round(2).to_string())
print(f"  corr(week gross, week abs move) over 9 weeks: {np.corrcoef(wk.gross_bp, wk.abs_move_bp)[0, 1]:+.2f}")
print(f"  R558's week abs move: {r558_abs:.2f} bp (range of the nine: {wk.abs_move_bp.min():.2f}-{wk.abs_move_bp.max():.2f})")
d = p.groupby("day").usd.sum()
print(f"\n== 3. one MNQ, 15 min: n {len(p)}, $/trade {p.usd.mean():+.2f}, days {len(d)}, $/day {d.mean():+.1f}, "
      f"positive days {(d > 0).mean():.2f}, worst day {d.min():+.1f} ({d.idxmin()}), best day {d.max():+.1f} ({d.idxmax()})")
fee = (FEE * 1e4 / p.mid_in).mean()
cost = ((p.gross_15 - p.touch_15) * 1e4 / p.mid_in).mean() + fee
print(f"   mean entry price {p.mid_in.mean():.1f}; 1x round-trip cost {cost:.3f} bp = fee {fee:.3f} bp (0.603 pt at each "
      f"trade's price) + spread {cost - fee:.3f} bp")
print("   $ per day:", {str(k): round(v, 1) for k, v in d.items()})
