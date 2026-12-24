"""After R595: which half of the index's week is worth its risk? The hours are chosen on Deribit's index before the contracts existed (April 2021 to March 2024); the contracts' weeks (April 2024 to September 2026) were read by R595, so what they give here is a description, not a proof."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_vol_week as W  # noqa: E402

H, COST = pd.Timedelta(hours=1), {"BVIV": 44e-4, "EVIV": 50e-4}                  # a side, half the spread shown on 2026-12-24 and near the trades of 2026
t = lambda x: W.M.nw(x.to_numpy(), 2)


def line(lab, g, cost):
    n = (g - cost).dropna()
    c = n.cumsum()
    top = n.sort_values(ascending=False)
    print(f"  {lab:40s} {len(n)} weeks, before costs {1e4 * (n + cost).mean():+.0f} (t {t(n + cost):+.2f}), after {1e4 * n.mean():+.0f} (t {t(n):+.2f}); above zero {(n > 0).mean():.0%}, deviation {1e4 * n.std():.0f}, skew {n.skew():+.1f}, worst {1e4 * n.min():.0f}, best {1e4 * n.max():.0f}, largest fall of the sum {1e4 * (c.cummax() - c).max():.0f}; "
          f"without the 5 best {1e4 * top[5:].mean():+.0f}; " + ", ".join(f"{y} {1e4 * v.mean():+.0f}" for y, v in n.groupby(n.index.year)))


print("The index before the contracts, April 2021 to March 2024, BTC and ETH, 45 bp a side")
S = pd.date_range("2021-04-03", "2024-03-23", freq="7D")                          # Saturdays 00:00
X = {}
for c in ("BTC", "ETH"):
    i = pd.read_parquet(ROOT / f"data/vol_index/{c}_1h.parquet")
    X[c] = pd.Series(i.close.to_numpy(float), pd.to_datetime(i.t, unit="ms") + H)[:"2024-03-31"]
leg = lambda a, b, side=1: pd.Series(np.mean([side * (x.reindex(S + b * H).to_numpy() / x.reindex(S + a * H).to_numpy() - 1) for x in X.values()], axis=0), S)
line("sold Thursday 09:00 to Saturday 09:00", leg(-39, 9, -1), 90e-4)
line("bought Saturday 09:00 to Monday 09:00", leg(9, 57), 90e-4)
line("bought Saturday 12:00 to Monday 20:00", leg(12, 68), 90e-4)
print("Bitfinex's contracts, April 2024 to September 2026, middle of the book, payments counted, 44 and 50 bp a side")
S = pd.date_range(W.FIRST + 2 * W.D, W.LAST + 2 * W.D, freq="7D").normalize()
both = {}
for name in ("BVIV", "EVIV"):
    d = W.load(name)
    f = W.charged(d, "ended")
    for lab, a, b, side in (("sold Thursday 09:00 to Saturday 09:00", -39, 9, -1), ("bought Saturday 09:00 to Monday 09:00", 9, 57, 1), ("bought Saturday 12:00 to Monday 20:00", 12, 68, 1)):
        g = pd.Series(side * (W.at(d, S + b * H).mid.to_numpy() / W.at(d, S + a * H).mid.to_numpy() - 1), S) - side * np.array([f[(f.index > s + a * H) & (f.index <= s + b * H)].sum() for s in S])
        both.setdefault(lab, []).append(g)
        if "12:00" in lab:
            line(f"{name}, {lab}", g, 2 * COST[name])
            low = pd.Series([d.mid[s + a * H:s + b * H].min() / W.at(d, pd.DatetimeIndex([s + a * H])).mid.iloc[0] - 1 for s in S], S)
            print(f"    lowest point inside the holding, from the entry: worst five " + " ".join(f"{1e2 * v:.0f}%" for v in low.sort_values()[:5]))
for lab, g in both.items():
    line(f"both, {lab}", pd.concat(g, axis=1).mean(axis=1, skipna=False), 94e-4)
g = {k: pd.concat(v, axis=1).mean(axis=1, skipna=False) for k, v in both.items()}
short, long = (g[k] for k in ("sold Thursday 09:00 to Saturday 09:00", "bought Saturday 09:00 to Monday 09:00"))
line("both, bought Saturday 09:00, 55 bp a side", long, 110e-4)
line("both halves of the week, 94 bp a half", short + long, 188e-4)
line("both, bought Saturday 09:00, last 26 weeks", long[-26:], 94e-4)
