"""Deribit's published daily delivery (settlement) prices for btc_usd and eth_usd (public/get_delivery_prices).

The price that settles every Deribit option and future at 08:00 UTC: the 30-minute time-weighted average of the
Deribit index before 08:00 (Deribit help center, "Delivery price"). One row per date. Used by R755 as the venue's own
settlement, beside the Binance 08:00 close that O3b and R751 use as a proxy.

Writes data/deribit_delivery/raw/<index>_<offset>.json (each response body as received) and
data/deribit_delivery/<index>.csv (date, delivery_price), dates from --start to the newest published.
Throttled to under 2 requests a second; every request is wrapped in a 30 s timeout.

usage: python scripts/fetch_deribit_delivery.py [--start 2024-11-20]
"""
import argparse
import csv
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "deribit_delivery"
URL = "https://www.deribit.com/api/v2/public/get_delivery_prices?index_name={index}&offset={offset}&count=100"
INDEXES = ("btc_usd", "eth_usd")
PAUSE = 0.6


def fetch(index, offset):
    req = urllib.request.Request(URL.format(index=index, offset=offset), headers={"User-Agent": "lab/1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read()
    doc = json.loads(body)
    if "result" not in doc:
        raise SystemExit(f"{index} offset {offset}: no result in {body[:200]!r}")
    return body, doc["result"]["data"]


def run(start):
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    for index in INDEXES:
        rows, offset = {}, 0
        while True:
            body, data = fetch(index, offset)
            (OUT / "raw" / f"{index}_{offset:05d}.json").write_bytes(body)
            for d in data:
                rows[d["date"]] = float(d["delivery_price"])
            time.sleep(PAUSE)
            if not data or min(d["date"] for d in data) < start:
                break
            offset += len(data)
        keep = sorted((d, p) for d, p in rows.items() if d >= start)
        with open(OUT / f"{index}.csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["date", "delivery_price"])
            w.writerows(keep)
        print(f"{index}: {len(keep)} dates {keep[0][0]}..{keep[-1][0]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2024-11-20")
    a = ap.parse_args()
    sys.exit(run(a.start))
