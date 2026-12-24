"""Why a volatility index has a week: the formula, against five years of Deribit's index and fifteen of Cboe's. Descriptive; no rule, no gain.

ln(index) moves by (variance that enters the window - variance that leaves it) / (2 x variance in the window). Per calendar day, with v a day's share of the week's mean and T the window in days:
  A, the far end is read between two fixed dates, so an average day enters: (1 - v[d]) / 2T
  B, the far end sees the exact day:                                       (v[d + T mod 7] - v[d]) / 2T
Predicted for the stock market before its files were opened, closed days worth nothing: A gives -20%/T on Tuesday to Friday and +80%/T on Monday; so the rise falls as 1/T.

usage: python experiments/vol_week_v1/results/formula.py      (needs data/cboe, data/vol_index, data/klines_1h)"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[3] / "data"
DAYS, H9 = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], pd.Timedelta(hours=9)
print("Cboe's indices, 2011 to 2026-09-30, mean change of the log by day, % (error); Monday x T; the same predicted by A")
for name, t in (("VIX9D", 9), ("VIX", 30), ("VIX3M", 93), ("VIX6M", 180)):
    c = pd.read_parquet(DATA / f"cboe/{name}.parquet")
    r = np.log(pd.Series(c.close.to_numpy(float), pd.DatetimeIndex(pd.to_datetime(c.t, unit="ms")).normalize())["2011":"2026-09-30"]).diff() * 100
    gap, w = r.index.to_series().diff().dt.days, r.index.dayofweek
    k = ((gap == 1) & (w > 0)) | ((gap == 3) & (w == 0))                                   # ordinary days only, no holiday
    g = r[k].groupby(w[k])
    print(f"  {name:6s}" + ", ".join(f"{DAYS[i]} {g.mean()[i]:+.2f} ({g.std()[i] / g.size()[i] ** .5:.2f})" for i in range(5)) + f"; {g.mean()[0] * t:+.0f}; +80")


def days(x, how):
    d = x.groupby((x.index - H9).normalize()).agg([how, "size"])
    d = d[how][d["size"] == 24]
    return d.groupby(d.index.dayofweek)


print("Deribit's 30-day index, days that start at 09:00 UTC, bp; v is the coin's own squared hourly moves, the largest thousandth capped")
for c in ("BTC", "ETH"):
    i, k = (pd.read_parquet(DATA / f) for f in (f"vol_index/{c}_1h.parquet", f"klines_1h/{c}USDT.parquet"))
    i, k = (np.log(pd.Series(x.close.to_numpy(float), pd.to_datetime(x.t, unit="ms"))) for x in (i, k))
    for a, b in (("2021-04-01", "2023-12-31"), ("2024-01-01", "2026-09-30")):
        x, r = i[a:b].asfreq("1h").diff().dropna(), k[a:b].asfreq("1h").diff().dropna() ** 2
        g = days(x, "sum")
        m, e, v = g.mean() - g.mean().mean(), (g.std() / g.size() ** .5).mean(), days(r.clip(upper=r.quantile(.999)), "sum").mean()
        v /= v.mean()
        far = v.to_numpy()[(np.arange(7) + 2) % 7]
        out = [f"{n}: " + " ".join(f"{q:+.0f}" for q in 1e4 * p) + f" (slope {np.polyfit(p, m, 1)[0]:.2f}, correlation {np.corrcoef(p, m)[0, 1]:.2f})" for n, p in (("A", (1 - v) / 60), ("B", (far - v) / 60))]
        print(f"  {c} {a[:4]}-{b[:4]}, Monday to Sunday: v " + " ".join(f"{q:.2f}" for q in v) + "; index " + " ".join(f"{q:+.0f}" for q in 1e4 * m) + f" (error {1e4 * e:.0f}); " + "; ".join(out))
