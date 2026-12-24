"""Bitfinex's two perpetuals on 30-day implied volatility (BVIV, EVIV; Volmex's indices): every status row (middle of the book, index, mark, payment, open interest) and every day's trades, 2024-04 to 2026-09-30, into data/vol_perps.
Public, no key, one request at a time, under the venue's 90 a minute. Prints counts only.

usage: python scripts/fetch_bitfinex_vol_perps.py [BVIV] [EVIV]      # the two can run side by side, about eight minutes each"""
import sys
import time
from pathlib import Path

import pandas as pd
import requests

API, OUT = "https://api-pub.bitfinex.com/v2", Path(__file__).resolve().parent.parent / "data/vol_perps"
START, END = 1712016000000, 1790812799999                              # 2024-04-02 to the last moment of 2026-09-30
FIELDS = {0: "t", 2: "mid", 3: "index", 7: "next_event", 8: "accrued", 9: "step", 11: "paid", 14: "mark", 17: "open_interest", 21: "clamp_min", 22: "clamp_max"}


def get(path, **p):
    for k in range(6):
        r = requests.get(API + path, params=p, timeout=60)
        if r.status_code == 200:
            return r.json()
        time.sleep(15 * (k + 1))
    r.raise_for_status()


def pages(path, limit):
    t = START
    while True:
        x = get(path, start=t, end=END, limit=limit, sort=1)
        yield x
        if len(x) < limit:
            return
        t = x[-1][0] + 1
        time.sleep(.72)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in sys.argv[1:] or ("BVIV", "EVIV"):
        key = f"t{s}F0:USTF0"
        bars = [r for x in pages(f"/candles/trade:1h:{key}/hist", 10000) for r in x]
        pd.DataFrame(bars, columns=["t", "open", "close", "high", "low", "volume"]).to_parquet(OUT / f"{s}_1h.parquet", index=False)
        rows = [[r[i] for i in FIELDS] for x in pages(f"/status/deriv/{key}/hist", 5000) for r in x]
        d = pd.DataFrame(rows, columns=list(FIELDS.values())).drop_duplicates("t")
        d.to_parquet(OUT / f"{s}_status.parquet", index=False)
        print(s, len(bars), "hours with a trade;", len(d), "status rows", flush=True)
