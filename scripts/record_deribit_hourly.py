"""Hourly GitHub snapshot of Deribit's BTC and ETH option chains: open interest, mark IV, mark price, underlying
and timestamp of every listed option, from one public request per currency (no key). Deribit serves only the
current chain, so a missing hour is lost. scripts/record_deribit_chain.py is frozen by several lanes and skips a
failed currency without marking the hour partial; this recorder is the GitHub writer.

R1456 (experiments/oi_absorb_deribit_v1) reads hourly files
`data/recorders/deribit_chain/<YYYY-MM-DD>/<HH>.parquet` with columns ts, base, strike, oi, and counts a file only
when its name matches `*.parquet`. A complete hour is written as `<HH>.parquet` with the same columns as the
frozen local recorder. A partial hour is written as `<HH>.parquet.partial` so R1456's glob does not count it, the
sidecar marks complete=false, and the process exits 1. A complete hour is never rewritten. A partial hour is retried.

usage: python scripts/record_deribit_hourly.py --out DIR
"""
import argparse
import hashlib
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

URL = "https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency={}&kind=option"
CURRENCIES = ("BTC", "ETH")
COLS = ["ts", "currency", "base", "instrument", "expiry_ms", "strike", "cp", "oi", "volume_usd", "mark_iv",
        "mark_price", "bid", "ask", "underlying_price", "underlying_index", "index_price"]
NAME = re.compile(r"^([A-Z0-9_]+)-(\d{1,2}[A-Z]{3}\d{2})-([0-9d.]+)-([CP])$")
MONTHS = {m: i for i, m in enumerate(("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV",
                                      "DEC"), 1)}
SCHEMA = pa.schema([
    ("ts", pa.int64()),
    ("currency", pa.string()),
    ("base", pa.string()),
    ("instrument", pa.string()),
    ("expiry_ms", pa.int64()),
    ("strike", pa.float64()),
    ("cp", pa.string()),
    ("oi", pa.float64()),
    ("volume_usd", pa.float64()),
    ("mark_iv", pa.float64()),
    ("mark_price", pa.float64()),
    ("bid", pa.float64()),
    ("ask", pa.float64()),
    ("underlying_price", pa.float64()),
    ("underlying_index", pa.string()),
    ("index_price", pa.float64()),
])
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def http(currency):
    req = urllib.request.Request(URL.format(currency), headers={"User-Agent": "lab/1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        payload = json.loads(r.read())
    if payload.get("error"):
        raise RuntimeError(payload["error"])
    result = payload.get("result")
    if not isinstance(result, list):
        raise RuntimeError(f"{currency}: response has no result list")
    return result, payload.get("usOut")


def parse(name):
    """(base, expiry at 08:00 UTC in ms, strike, 'C' or 'P') from e.g. BTC-27NOV26-73000-P; None otherwise."""
    m = NAME.match(name)
    if not m:
        return None
    base, day, strike, cp = m.groups()
    d = re.match(r"(\d{1,2})([A-Z]{3})(\d{2})", day)
    exp = datetime(2000 + int(d.group(3)), MONTHS[d.group(2)], int(d.group(1)), 8, tzinfo=timezone.utc)
    return base.split("_")[0], int(exp.timestamp() * 1000), float(strike.replace("d", ".")), cp


def _num(value):
    if value is None or value == "":
        return None
    return float(value)


def rows(currency, result, ts):
    out = []
    for o in result:
        p = parse(o.get("instrument_name", ""))
        if p is None:
            continue
        base, exp, k, cp = p
        out.append({"ts": ts, "currency": currency, "base": base, "instrument": o["instrument_name"],
                    "expiry_ms": exp, "strike": k, "cp": cp, "oi": _num(o.get("open_interest")),
                    "volume_usd": _num(o.get("volume_usd")), "mark_iv": _num(o.get("mark_iv")),
                    "mark_price": _num(o.get("mark_price")), "bid": _num(o.get("bid_price")),
                    "ask": _num(o.get("ask_price")), "underlying_price": _num(o.get("underlying_price")),
                    "underlying_index": o.get("underlying_index"), "index_price": _num(o.get("estimated_delivery_price"))})
    return out


def hour_paths(out, now):
    day = time.strftime("%Y-%m-%d", now)
    hh = time.strftime("%H", now)
    folder = Path(out) / day
    return folder / f"{hh}.parquet", folder / f"{hh}.parquet.partial", folder / f"{hh}.json"


def read_sidecar(path):
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def write_parquet(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist([{k: rec.get(k) for k in COLS} for rec in records], schema=SCHEMA)
    tmp = path.with_name(path.name + ".part")
    pq.write_table(table, tmp, compression="zstd")
    tmp.replace(path)
    return hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size


def write_sidecar(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def snapshot(get, ts):
    """Fetch every currency. A failure is recorded and the others still run."""
    currencies, records, failed = {}, [], []
    for c in CURRENCIES:
        t0 = int(time.time() * 1000)
        try:
            result, us_out = get(c)
            got = rows(c, result, ts)
            if not got:
                raise RuntimeError(f"{c}: empty option chain")
            records.extend(got)
            currencies[c] = {"ok": True, "rows": len(got), "fetched_at_ms": t0, "us_out": us_out, "error": None}
        except Exception as e:  # noqa: BLE001 - one currency failing must not drop the others
            failed.append(c)
            currencies[c] = {"ok": False, "rows": 0, "fetched_at_ms": t0, "us_out": None,
                             "error": f"{type(e).__name__}: {e}"}
            log(f"deribit hourly: {c} failed: {e}")
    return records, currencies, failed


def main(argv=None, get=http, now=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    now = time.gmtime() if now is None else now
    parquet_path, partial_path, side_path = hour_paths(a.out, now)
    prev = read_sidecar(side_path)
    if prev and prev.get("complete") is True and parquet_path.is_file():
        log(f"deribit hourly: {parquet_path.as_posix()} already complete")
        return 0
    ts = int(time.time() * 1000)
    records, currencies, failed = snapshot(get, ts)
    complete = not failed and all(currencies[c]["ok"] for c in CURRENCIES)
    hour = time.strftime("%Y-%m-%dT%H", now)
    doc = {
        "hour": hour,
        "complete": complete,
        "partial": not complete,
        "ts_ms": ts,
        "fetched_at": datetime.fromtimestamp(ts / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "currencies": currencies,
        "failed": failed,
        "rows": len(records),
        "file": None,
        "sha256": None,
        "bytes": 0,
        "source": URL,
        "columns": COLS,
    }
    target = parquet_path if complete else partial_path
    if records:
        digest, nbytes = write_parquet(target, records)
        if complete and partial_path.exists():
            partial_path.unlink()
        if not complete and parquet_path.exists():
            parquet_path.unlink()
        doc["file"] = f"{target.parent.name}/{target.name}"
        doc["sha256"] = digest
        doc["bytes"] = nbytes
        counts = ", ".join(f"{c} {currencies[c]['rows']}" for c in CURRENCIES)
        log(f"deribit hourly: {len(records)} options ({counts}) complete={complete} -> {target.as_posix()}")
    else:
        for leftover in (parquet_path, partial_path):
            if leftover.exists():
                leftover.unlink()
        log("deribit hourly: nothing read")
    write_sidecar(side_path, doc)
    return 0 if complete else 1


if __name__ == "__main__":
    sys.exit(main())
