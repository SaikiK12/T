"""Hourly funding rate and premium of the trade.xyz (HIP-3) equity perps that shared a Binance dividend atom in
2026-05..09 (docs/reviews/d1_dividend_audit_20261201.md). data/hip3list keeps only the rate; the venue's
fundingHistory also returns the premium, which the MA-D1 premium-path test needs.

Public endpoint only (POST https://api.hyperliquid.xyz/info, type fundingHistory). Writes
data/xyz_premium/<NAME>.parquet (t ms, rate, premium) and data/xyz_premium/manifest.json.

usage: python scripts/fetch_xyz_premium.py --start 2026-04-01 --end 2026-10-01
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_hip3stock as fs  # noqa: E402  (frozen in R475; funding() returns time, fundingRate, premium)

NAMES = ("AAPL", "MSFT", "NVDA", "GOOGL", "BABA", "META", "AVGO", "MU", "GLW", "LRCX")


def fetch(start, end, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    a, b = fs.ms(start), fs.ms(end)
    counts = {}
    for n in NAMES:
        f = fs.funding(f"xyz:{n}", a, b)
        df = pd.DataFrame({"t": f["time"].astype("int64"), "rate": f["fundingRate"].astype(float),
                           "premium": f["premium"].astype(float)})
        df.to_parquet(out / f"{n}.parquet", index=False)
        counts[n] = len(df)
        time.sleep(1.0)
    man = {"source": "api.hyperliquid.xyz/info (fundingHistory: time, fundingRate, premium), dex xyz",
           "start": start, "end": end, "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "rows": counts, "files": {}}
    for p in sorted(out.glob("*.parquet")):
        man["files"][p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(json.dumps({"names": len(counts), "rows": sum(counts.values())}), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--out", default=str(ROOT / "data" / "xyz_premium"))
    a = ap.parse_args()
    fetch(a.start, a.end, a.out)


if __name__ == "__main__":
    main()
