"""False alarms and power of B and C: the real answers and groups, made-up t's. Never reads the real t's. usage: python power.py B|C [link ...]"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts")]
import run_bases as B  # noqa: E402

a = B.pages(); o = pd.read_csv(B.LANE / "outcomes.csv", usecols=["page", "group"]).set_index("page"); d = a.join(o, how="inner"); r = np.random.default_rng(3)
code = d.group.astype("category").cat.codes.to_numpy(); z = lambda v: ((v - v.mean()) / v.std()).to_numpy()
for name, col, given in [x for x in (("B", "count", None), ("C", "outside", "inside")) if x[0] == sys.argv[1]]:
    for size in [float(v) for v in sys.argv[2:]] or (0, .2, .3):
        w = []
        for k in range(150):
            e = .3 ** .5 * r.normal(size=code.max() + 1)[code] + .7 ** .5 * r.normal(size=len(d))              # 30% of the chance is common to a week and a family
            d["t"] = (z(d[given]) * .2 if given else 0) + size * z(d[col]) + (1 - size ** 2) ** .5 * e
            low, up = B.drawn(d, (lambda v: B.link(v["count"], v.t)) if name == "B" else (lambda v: B.link(v.outside, v.t, v.inside)), 200, k); w.append(1 if low > 0 else -1 if up < 0 else 0)
        w = np.array(w); print(name, f"true link {size:.1f}: yes {(w == 1).mean():.0%}, misleads {(w == -1).mean():.0%}, undecided {(w == 0).mean():.0%}", flush=True)
