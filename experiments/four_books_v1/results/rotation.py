"""Pilot on months already seen (owner, 2026-12-25: go to the one with the better month, but when?): all the money in the best of the four books against equal shares.
Each book is sized by its own past only (the last 12 months, or all of them), a change costs 35 bp. python experiments/four_books_v1/results/rotation.py"""
import contextlib
import io
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
with contextlib.redirect_stdout(io.StringIO()):
    space = {"__name__": "past", "__file__": str(HERE / "long_past.py")}
    exec((HERE / "long_past.py").read_text().split('print("weeks without a value:"')[0], space)
b = space["b"].fillna(0.0)
m = b.groupby(b.index.to_period("M")).sum()
print(len(m), "months,", ", ".join(m.columns), "; links between them, months:", m.corr().round(2).to_numpy()[np.triu_indices(4, 1)])
for lab, past in (("sized by the last 12 months", m.rolling(12).std()), ("sized by all the past", m.expanding(12).std())):
    z = (m / past.shift(1) * .02).dropna()
    for look in (1, 3, 6):
        s, held, best, same = z.rolling(look).sum().shift(1).dropna(), None, [], []
        for t in s.index:
            k = s.loc[t].idxmax()
            best.append(z.loc[t, k] - .0035 * (k != held))
            same.append(z.loc[t].mean())
            held = k
        x, y = np.array(best), np.array(same)
        print(f"{lab}, best of the last {look} month(s): {2000 * x.mean():+.1f} euros a month at a swing of {2000 * x.std(ddof=1):.0f}; equal shares {2000 * y.mean():+.1f} at {2000 * y.std(ddof=1):.0f}; gain per unit of swing {x.mean() / x.std(ddof=1):.2f} against {y.mean() / y.std(ddof=1):.2f}; {len(x)} months")
