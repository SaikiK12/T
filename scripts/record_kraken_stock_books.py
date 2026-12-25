"""Hourly book costs of Kraken's contracts on shares, funds and pre-listed names (register row KRKWK1): what a small market order costs, week-ends included.
Public data, no key, no order; standard library only. Runs in .github/workflows/claude-xyz-books.yml, beside the Lighter recorder whose arithmetic it uses.

Writes OUT/kraken/books/YYYY-MM-DD.csv: ts (the run's time, ms), symbol, bid, ask, then the cost in bp from the mid of a market order of 200, 1,000 and 5,000 dollars on each side.
An empty cell: the book shown was too thin. Logs counts only.

usage: python scripts/record_kraken_stock_books.py --out DIR"""
import argparse
import csv
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from record_lighter_costs import impact  # noqa: E402

API = "https://futures.kraken.com/derivatives/api/v3/"
KINDS, SIZES = ("xStocks", "Equities", "Pre-IPO"), (200, 1_000, 5_000)
COLS = ["ts", "symbol", "bid", "ask"] + [f"{side}_{usd}_bp" for usd in SIZES for side in ("buy", "sell")]


def get(path):
    for k in range(4):
        try:
            return json.load(urllib.request.urlopen(API + path, timeout=20))
        except OSError as e:
            err = e
            time.sleep(2 * (k + 1))
    raise err


def symbols(instruments):
    return sorted(i["symbol"] for i in instruments if i.get("tradeable") and i.get("category") in KINDS)


def row(ts, symbol, book):
    bids, asks = sorted(book.get("bids") or [], reverse=True), sorted(book.get("asks") or [])
    if not bids or not asks:
        return None
    mid = (bids[0][0] + asks[0][0]) / 2
    cost = [impact(side, usd, mid) for usd in SIZES for side in (asks, bids)]
    return [ts, symbol, bids[0][0], asks[0][0]] + ["" if c is None else round(c, 2) for c in cost]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    now, rows, failed = int(time.time() * 1000), [], 0
    f = Path(ap.parse_args().out) / "kraken/books" / time.strftime("%Y-%m-%d.csv", time.gmtime(now / 1000))
    names = symbols(get("instruments")["instruments"])
    for s in names:
        try:
            r = row(now, s, get(f"orderbook?symbol={s}")["orderBook"])
        except (OSError, KeyError, ValueError):
            r, failed = None, failed + 1
        if r:
            rows.append(r)
        time.sleep(.3)
    f.parent.mkdir(parents=True, exist_ok=True)
    new = not f.exists()
    with open(f, "a", newline="") as h:
        w = csv.writer(h, lineterminator="\n")
        w.writerows(([COLS] if new else []) + rows)
    print(f"{len(names)} contracts, {len(rows)} books written, {failed} failed")
    return 0 if rows and failed <= len(names) // 4 else 1


if __name__ == "__main__":
    sys.exit(main())
