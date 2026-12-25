"""When did the outside price come back, before and after 25 October 2026? The absolute gap between contract and reference (Hyperliquid's hourly `premium`), middle value by New York hour, no sign and no price.
While the reference follows the contract's own book the gap is small; it widens in the hour the outside price returns. COST and RIVN (R462's list, back on Sunday 20:05) are the yardstick."""
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd


def ask(a):
    c, start = a
    for k in range(8):
        try:
            b = {"type": "fundingHistory", "coin": "xyz:" + c, "startTime": start, "endTime": min(start + 20 * 86400000, END) - 1}
            r = json.load(urllib.request.urlopen(urllib.request.Request("https://api.hyperliquid.xyz/info", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=30))
            if r is not None:
                return [(c, x["time"], abs(float(x["premium"])) * 1e4) for x in r]
        except OSError:
            pass
        time.sleep(2 * (k + 1))
    raise SystemExit("no answer")


at = lambda d: int(pd.Timestamp(d, tz="UTC").timestamp() * 1000)  # noqa: E731
START, END = at("2026-07-10"), at("2026-11-09 16:00")
jobs = [(c, s) for c in "COST RIVN BB BIRD BOT BX DKNG EBAY NCLD SHAZ URNM ZM".split() for s in range(START, END, 20 * 86400000)]
with ThreadPoolExecutor(2) as p:
    t = pd.DataFrame([x for r in p.map(ask, jobs) for x in r], columns=["c", "t", "gap"])
d = pd.to_datetime(t.t, unit="ms", utc=True).dt.tz_convert("America/New_York")      # the value stamped at an hour covers the hour before
t["d"], t["h"], t["late"] = d.dt.dayofweek, d.dt.hour, d >= pd.Timestamp("2026-10-25", tz="America/New_York")
order = [(6, h) for h in (12, 15, 17, 18, 19, 20, 21, 22, 23)] + [(0, h) for h in (0, 1, 2, 3, 4, 5, 6, 7, 8)]
for late in (False, True):
    g = t[t.late == late].groupby(["c", "d", "h"]).gap.median().unstack([1, 2])
    print(("\nfrom 25 October to 9 November 2026" if late else "10 July to 24 October 2026") + ": middle gap in bp, Sunday 12h to Monday 8h New York (d 6 = Sunday, 0 = Monday)")
    print(g[[o for o in order if o in g.columns]].round(1).to_string())
