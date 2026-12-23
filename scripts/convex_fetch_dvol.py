"""Fetch Deribit DVOL at each month start (00:00 UTC) for BTC and ETH, 2021-04..2026-09, for lane x_convex_v1.

The value at month start d is the close of the hourly DVOL bar that opens at d - 1 h (the definition of
experiments/dvolvrp_v1/PREREG.md). Every request ends at least one day before 2026-10-01 (data rule). Throttled to
under 2 requests per second. Writes data/convex_dvol_20261223/{dvol_month_start.csv, raw.jsonl} and
docs/provenance/convex_dvol_20261223.json.

Usage: python scripts/convex_fetch_dvol.py
"""
import csv
import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "convex_dvol_20261223"
PROV = ROOT / "docs" / "provenance" / "convex_dvol_20261223.json"
URL = ("https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={c}&start_timestamp={t}"
       "&end_timestamp={t}&resolution=3600")
CUT_MS = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp() * 1000)
HOUR_MS = 3_600_000


def month_starts():
    y, m = 2021, 4
    while (y, m) <= (2026, 9):
        yield datetime(y, m, 1, tzinfo=timezone.utc)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fetched = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows, raw = [], []
    for coin in ("BTC", "ETH"):
        for ms in month_starts():
            t = int(ms.timestamp() * 1000) - HOUR_MS
            assert t < CUT_MS - 86_400_000, "request would touch rows at or after 2026-10-01"
            url = URL.format(c=coin, t=t)
            for attempt in range(4):
                try:
                    with urllib.request.urlopen(url, timeout=20) as resp:
                        body = resp.read()
                    break
                except Exception as exc:  # noqa: BLE001 - network: back off and retry
                    if attempt == 3:
                        raise
                    time.sleep(2.0 * (attempt + 1))
                    print("retry", coin, ms.date(), exc, file=sys.stderr)
            raw.append(json.dumps({"url": url, "body": body.decode()}))
            data = json.loads(body)["result"]["data"]
            bar = [b for b in data if int(b[0]) == t]
            rows.append({"coin": coin, "month_start": ms.strftime("%Y-%m-%d"), "bar_open_ms": t,
                         "dvol": float(bar[0][4]) if bar else ""})
            time.sleep(0.6)
    with open(OUT / "dvol_month_start.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["coin", "month_start", "bar_open_ms", "dvol"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (OUT / "raw.jsonl").write_text("\n".join(raw) + "\n")
    files = []
    for p in sorted(OUT.iterdir()):
        files.append({"path": p.name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    PROV.write_text(json.dumps({
        "folder": "data/convex_dvol_20261223", "script": "scripts/convex_fetch_dvol.py", "recorded_utc": fetched,
        "source": "Deribit public API get_volatility_index_data, resolution 3600 (hourly DVOL OHLC), BTC and ETH",
        "url_pattern": URL, "definition": "dvol at month start d = close of the hourly bar opening at d - 1 h",
        "months": "2021-04-01..2026-09-01", "request_end_max_utc": "2026-08-31T23:00:00Z",
        "data_rule": "no request reaches 2026-10-01 (research/discovery/radar/denylist.csv)",
        "missing": [r for r in rows if r["dvol"] == ""], "files": files}, indent=1) + "\n")
    print(len(rows), "rows;", sum(1 for r in rows if r["dvol"] == ""), "missing")


if __name__ == "__main__":
    main()
