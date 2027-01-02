"""SHIELD2's pilot on spent days: the two-sided robot of twoside.py on the contracts that kept more than 4 bp in the seven days before (1,000 capped dollars a day or more), against the rest. python experiments/maker_shield_v1/results/group_robot.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_maker_shield as m  # noqa: E402

c = m.cells(m.load(m.PILOT, list(m.waves().coin)).dropna(subset=["keep5"])); q = pd.read_parquet(R / "data/kraken_makers_marks/_twoside.parquet"); days = list(m.PILOT); o = []
for i in range(7, len(days)):
    p = c[c.day.isin(days[i - 7:i])].assign(v=lambda x: x.keep5 * x.w).groupby("coin")[["v", "w"]].sum(); good = set(p.index[(p.v / p.w > 4) & (p.w / 7 >= 1000)]); past = q[q.day.isin(days[i - 7:i]) & q.coin.isin(good)].groupby("k").gain.sum(); best = past.idxmax(); x = q[(q.day == days[i])]; g = x[x.coin.isin(good)]
    o.append(dict(day=days[i], contracts=len(good), k=best, chosen=g[g.k == best].gain.sum(), **{f"group {k}": g[g.k == k].gain.sum() for k in (10, 20, 40, 80, 120)}, **{f"rest {k}": x[~x.coin.isin(good) & (x.k == k)].gain.sum() for k in (40, 120)}, turn=g[g.k == best].turn.sum()))
z = pd.DataFrame(o); print(z.round(0).to_string(index=False)); v = z.drop(columns=["day", "contracts", "k", "turn"]); print("dollars a day and t"); print(pd.DataFrame({"mean": v.mean(), "t": v.mean() / v.std() * len(v) ** .5}).round(2).T.to_string())
