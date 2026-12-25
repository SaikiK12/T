"""R1407, description after the read (no word changes): part A by month, side, leg, size of the drift and cost, and the hour-by-hour path. usage: python after.py [hourly.pkl]"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import run_fund_weekend as f  # noqa: E402

a, _ = f.load()
rows = []
for n, (u, m) in f.EXACT.items():
    for d in f.FRIDAYS_A:
        ref, enter, leave = f.clock(d)
        w = f.multiple(a[u], m, d)
        p = {(c, k): g(a[c], t) for c in (n, u) for k, g, t in (("0", f.before, ref), ("1", f.before, enter), ("2", f.after, enter), ("3", lambda k, t: f.after(k, t, f.WAIT), leave))}
        if not np.isfinite([*p.values(), w]).all():
            continue
        size = 1 + abs(w)
        fund, share = (1e4 * (p[c, "3"] / p[c, "2"] - 1) for c in (n, u))
        gap = 1e4 * ((p[n, "1"] / p[n, "0"] - 1) - w * (p[u, "1"] / p[u, "0"] - 1)) / size
        cost = 2 * (f.SIDE_A[n] + abs(w) * f.SIDE_A[u]) / size
        rows.append({"day": d.tz_localize(None).normalize(), "set": n, "gap": gap, "cost": cost, "fund": -np.sign(gap) * fund / size, "share": np.sign(gap) * w * share / size, "jump": -np.sign(gap) * 1e4 * ((p[n, "2"] / p[n, "1"] - 1) - w * (p[u, "2"] / p[u, "1"] - 1)) / size})
b = pd.DataFrame(rows)
b["gross"], b["net"] = b.fund + b.share, b.fund + b.share - b.cost
t = b[b.gap.abs() >= 2 * b.cost]


def line(name, x):
    w = x.groupby("day").net.mean()
    print(f"{name:44s} {len(x):3d} trades, {len(w):2d} week-ends: before {x.gross.mean():+6.1f}, after {x.net.mean():+6.1f}; a week-end {w.mean():+6.1f} (t {w.mean() / w.std(ddof=1) * len(w) ** .5 if len(w) > 2 else np.nan:+.1f})")


line("all", t)
for k, x in t.groupby(t.day.dt.to_period("M")):
    line(f"  {k}", x)
line("fund too dear (sold)", t[t.gap > 0])
line("fund too cheap (bought)", t[t.gap < 0])
line("without SOXX's pairs", t[~t.set.isin(["SOXL", "SOXS"])])
line("contracts really traded (MUU MSTU SNXX KORU SOXL SOXS)", t[t.set.isin(["MUU", "MSTU", "SNXX", "KORU", "SOXL", "SOXS"])])
for lo, hi in ((2, 3), (3, 5), (5, 99)):
    line(f"drift {lo} to {hi} times the cost", t[(t.gap.abs() / t.cost >= lo) & (t.gap.abs() / t.cost < hi)])
line("drift under twice the cost (not traded)", b[b.gap.abs() < 2 * b.cost])
print(f"legs, before costs: the fund {t.fund.mean():+.1f}, the share {t.share.mean():+.1f}; already back between the decision and the entry {t.jump.mean():+.1f}")
if len(sys.argv) > 1:                                                       # hourly closes, kept out of the repository
    H = {n: pd.Series(x.close.to_numpy(float), pd.to_datetime(x.time, unit="s", utc=True) + pd.Timedelta("1h"))[lambda s: ~s.index.duplicated()] for n, x in pickle.load(open(sys.argv[1], "rb")).items()}
    hours, path = range(-20, 19), {}
    for _, x in t.iterrows():
        n, (u, _) = x.set, f.EXACT[x.set]
        d = x.day.tz_localize("America/New_York")
        ref, enter, _ = f.clock(d)
        w = f.multiple(a[u], f.EXACT[n][1], d)
        path[(x.day, n)] = [np.sign(x.gap) * 1e4 * ((H[n].get(enter + pd.Timedelta(hours=h), np.nan) / H[n].get(ref, np.nan) - 1) - w * (H[u].get(enter + pd.Timedelta(hours=h), np.nan) / H[u].get(ref, np.nan) - 1)) / (1 + abs(w)) for h in hours]
    m = pd.DataFrame(path, index=[(16 + h) % 24 for h in hours]).T.mean()
    print("mean drift, signed by the decision, by hour of New York from Saturday 20:00 to Monday 10:00:", " ".join(f"{h}h {v:+.0f}" for h, v in m.items()))
