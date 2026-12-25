"""Chance to be ahead of cash with copper's week-end trade alone, one time the capital, from the 43 week-ends already read (draws of whole week-ends)."""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "scripts")
import run_copper_weekend as r  # noqa: E402

calm = r.trades(r.candles(r.utc(pd.Timestamp(r.SEEN[0]), 0), r.utc(pd.Timestamp("2026-11-09"), 4)), *r.SEEN)
rough = r.trades(r.candles(r.utc(pd.Timestamp("2026-01-15"), 0), r.utc(pd.Timestamp("2026-04-13"), 4)), *r.UNREAD)
t = pd.concat([rough, calm])
x = np.where(t.traded, t.back - r.COST, 0.0)
g, cash = np.random.default_rng(24), 1.21 * 7
print(f"{len(x)} week-ends, mean {x.mean():+.1f} bp of the stake a week-end, cash {cash:.1f} a week, idle money at zero")
for part in (1, .5, 0):
    y = np.where(t.traded, t.back - r.COST - (1 - part) * x.sum() / t.traded.sum(), 0.0)
    for name, n in (("a month (4 week-ends)", 4), ("a year (48)", 48)):
        s = y[g.integers(0, len(y), (20000, n))]
        c = s.cumsum(1)
        fall = (np.maximum.accumulate(np.maximum(c, 0), 1) - c).max(1)
        print(f"  {part:.0%} of the gain, {name}: ahead of zero {np.mean(c[:, -1] > 0):.0%}, of cash {np.mean(c[:, -1] > cash * n):.0%}; middle {np.median(c[:, -1]) / 100:+.1f}% of the stake, one in twenty under {np.quantile(c[:, -1], .05) / 100:+.1f}%; deepest fall, one in twenty over {np.quantile(fall, .95) / 100:.1f}%")
