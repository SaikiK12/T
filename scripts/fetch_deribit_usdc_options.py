"""Every trade of Deribit's dollar-settled options (SOL, XRP, BNB, PAXG, AVAX, TRX, HYPE; BTC and ETH small contracts), from Deribit's public history server.

The server keeps about two years: on 2026-12-24 it answered nothing before December 2024, for bitcoin and ether too (it went back to 2016 in October). What is not saved is lost.
One file a month, data/deribit_usdc_options/<YYYY-MM>.parquet: time (ms), instrument, price and mark price (dollars a coin), iv, index price, taker's side, coins. Stops at 2026-09-30.

usage: python scripts/fetch_deribit_usdc_options.py [--currency USDC]"""
import argparse
import datetime as dt
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
URL = "https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time?currency={}&kind=option&start_timestamp={}&end_timestamp={}&count=1000&sorting=asc"
KEEP = ["trade_id", "timestamp", "instrument_name", "price", "mark_price", "iv", "index_price", "direction", "amount"]


def ask(url):
    for k in range(7):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research"}), timeout=60) as r:
                return json.load(r)["result"]
        except Exception:
            time.sleep(1.5 * 2 ** k)
    raise RuntimeError(url)


def days(cur, a, b):
    """All trades between two times (ms); a page that ends inside a millisecond is asked again from it, and trades seen twice are dropped."""
    out, seen = [], set()
    while True:
        r = ask(URL.format(cur, a, b - 1))
        new = [x for x in r["trades"] if x["trade_id"] not in seen]
        out += [[x.get(k) for k in KEEP] for x in new]
        seen.update(x["trade_id"] for x in new)
        if not r["has_more"] or not new:
            return out
        a = r["trades"][-1]["timestamp"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--currency", default="USDC")
    cur = p.parse_args().currency
    out = DATA / f"deribit_{cur.lower()}_options"
    out.mkdir(parents=True, exist_ok=True)
    ms = lambda d: int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.UTC).timestamp() * 1000)
    months = [dt.date(2024 + (11 + k) // 12, (11 + k) % 12 + 1, 1) for k in range(23)]
    for a, b in zip(months, months[1:]):
        f = out / f"{a:%Y-%m}.parquet"
        if f.exists():
            continue
        cuts = [ms(a + dt.timedelta(k)) for k in range((b - a).days)] + [ms(b)]
        with ThreadPoolExecutor(6) as ex:
            rows = [r for x in ex.map(lambda c: days(cur, *c), zip(cuts, cuts[1:])) for r in x]
        t = pd.DataFrame(rows, columns=KEEP).drop_duplicates("trade_id")
        t.to_parquet(f, index=False)
        names = t.instrument_name.str.split("-").str[0].value_counts().to_dict() if len(t) else {}
        print(f"{a:%Y-%m}", len(t), "trades", names, flush=True)


if __name__ == "__main__":
    main()
