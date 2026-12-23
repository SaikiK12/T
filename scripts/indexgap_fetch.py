"""Fetch Kraken Futures charts v1 candles of the real-time index (tick type ``spot``) and the mark price at 1h for
CARRY_KHL's Kraken contracts (experiments/xfund_eea_v1/symbols.csv), for INDEXGAP (experiments/x_indexgap_v1).

Every request ends before 2026-10-01 00:00 UTC (Kraken is reserved from that date by R569): ``to`` is at most the
start of the 2026-09-30 23:00 UTC candle, and any candle at or after the cut is refused (never written).
At most 2 requests a second; resumable (a finished symbol file is skipped). Each response body is hashed (sha256)
in fetch_log.jsonl with its URL and UTC time.

    $PY scripts/indexgap_fetch.py fetch [--ticks spot,mark] [--limit N]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "index_gap_20261223"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
BASE_URL = "https://futures.kraken.com/api/charts/v1/{tick}/{symbol}/1h?from={start}&to={end}"
START_S = int(datetime(2025, 12, 17, tzinfo=timezone.utc).timestamp())   # first hour of Kraken in the funding panel
CUT_S = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp())      # reserved from here (R569)
LAST_S = CUT_S - 3600                                                    # start of the last 1h candle
STEP_S = 2000 * 3600                                                     # the API returns at most 2000 candles
MIN_GAP_S = 0.55                                                         # <= 2 requests a second


def symbols(path: Path = SYMBOLS) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def windows(start_s: int = START_S, last_s: int = LAST_S, step_s: int = STEP_S) -> list[tuple[int, int]]:
    """[from, to] request windows (inclusive candle starts), all ending at or before the last pre-cut candle."""
    out, s = [], start_s
    while s <= last_s:
        e = min(s + step_s - 3600, last_s)
        out.append((s, e))
        s = e + 3600
    return out


_last = [0.0]


def get(url: str) -> bytes:
    wait = MIN_GAP_S - (time.monotonic() - _last[0])
    if wait > 0:
        time.sleep(wait)
    for attempt in range(5):
        _last[0] = time.monotonic()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "T-lab-indexgap/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:   # back off on 429 / 5xx
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"failed after retries: {url}")


def fetch_one(tick: str, symbol: str, log) -> int:
    dest = OUT / f"kraken_{tick}_1h" / f"{symbol}.json"
    if dest.exists():
        return -1
    candles = []
    for s, e in windows():
        url = BASE_URL.format(tick=tick, symbol=symbol, start=s, end=e)
        body = get(url)
        d = json.loads(body)
        got = d.get("candles", [])
        bad = [c for c in got if int(c["time"]) // 1000 >= CUT_S]
        if bad:
            raise RuntimeError(f"{symbol} {tick}: candle at or after the cut")
        candles.extend(got)
        log.write(json.dumps({"url": url, "utc": datetime.now(timezone.utc).isoformat(), "tick": tick,
                              "symbol": symbol, "n": len(got), "sha256": hashlib.sha256(body).hexdigest()}) + "\n")
        log.flush()
    seen, uniq = set(), []
    for c in candles:
        if c["time"] not in seen:
            seen.add(c["time"])
            uniq.append(c)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps({"symbol": symbol, "tick": tick, "resolution": "1h", "candles": uniq}))
    tmp.replace(dest)
    return len(uniq)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch"])
    ap.add_argument("--ticks", default="spot,mark")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = symbols()
    if a.limit:
        rows = rows[:a.limit]
    with open(OUT / "fetch_log.jsonl", "a") as log:
        for tick in a.ticks.split(","):
            for r in rows:
                try:
                    n = fetch_one(tick, r["kraken"], log)
                except Exception as e:  # keep going; the symbol is retried on the next run
                    print(f"ERR {tick} {r['kraken']}: {e}", flush=True)
                    continue
                if n >= 0:
                    print(f"{tick} {r['kraken']} {n}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
