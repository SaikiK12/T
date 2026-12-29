"""Is every group under the fee? Two groups known beforehand: contracts by the share of Market orders the day before, and contracts by what they kept before the 24th. python experiments/maker_shield_v1/results/groups.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R), str(R / "scripts")]
import run_maker_shield as m  # noqa: E402

w = m.waves(); first = set(w.coin[w["from"] == "2026-09-24"]); d = m.load(m.PILOT, list(w.coin)).dropna(subset=["keep5"]); d["w"] = d.usd.clip(upper=m.SMALL); c = m.cells(d); c["g"] = np.where(c.coin.isin(first), "covered", "others"); c["after"] = c.day >= "2026-09-24"


def line(name, x):
    """Capped-dollar average, its error by day and by contract."""
    a = m.mean(x, "keep5"); e = []
    for by in ("day", "coin"): g = x.assign(v=(x.keep5 - a) * x.w).groupby(by).v.sum(); e.append((g ** 2).sum() ** .5 / x.w.sum())
    big = x.groupby("coin").w.sum().nlargest(3).index; print(f"{name}: {x.coin.nunique()} contracts, {x.w.sum() / x.day.nunique() / 1e3:,.0f} capped k$ a day, kept {a:+.1f} (error by day {e[0]:.1f}, by contract {e[1]:.1f}), without its three largest {m.mean(x[~x.coin.isin(big)], 'keep5'):+.1f}, half {m.mean(x, 'half'):+.1f}")


kind = next(k for k in d.columns if k.lower() in ("taker", "takertype", "taker_type")); s = d.assign(p=(d[kind].astype(str).str.lower() == "market") * d.w).groupby(["coin", "day"])[["p", "w"]].sum(); s = (s.p / s.w).unstack("day").shift(1, axis=1).stack().rename("share").reset_index(); x = c.merge(s, on=["coin", "day"]); x["top"] = x.groupby("day").share.rank(pct=True) > .8
print("a fifth of the contracts, those with most Market orders the day before")
for a, n in ((False, "before the 24th"), (True, "after")):
    for g in ("covered", "others"): line(f"  {n}, {g}", x[x.top & (x.after == a) & (x.g == g)])
    line(f"  {n}, all", x[x.top & (x.after == a)])
print("the contracts that kept more than 4 bp in the first part, with 1,000 capped dollars a day or more")
for name, one, two in (("chosen before the 24th, read after", ~c.after, c.after), ("chosen 10-16, read 17-23", c.day < "2026-09-17", (c.day >= "2026-09-17") & ~c.after), ("chosen 17-23, read 10-16", (c.day >= "2026-09-17") & ~c.after, c.day < "2026-09-17")):
    a = c[one]; n = a.day.nunique(); g = a.assign(v=a.keep5 * a.w).groupby("coin")[["v", "w"]].sum(); keep = g.index[(g.v / g.w > 4) & (g.w / n >= 1000)]; print(name)
    line("  where chosen", a[a.coin.isin(keep)]); line("  where read", c[two & c.coin.isin(keep)])
    for z in ("covered", "others"): line(f"  where read, {z}", c[two & c.coin.isin(keep) & (c.g == z)])
print("by order type of the taker, kept after five minutes, whole pilot")
for k, y in d.groupby(d[kind].astype(str)): print(f"  {k}: {y.w.sum() / d.w.sum() * 100:.0f}% of the capped dollars, {np.average(y.keep5, weights=y.w):+.1f}")
