"""R558 post-run diagnostics (not part of the frozen decision): by day and side, the week's drift, day-blocked sign
flips, trimmed means, the spread paid, trades per minute, and the yield line. Reads results/events.csv and the raw
tbbo file through the runner's loader. usage: python experiments/nq_absorb_v1/post_run.py"""
import importlib.util
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rna", HERE.parent.parent / "scripts" / "run_nq_absorb.py")
rna = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rna)
FEE, USD_PER_PT = rna.FEE_PTS["MNQ"], 2.0

ev = pd.read_csv(HERE / "results" / "events.csv")
p = ev[(ev.win_s == rna.PRIMARY[0]) & (ev.pct == rna.PRIMARY[1]) & ev.ok_15].copy()
p["day"] = pd.to_datetime(p.entry_ns, utc=True).dt.date
bp = 1e4 / p.mid_in
p["gross"], p["net"], p["move"] = p.gross_15 * bp, (p.touch_15 - FEE) * bp, p.gross_15 * bp * p.dirn
p["usd"] = (p.touch_15 - FEE) * USD_PER_PT

print("== 15 min by day (MNQ 1x)")
t = p.groupby("day").agg(n=("net", "size"), gross=("gross", "mean"), net=("net", "mean"), net_sum=("net", "sum"),
                         usd=("usd", "sum"))
print(t.round(2).to_string())
print("best day's share of the net sum:", round(t.net_sum.max() / p.net.sum(), 3), "| positive days:",
      int((t.net_sum > 0).sum()), "of", len(t))
print(p.groupby(["day", "dirn"]).move.agg(["size", "mean"]).round(2).to_string())
print("longs on 12-04:", int(((p.dirn == 1) & (p.day == pd.Timestamp("2026-12-04").date())).sum()), "of",
      int((p.dirn == 1).sum()))


def day_blocked_flip(x, day):
    """Exact sign flips of whole days: one- and two-sided p of the mean."""
    days = sorted(set(day))
    obs, ge, ab = x.mean(), 0, 0
    for signs in itertools.product((-1.0, 1.0), repeat=len(days)):
        m = np.mean(x * np.array([dict(zip(days, signs))[d] for d in day]))
        ge += m >= obs - 1e-12
        ab += abs(m) >= abs(obs) - 1e-12
    k = 2 ** len(days)
    return ge / k, ab / k


x, day = p.gross.values, p.day.values
print("\n== gross 15 min: iid sign-flip (one-sided) from summary; day-blocked exact (one, two-sided):",
      day_blocked_flip(x, day))
print("day-clustered t: gross", round(x.mean() / rna.day_se(x, day), 2), "net",
      round(p.net.mean() / rna.day_se(p.net.values, day), 2))
s = np.sort(x)
k = int(0.1 * len(s))
print("median", round(np.median(x), 2), "| 10% trimmed per tail (", k, "each )", round(s[k:len(s) - k].mean(), 2),
      "| without top 3", round(s[:-3].mean(), 2), "| top 3", np.round(s[-3:][::-1], 1))
spr = p.gross_15 - p.touch_15
print("spread paid per round trip, points: min", spr.min(), "max", spr.max(), "median", spr.median(),
      "| count < 0.25:", int((spr < 0.25).sum()))

print("\n== raw tape: drift, open-to-close, trades per minute")
d = rna.load()
d["mid"] = (d.bid_px_00 + d.ask_px_00) / 2
ti = pd.to_datetime(d.ns, utc=True)
g = pd.Series(d.mid.values, index=ti).resample("1min").last().dropna()
g = g[g.index >= rna.WARMUP]
r15 = (g.shift(-15) / g - 1).dropna() * 1e4
r15 = r15[(r15.index + pd.Timedelta(minutes=15)).isin(g.index)]
drift = r15.groupby(r15.index.date).mean()
print("mean 15-min move by day (bp):", drift.round(2).to_dict(), "| week", round(r15.mean(), 2))
p["resid"] = p.dirn * (p.move - p.day.map(drift))
print("drift-adjusted gross: mean", round(p.resid.mean(), 2), "iid t", round(p.resid.mean() / (p.resid.std(ddof=1)
      / np.sqrt(len(p))), 2), "day-clustered t", round(p.resid.mean() / rna.day_se(p.resid.values, day), 2))
oc = g.groupby(g.index.date).agg(["first", "last"])
print("NQ mid from 12:00 UTC on 11-30, first to last minute by day (points):", (oc["last"] - oc["first"]).round(1).to_dict())
h = ti.dt.hour * 60 + ti.dt.minute
rth = (h >= 14 * 60 + 30) & (h < 21 * 60)
print("trades per minute in RTH:", round(rth.sum() / (5 * 390), 0), "| 30 trades take about",
      round(30 / (rth.sum() / (5 * 390)) * 60, 1), "s in RTH")
