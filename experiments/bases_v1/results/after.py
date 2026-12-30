"""After the read, no word: at an equal own record, what do the other bases add (outside America)? And B inside the families. usage: python experiments/bases_v1/results/after.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_bases as B  # noqa: E402
import run_world_rules as W  # noqa: E402

t = W.load(ROOT / "data/jkp_202612"); d = pd.concat([c for p in t if p != W.HOME for y in B.YEARS if (c := B.cell(p, t, y * 12)) is not None])
d["others"] = (d[["before", "elsewhere"]] >= 2).sum(axis=1); d["record"] = pd.cut(d.own, [-99, 0, 1, 2, 3, 99], labels=["under 0", "0-1", "1-2", "2-3", "3 or more"])
g = d.groupby(["record", "others"], observed=True).agg(cases=("win", "size"), won=("win", "mean"), sharpe=("after", "mean")).round(2); print(g.unstack().to_string())
r = d[d.own >= 2].groupby(["start", "others"]).after.mean().unstack(); q = (r[2] - r[0]).dropna(); print(f"own t of 2 or more: two other bases less none, yearly Sharpe afterwards {q.mean():+.2f}, t over {len(q)} starts {q.mean() / q.std() * len(q) ** .5:+.1f}")
q = (r[1] - r[0]).dropna(); print(f"one other base less none {q.mean():+.2f}, t {q.mean() / q.std() * len(q) ** .5:+.1f}")
X = d[["own", "before", "elsewhere"]].fillna(0).clip(-6, 6); co = []
for s, k in d.reset_index(drop=True).groupby("start"):
    x = np.c_[np.ones(len(k)), X.reset_index(drop=True).loc[k.index]]; co.append(np.linalg.lstsq(x, k.after, rcond=None)[0][1:])
co = np.array(co); print("Sharpe afterwards per point of t, together:", dict(zip(X.columns, co.mean(0).round(3))), "t over starts", dict(zip(X.columns, (co.mean(0) / co.std(0, ddof=1) * len(co) ** .5).round(1))))
_, _, _, o = B.ours(n=50); o["family"] = o.group.str.split().str[0]; z = o.groupby("family")[["count", "t"]].rank(pct=True); n = o.groupby("family").t.transform("size") >= 6
print("our tests, rank link of count and t inside the families of six or more:", round(float(np.corrcoef(z[n]["count"], z[n].t)[0, 1]), 2), "on", int(n.sum())); print(o.groupby("family").agg(tests=("t", "size"), count=("count", "mean"), won=("won", "mean")).round(2).to_string())
p = B.curve(o["count"], o.won)(o["count"]); print(f"Brier on the same tests (in sample): curve {np.mean((p - o.won) ** 2):.3f}, plain share {np.mean((o.won.mean() - o.won) ** 2):.3f}")
