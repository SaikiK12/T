"""Track B forced-flow data: Tardis free first-of-month liquidation prints and 100 ms trade bars (no key).

- Source: https://datasets.tardis.dev/v1/<exchange>/<type>/<YYYY>/<MM>/01/<SYMBOL>.csv.gz (302 redirect to the file,
  followed). Only the first day of each month is free; any other day returns 401. Columns of both types:
  exchange,symbol,timestamp,local_timestamp,id,side,price,amount (timestamps in microseconds since epoch).
- Side conventions (https://docs.tardis.dev/downloadable-csv-files/data-types): liquidations `buy` = a short position
  was liquidated, `sell` = a long position was liquidated; trades `side` = the liquidity taker (aggressor) side.
  `amount` is in exchange units: base coin on binance-futures and bybit linear, contracts on okex-swap (convert with
  ctVal from data/tardis_free/okx_instruments.json).
- Liquidations: the grouped PERPETUALS file of each exchange-day, kept raw at
  data/tardis_free/liquidations/<exchange>/<YYYY-MM-01>.csv.gz.
- Trades: each file is downloaded to data/tardis_free/_tmp, hashed, then reduced to 100 ms bars on the exchange
  timestamp, data/tardis_free/bars100ms/<exchange>/<SYMBOL>/<YYYY-MM-01>.parquet with columns t_ms (bucket start, ms),
  first, last, low, high (price), buy_qty, sell_qty (exchange amount units), buy_notional, sell_notional (quote
  currency; okex-swap uses price * amount * ctVal), n (trades, all sides). Only buckets with a trade are written. The
  raw gz is deleted unless --keep-raw (then kept under data/tardis_free/trades_raw/).
- data/tardis_free/manifest.json: one entry per exchange-type-symbol-day with url, http status, bytes, sha256 of the raw
  download, rows, first/last exchange timestamp, local path, status ok / missing (400, 401, 404 or an empty file) /
  error (transient, retried on the next run). Resumable: an ok or missing entry whose output is present is skipped.
- Reserved samples (docs/GATES.md): no 2020 day is ever requested; the date helpers refuse it.

The script counts rows and bytes only; it computes no price change.
usage: python scripts/fetch_tardis_free.py [--exchanges binance-futures,bybit,okex-swap] [--types liquidations,trades]
           [--start 2021-01] [--end 2026-12] [--symbols SYM ...] [--workers 8] [--keep-raw] [--limit N]
           [--retry-missing] [--okx-instruments]
       python scripts/fetch_tardis_free.py --provenance    (writes docs/provenance/tardis_free.json)
"""
import argparse
import gzip
import hashlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pacsv
import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "tardis_free"
BASE = "https://datasets.tardis.dev/v1"
OKX_INSTRUMENTS = "https://www.okx.com/api/v5/public/instruments?instType=SWAP"
EXCHANGES = ("binance-futures", "bybit", "okex-swap")
TYPES = ("liquidations", "trades")
SYMBOLS = {"binance-futures": ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT"],
           "bybit": ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT"],
           "okex-swap": ["BTC-USDT-SWAP", "ETH-USDT-SWAP", "SOL-USDT-SWAP", "XRP-USDT-SWAP", "DOGE-USDT-SWAP"]}
LIQ_SYMBOL = "PERPETUALS"
FIRST_YEAR = 2021                                  # 2020 is a reserved sample: never requested
MISSING_HTTP = (400, 401, 403, 404)
BAR_COLS = ["t_ms", "first", "last", "low", "high", "buy_qty", "sell_qty", "buy_notional", "sell_notional", "n"]
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def check_day(day):
    """'YYYY-MM-01' -> itself; refuses any non-first day and any day before 2021 (reserved sample)."""
    y, m, d = (int(x) for x in day.split("-"))
    if y < FIRST_YEAR:
        raise ValueError(f"{day}: {y} is a reserved sample (docs/GATES.md); no day before {FIRST_YEAR}-01-01")
    if d != 1 or not 1 <= m <= 12:
        raise ValueError(f"{day}: only the first day of a month is free on Tardis")
    return day


def month_days(start, end):
    """First-of-month days from 'YYYY-MM' start to 'YYYY-MM' end inclusive."""
    y, m = (int(x) for x in start.split("-"))
    ey, em = (int(x) for x in end.split("-"))
    out = []
    while (y, m) <= (ey, em):
        out.append(check_day(f"{y:04d}-{m:02d}-01"))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def url(exchange, typ, day, symbol):
    check_day(day)
    y, m, d = day.split("-")
    return f"{BASE}/{exchange}/{typ}/{y}/{m}/{d}/{symbol}.csv.gz"


def key(typ, exchange, symbol, day):
    return f"{typ}/{exchange}/{symbol}/{day}"


def out_path(typ, exchange, symbol, day, root=OUT):
    if typ == "liquidations":
        return root / "liquidations" / exchange / f"{day}.csv.gz"
    return root / "bars100ms" / exchange / symbol / f"{day}.parquet"


def is_done(entry, path, retry_missing=False):
    """True when a manifest entry needs no new request: ok with its output present at the recorded size, or missing."""
    if not entry:
        return False
    if entry.get("status") == "missing":
        return not retry_missing
    if entry.get("status") != "ok":
        return False
    p = Path(path)
    return p.exists() and p.stat().st_size == entry.get("out_bytes")


def download(u, dest, tries=4, session=None):
    """GET u (redirects followed) into dest via dest.part. Returns (http status, bytes, sha256 or None)."""
    get = (session or requests).get
    part = Path(str(dest) + ".part")
    for i in range(tries):
        try:
            with get(u, stream=True, timeout=(20, 120), allow_redirects=True) as r:
                if r.status_code in MISSING_HTTP:
                    return r.status_code, 0, None
                if r.status_code != 200:
                    raise IOError(f"http {r.status_code}")
                h, n = hashlib.sha256(), 0
                with open(part, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                        h.update(chunk)
                        n += len(chunk)
            os.replace(part, dest)
            return 200, n, h.hexdigest()
        except (requests.RequestException, IOError) as e:
            if part.exists():
                part.unlink()
            if i == tries - 1:
                raise
            log("retry", u, repr(e)[:120])
            time.sleep(2 ** (i + 1))


def read_trades(path):
    """Raw Tardis CSV.gz -> pyarrow table of timestamp, side, price, amount."""
    conv = pacsv.ConvertOptions(include_columns=["timestamp", "side", "price", "amount"],
                                column_types={"timestamp": pa.int64(), "side": pa.string(), "price": pa.float64(),
                                              "amount": pa.float64()})
    with pa.input_stream(str(path), compression="gzip") as s:
        return pacsv.read_csv(s, convert_options=conv)


def side_codes(side):
    """'buy' -> 1, 'sell' -> -1, anything else -> 0 (int8); a pyarrow array, list or numpy array; codes pass through."""
    if isinstance(side, (pa.Array, pa.ChunkedArray)):
        buy = pc.equal(side, "buy").fill_null(False).to_numpy(zero_copy_only=False)
        sell = pc.equal(side, "sell").fill_null(False).to_numpy(zero_copy_only=False)
        return (buy.astype("int8") - sell.astype("int8"))
    side = np.asarray(side)
    if side.dtype.kind in "iu":
        return side.astype("int8")
    side = side.astype(str)
    return ((side == "buy").astype("int8") - (side == "sell").astype("int8"))


def bars_100ms(ts_us, side, price, amount, ct_val=1.0):
    """100 ms bars on the exchange timestamp: rows in file order, stable-sorted by timestamp.

    ts_us int64 microseconds, side array of 'buy'/'sell'/other, price, amount (exchange units). Notional is
    price * amount * ct_val. Trades of unknown side count in n and the price fields, in neither side's sums."""
    ts_us, price, amount = np.asarray(ts_us, "int64"), np.asarray(price, "float64"), np.asarray(amount, "float64")
    side = side_codes(side)
    if len(ts_us) == 0:
        return pd.DataFrame({c: pd.Series(dtype="int64" if c in ("t_ms", "n") else "float64") for c in BAR_COLS})
    o = np.argsort(ts_us, kind="stable")
    ts_us, side, price, amount = ts_us[o], side[o], price[o], amount[o]
    b = ts_us // 100_000
    starts = np.flatnonzero(np.r_[True, b[1:] != b[:-1]])
    ends = np.r_[starts[1:], len(b)] - 1
    buy, sell = side == 1, side == -1
    notional = price * amount * ct_val
    red = lambda x: np.add.reduceat(x, starts)
    return pd.DataFrame({"t_ms": b[starts] * 100, "first": price[starts], "last": price[ends],
                         "low": np.minimum.reduceat(price, starts), "high": np.maximum.reduceat(price, starts),
                         "buy_qty": red(np.where(buy, amount, 0.0)), "sell_qty": red(np.where(sell, amount, 0.0)),
                         "buy_notional": red(np.where(buy, notional, 0.0)),
                         "sell_notional": red(np.where(sell, notional, 0.0)),
                         "n": (ends - starts + 1).astype("int64")})


def count_liquidations(path, symbols):
    """Rows, first/last timestamp and per-symbol/side row counts of a raw liquidation file (counts only)."""
    conv = pacsv.ConvertOptions(include_columns=["symbol", "timestamp", "side"],
                                column_types={"symbol": pa.string(), "timestamp": pa.int64(), "side": pa.string()})
    with pa.input_stream(str(path), compression="gzip") as s:
        t = pacsv.read_csv(s, convert_options=conv).to_pandas()
    per = {s: {"buy": int(((t.symbol == s) & (t.side == "buy")).sum()),
               "sell": int(((t.symbol == s) & (t.side == "sell")).sum())} for s in symbols}
    return {"rows": int(len(t)), "first_ts_us": int(t.timestamp.min()) if len(t) else None,
            "last_ts_us": int(t.timestamp.max()) if len(t) else None, "universe_rows": per,
            "sides": {k: int(v) for k, v in t.side.value_counts().items()}}


def gz_is_empty(path):
    """True when a gz holds no data row (Tardis serves a ~20 byte empty file for days without data)."""
    with gzip.open(path, "rt") as f:
        f.readline()
        return f.readline() == ""


class Manifest:
    def __init__(self, path):
        self.path, self.lock = Path(path), threading.Lock()
        self.entries = json.loads(self.path.read_text())["entries"] if self.path.exists() else {}

    def get(self, k):
        return self.entries.get(k)

    def put(self, k, entry):
        with self.lock:
            self.entries[k] = entry
            self.path.parent.mkdir(parents=True, exist_ok=True)
            part = Path(str(self.path) + ".part")
            part.write_text(json.dumps({"source": BASE, "entries": dict(sorted(self.entries.items()))}, indent=0))
            os.replace(part, self.path)


def okx_ct_vals(root=OUT, fetch=False, symbols=SYMBOLS["okex-swap"]):
    """{instId: ctVal} for the OKX swaps, from root/okx_instruments.json (fetched when absent or fetch=True)."""
    p = root / "okx_instruments.json"
    if fetch or not p.exists():
        r = requests.get(OKX_INSTRUMENTS, timeout=30)
        r.raise_for_status()
        rows = [x for x in r.json()["data"] if x["instId"] in symbols]
        keep = ("instId", "ctVal", "ctMult", "ctValCcy", "ctType", "settleCcy", "tickSz", "lotSz", "minSz", "listTime")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"url": OKX_INSTRUMENTS, "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                 "note": "current values; historical ctVal assumed unchanged",
                                 "instruments": [{k: x.get(k) for k in keep} for x in rows]}, indent=1) + "\n")
    rows = json.loads(p.read_text())["instruments"]
    # The frozen runners (scripts/run_b_liqflow.py ctvals, imported by run_b_liqlag.py) read ctVal alone. Refuse any
    # instrument with ctMult != 1 so bar notionals and runner prices can never use different contract sizes.
    odd = [x["instId"] for x in rows if float(x.get("ctMult") or 1) != 1.0]
    if odd:
        raise ValueError(f"ctMult != 1 for {odd}: the frozen runners read ctVal alone; add a runner that uses "
                         "ctVal * ctMult before fetching these")
    return {x["instId"]: float(x["ctVal"]) for x in rows}


def job(typ, exchange, symbol, day, man, root, keep_raw, ct_val, session):
    u = url(exchange, typ, day, symbol)
    dest = out_path(typ, exchange, symbol, day, root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    k = key(typ, exchange, symbol, day)
    base = {"url": u, "type": typ, "exchange": exchange, "symbol": symbol, "day": day,
            "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    raw = dest if typ == "liquidations" else root / "_tmp" / f"{exchange}_{symbol}_{day}.csv.gz"
    raw.parent.mkdir(parents=True, exist_ok=True)
    try:
        status, nbytes, digest = download(u, raw, session=session)
    except Exception as e:                        # transient after retries: recorded, retried on the next run
        man.put(k, {**base, "status": "error", "error": repr(e)[:300]})
        return k, "error"
    if status != 200:
        man.put(k, {**base, "status": "missing", "http": status})
        return k, "missing"
    entry = {**base, "http": status, "bytes": nbytes, "sha256": digest}
    if gz_is_empty(raw):
        raw.unlink()
        man.put(k, {**entry, "status": "missing", "reason": "empty file", "rows": 0})
        return k, "missing"
    if typ == "liquidations":
        c = count_liquidations(raw, SYMBOLS[exchange])
        man.put(k, {**entry, **c, "status": "ok", "path": dest.relative_to(ROOT).as_posix(),
                    "out_bytes": dest.stat().st_size})
        return k, "ok"
    t = read_trades(raw)
    ts = t.column("timestamp").to_numpy()
    codes = side_codes(t.column("side"))
    bars = bars_100ms(ts, codes, t.column("price").to_numpy(), t.column("amount").to_numpy(), ct_val)
    sides = {"buy": int((codes == 1).sum()), "sell": int((codes == -1).sum()), "other": int((codes == 0).sum())}
    del t
    part = Path(str(dest) + ".part")
    bars.to_parquet(part, index=False, compression="zstd")
    os.replace(part, dest)
    extra = {}
    if keep_raw:
        kept = root / "trades_raw" / exchange / symbol / f"{day}.csv.gz"
        kept.parent.mkdir(parents=True, exist_ok=True)
        os.replace(raw, kept)
        extra["raw_path"] = kept.relative_to(ROOT).as_posix()
    else:
        raw.unlink()
    man.put(k, {**entry, **extra, "status": "ok", "rows": int(len(ts)), "first_ts_us": int(ts.min()),
                "last_ts_us": int(ts.max()), "sides": sides,
                "ct_val": ct_val, "bars": int(len(bars)), "path": dest.relative_to(ROOT).as_posix(),
                "out_bytes": dest.stat().st_size})
    return k, "ok"


def plan(exchanges, types, days, symbols=None):
    """[(type, exchange, symbol, day)]: liquidations (grouped PERPETUALS) first, then trades per symbol."""
    out = []
    for typ in types:
        for ex in exchanges:
            syms = [LIQ_SYMBOL] if typ == "liquidations" else (symbols or SYMBOLS[ex])
            for d in days:
                for s in syms:
                    out.append((typ, ex, s, d))
    return out


def write_provenance(root=OUT):
    """docs/provenance/tardis_free.json via scripts/data_provenance.py, plus the source, license, reserved-sample
    and missing-file notes from the manifest."""
    import subprocess
    script = "python scripts/fetch_tardis_free.py"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "data_provenance.py"), str(root), "--source", BASE,
                    "--script", script, "--hourly"], check=True, stdout=subprocess.DEVNULL)
    dest = ROOT / "docs" / "provenance" / f"{root.name}.json"
    rec = json.loads(dest.read_text())
    ents = json.loads((root / "manifest.json").read_text())["entries"]
    fetched = sorted(e["fetched_utc"] for e in ents.values() if "fetched_utc" in e)
    by = {}
    for e in ents.values():
        s = by.setdefault(f"{e['type']}/{e['exchange']}", {"ok": 0, "missing": 0, "error": 0})
        s[e["status"]] = s.get(e["status"], 0) + 1
    rec["source"] = {
        "tardis": f"{BASE}/<exchange>/<type>/<YYYY>/<MM>/01/<SYMBOL>.csv.gz (free first-day-of-month samples, no key; "
                  "302 redirect followed)",
        "okx_instruments": OKX_INSTRUMENTS + " (ctVal, ctMult, ctValCcy, tickSz of the five swaps; data/tardis_free/"
                           "okx_instruments.json)"}
    rec.update({
        "fetched_utc": {"first": fetched[0] if fetched else None, "last": fetched[-1] if fetched else None},
        "license": "Tardis.dev free first-day-of-month CSV samples (https://docs.tardis.dev/downloadable-csv-files). "
                   "Used for research only and kept in the gitignored data/ folder; not redistributed.",
        "reserved_sample": "No 2020 day was requested (docs/GATES.md reserves Binance 2020 rows); the fetcher refuses "
                           "any day before 2021-01-01. Days: the first of each month 2021-01-01..2026-12-01.",
        "universe": SYMBOLS, "liquidation_file": f"{LIQ_SYMBOL} (all perpetuals of the exchange, kept raw)",
        "conventions": "Liquidation side: buy = a short position was liquidated, sell = a long position was "
                       "liquidated (Tardis data-types docs). Trade side: liquidity taker (aggressor) side. amount: "
                       "base coin on binance-futures and bybit, contracts on okex-swap. Bars: 100 ms buckets on the "
                       "exchange timestamp; qty in exchange units; notional = price * amount * ctVal (ctVal = 1 off "
                       "OKX). OKX ctVal is the current value from the instruments endpoint, assumed unchanged since "
                       "2021 (no contract-size change of these five swaps was known when fetched). Binance "
                       "forceOrder is a 1-per-second-per-symbol snapshot after 2021-04-27, so Binance liquidation "
                       "rows undercount true liquidations.",
        "manifest": "data/tardis_free/manifest.json (url, http, bytes, sha256 of each raw download, rows, first/last "
                    "exchange timestamp, path)",
        "status_counts": dict(sorted(by.items())),
        "files_missing": sorted(k for k, e in ents.items() if e["status"] != "ok"),
    })
    dest.write_text(json.dumps(rec, indent=0) + "\n")
    log("wrote", dest.relative_to(ROOT))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--provenance", action="store_true", help="only write docs/provenance/tardis_free.json")
    ap.add_argument("--exchanges", default=",".join(EXCHANGES))
    ap.add_argument("--types", default=",".join(TYPES))
    ap.add_argument("--start", default="2021-01")
    ap.add_argument("--end", default="2026-12")
    ap.add_argument("--symbols", nargs="*", default=None, help="trade symbols (default: the exchange's universe)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--keep-raw", action="store_true")
    ap.add_argument("--retry-missing", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="stop after this many new jobs (chunking)")
    ap.add_argument("--okx-instruments", action="store_true", help="refresh data/tardis_free/okx_instruments.json")
    a = ap.parse_args(argv)
    if a.provenance:
        return write_provenance()
    exchanges = [x for x in a.exchanges.split(",") if x]
    types = [x for x in a.types.split(",") if x]
    assert set(exchanges) <= set(EXCHANGES) and set(types) <= set(TYPES), (exchanges, types)
    days = month_days(a.start, a.end)
    man = Manifest(OUT / "manifest.json")
    ct = okx_ct_vals(fetch=a.okx_instruments) if "okex-swap" in exchanges and "trades" in types else {}
    todo = [j for j in plan(exchanges, types, days, a.symbols)
            if not is_done(man.get(key(*j)), out_path(*j), a.retry_missing)]
    if a.limit:
        todo = todo[:a.limit]
    log(f"{len(todo)} jobs to run")
    session = requests.Session()
    session.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=max(8, a.workers)))
    counts = {}
    with ThreadPoolExecutor(a.workers) as pool:
        futs = {pool.submit(job, typ, ex, s, d, man, OUT, a.keep_raw, ct.get(s, 1.0) if ex == "okex-swap" else 1.0,
                            session): (typ, ex, s, d) for typ, ex, s, d in todo}
        for f in as_completed(futs):
            try:
                k, st = f.result()
            except Exception as e:                 # a parse failure is recorded, not fatal
                k, st = key(*futs[f]), "error"
                typ, ex, s, d = futs[f]
                man.put(k, {"status": "error", "url": url(ex, typ, d, s), "type": typ, "exchange": ex, "symbol": s,
                            "day": d, "error": repr(e)[:300]})
            counts[st] = counts.get(st, 0) + 1
            log(st, k)
    tmp = OUT / "_tmp"
    if tmp.exists() and not any(tmp.iterdir()):
        tmp.rmdir()
    log("done", counts)


if __name__ == "__main__":
    sys.exit(main())
