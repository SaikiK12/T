"""What the books of the perpetuals on 30-day implied volatility cost, once an hour: Hyperliquid's mkts:BVIV, Bitfinex's BVIV and EVIV. Data for the forward pages that follow R595; no rule reads it before such a page is frozen.
One row a contract: half the spread and the cost of a sale and a purchase of 1,000, 3,000 and 10,000 dollars, bp against the middle of the book, blank when the levels shown do not hold the order; dollars shown within 1% of the middle. Hyperliquid's best prices are kept, Bitfinex's are not (its middle can be asked again later).
Standard library only, public endpoints, no key, no order. Prints counts, never a price.

usage: python3 scripts/record_vol_books.py --out DIR      (appends to DIR/vol_books.csv)"""
import argparse
import csv
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SIZES = (1000, 3000, 10000)
FIELDS = ["utc", "venue", "contract", "half_spread_bp"] + [f"{s}_{n}_bp" for n in SIZES for s in ("sell", "buy")] + ["bid_usd_1pct", "ask_usd_1pct", "bid", "ask"]


def get(url, body=None):
    for k in range(4):
        try:
            q = urllib.request.Request(url, json.dumps(body).encode() if body else None, {"Content-Type": "application/json", "User-Agent": "research-recorder"})
            with urllib.request.urlopen(q, timeout=30) as r:
                return json.load(r)
        except OSError as e:
            last = e
            time.sleep(5 * (k + 1))
    raise last


def through(levels, usd):
    """Average price of an order for so many dollars, or None if the levels do not hold it."""
    left, units = usd, 0.0
    for p, z in levels:
        x = min(left, p * z)
        units, left = units + x / p, left - x
        if left <= 1e-9:
            return usd / units
    return None


def row(venue, contract, bids, asks, keep):
    if not bids and not asks:                                                    # the market is closed to orders: the date is kept, the rest blank
        return [f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}", venue, contract] + [""] * (len(FIELDS) - 3)
    mid = (bids[0][0] + asks[0][0]) / 2
    cost = []
    for n in SIZES:
        s, b = through(bids, n), through(asks, n)
        cost += ["" if s is None else round(1e4 * (1 - s / mid), 2), "" if b is None else round(1e4 * (b / mid - 1), 2)]
    near = [round(sum(p * z for p, z in side if abs(p / mid - 1) <= .01)) for side in (bids, asks)]
    return [f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}", venue, contract, round(1e4 * (asks[0][0] / mid - 1), 2), *cost, *near, *((bids[0][0], asks[0][0]) if keep else ("", ""))]


def hyperliquid(coin="mkts:BVIV"):
    b = get("https://api.hyperliquid.xyz/info", {"type": "l2Book", "coin": coin})
    return row("hyperliquid", coin, *([(float(x["px"]), float(x["sz"])) for x in s] for s in b["levels"]), True)


def bitfinex(name):
    b = get(f"https://api-pub.bitfinex.com/v2/book/t{name}F0:USTF0/P0?len=25")
    bids, asks = sorted(((p, z) for p, _, z in b if z > 0), reverse=True), sorted((p, -z) for p, _, z in b if z < 0)
    return row("bitfinex", name, bids, asks, False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    f = ap.parse_args().out / "vol_books.csv"
    rows, failed = [], []
    for name, ask in (("mkts:BVIV", hyperliquid), ("BVIV", bitfinex), ("EVIV", bitfinex)):
        try:
            rows.append(ask(name))
        except (OSError, LookupError, ValueError) as e:
            failed.append(f"{ask.__name__} {name}: {type(e).__name__}")
    new = not f.exists()
    with f.open("a", newline="") as h:
        w = csv.writer(h, lineterminator="\n")
        w.writerows(([FIELDS] if new else []) + rows)
    shut = [r[2] for r in rows if r[3] == ""]
    print(f"{len(rows) - len(shut)} books kept" + (f"; closed to orders: {', '.join(shut)}" if shut else "") + (f"; missing: {', '.join(failed)}" if failed else ""))
    raise SystemExit(bool(failed))
