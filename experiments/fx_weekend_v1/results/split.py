"""After the read, no word: the result by currency, and the drift cut in two, the dollar's part (euro down and dollar-yen up together) and the euro against the yen. usage: python experiments/fx_weekend_v1/results/split.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import run_fx_weekend as R  # noqa: E402

both = {"unread": R.book(R.MAIN, R.FRESH), "read before": R.book(R.MAIN, R.SEEN)}
for lab, b in both.items():
    b["yen"] = b.name.str.contains("JPY")
    for y in (False, True):
        print(R.line(f"{lab}, {'yen' if y else 'euro'}, after costs", R.weeks(b[b.yen == y], "net")))
    n = R.weeks(b, "net")
    print(R.line(f"{lab}, without the two largest week-ends in size", n.drop(n.abs().sort_values().index[-2:])))
for lab, weeks in (("unread", R.FRESH), ("read before", R.SEEN)):
    for venue, e, y in (("trade.xyz", "xyz_EUR", "xyz_JPY"), ("Lighter", "lighter_EURUSD", "lighter_USDJPY")):
        a, c = (R.events(pd.read_parquet(R.DATA / f"{k}.parquet"), R.MAIN[k][0], weeks).set_index("friday") for k in (e, y))
        j = a.join(c, lsuffix="_e", rsuffix="_y", how="inner")
        for part, s in (("dollar", -1), ("euro against yen", 1)):
            x, z = (j.drift_e * s + j.drift_y) / 2, (j.after_next_e * s + j.after_next_y) / 2
            f = R.np.polyfit(x, z, 1)[0]
            r = z - np.polyval(np.polyfit(x, z, 1), x)
            se = np.sqrt((r ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())
            print(f"{lab:12s} {venue:9s} {part:17s} {len(x):2d} week-ends, drift deviation {x.std():5.1f} bp, share given back {-f:+.2f} (error {se:.2f})")
