"""R1409, description after the read (no word changes): each side's payments by week, hours near the cap, and the trade held without a rule."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import run_kraken_samsung as s  # noqa: E402

r = lambda k: pd.read_csv(s.DATA / f"{k}.csv")                               # noqa: E731
gap, rho = s.series(r("kraken_paid"), r("xyz_paid"), r("kraken_1h"), r("xyz_1h"))
one = lambda x: pd.Series(1e4 * x.rate.to_numpy(float), pd.to_datetime(x.t, unit="ms").dt.floor("h"))   # noqa: E731
b = pd.DataFrame({"kraken": one(r("kraken_paid")), "xyz": one(r("xyz_paid"))}).dropna()
b = b[b.index >= s.START]
b["gap"] = b.kraken - b.xyz
print("payments, bp of one leg a day, by week:")
print((24 * b.groupby((b.index - s.START).days // 7).mean()).round(1).to_string())
print("October", (24 * b[b.index < "2026-11-01"].mean()).round(1).to_dict(), "November", (24 * b[b.index >= "2026-11-01"].mean()).round(1).to_dict())
big = b.kraken.abs() >= 40
print(f"hours at 40 bp or more on Kraken: {big.sum()}, {b.kraken[big].sum():+.0f} bp of {b.kraken.sum():+.0f}")
v = r("kraken_1h")
d = (v.close.astype(float) * v.volume.astype(float)).groupby(pd.to_datetime(v.t, unit="ms").dt.floor("D")).sum()
print(f"Kraken's volume a day, middle: October {d['2026-10'].median() / 1e3:.0f} k$, November {d['2026-11'].median() / 1e3:.0f} k$")
x = rho[(rho.index >= s.START + pd.Timedelta("16h")) & (rho.index < s.END)]
h = gap[(gap.index >= s.START + pd.Timedelta("17h")) & (gap.index < s.END)]
net = (h.sum() - (x.iloc[-1] - x.iloc[0]) - s.COST) / 2 / 41
print(f"Kraken sold for the 41 days with no rule: payments {h.sum():+.0f}, prices {-(x.iloc[-1] - x.iloc[0]):+.0f}, costs {-s.COST:.0f} bp of one leg; net {net:+.2f} bp of the capital a day, {.2 * net:+.2f} euro")
print("price gap, bp: spread", round(np.std(x), 1), "middle", round(x.median(), 1))
