"""Track B ETF fixing-hour data: Binance 1-minute klines for BTCUSDT and ETHUSDT, USD-M perp and spot.

- Source: https://data.binance.vision public archives, monthly zips
  data/<futures/um|spot>/monthly/klines/<SYMBOL>/1m/<SYMBOL>-1m-<YYYY-MM>.zip for --start .. the latest full month,
  then the daily zips .../daily/klines/... for the current month up to yesterday (UTC). Each zip is checked against
  the sha256 in the .CHECKSUM file Binance publishes next to it; a mismatch is retried, then recorded as an error.
- Kept raw (zips are small): data/binance_1m/<um|spot>/<SYMBOL>/<SYMBOL>-1m-<period>.zip.
- data/binance_1m/manifest.json: per file url, http status, bytes, sha256, checksum_ok, rows (data lines, any header
  excluded), first/last open time as written in the file. Spot files from 2025-01 write times in microseconds,
  futures files in milliseconds; the manifest records the raw values and their unit.
- Resumable: an ok entry whose zip is present at the recorded size is skipped. 2020 is never requested.

The script counts rows and bytes only; it computes no price change.
usage: python scripts/fetch_binance_klines_1m.py [--start 2023-01] [--symbols BTCUSDT ETHUSDT] [--markets um spot]
           [--workers 8] [--today YYYY-MM-DD]
       python scripts/fetch_binance_klines_1m.py --provenance    (writes docs/provenance/binance_1m.json)
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "binance_1m"
BASE = "https://data.binance.vision/data"
MARKETS = {"um": "futures/um", "spot": "spot"}
FIRST_YEAR = 2021                                  # 2020 Binance rows are a reserved sample (docs/GATES.md)
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def periods(start, today):
    """Monthly periods 'YYYY-MM' from start to the last full month before today, then daily 'YYYY-MM-DD' of today's
    month before today."""
    y, m = (int(x) for x in start.split("-"))
    if y < FIRST_YEAR:
        raise ValueError(f"{start}: {y} is a reserved sample (docs/GATES.md)")
    out = []
    while (y, m) < (today.year, today.month):
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    d = dt.date(today.year, today.month, 1)
    while d < today:
        out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def url(market, symbol, period):
    if int(period[:4]) < FIRST_YEAR:
        raise ValueError(f"{period}: reserved sample")
    freq = "daily" if len(period) == 10 else "monthly"
    return f"{BASE}/{MARKETS[market]}/{freq}/klines/{symbol}/1m/{symbol}-1m-{period}.zip"


def parse_checksum(text):
    """'<sha256>  <file name>' -> (sha256 lowercase, file name)."""
    parts = text.strip().split()
    if len(parts) < 1 or len(parts[0]) != 64 or any(c not in "0123456789abcdefABCDEF" for c in parts[0]):
        raise ValueError(f"bad CHECKSUM line: {text[:100]!r}")
    return parts[0].lower(), (parts[1] if len(parts) > 1 else "")


def count_rows(data):
    """Zip bytes -> (rows, first open time, last open time); a header line (open_time,...) is not counted."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        lines = z.read(z.namelist()[0]).decode().splitlines()
    rows = [ln for ln in lines if ln and ln[0].isdigit()]
    if not rows:
        return 0, None, None
    return len(rows), int(rows[0].split(",")[0]), int(rows[-1].split(",")[0])


def time_unit(t):
    return None if t is None else ("us" if t > 10 ** 14 else "ms")


def get(session, u, tries=4):
    for i in range(tries):
        try:
            r = session.get(u, timeout=(20, 120))
            if r.status_code in (403, 404):
                return r.status_code, None
            r.raise_for_status()
            return r.status_code, r.content
        except requests.RequestException as e:
            if i == tries - 1:
                raise
            log("retry", u, repr(e)[:120])
            time.sleep(2 ** (i + 1))


def job(market, symbol, period, session, root=OUT):
    u = url(market, symbol, period)
    dest = root / market / symbol / f"{symbol}-1m-{period}.zip"
    base = {"url": u, "market": market, "symbol": symbol, "period": period,
            "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    for attempt in range(2):
        status, data = get(session, u)
        if data is None:
            return {**base, "status": "missing", "http": status}
        cs_status, cs = get(session, u + ".CHECKSUM")
        if cs is None:
            return {**base, "status": "error", "http": status, "error": f"CHECKSUM http {cs_status}"}
        want, _ = parse_checksum(cs.decode())
        got = hashlib.sha256(data).hexdigest()
        if got == want:
            break
    else:
        return {**base, "status": "error", "http": status, "sha256": got, "checksum": want, "checksum_ok": False}
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = Path(str(dest) + ".part")
    part.write_bytes(data)
    os.replace(part, dest)
    rows, first, last = count_rows(data)
    return {**base, "status": "ok", "http": status, "bytes": len(data), "sha256": got, "checksum_ok": True,
            "rows": rows, "first_open": first, "last_open": last, "time_unit": time_unit(first),
            "path": dest.relative_to(ROOT).as_posix()}


def is_done(entry, root=ROOT):
    return bool(entry) and entry.get("status") == "ok" and (root / entry["path"]).exists() and \
        (root / entry["path"]).stat().st_size == entry["bytes"]


def write_provenance(root=OUT):
    """docs/provenance/binance_1m.json via scripts/data_provenance.py, plus source, checksum and missing notes."""
    import subprocess
    subprocess.run([sys.executable, str(ROOT / "scripts" / "data_provenance.py"), str(root), "--source", BASE,
                    "--script", "python scripts/fetch_binance_klines_1m.py", "--hourly"], check=True,
                   stdout=subprocess.DEVNULL)
    dest = ROOT / "docs" / "provenance" / f"{root.name}.json"
    rec = json.loads(dest.read_text())
    ents = json.loads((root / "manifest.json").read_text())["entries"]
    fetched = sorted(e["fetched_utc"] for e in ents.values() if "fetched_utc" in e)
    periods_ = sorted(e["period"] for e in ents.values())
    rec["source"] = {m: f"{BASE}/{p}/<monthly|daily>/klines/<SYMBOL>/1m/<SYMBOL>-1m-<period>.zip" for m, p in
                     MARKETS.items()}
    rec.update({
        "fetched_utc": {"first": fetched[0] if fetched else None, "last": fetched[-1] if fetched else None},
        "license": "Binance public market data archive (data.binance.vision), free public download; kept in the "
                   "gitignored data/ folder.",
        "reserved_sample": "No 2020 period requested (docs/GATES.md reserves Binance 2020 rows); first period "
                           f"{periods_[0] if periods_ else None}, last {periods_[-1] if periods_ else None}.",
        "checksums": "every zip matched the sha256 of its published .CHECKSUM file"
                     if all(e.get("checksum_ok") for e in ents.values() if e["status"] == "ok") else "see manifest",
        "time_units": "open time in ms for USD-M; spot files from 2025-01 write microseconds (manifest time_unit)",
        "rows": sum(e.get("rows", 0) for e in ents.values()),
        "short_months": {k: e["rows"] for k, e in ents.items() if e["status"] == "ok" and len(e["period"]) == 7
                         and e["rows"] % 1440},
        "files_missing": sorted(k for k, e in ents.items() if e["status"] != "ok"),
    })
    dest.write_text(json.dumps(rec, indent=0) + "\n")
    log("wrote", dest.relative_to(ROOT))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--provenance", action="store_true", help="only write docs/provenance/binance_1m.json")
    ap.add_argument("--start", default="2023-01")
    ap.add_argument("--symbols", nargs="*", default=["BTCUSDT", "ETHUSDT"])
    ap.add_argument("--markets", nargs="*", default=["um", "spot"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--today", default=None, help="UTC date treated as today (default: now)")
    a = ap.parse_args(argv)
    if a.provenance:
        return write_provenance()
    today = dt.date.fromisoformat(a.today) if a.today else dt.datetime.now(dt.timezone.utc).date()
    mpath = OUT / "manifest.json"
    entries = json.loads(mpath.read_text())["entries"] if mpath.exists() else {}
    todo = [(mk, s, p) for mk in a.markets for s in a.symbols for p in periods(a.start, today)
            if not is_done(entries.get(f"{mk}/{s}/{p}"))]
    log(f"{len(todo)} files to fetch")
    lock, session = threading.Lock(), requests.Session()
    counts = {}
    with ThreadPoolExecutor(a.workers) as pool:
        futs = {pool.submit(job, mk, s, p, session): (mk, s, p) for mk, s, p in todo}
        for f in as_completed(futs):
            mk, s, p = futs[f]
            try:
                e = f.result()
            except Exception as ex:
                e = {"url": url(mk, s, p), "market": mk, "symbol": s, "period": p, "status": "error",
                     "error": repr(ex)[:300]}
            with lock:
                entries[f"{mk}/{s}/{p}"] = e
                OUT.mkdir(parents=True, exist_ok=True)
                part = Path(str(mpath) + ".part")
                part.write_text(json.dumps({"source": BASE, "entries": dict(sorted(entries.items()))}, indent=0))
                os.replace(part, mpath)
            counts[e["status"]] = counts.get(e["status"], 0) + 1
            log(e["status"], mk, s, p, e.get("rows"))
    log("done", counts)


if __name__ == "__main__":
    sys.exit(main())
