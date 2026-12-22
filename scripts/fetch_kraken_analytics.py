"""Kraken Futures public market analytics for every PF_ perp whose asset also trades on Hyperliquid's main dex,
cut before 2026-10-01 00:00 UTC (KRAKENWHY unit, 2026-12-22).

Source (public, no key, no order): GET https://futures.kraken.com/api/charts/v1/analytics/<symbol>/<type>
?since=<unix s>&interval=<s>&to=<unix s>. The docs copy is
research/intake/funding_notional_20261103/kraken_eea_20261106/kraken_analytics_docs.txt. A page holds at most 2,000
buckets and says `more` when the range continues; buckets are labelled by their start time.

The cut: Kraken funding and price rows from 2026-10-01 on are reserved (R569 and other forward lanes). Every request
asks `to` = cut - 1 s, and every answer is cut again in memory: a bucket is kept only when it ends at or before the
cut (ts + interval <= cut). Only kept buckets are written. The raw body's sha256 and the number of dropped buckets are
logged, never their values.

Universe: data/allvenue_funding/kraken/contracts.csv PF_ rows whose `asset` is in
data/allvenue_funding/hyperliquid/contracts.csv with an empty `dex` (the main dex). Both lists are the venues'
listings as fetched on 2026-12-21, so contracts delisted before then are missing (survivorship).

Writes data/kraken_analytics_20261222/ (gitignored; provenance docs/provenance/kraken_analytics_20261222.json):
  daily/<type>/<symbol>.json    every daily bucket from the first served one (2023-03-07 at the earliest) to 09-30
  hourly/<type>/<symbol>.json   hourly long-short-info from 2025-12-01 (Kraken perp funding starts 2025-12-17)
  universe.csv                  symbol, asset, multiplier, listed_ms
  fetch_log.jsonl               per series: pages, kept, dropped, raw sha256 per page, fetched_utc
Each series file is {"symbol", "type", "interval", "timestamp": [...], "data": <the API's data, cut>}.
Resumable: a series whose file exists is skipped. Throttle: at most 2 requests per second, backoff on 429/5xx.

usage: python scripts/fetch_kraken_analytics.py [--out DIR] [--types ...] [--symbols ...] [--no-hourly]
"""
import argparse
import csv
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "kraken_analytics_20261222"
POOL = ROOT / "data" / "allvenue_funding"

CUT_S = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp())      # first reserved instant
DAILY_SINCE = int(datetime(2023, 1, 1, tzinfo=timezone.utc).timestamp())  # before the first served bucket
HOURLY_SINCE = int(datetime(2025, 12, 1, tzinfo=timezone.utc).timestamp())
URL = "https://futures.kraken.com/api/charts/v1/analytics/{sym}/{typ}?since={since}&interval={iv}&to={to}"
DAILY_TYPES = ["open-interest", "long-short-info", "long-short-ratio", "top-traders", "aggressor-differential",
               "liquidation-volume", "cvd", "trade-volume"]
HOURLY_TYPES = ["long-short-info"]
PAGE = 2000
MIN_GAP = 0.5   # seconds between request starts: at most 2 per second

_last = [0.0]


def cut_series(timestamps, data, interval, cut=CUT_S):
    """Keep the buckets that end at or before `cut` (ts + interval <= cut).

    `data` is the API's data: a list aligned with `timestamps` (numbers, strings or OHLC lists) or a dict, possibly
    nested, of such lists. Every aligned list is cut with the same mask; a list of another length raises, so nothing
    unaligned is written. Returns (timestamps, data, dropped)."""
    keep = [ts + interval <= cut for ts in timestamps]
    n = len(timestamps)

    def apply(node):
        if isinstance(node, dict):
            return {k: apply(v) for k, v in node.items()}
        if isinstance(node, list):
            if len(node) != n:
                raise ValueError(f"data list of length {len(node)} not aligned with {n} timestamps")
            return [v for v, k in zip(node, keep) if k]
        raise ValueError(f"unexpected data node {type(node).__name__}")

    kept_ts = [ts for ts, k in zip(timestamps, keep) if k]
    return kept_ts, apply(data), n - len(kept_ts)


def merge(a, b):
    """Concatenate two cut pages of the same shape."""
    if a is None:
        return b
    if isinstance(a, dict):
        return {k: merge(a[k], b[k]) for k in a}
    return a + b


def fetch(url, tries=6):
    for i in range(tries):
        wait = _last[0] + MIN_GAP - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "lab-research/1.0 (public analytics)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code not in (429, 500, 502, 503, 504) or i == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if i == tries - 1:
                raise
        time.sleep(5 * 2 ** i)
    return None


def fetch_series(sym, typ, interval, since, cut=CUT_S):
    """All pages from `since` to the cut; returns (timestamps, data, log) with only kept buckets."""
    ts_all, data_all, pages, dropped = [], None, [], 0
    s = since
    while s < cut:
        raw = fetch(URL.format(sym=sym, typ=typ, since=s, iv=interval, to=cut - 1))
        if raw is None:
            pages.append({"since": s, "status": 404})
            break
        body = json.loads(raw)
        res = body.get("result") or {}
        ts = res.get("timestamp") or []
        page = {"since": s, "raw_sha256": hashlib.sha256(raw).hexdigest(), "n": len(ts),
                "errors": body.get("errors") or []}
        if ts:
            kts, kdata, d = cut_series(ts, res.get("data"), interval, cut)
            dropped += d
            if ts_all and kts and kts[0] <= ts_all[-1]:          # overlap between pages: keep the new tail only
                first = sum(1 for t in kts if t <= ts_all[-1])
                kts, kdata = _tail(kts, kdata, first)
            ts_all += kts
            data_all = merge(data_all, kdata) if kts else data_all
            nxt = ts[-1] + interval
        else:
            nxt = s + PAGE * interval                              # empty window before the first served bucket
        pages.append(page)
        if not res.get("more") or nxt <= s:
            break
        s = nxt
    return ts_all, data_all, {"pages": pages, "kept": len(ts_all), "dropped": dropped}


def _tail(ts, data, first):
    def apply(node):
        if isinstance(node, dict):
            return {k: apply(v) for k, v in node.items()}
        return node[first:]
    return ts[first:], apply(data)


def universe(pool=POOL):
    with open(pool / "kraken" / "contracts.csv") as f:
        kr = list(csv.DictReader(f))
    with open(pool / "hyperliquid" / "contracts.csv") as f:
        hl = {r["asset"] for r in csv.DictReader(f) if not r["dex"]}
    return [r for r in kr if r["symbol"].startswith("PF_") and r["asset"] in hl]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--types", nargs="*", default=DAILY_TYPES)
    ap.add_argument("--symbols", nargs="*", default=None)
    ap.add_argument("--no-hourly", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    uni = universe()
    with open(out / "universe.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "asset", "multiplier", "listed_ms"])
        for r in uni:
            w.writerow([r["symbol"], r["asset"], r["multiplier"], r["listed_ms"]])
    syms = [r["symbol"] for r in uni if a.symbols is None or r["symbol"] in a.symbols]
    jobs = [(s, t, 86400, DAILY_SINCE, "daily") for t in a.types for s in syms]
    if not a.no_hourly:
        jobs += [(s, t, 3600, HOURLY_SINCE, "hourly") for t in HOURLY_TYPES for s in syms]
    done = 0
    for sym, typ, iv, since, sub in jobs:
        path = out / sub / typ / f"{sym}.json"
        if path.exists():
            continue
        ts, data, log = fetch_series(sym, typ, iv, since)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"symbol": sym, "type": typ, "interval": iv, "timestamp": ts, "data": data},
                                  separators=(",", ":")))
        tmp.replace(path)
        log.update(symbol=sym, type=typ, interval=iv, since=since, cut=CUT_S,
                   fetched_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        with open(out / "fetch_log.jsonl", "a") as f:
            f.write(json.dumps(log) + "\n")
        done += 1
        if done % 25 == 0:
            print(f"{done} series fetched ({sub}/{typ} {sym}: kept {log['kept']})", flush=True)
    print(f"done: {done} new series, {len(jobs)} jobs", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
