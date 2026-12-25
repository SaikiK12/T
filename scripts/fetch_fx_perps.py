"""FXWK1: hourly candles of the perpetual contracts on currencies that trade through the week-end, on four platforms, up to 2026-09-30 and no further.
Bitfinex (EUR, GBP against USDt, since September 2020), Kraken (EUR, GBP, CHF against the dollar, since April 2025), Lighter (eight pairs, since 30 October 2025),
trade.xyz on Hyperliquid (EUR, JPY, since 23 December 2025: four-hour candles, the hourly ones are kept for 5,000 hours only). Public interfaces, no key.
Prints dates and counts only. usage: python scripts/fetch_fx_perps.py"""
import json
import time
import urllib.request
from pathlib import Path

import pandas as pd

OUT, END, HOUR = Path(__file__).resolve().parent.parent / "data/fx_perps", int(pd.Timestamp("2026-09-30").value // 10 ** 6), 3_600_000
LIGHTER = {"EURUSD": 96, "GBPUSD": 97, "USDJPY": 98, "USDCHF": 99, "USDCAD": 100, "USDKRW": 105, "AUDUSD": 106, "NZDUSD": 107}


def get(url, body=None):
    for k in range(6):
        try:
            q = urllib.request.Request(url, json.dumps(body).encode() if body else None, {"Content-Type": "application/json", "User-Agent": "research-client"})
            with urllib.request.urlopen(q, timeout=40) as r:
                return json.load(r)
        except OSError as e:
            err = e
            time.sleep(6 * (k + 1))
    raise err


def ms(day):
    return int(pd.Timestamp(day).value // 10 ** 6)


def bitfinex(pair):
    rows, a = [], ms("2020-09-01")
    while a < END:
        r = get(f"https://api-pub.bitfinex.com/v2/candles/trade:1h:t{pair}/hist?limit=10000&sort=1&start={a}&end={END}")
        rows += [(x[0], x[1], x[3], x[4], x[2], x[5]) for x in r]
        if len(r) < 10000:
            break
        a = r[-1][0] + HOUR
        time.sleep(1.5)
    return rows


def kraken(symbol):
    rows, a = [], ms("2025-04-17")
    while a < END:
        r = get(f"https://futures.kraken.com/api/charts/v1/trade/{symbol}/1h?from={a // 1000}&to={END // 1000}")["candles"]
        rows += [(int(x["time"]), *(float(x[k]) for k in ("open", "high", "low", "close", "volume"))) for x in r]
        if not r or r[-1]["time"] + HOUR >= END or r[-1]["time"] < a:
            break
        a = int(r[-1]["time"]) + HOUR
        time.sleep(.5)
    return rows


def lighter(market):
    rows, a = [], ms("2025-10-30")
    while a < END:
        b = min(a + 480 * HOUR, END)
        r = get(f"https://mainnet.zklighter.elliot.ai/api/v1/candles?market_id={market}&resolution=1h&start_timestamp={a}&end_timestamp={b}&count_back=500&set_timestamp_to_end=false")
        rows += [(x["t"], *(float(x[k]) for k in ("o", "h", "l", "c", "v"))) for x in r["c"]]
        a = b
        time.sleep(.8)
    return rows


def xyz(coin):
    r = get("https://api.hyperliquid.xyz/info", {"type": "candleSnapshot", "req": {"coin": f"xyz:{coin}", "interval": "4h", "startTime": ms("2025-12-01"), "endTime": END}})
    time.sleep(1)
    return [(x["t"], *(float(x[k]) for k in "ohlcv")) for x in r]


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [("bitfinex", c, bitfinex, f"{c}F0:USTF0") for c in ("EUR", "GBP")] + [("kraken", c, kraken, f"PF_{c}USD") for c in ("EUR", "GBP", "CHF")]
    jobs += [("lighter", k, lighter, v) for k, v in LIGHTER.items()] + [("xyz", c, xyz, c) for c in ("EUR", "JPY")]
    for venue, name, f, arg in jobs:
        path = OUT / f"{venue}_{name}.parquet"
        if not path.exists():
            d = pd.DataFrame(f(arg), columns="t o h l c v".split()).drop_duplicates("t").sort_values("t")
            d[d.t < END].to_parquet(path, index=False)
        d = pd.read_parquet(path)
        t = pd.to_datetime(d.t, unit="ms")
        s = d[(t.dt.weekday == 6) & (t.dt.hour.isin([18, 19, 20]))]
        print(f"{venue:8s} {name:6s} {len(d):6d} candles, {t.min():%Y-%m-%d} to {t.max():%Y-%m-%d}; Sunday 18:00 to 21:00 UTC: {len(s)} candles, {(s.v > 0).mean():.0%} with a trade", flush=True)
