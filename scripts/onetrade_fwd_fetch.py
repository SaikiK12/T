"""ONETRADE forward fetch (x_onetrade_fwd_v1, R922): the window 2026-12-24..2027-06-30, fetched once at the read.

Refuses to run before 2027-06-30T01:00Z and when experiments/x_onetrade_fwd_v1/results/.read_started exists (the read
has started). Every request carries bounds inside the window:
- One Trading `GET /fast/v1/funding-rate/history` per `<COIN>_USD_P`, `from` 2026-12-24T00:00:01Z (inclusive) and `to`
  2027-06-30T00:00:01Z (exclusive): one range of 188 days (the API allows 366), cursor pages of 100, ascending;
- Hyperliquid `fundingHistory` (startTime t0 + 1 s, endTime 2027-06-30 00:00:00.999) paged by the last stamp, and
  `candleSnapshot` 1d (open times 2026-12-24 .. 2027-06-29);
- the static methodology page and instruments list (sha256 compared with the freeze's copies at the read).
A response holding a row outside the window is not stored (One Trading) or loses those rows before it is written
(Hyperliquid); the log keeps URL, parameters, UTC, status, bytes, sha256 and the rows dropped.

Writes data/onetrade_fwd_20270630/ (raw/, fetch_log.jsonl, fetch_done.json). Paper only: public endpoints, no keys.

usage: python scripts/onetrade_fwd_fetch.py
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_x_onetrade_fwd as R  # noqa: E402

OUT = R.DATA
UA = "Mozilla/5.0 (X11; Linux x86_64) research-lab forward read"
OT_URL = "https://api.onetrading.com/fast/v1/funding-rate/history"
HL_URL = "https://api.hyperliquid.xyz/info"
STATIC = {"ot_funding_methodology.md":
          "https://docs.onetrading.com/llms.mdx/docs/exchange/funding-rate-methodology.md",
          "ot_instruments_live.json": "https://api.onetrading.com/fast/v1/instruments"}
FROZEN_STATIC_SHA = {"ot_funding_methodology.md": "368781e711425feeb80ff1a1775527892498f397a41e3af1c14a8cfea3915cf1",
                     "ot_instruments_live.json": "e0e2887ec8e7a04087f2f1e18b8bfaab70a7189493c0cfa32ccac0537f72a33a"}
_last = {}


def guard(now_ms=None, res=R.RES):
    """SystemExit unless the fetch may run now: on or after 2027-06-30T01:00Z and before the read has started."""
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    if now_ms < R.READ_FROM_MS:
        raise SystemExit(f"R922's window is fetched on or after 2027-06-30T01:00Z; not before (now {now_ms})")
    if (Path(res) / ".read_started").exists():
        raise SystemExit(f"{Path(res) / '.read_started'} exists: R922 was read; no second fetch")
    return now_ms


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _log(rec):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def _request(req, host):
    """Throttled (<= 2 requests/s per host) request with back-off on HTTP 429; (status, body)."""
    wait = 0.6 - (time.time() - _last.get(host, 0.0))
    if wait > 0:
        time.sleep(wait)
    status, body = None, b""
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                status, body = r.status, r.read()
            break
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read() if hasattr(e, "read") else b""
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            break
        except Exception as e:                   # network error: logged, retried
            status, body = f"error:{type(e).__name__}", str(e).encode()
            time.sleep(2)
    _last[host] = time.time()
    return status, body


def ot_page_ok(body, lo, hi):
    """(ok, rows, cursor): ok only if every settlement stamp is inside [lo, hi]."""
    try:
        d = json.loads(body)
    except Exception:
        return False, 0, None
    rows = d.get("funding_rates", []) if isinstance(d, dict) else []
    ts = [R._stamp_ms(r) for r in rows]
    return all(lo <= t <= hi for t in ts), len(rows), d.get("cursor") if isinstance(d, dict) else None


def keep_inside(rows, key, lo, hi):
    """Rows whose stamp `key` (ms) is inside [lo, hi], and the number dropped."""
    k = [r for r in rows if lo <= int(r[key]) <= hi]
    return k, len(rows) - len(k)


def fetch_onetrading(b):
    lo, hi = b["ot"]
    for coin in R.COINS:
        code, cursor, page = f"{coin}_USD_P", None, 0
        while True:
            params = {"instrument_code": code, "from": str(lo), "to": str(hi + 1000), "limit": 100, "order": "ASC"}
            if cursor:
                params["cursor"] = cursor
            url = OT_URL + "?" + urllib.parse.urlencode(params)
            st, body = _request(urllib.request.Request(url, headers={"User-Agent": UA}), "api.onetrading.com")
            ok, n, cursor = ot_page_ok(body, lo, hi) if st == 200 else (False, 0, None)
            name = f"raw/ot_frh/{code}_p{page:03d}.json"
            rec = {"utc": _now(), "url": OT_URL, "params": params, "status": st, "bytes": len(body),
                   "sha256": hashlib.sha256(body).hexdigest(), "rows": n, "file": name if ok else None}
            if st == 200 and not ok:
                rec["bound_violated"] = True
            if ok:
                (OUT / name).parent.mkdir(parents=True, exist_ok=True)
                (OUT / name).write_bytes(body)
            _log(rec)
            page += 1
            if not ok or not cursor or page > 300:
                break


def _post(payload, name):
    req = urllib.request.Request(HL_URL, data=json.dumps(payload).encode(),
                                 headers={"User-Agent": UA, "Content-Type": "application/json"})
    st, body = _request(req, "api.hyperliquid.xyz")
    _log({"utc": _now(), "url": HL_URL, "params": payload, "status": st, "bytes": len(body),
          "sha256": hashlib.sha256(body).hexdigest(), "file": name})
    try:
        return st, (json.loads(body) if st == 200 else [])
    except Exception:
        return st, []


def fetch_hyperliquid(b):
    flo, fhi = b["hl_funding"]
    clo, chi = b["hl_candles"]
    for coin in R.COINS:
        rows, start, dropped = [], flo, 0
        while start <= fhi:
            st, page = _post({"type": "fundingHistory", "coin": coin, "startTime": start, "endTime": fhi}, None)
            page, nd = keep_inside(page if isinstance(page, list) else [], "time", flo, fhi)
            dropped += nd
            if not page:
                break
            rows += page
            start = int(page[-1]["time"]) + 1
        (OUT / "raw" / "hl_funding").mkdir(parents=True, exist_ok=True)
        (OUT / "raw" / "hl_funding" / f"{coin}.json").write_text(json.dumps(rows))
        st, cand = _post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1d", "startTime": clo,
                                                             "endTime": chi}}, f"raw/hl_candles/{coin}.json")
        cand, nc = keep_inside(cand if isinstance(cand, list) else [], "t", clo, chi)
        (OUT / "raw" / "hl_candles").mkdir(parents=True, exist_ok=True)
        (OUT / "raw" / "hl_candles" / f"{coin}.json").write_text(json.dumps(cand))
        _log({"utc": _now(), "coin": coin, "hl_funding_rows": len(rows), "hl_candles": len(cand),
              "dropped_outside_window": dropped + nc})


def fetch_static():
    out = {}
    for name, url in STATIC.items():
        st, body = _request(urllib.request.Request(url, headers={"User-Agent": UA}), url.split("/")[2])
        sha = hashlib.sha256(body).hexdigest()
        if st == 200:
            (OUT / "raw" / name).parent.mkdir(parents=True, exist_ok=True)
            (OUT / "raw" / name).write_bytes(body)
        _log({"utc": _now(), "url": url, "status": st, "bytes": len(body), "sha256": sha, "file": f"raw/{name}"})
        out[name] = {"status": st, "sha256": sha, "same_as_freeze": sha == FROZEN_STATIC_SHA[name]}
    return out


def main(now_ms=None):
    guard(now_ms)
    b = R.bounds()
    static = fetch_static()
    fetch_onetrading(b)
    fetch_hyperliquid(b)
    (OUT / "fetch_done.json").write_text(json.dumps({"utc": _now(), "bounds_ms": b, "static": static}, indent=1) + "\n")
    print(OUT, "done")


if __name__ == "__main__":
    main()
