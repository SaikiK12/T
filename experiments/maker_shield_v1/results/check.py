"""Is the pilot's gain real? Other weights, a fake switch on 17 September, the largest contracts out, the table by contract. After pilot(): python experiments/maker_shield_v1/results/check.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_maker_shield as m  # noqa: E402

w = m.waves(); first = set(w.coin[w["from"] == "2026-09-24"]); c = m.cells(m.load(m.PILOT, list(w.coin)))


def change(x, k, since, how):
    """After less before by contract; weights: both sides' dollars (harmonic, the page's), dollars before, dollars after, or one a contract above 5,000 capped dollars a side."""
    after = x.day >= since; g = x.assign(v=x[k] * x.w); b, e = (y.groupby("coin")[["v", "w"]].sum() for y in (g[~after], g[after])); z = pd.DataFrame(dict(d=e.v / e.w - b.v / b.w, b=b.w, e=e.w)).dropna()
    z["w"] = {"harmonic": 1 / (1 / z.b + 1 / z.e), "before": z.b, "after": z.e, "equal": ((z.b > 5000) & (z.e > 5000)).astype(float)}[how]; t = z.index.isin(first); o = []
    for y in (z[t], z[~t]): a = np.average(y.d, weights=y.w); o += [a, (y.w ** 2 * (y.d - a) ** 2).sum() ** .5 / y.w.sum()]
    return f"{o[0] - o[2]:+6.2f} ({(o[1] ** 2 + o[3] ** 2) ** .5:.2f})"


for name, x, since in (("the switch, 24 September", c, "2026-09-24"), ("a fake switch, 17 September (days before the 24th)", c[c.day < "2026-09-24"], "2026-09-17"), ("the switch, 17 to 30 September", c[c.day >= "2026-09-17"], "2026-09-24")):
    print(name); print(pd.DataFrame({h: {k: change(x, k, since, h) for k in ("half", "keep1", "keep5")} for h in ("harmonic", "before", "after", "equal")}).to_string())
f = c[c.coin.isin(first)]; big = f.groupby("coin").w.sum().sort_values(ascending=False)
for n in (1, 3, 5): print(f"without the first wave's {n} largest ({', '.join(x[3:-3] for x in big.index[:n])}):", *(f"{k} {change(c[~c.coin.isin(big.index[:n])], k, '2026-09-24', 'harmonic')}" for k in ("keep1", "keep5")))
d = c.assign(p=np.where(c.day < "2026-09-24", "before", "after")); d = d[d.coin.isin(big.index[:15])]; g = d.groupby(["coin", "p"]); t = pd.DataFrame({k: (d[k] * d.w).groupby([d.coin, d.p]).sum() / g.w.sum() for k in ("half", "keep1", "keep5")}); t["capped k$"] = g.w.sum() / 1e3
print("the first wave's 15 largest"); print(t.unstack().round(1).loc[big.index[:15]].to_string())
day = c.assign(g=np.where(c.coin.isin(first), "first", "others")); print("kept after five minutes, day by day"); print(day.groupby(["g", "day"]).apply(lambda x: m.mean(x, "keep5"), include_groups=False).unstack(0).round(1).T.to_string())
