"""After the read, no word: the result without gold and silver, by sample; the two oils; gold and silver with amounts that follow their recent swings. usage: python experiments/twin_weekend_v1/results/after.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import run_twin_weekend as R  # noqa: E402

fresh = R.fresh()
summer = pd.concat([R.pair_rows(k, v, R.SUMMER) for k, v in {**R.PAIRS, "gold / silver": ("xyz", ("GOLD", "SILVER"), (.67, .33), 1, 1.2, 18)}.items()], ignore_index=True)
for lab, rows in (("unread", fresh), ("summer", summer), ("both", pd.concat([fresh, summer]))):
    k = R.trades(rows)
    k = k[k.pair != "gold / silver"]
    print(R.line(f"{lab}, four pairs still shut, after costs", R.weeks(k, "net")))
    print(R.line(f"{lab}, the same, costs twice", 2 * R.weeks(k, "net") - R.weeks(k, "gross")))
    for p in k.pair.unique():
        x = k[k.pair == p].set_index("friday").net
        print(R.line(f"  {p}", x) + (f", without the best three {np.sort(x)[:-3].mean():+.1f}" if len(x) > 6 else ""))
        r = rows[rows.pair == p]
        print(R.share_back("    share", r.gap, r.back))
    three = k[k.pair != "platinum / palladium"]
    print(R.line(f"{lab}, without platinum too", R.weeks(three, "net")))
d = {c: R.table("lighter", c).assign(t=lambda x: pd.to_datetime(x.t, unit="ms")).set_index("t").c for c in ("XAU", "XAG")}
rows = []
for f in R.EARLY:
    s = []
    for c in d.values():
        x = np.log(c[(c.index >= f - pd.Timedelta(days=14)) & (c.index < f + pd.Timedelta(hours=20))]).diff()
        s.append(x[x.index.weekday < 5].std())
    share = (s[1] / sum(s), s[0] / sum(s))
    r = R.pair_rows("gold / silver", ("lighter", ("XAU", "XAG"), share, 1, 1.2, 18), pd.DatetimeIndex([f]))
    rows.append(r.assign(ratio=s[1] / s[0]))
g = pd.concat([x for x in rows if len(x)], ignore_index=True)
print(f"gold / silver, silver's swings against gold's over two weeks: median {g.ratio.median():.1f}, from {g.ratio.min():.1f} to {g.ratio.max():.1f}")
print(R.line("gold / silver, amounts that follow it, after costs", R.trades(g).set_index("friday").net))
print(R.share_back("    share", g.gap, g.back))
k = R.trades(pd.concat([fresh, summer]))
k = k[k.pair != "gold / silver"]
for a, b in (("2026-03-01", "2026-07-06"), ("2026-07-06", "2026-11-10")):
    x = k[(k.friday >= a) & (k.friday < b)]
    print(R.line(f"four pairs still shut, {a} to {b}, after costs", R.weeks(x, "net")))
