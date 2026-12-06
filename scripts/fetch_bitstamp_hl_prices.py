"""Raw public DAILY prices for R550 bitstamp_px_v1 (method M574): Bitstamp-by-Robinhood perps and Hyperliquid perps.

Acquisition only: no return, gap, correlation, mean or performance number is computed.

coins     -> BTC ETH SOL XRP DOGE SUI ADA AVAX LINK ENA HYPE TAO ASTER
Bitstamp  -> GET https://www.bitstamp.net/api/v2/ohlc/<coin>usd-perp/?step=86400&limit=1000&end=<unix>, paged backwards
             (limit <= 1000). Response {"data": {"pair": ..., "ohlc": [{timestamp, open, high, low, close, volume}]}},
             every value a string; `timestamp` is the UTC bar OPEN, volume is in base units.
Hyper-    -> POST https://api.hyperliquid.xyz/info {"type": "candleSnapshot", "req": {"coin", "interval": "1d",
liquid       "startTime", "endTime"}}; rows {t (open ms), T (close ms), o, h, l, c, v (base units), n}.
window    -> bars OPENED in [2025-11-15T00:00:00Z, 2026-12-01T00:00:00Z), i.e. 2025-11-15 .. 2026-11-30 inclusive.
             The bar opened on 2026-11-30 closes at 2026-12-01 00:00 (a seen-excluded day): it is stored, the runner
             never uses it.
output    -> data/bitstamp_px/ (gitignored, raw public data, keyless)
    bitstamp/<COIN>.csv and hyperliquid/<COIN>.csv: time_unix (bar open, seconds), open, high, low, close, volume
      (as published), notional = close * volume (USD, base-unit volume times the close), ascending, one row per bar
    receipts.jsonl: one line per response (request, sha256, bytes, fetch time), opened with mode "x"
    manifest.json: source, window, fetch time, per-file rows / first / last / sha256 / dropped still-forming bars /
      missing days, coins without history, failures. Written last.

Only COMPLETE candles are stored: a bar is dropped when open + 86400 s is after the fetch time (still forming).
Public endpoints only, generic client name, paced at one request per PACE_S seconds, retries with backoff, no
credentials.

Safety (same as scripts/fetch_hl_funding_bitstamp.py and audit X-01..X-05): refuses to start when OUT/manifest.json,
OUT/receipts.jsonl or any CSV below OUT already exists (raw data is hashed by the PREREG and never overwritten);
refuses an --end in the future; exit code 1 when any request failed; a failed coin never leaves a CSV (temp file
renamed only on success); hitting the page cap, a non-conforming page or a bar not opened at 00:00 UTC raises.

usage: .venv/bin/python scripts/fetch_bitstamp_hl_prices.py [--start 2025-11-15T00:00:00Z]
       [--end 2026-12-01T00:00:00Z] [--out DIR]       (run by the owner, not in the authoring session)
"""
import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "bitstamp_px"
BS_URL = "https://www.bitstamp.net/api/v2/ohlc"
HL_URL = "https://api.hyperliquid.xyz/info"
UA = "lab-research-fetch/1.0"
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "SUI", "ADA", "AVAX", "LINK", "ENA", "HYPE", "TAO", "ASTER"]
DEFAULT_START = "2025-11-15T00:00:00Z"
DEFAULT_END = "2026-12-01T00:00:00Z"        # exclusive: the last bar fetched opened 2026-11-30 00:00 UTC
DAY_S = 86_400
BS_LIMIT = 1000                               # Bitstamp ohlc: at most 1000 bars per request
MAX_PAGES = 50
PACE_S = 1.0
COIN_RE = re.compile(r"[A-Za-z0-9_.-]+")
CSV_HEADER = ["time_unix", "open", "high", "low", "close", "volume", "notional"]
BS_KEYS = ("timestamp", "open", "high", "low", "close", "volume")
HL_KEYS = ("t", "o", "h", "l", "c", "v")


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def now_s():
    return int(time.time())


def epoch_s(s):
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())


def iso_s(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(t)))


def valid_coin(coin):
    """True only for a strict [A-Za-z0-9_.-]+ name (fullmatch: no newline, slash or other separator)."""
    return isinstance(coin, str) and COIN_RE.fullmatch(coin) is not None


def http(url, body=None, tries=6):
    """GET `url` (body None) or POST the JSON `body`; retries with exponential backoff, longer on HTTP 429.
    Returns the raw bytes, or None on HTTP 404. This is the only function that touches the network."""
    head = {"User-Agent": UA, "Accept": "application/json"}
    data = None
    if body is not None:
        head["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=head), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if k == tries - 1:
                raise
            wait = 20 * (k + 1) if e.code == 429 else 2 ** (k + 1)
        except Exception:
            if k == tries - 1:
                raise
            wait = 2 ** (k + 1)
        time.sleep(wait)


def fetch(url, body, rec):
    raw = http(url, body)
    if raw is None:
        return None
    rec.write(json.dumps({"url": url, "body": body, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                          "at": now_iso()}) + "\n")
    rec.flush()
    time.sleep(PACE_S)
    return json.loads(raw)


def num(x, what, positive=False):
    try:
        v = float(x)
    except (TypeError, ValueError) as e:
        raise RuntimeError(f"{what}: not a number {x!r}") from e
    if not math.isfinite(v) or (positive and v <= 0):
        raise RuntimeError(f"{what}: bad value {x!r}")
    return v


def norm_row(t_s, o, h, l, c, v, what):
    """One CSV row from published strings; the bar must open at 00:00 UTC; notional = close * base volume."""
    if t_s % DAY_S != 0:
        raise RuntimeError(f"{what}: bar opens at {iso_s(t_s)}, not at 00:00 UTC")
    for name, x in (("open", o), ("high", h), ("low", l)):
        num(x, f"{what} {name}", positive=True)
    close, vol = num(c, f"{what} close", positive=True), num(v, f"{what} volume")
    if vol < 0:
        raise RuntimeError(f"{what}: negative volume {v!r}")
    return [int(t_s), str(o), str(h), str(l), str(c), str(v), repr(close * vol)]


def bs_page(page, what):
    """The ohlc list of a Bitstamp response (None counts as empty); every bar must carry the six keys."""
    if page is None:
        return []
    if not isinstance(page, dict) or not isinstance(page.get("data"), dict) or not isinstance(page["data"].get("ohlc"), list):
        raise RuntimeError(f"{what}: unexpected response shape {str(page)[:120]!r}")
    for x in page["data"]["ohlc"]:
        if not isinstance(x, dict) or any(k not in x for k in BS_KEYS):
            raise RuntimeError(f"{what}: malformed bar {str(x)[:120]!r}")
    return page["data"]["ohlc"]


def bitstamp_bars(coin, s0, s1, rec):
    """Rows for bars opened in [s0, s1), ascending, one per bar. Pages backwards from `end` = s1 until the page
    reaches s0, comes back short (history starts later) or empty."""
    got, end = {}, s1
    for _ in range(MAX_PAGES):
        url = f"{BS_URL}/{coin.lower()}usd-perp/?step={DAY_S}&limit={BS_LIMIT}&end={end}"
        page = bs_page(fetch(url, None, rec), "bitstamp ohlc " + coin)
        if not page:
            break
        ts = [int(x["timestamp"]) for x in page]
        for x, t in zip(page, ts):
            if s0 <= t < s1:
                got[t] = norm_row(t, x["open"], x["high"], x["low"], x["close"], x["volume"], f"bitstamp {coin}")
        lo = min(ts)
        if lo <= s0 or len(page) < BS_LIMIT:
            break
        if lo - 1 >= end:
            raise RuntimeError(f"bitstamp {coin}: paging made no progress at end={end}")
        end = lo - 1
    else:
        raise RuntimeError(f"bitstamp {coin}: page cap {MAX_PAGES} reached; history would be truncated")
    return [got[t] for t in sorted(got)]


def hl_page(page, what):
    if page is None:
        return []
    if not isinstance(page, list):
        raise RuntimeError(f"{what}: expected a JSON list, got {type(page).__name__}")
    for x in page:
        if not isinstance(x, dict) or any(k not in x for k in HL_KEYS):
            raise RuntimeError(f"{what}: malformed candle {str(x)[:120]!r}")
    return page


def hyperliquid_bars(coin, s0, s1, rec):
    """Rows for daily candles opened in [s0, s1), ascending. One request covers the window (<= 5000 candles)."""
    body = {"type": "candleSnapshot", "req": {"coin": coin, "interval": "1d", "startTime": s0 * 1000,
                                               "endTime": s1 * 1000}}
    page = hl_page(fetch(HL_URL, body, rec), "candleSnapshot " + coin)
    got = {}
    for x in page:
        t_ms = int(x["t"])
        if t_ms % 1000 != 0:
            raise RuntimeError(f"hyperliquid {coin}: candle open {t_ms} ms is not a whole second")
        t = t_ms // 1000
        if s0 <= t < s1:
            got[t] = norm_row(t, x["o"], x["h"], x["l"], x["c"], x["v"], f"hyperliquid {coin}")
    return [got[t] for t in sorted(got)]


def complete_only(rows, now):
    """(complete rows, number dropped). A daily bar is complete only when open + 86400 s <= now."""
    keep = [r for r in rows if r[0] + DAY_S <= now]
    return keep, len(rows) - len(keep)


def missing_days(times):
    """Days without a bar between the first and last bar (before the listing is not a gap)."""
    have = set(times)
    return [t for t in range(min(have), max(have) + 1, DAY_S) if t not in have] if have else []


def write_csv(path, header, rows):
    """Write to a temp name and rename on success, so a failure never leaves a partial or replaced file."""
    tmp = path.with_name(path.name + ".tmp")
    try:
        with open(tmp, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header)
            w.writerows(rows)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


VENUES = (("bitstamp", bitstamp_bars), ("hyperliquid", hyperliquid_bars))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=DEFAULT_START)
    ap.add_argument("--end", default=DEFAULT_END, help="exclusive UTC end (bar open times)")
    ap.add_argument("--out", default=str(OUT), help="output directory; must hold no manifest, receipts or CSV")
    a = ap.parse_args(argv)
    out = Path(a.out)
    s0, s1 = epoch_s(a.start), epoch_s(a.end)
    if s0 >= s1 or s0 % DAY_S or s1 % DAY_S:
        print("refusing to run: --start/--end must be 00:00 UTC with --start before --end", file=sys.stderr)
        return 2
    if s1 > now_s():
        print("refusing to run: --end lies in the future", file=sys.stderr)
        return 2
    existing = [p for p in ("manifest.json", "receipts.jsonl") if (out / p).exists()]
    existing += sorted(str(p.relative_to(out)) for p in out.glob("**/*.csv")) if out.exists() else []
    if existing:
        print(f"refusing to run: {out} already holds {existing[:5]} (raw data is hashed by the PREREG and never "
              "overwritten); pass --out with a new directory", file=sys.stderr)
        return 2
    bad = [c for c in COINS if not valid_coin(c)]
    if bad:
        print(f"refusing to run: invalid coin name(s) {bad!r}", file=sys.stderr)
        return 2

    for venue, _ in VENUES:
        (out / venue).mkdir(parents=True, exist_ok=True)
    started = now_s()
    man = {
        "source": {"bitstamp": BS_URL + "/<coin>usd-perp/?step=86400&limit=1000&end=<unix> (public, no key); "
                               "timestamp = UTC bar open, volume in base units",
                   "hyperliquid": HL_URL + " candleSnapshot interval 1d (public, no key); t = UTC bar open, "
                                  "v in base units"},
        "start": iso_s(s0),
        "end_exclusive": iso_s(s1),
        "fetched_utc": now_iso(),
        "columns": CSV_HEADER,
        "notional": "close * volume (USD; volume is in base units)",
        "coins_requested": COINS,
        "files": {},
        "skipped_no_data": [],
        "failures": [],
    }
    with open(out / "receipts.jsonl", "x") as rec:
        for venue, getter in VENUES:
            for coin in COINS:
                key = f"{venue}/{coin}.csv"
                path = out / venue / f"{coin}.csv"
                try:
                    rows = getter(coin, s0, s1, rec)
                    rows, dropped = complete_only(rows, started)
                    if not rows:
                        man["skipped_no_data"].append(key)
                        print(key, "no bars: skipped", flush=True)
                        continue
                    write_csv(path, CSV_HEADER, rows)
                    miss = missing_days([r[0] for r in rows])
                    man["files"][key] = {
                        "rows": len(rows), "first_time": rows[0][0], "last_time": rows[-1][0],
                        "first_iso": iso_s(rows[0][0]), "last_iso": iso_s(rows[-1][0]),
                        "dropped_still_forming": dropped, "missing_days": [iso_s(t)[:10] for t in miss],
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                    print(key, len(rows), "bars", "missing days", len(miss), "dropped forming", dropped, flush=True)
                except Exception as e:  # noqa: BLE001 - recorded, exit code 1
                    path.unlink(missing_ok=True)
                    path.with_name(path.name + ".tmp").unlink(missing_ok=True)
                    man["failures"].append({"file": key, "error": repr(e)})
                    print(key, "FAILED", repr(e), flush=True)
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(2 * len(COINS), "series;", len(man["files"]), "files;", len(man["skipped_no_data"]), "skipped;",
          len(man["failures"]), "failures")
    return 1 if man["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
