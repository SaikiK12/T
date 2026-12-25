"""R527-30, description after the frozen reader's word (it changes no word): the first 30 common days, by lane, with the reader's own series() and combine()."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from lab.stats import newey_west_t  # noqa: E402
from scripts import read_combined_gap3_fast as r527  # noqa: E402
from scripts import read_gap3_fast_30d as look  # noqa: E402

CASH = 1.21
lanes = r527.lanes()
c = r527.combine(*lanes)
c = c.iloc[:look.K]
print(f"{c.day.iloc[0]} to {c.day.iloc[-1]}, {len(c)} days, {look.decide30(c)}")


def line(name, x):
    x = 1e4 * np.asarray(x, float)
    s = pd.Series(x)
    print(f"{name:40s} mean {x.mean():+6.2f} t5 {newey_west_t(x, r527.NW_LAG)[2]:+6.2f} cum {x.sum() / 100:+5.2f}% above zero {np.sum(x > 0):2d} worst {x.min():+6.1f} best {x.max():+6.1f} skew {s.skew():+5.2f} without best {np.sort(x)[:-1].mean():+5.2f}"
          f" low point {np.minimum(0, x.cumsum()).min() / 100:+5.2f}%")


line("combined fund_book (decides)", c.fund_book)
line("combined net_book (guard)", c.net_book)
line("combined net less cash", c.net_book - CASH / 1e4)
own = {}
for n, x in zip(r527.NAMES, lanes):
    y = x[x.day.isin(c.day)].sort_values("day")
    own[n] = y
    line(f"{n}, funding less cost", y.fund_book)
    line(f"{n}, full net", y.net_book)
line("kraken, full net less cash", own["kraken"].net_book - CASH / 1e4)
print("by ten days, combined fund / net / kraken net:", [tuple(round(1e4 * float(np.mean(z[i:i + 10])), 2) for z in (c.fund_book.to_numpy(float), c.net_book.to_numpy(float), own["kraken"].net_book.to_numpy(float))) for i in (0, 10, 20)])
print("links between lanes, full net:", pd.DataFrame({n: y.net_book.to_numpy(float) for n, y in own.items()}).corr().round(2).to_dict())
k = lanes[0].sort_values("day")
print("kraken's days before the common window:", [(str(d), round(1e4 * float(v), 1)) for d, v in zip(k.day, k.net_book) if d < c.day.iloc[0]])
