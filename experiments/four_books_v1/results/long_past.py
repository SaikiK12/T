"""After the freeze, on weeks already read: the same four shares from April 2021, so that the bad weeks of 2022 are in. What differs from R599:
the sale is Bitcoin and Ether only (the other coins' options begin in December 2024), the carry is the four venues' (15.8 bp a side), and
before April 2024 the week-end purchase is Deribit's index less 39 bp (what the contracts gave up against it later) and 110 bp of costs."""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "experiments/vol_week_v1/results")]
with contextlib.redirect_stdout(io.StringIO()):
    import mix_carry as M
import run_four_books as F  # noqa: E402

c = pd.read_csv(ROOT / "experiments/carry5_v1/results/daily.csv", parse_dates=["date"])
c = c[c.tag == "ref4"].set_index("date")
carry = F.whole_weeks(c.net_1x - (c.net_1x - c.net_2x) / 7 * (15.8 - 7))
y = M.B.seen()[0]
trend = F.whole_weeks(y.gross + y.funding - y.cost)
s = pd.DataFrame([(pd.Timestamp(r["friday"]) + pd.Timedelta(days=7), (r["gross"] - r["cost"]) / 1e4) for r in M.M.old("2021") if r["coin"] in ("BTC", "ETH")], columns=["day", "net"])
sale = s.groupby("day").net.mean()
H, sat = pd.Timedelta(hours=1), pd.date_range("2021-04-03", "2024-03-30", freq="7D")
legs = []
for k in ("BTC", "ETH"):
    i = pd.read_parquet(ROOT / f"data/vol_index/{k}_1h.parquet")
    x = pd.Series(i.close.to_numpy(float), pd.to_datetime(i.t, unit="ms") + H)
    legs.append(x.reindex(sat + 57 * H).to_numpy() / x.reindex(sat + 9 * H).to_numpy() - 1)
before = pd.Series(np.mean(legs, axis=0) - 149e-4, sat + pd.Timedelta(days=6))
after = F.whole_weeks(M.vol)
weekend = pd.concat([before, after[after.index > before.index[-1]]])
b = pd.DataFrame({"carry": carry, "weekend": weekend, "trend": trend, "sale": sale})["2021-04-09":"2026-09-25"]
print("weeks without a value:", b.isna().sum().to_dict())
w = b.fillna(0.0) @ pd.Series(F.SHARE)
F.show("April 2021 to September 2026", b)
print("  links between weeks:", ", ".join(f"{i}/{j} {b[i].corr(b[j]):+.2f}" for k, i in enumerate(b) for j in list(b)[k + 1:]))
bad = w <= w.quantile(.05)
print(f"  links in the {bad.sum()} worst weeks of the four together: each book's mean there, bp of capital: " + ", ".join(f"{k} {1e4 * F.SHARE[k] * b.loc[bad, k].mean():+.0f}" for k in b))
m = 2000 * w.groupby(w.index.to_period("M")).sum()
print(f"  months above zero {(m > 0).mean():.0%} of {len(m)}, worst {m.min():.0f} euros ({m.idxmin()}), best {m.max() / m.sum():.0%} of the total")
print("  euros a day on 2,000 by year: " + ", ".join(f"{y} {2000 * v.mean() / 7:.2f} (" + " ".join(f"{k} {2000 * F.SHARE[k] * b.loc[v.index, k].mean() / 7:.2f}" for k in b) + ")" for y, v in w.groupby(w.index.year)))
print("  the ten worst weeks, euros: " + ", ".join(f"{d:%Y-%m-%d} {2000 * v:.0f}" for d, v in w.nsmallest(10).items()))
for lab, a, z in (("Luna, May and June 2022", "2022-05-01", "2022-06-30"), ("FTX, November 2022", "2022-11-01", "2022-11-30"), ("5 August 2024", "2024-08-01", "2024-08-16"), ("10 October 2025", "2025-10-04", "2025-10-24")):
    print(f"  {lab}: {2000 * w[a:z].sum():+.0f} euros (" + ", ".join(f"{k} {2000 * F.SHARE[k] * b.loc[a:z, k].sum():+.0f}" for k in b) + ")")
for k in b:                                                                       # what each one adds: the rest without it
    r = b.drop(columns=k)
    p = F.pooled(r)
    print(f"  without the {k}: {1e4 / 7 * (p[0] + F.CASH):.2f} bp a day, t less cash {p[0] / p[1]:+.2f}")
