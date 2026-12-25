"""Costs only: did trade.xyz's books on American shares get tighter at week-ends once Bruce ATS opened from Friday 20:00 to Monday 04:00 (first on 11 December 2026)?
Width for 1,000 and 10,000 dollars, bp in and out, R530's 49 names, Saturday and Sunday hours, against the same names' Tuesday to Thursday nights (20:00 to 04:00 New York). Prices are sealed: only names, times and cost columns are opened.
python experiments/xyzwinter_v1/results/bruce_cost.py"""
import io
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
names = set(pd.read_csv(ROOT / "experiments/xyzwknd_v1/universe.csv").coin.str.split(":").str[-1])
out = []
for d in pd.date_range("2026-11-13", "2026-12-24"):
    s = subprocess.run(["git", "-C", str(ROOT), "show", f"origin/claude/xyz-books-data:books/{d:%Y-%m-%d}.csv"], capture_output=True, text=True).stdout
    if not s:
        continue
    t = pd.read_csv(io.StringIO(s), usecols=["coin", "ts", "buy_1000_bp", "sell_1000_bp", "buy_10000_bp", "sell_10000_bp"])
    t["name"] = t.coin.str.split(":").str[-1]
    t = t[t.name.isin(names)]
    ny = pd.to_datetime(t.ts, unit="ms", utc=True).dt.tz_convert("America/New_York")
    out.append(pd.DataFrame({"name": t.name, "ny": ny, "small": t.buy_1000_bp + t.sell_1000_bp, "large": t.buy_10000_bp + t.sell_10000_bp}))
a = pd.concat(out)
h = a.ny.dt.dayofweek * 24 + a.ny.dt.hour                                         # Monday 00:00 = 0
a["when"] = np.select([(h >= 5 * 24) & (h < 6 * 24 + 17), (h >= 24 + 20) & (h < 4 * 24 + 4) & ((h % 24 >= 20) | (h % 24 < 4))], ["weekend", "night"], "other")
a["week"] = (a.ny.dt.tz_localize(None) - pd.to_timedelta(a.ny.dt.dayofweek, unit="D")).dt.normalize()
a = a[a.when != "other"]
for col in ("small", "large"):
    m = a.groupby(["week", "when", "name"])[col].median().unstack("when")
    m["ratio"] = m.weekend / m.night
    g = m.dropna().groupby("week")
    print(f"{'1,000' if col == 'small' else '10,000'} dollars, bp in and out, median name, by week (its Monday):")
    for w, v in g:
        print(f"  {w:%Y-%m-%d}: week-end {v.weekend.median():5.1f}, week nights {v.night.median():5.1f}, ratio by name {v.ratio.median():.2f} ({len(v)} names)")
    x = m.ratio.dropna().unstack("week")
    cut = pd.Timestamp("2026-12-07")
    r = np.log(x.loc[:, x.columns >= cut].mean(axis=1) / x.loc[:, x.columns < cut].mean(axis=1)).dropna()
    print(f"  ratio since 11 December over before, by name: median {np.exp(r.median()):.2f}, names narrower {np.mean(r < 0):.0%} of {len(r)}")
