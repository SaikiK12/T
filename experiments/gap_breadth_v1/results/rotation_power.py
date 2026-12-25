"""Could ROT1 (experiments/gap_breadth_v1/results/rotation.py) be proven forward? Chance that its lead over equal shares reaches a one-sided 5% in 90, 180, 365 or 730 days,
from blocks of 30 days of the seen difference, at the seen lead, half of it and none; and how many moves that window holds."""
import contextlib
import io
import re

import numpy as np

src = open("experiments/gap_breadth_v1/results/rotation.py", encoding="utf-8").read()
space = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(src, "rotation.py", "exec"), space)
r, play, g = space["r"], space["play"], np.random.default_rng(1)
for name, cols in (("twelve pairs", list(r)), ("three with Hyperliquid", [c for c in r if re.search("yperliquid", c)])):
    p = r[cols].dropna(how="all")
    p = p[p.notna().sum(1) >= 2]
    d, moves = play(p, 90, 30, .0035)
    x = (d - p.mean(axis=1).reindex(d.index)).to_numpy()
    print(f"{name}: lead {2000 * x.mean():.2f} a day on 2,000, {len(x)} days, {moves} moves")
    b = np.array([x[i:i + 30].sum() for i in range(len(x) - 30)])
    for days in (90, 180, 365, 730):
        k = days // 30
        out = []
        for part in (1, .5, 0):
            s = b[g.integers(0, len(b), (20000, k))] - (1 - part) * b.mean()
            null = b[g.integers(0, len(b), (20000, k))].sum(1) - k * b.mean()
            out.append(f"{part:.0%} {np.mean(s.sum(1) > np.quantile(null, .95)):.0%}")
        print(f"  {days} days ({k / 12.17 * moves / (len(x) / 365):.1f} moves): chance to say so, lead at " + ", ".join(out))
