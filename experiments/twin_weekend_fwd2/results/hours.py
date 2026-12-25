"""Where the return of the four pairs sits, hour by hour in New York time, on the 17 week-ends from 5 June to 25 September 2026 (already read by R1402).
usage: python experiments/twin_weekend_fwd2/results/hours.py (fetches trade.xyz's public hourly candles into data/twin_perps_1h when absent; they go back 5,000 hours only)"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import run_twin_weekend as R  # noqa: E402

DATA = ROOT / "data/twin_perps_1h"
DATA.mkdir(parents=True, exist_ok=True)


def opens(coin):
    path = DATA / f"{coin}.parquet"
    if not path.exists():
        r = R.get("https://api.hyperliquid.xyz/info", {"type": "candleSnapshot", "req": {"coin": f"xyz:{coin}", "interval": "1h", "startTime": R.ms("2026-04-01"), "endTime": R.ms("2026-09-28 12:00") - 1}})
        pd.DataFrame([(x["t"], *(float(x[k]) for k in "ohlcv")) for x in r], columns="t o h l c v".split()).to_parquet(path, index=False)
        time.sleep(1.5)
    d = pd.read_parquet(path)
    d = d[d.v > 0]
    return pd.Series(d.o.values, index=pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None))


net = {}
for name, (_, coins, share, sign, cost, _) in R.PAIRS.items():
    if name == "gold / silver":
        continue
    o = [opens(c) for c in coins]
    path = {}
    for f in R.SUMMER[7:]:
        t = [f + pd.Timedelta(hours=20)] + [f + pd.Timedelta(days=2, hours=h) for h in range(8, 33)]
        x = [s.reindex(t, method="ffill", tolerance=pd.Timedelta(hours=3)).to_numpy() for s in o]
        path[f] = 1e4 * (share[0] * np.log(x[0] / x[0][0]) - sign * share[1] * np.log(x[1] / x[1][0]))[1:]
    g = pd.DataFrame(path, index=range(8, 33)).T
    for enter in (14, 16, 17):
        k = g[g[enter].abs() >= 2 * cost]
        for leave in (18, 19, 20, 21, 22, 24, 28):
            net.setdefault((enter, leave), {})[name] = np.sign(k[enter]) * (k[enter] - k[leave]) - cost
for (enter, leave), v in net.items():
    x = pd.concat(v, axis=1)
    m = x.mean(axis=1).dropna()
    print(f"in at {enter}:00, out at {leave}:00 New York, after costs: {m.mean():+.1f} bp (t {R.tstat(m):+.1f}, {len(m)} week-ends); " + ", ".join(f"{p} {x[p].mean():+.1f} ({x[p].count()})" for p in x))
