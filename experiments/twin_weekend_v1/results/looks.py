"""The looks at the summer that wrote the rule: the return by four-hour step of the week-end, and the same fade of a gap opened in the week. usage: python experiments/twin_weekend_v1/results/looks.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import run_twin_weekend as R  # noqa: E402

for name, (_, coins, share, sign, *_) in {**R.PAIRS, "gold / silver": ("xyz", ("GOLD", "SILVER"), (.67, .33), 1)}.items():
    d = [R.table("xyz", c).assign(t=lambda x: pd.to_datetime(x.t, unit="ms")).set_index("t").loc["2026-04-17":"2026-09-28"] for c in coins]
    c, o = (1e4 * (share[0] * np.log(d[0][k]) - sign * share[1] * np.log(d[1][k])) for k in "co")
    steps = []
    for h in range(4, 61, 4):
        x, z = [], []
        for f in R.SUMMER:
            sat, e = f + pd.Timedelta(days=1), f + pd.Timedelta(days=1, hours=h)
            if {sat - pd.Timedelta(hours=4), e - pd.Timedelta(hours=4), e} <= set(c.index):
                x.append(c[e - pd.Timedelta(hours=4)] - c[sat - pd.Timedelta(hours=4)])
                z.append(c[e] - o[e])
        steps.append(f"{('Sat', 'Sun', 'Mon')[h // 24]} {h % 24:02d}h {np.mean(-np.sign(x) * np.array(z)):+.1f}")
    x, z = c - c.shift(11), (c - o).shift(-1)
    w = x.notna() & z.notna() & x.index.weekday.isin([2, 3, 4]) & (x.index.hour < 16)
    g = -np.sign(x[w]) * z[w]
    print(f"{name}: bp given back in the four hours from: " + ", ".join(steps) + f"; in the week, a gap of 44 hours: {g.mean():+.2f} (t {R.tstat(g):+.1f}, {len(g)} steps)")
