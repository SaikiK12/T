"""Acquire raw public OKX data for the later frozen "oracle echo" study. Data collection only.

No returns, spreads, correlations, performance or any market statistic is computed here. No credentials, no orders.

What one run writes under data/oracle_echo/ (nothing else is touched):
- index_components/{INDEX}.json: raw /api/v5/market/index-components response for AAPL-USD, NVDA-USD, TSLA-USD,
  AMZN-USD, wrapped with the UTC fetch timestamp and source URL;
- index_1h/{INDEX}.csv: tidy 1H history-index-candles (instId, ts, o, h, l, c) from 2026-06-09T00:00:00Z to now;
- mark_1h/{INSTID}.csv: tidy 1H history-mark-price-candles for the four stock X-Perps
  {AAPL,NVDA,TSLA,AMZN}-USD_UM_XPERP-310613 over the same window;
- raw/{kind}_{INSTID}.json: every raw page (source URL, UTC fetch time, rows) behind each tidy CSV, so the CSVs can
  be reproduced without re-calling the API;
- manifest.json: source URLs, fetch time, row counts, first/last ts, sha256 of every file written, gaps and failures.

Public endpoints only, eea.okx.com with www.okx.com fallback, no key. Pace: one request per >=0.21 s, retries with
backoff on rate limit / busy / transport errors; a series that still fails is recorded in the manifest and the run
continues. Candles the exchange flags as still forming (confirm != "1", sixth field of a raw row) are dropped from
the tidy CSVs (the raw pages keep them) and counted in the manifest. A history longer than the page cap raises
instead of being truncated. The run refuses to start when OUT/manifest.json already exists (the raw data is frozen
and hashed); pass --out with a new directory to acquire again.

usage: .venv/bin/python scripts/fetch_oracle_echo.py [--out DIR] [--start YYYY-MM-DD]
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
HOSTS = ("https://eea.okx.com/api/v5/", "https://www.okx.com/api/v5/")
PAUSE = 0.21
HOUR = 3_600_000
INDICES = ("AAPL-USD", "NVDA-USD", "TSLA-USD", "AMZN-USD")
XPERPS = tuple(f"{b}-USD_UM_XPERP-310613" for b in ("AAPL", "NVDA", "TSLA", "AMZN"))
DEFAULT_START = "2026-06-09"
MAX_PAGES = 100
COLS = ["instId", "ts", "o", "h", "l", "c"]
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def utc_iso(ms=None):
    return datetime.fromtimestamp((ms if ms is not None else time.time() * 1000) / 1000,
                                  timezone.utc).isoformat()


class Fetcher:
    """Polite public GET with retries; counts requests and remembers failures."""

    def __init__(self, pause=PAUSE, tries=4):
        self.pause, self.tries = pause, tries
        self.requests = 0
        self.failures = []

    def get(self, path):
        """GET an API path (no host) -> (data, url). Raises RuntimeError after retries on every host."""
        err = None
        for base in HOSTS:
            delay = 1.0
            for _ in range(self.tries):
                url = base + path
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "lab-research/1.0"})
                    with urllib.request.urlopen(req, timeout=30) as r:
                        d = json.load(r)
                    if not isinstance(d, dict):
                        raise ValueError(f"expected a JSON object, got {type(d).__name__}")
                    self.requests += 1
                    time.sleep(self.pause)
                    if d.get("code") == "0":
                        return d["data"], url
                    err = RuntimeError(f"code {d.get('code')} {d.get('msg')}")
                    if d.get("code") not in ("50011", "50013"):   # rate limit / busy: retry; else give up host
                        break
                except (urllib.error.URLError, OSError, ValueError) as e:
                    err = e
                    self.requests += 1
                    time.sleep(self.pause)
                time.sleep(delay)
                delay *= 2
        raise RuntimeError(f"{path}: {err}")


def pages(fetch, path, start_ms, max_pages=MAX_PAGES):
    """Walk a history endpoint newest-first back to start_ms. Returns (raw_rows, page_records).

    Raises RuntimeError when max_pages is used up before the history ends (it would be silently truncated).
    """
    rows, recs, after = [], [], ""
    for _ in range(max_pages):
        data, url = fetch.get(path + (f"&after={after}" if after else ""))
        if not isinstance(data, list) or any(not isinstance(x, (list, tuple)) or len(x) < 5 for x in data):
            raise RuntimeError(f"{path}: unexpected page shape {str(data)[:120]!r}")
        recs.append({"url": url, "fetched_utc": utc_iso(), "rows": data})
        if not data:
            break
        rows += data
        oldest = int(data[-1][0])
        if oldest <= start_ms or len(data) < 100:
            break
        if str(oldest) == after:
            break
        after = str(oldest)
    else:
        raise RuntimeError(f"{path}: page cap {max_pages} reached before start; history would be truncated")
    return rows, recs


def drop_forming(raw):
    """Drop raw rows whose confirm flag (6th field) is present and not "1": the candle is still forming.

    Returns (kept_rows, dropped_count). Rows without the flag are kept.
    """
    kept = [x for x in raw if len(x) < 6 or str(x[5]) == "1"]
    return kept, len(raw) - len(kept)


def tidy(raw, inst, start_ms, end_ms):
    """Raw [ts,o,h,l,c,...] rows -> deduplicated dicts in [start_ms, end_ms], ascending ts."""
    seen = {}
    for x in raw:
        ts = int(x[0])
        if start_ms <= ts <= end_ms:
            seen[ts] = {"instId": inst, "ts": ts, "o": x[1], "h": x[2], "l": x[3], "c": x[4]}
    return [seen[t] for t in sorted(seen)]


def gaps(rows):
    """Missing hourly slots between first and last ts (raw acquisition QA, not a market statistic)."""
    if len(rows) < 2:
        return []
    have = {r["ts"] for r in rows}
    return [t for t in range(rows[0]["ts"], rows[-1]["ts"] + 1, HOUR) if t not in have]


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data" / "oracle_echo"))
    ap.add_argument("--start", default=DEFAULT_START, help="UTC date YYYY-MM-DD (inclusive)")
    a = ap.parse_args(argv)
    out = Path(a.out)
    if (out / "manifest.json").exists():
        print(f"refusing to run: {out / 'manifest.json'} already exists (raw data is frozen and hashed); "
              "pass --out with a new directory", file=sys.stderr)
        return 2
    start_ms = int(datetime.strptime(a.start, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)
    end_ms = int(time.time() * 1000)
    fetch = Fetcher()
    t0 = time.time()
    failures = []

    # (1) current index components, raw JSON + UTC fetch timestamp
    components = []
    for idx in INDICES:
        path = f"market/index-components?index={idx}"
        try:
            data, url = fetch.get(path)
            if not isinstance(data, dict):
                raise RuntimeError(f"unexpected index-components shape {type(data).__name__}")
            rec = {"fetched_utc": utc_iso(), "url": url, "response": {"code": "0", "data": data, "msg": ""}}
            p = out / "index_components" / f"{idx}.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(rec, indent=1) + "\n")
            components.append({"index": idx, "url": url, "fetched_utc": rec["fetched_utc"],
                               "n_components": len(data.get("components", [])), "index_ts": data.get("ts")})
            log(f"{idx} components: {len(data.get('components', []))} rows")
        except Exception as e:  # noqa: BLE001 - one index must not stop the others
            failures.append(f"{idx} index-components: {type(e).__name__}: {e}")
            log(f"{idx} components FAILED: {e}")

    # (2) paginated 1H index and mark-price candles
    jobs = [("index_1h", idx, f"market/history-index-candles?instId={idx}&bar=1H&limit=100") for idx in INDICES]
    jobs += [("mark_1h", x, f"market/history-mark-price-candles?instId={x}&bar=1H&limit=100") for x in XPERPS]
    series = []
    dropped_total = 0
    for kind, inst, path in jobs:
        rec = {"kind": kind, "instId": inst, "endpoint": path.split("?")[0]}
        try:
            raw, page_recs = pages(fetch, path, start_ms)
            raw, n_forming = drop_forming(raw)
            rows = tidy(raw, inst, start_ms, end_ms)
            write_csv(out / kind / f"{inst}.csv", rows)
            raw_path = out / "raw" / f"{kind}_{inst}.json"
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            raw_path.write_text(json.dumps({"instId": inst, "kind": kind, "bar": "1H", "endpoint": path,
                                            "window": {"start_ms": start_ms, "end_ms": end_ms},
                                            "fetched_utc": utc_iso(), "pages": page_recs},
                                           separators=(",", ":")) + "\n")
            missing = gaps(rows)
            dropped_total += n_forming
            rec.update(rows=len(rows), pages=len(page_recs), dropped_forming=n_forming,
                       first_ts=rows[0]["ts"] if rows else None,
                       first_utc=utc_iso(rows[0]["ts"]) if rows else None,
                       last_ts=rows[-1]["ts"] if rows else None,
                       last_utc=utc_iso(rows[-1]["ts"]) if rows else None,
                       missing_hours=len(missing), missing_ts=missing[:50])
            log(f"{inst} {kind}: {len(rows)} rows, {len(page_recs)} pages, "
                f"{rec['first_utc']} .. {rec['last_utc']}, missing {len(missing)}")
        except Exception as e:  # noqa: BLE001 - one series must not stop the others
            failures.append(f"{inst} {kind}: {type(e).__name__}: {e}")
            rec["error"] = f"{type(e).__name__}: {e}"
            log(f"{inst} {kind} FAILED: {e}")
        series.append(rec)

    # (3) manifest with sha256 of every file written
    out.mkdir(parents=True, exist_ok=True)   # every series may have failed: still write the manifest
    files = {}
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            files[str(p.relative_to(out))] = {"sha256": sha256(p), "bytes": p.stat().st_size}
    manifest = {
        "study": "oracle_echo",
        "note": "Raw public OKX acquisition only; no returns, spreads, correlations, performance or market statistics.",
        "created_utc": utc_iso(),
        "source": {"hosts": list(HOSTS), "auth": "none",
                   "endpoints": ["/api/v5/market/index-components",
                                 "/api/v5/market/history-index-candles",
                                 "/api/v5/market/history-mark-price-candles"]},
        "window": {"start_utc": utc_iso(start_ms), "start_ms": start_ms,
                   "end_utc": utc_iso(end_ms), "end_ms": end_ms, "bar": "1H"},
        "pacing_seconds": PAUSE,
        "requests": fetch.requests,
        "elapsed_seconds": round(time.time() - t0, 1),
        "index_components": components,
        "series": series,
        "dropped_forming_total": dropped_total,
        "files": files,
        "failures": failures,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    log(f"done: {fetch.requests} requests in {time.time() - t0:.0f}s; failures {len(failures)}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())