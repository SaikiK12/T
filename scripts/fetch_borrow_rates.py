"""Borrow-rate histories for AL2 (borrow-financed carry; docs/reviews/open_questions.md row AL2): what a borrowed dollar
or a borrowed coin costs, day by day.

Sources (public GET, no key, no login; fetch approved by the owner on 2026-12-15, "Vasy"):
- DefiLlama `yields.llama.fi/chartLendBorrow/<pool>` for the Aave v3 Ethereum Core market (poolMeta null in
  `yields.llama.fi/pools`): one row a day from 2023-02-06 with apyBase (supply), apyBaseBorrow (variable borrow),
  totalSupplyUsd and totalBorrowUsd. Utilization = borrow / supply.
- Bitfinex margin funding candles `trade:1D:f<CCY>:a30:p2:p30` (daily, aggregated over 2-30 day offers): the USD and
  USDt lending rate a margin trader pays, per day. Cut at 2026-11-18 (the lab's forward lanes read Bitfinex after it;
  these lending rates are not a lane input, but the cut keeps every Bitfinex series on the same side of the seal).

Writes data/borrow_rates/raw/<name>.json (the body as served), data/borrow_rates/<name>.csv (parsed) and
data/borrow_rates/receipts.json (url, time, bytes, sha256). Then run scripts/data_provenance.py on the folder.

usage: python scripts/fetch_borrow_rates.py [--out data/borrow_rates]
"""
import argparse
import csv
import hashlib
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AAVE = {  # symbol -> DefiLlama pool id (aave-v3, Ethereum, poolMeta null), read from yields.llama.fi/pools on 2026-12-15
    "aave_usdc": "aa70268e-4b52-42bf-a116-608b370f9501",
    "aave_usdt": "f981a304-bb6c-45b8-b0c5-fd2f515ad23a",
    "aave_weth": "e880e828-ca59-4ec6-8d4f-27182a4dc23d",
    "aave_wbtc": "7e382157-b1bc-406d-b17b-facba43b716e",
}
BFX = {"bfx_fusd": "fUSD", "bfx_fust": "fUST"}
BFX_START = datetime(2019, 1, 1, tzinfo=timezone.utc)
BFX_END = datetime(2026, 11, 18, 23, 59, 59, tzinfo=timezone.utc)
UA = {"User-Agent": "lab/1"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def parse_aave(body):
    """Rows (date, supply_apy, borrow_apy, supply_usd, borrow_usd, utilization); APYs in percent, as served."""
    out = []
    for x in json.loads(body)["data"]:
        s, b = x.get("totalSupplyUsd"), x.get("totalBorrowUsd")
        out.append({"date": x["timestamp"][:10], "supply_apy": x.get("apyBase"), "borrow_apy": x.get("apyBaseBorrow"),
                    "supply_usd": s, "borrow_usd": b, "utilization": (b / s) if s and b is not None else None})
    return out


def parse_bfx(body):
    """Rows (date, open, close, high, low, volume); the rates are per day, as served (candle order MTS, O, C, H, L, V)."""
    rows = sorted(json.loads(body), key=lambda c: c[0])
    return [{"date": datetime.fromtimestamp(c[0] / 1000, timezone.utc).strftime("%Y-%m-%d"),
             "open": c[1], "close": c[2], "high": c[3], "low": c[4], "volume": c[5]} for c in rows
            if c[0] <= BFX_END.timestamp() * 1000]


def bfx_url(sym, start_ms):
    return (f"https://api-pub.bitfinex.com/v2/candles/trade:1D:{sym}:a30:p2:p30/hist"
            f"?start={start_ms}&end={int(BFX_END.timestamp() * 1000)}&limit=10000&sort=1")


def save(out, name, url, body, rows, receipts):
    (out / "raw").mkdir(parents=True, exist_ok=True)
    (out / "raw" / f"{name}.json").write_bytes(body)
    with open(out / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    receipts[name] = {"url": url, "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                      "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "rows": len(rows),
                      "first": rows[0]["date"], "last": rows[-1]["date"]}
    print(f"{name}: {len(rows)} rows {rows[0]['date']}..{rows[-1]['date']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data" / "borrow_rates"))
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty: this fetch writes a new folder once")
    receipts = {}
    for name, pool in AAVE.items():
        url = f"https://yields.llama.fi/chartLendBorrow/{pool}"
        body = get(url)
        save(out, name, url, body, parse_aave(body), receipts)
        time.sleep(1)
    for name, sym in BFX.items():
        url = bfx_url(sym, int(BFX_START.timestamp() * 1000))
        body = get(url)
        save(out, name, url, body, parse_bfx(body), receipts)
        time.sleep(1)
    (out / "receipts.json").write_text(json.dumps(receipts, indent=1) + "\n")


if __name__ == "__main__":
    main()
