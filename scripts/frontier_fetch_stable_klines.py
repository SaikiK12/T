"""Fetch Binance spot daily klines of USD stablecoins against USDT, months before 2025-07-01 only (FRONTIER probe).

Descriptive depeg probe (docs/reviews/frontier_scan_20261222.md): no file dated 2025-07 or later is requested, so the
period from 2025-07-01 stays unread. Writes data/frontier_stable_1d/<SYM>-1d-<YYYY-MM>.zip (data.binance.vision) and
fetch_log.json. Resumable; 404 months are logged and skipped. At most 2 requests/s.
Usage: python scripts/frontier_fetch_stable_klines.py
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "frontier_stable_1d"
VISION = "https://data.binance.vision/data/spot/monthly/klines"
LAST = (2025, 6)                      # the split: nothing from 2025-07 on
RANGES = {                            # first month tried per pair (listing dates approximate; 404 months are skipped)
    "USDCUSDT": (2019, 1), "TUSDUSDT": (2019, 3), "BUSDUSDT": (2019, 9), "PAXUSDT": (2019, 1),
    "USDPUSDT": (2021, 8), "FDUSDUSDT": (2023, 7), "DAIUSDT": (2020, 1), "USTUSDT": (2021, 9),
}
STOP = {"PAXUSDT": (2021, 9), "USTUSDT": (2022, 7), "BUSDUSDT": (2024, 4)}


def months(a: tuple[int, int], b: tuple[int, int]):
    y, m = a
    while (y, m) <= b:
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    log = {"fetched": [], "missing": [], "split_last_month": "%04d-%02d" % LAST}
    last = 0.0
    for sym, start in RANGES.items():
        for y, m in months(start, min(LAST, STOP.get(sym, LAST))):
            name = f"{sym}-1d-{y:04d}-{m:02d}.zip"
            path = OUT / name
            if path.exists():
                continue
            wait = 0.5 - (time.time() - last)
            if wait > 0:
                time.sleep(wait)
            url = f"{VISION}/{sym}/1d/{name}"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "T lab FRONTIER"}), timeout=20) as r:
                    path.write_bytes(r.read())
                log["fetched"].append(name)
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                log["missing"].append(name)
            last = time.time()
    (OUT / "fetch_log.json").write_text(json.dumps(log, indent=1))
    print("fetched", len(log["fetched"]), "missing", len(log["missing"]))


if __name__ == "__main__":
    main()
