"""Fetch Kraken Futures public order events and 1m index candles for THINBOOK (R927, experiments/x_thinbook_v1).

Sources (public, no key):
- order events: https://futures.kraken.com/api/history/v3/market/<PF_>/orders?since=<ms>&before=<ms>&sort=asc&count=1000
  (continuation token in the `Next-Continuation-Token` header or the body's `continuationToken`);
- real-time index ("Real Time Platform Ticker"): https://futures.kraken.com/api/charts/v1/spot/<PF_>/1m?from=<s>&to=<s>
  (candle starts, at most 2000 a page).

Data rule (R927 brief, R569): every request is bounded at request time. A calibration request ends at or before
2026-06-02T00:00Z (n = 24 regime) and starts at or after 2025-12-17T00:00Z; an out-of-time request ends at or before
2025-12-17T00:00Z. Nothing at or after 2026-10-01 is ever requested. Raw pages are stored gzipped with their sha256 in
`data/thin_book_20261223/fetch_log.jsonl`; at most 2 requests a second (0.55 s between requests), back-off on 429/5xx.

Usage:
  python scripts/thinbook_fetch.py window --sym PF_TRBUSD --start 2026-01-20T11:30 --minutes 90 --phase cal
  python scripts/thinbook_fetch.py plan --phase cal|oot        # print the frozen sample's windows (no request)
  python scripts/thinbook_fetch.py run --phase cal|oot --budget 840   # resumable; skips windows already stored
  python scripts/thinbook_fetch.py manifest
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "thin_book_20261223"
LOG = OUT / "fetch_log.jsonl"
KBASE = "https://futures.kraken.com/api/history/v3/market"
KCHART = "https://futures.kraken.com/api/charts/v1/spot"
MIN_GAP = 0.55
UA = "T-lab-thinbook/1.0"


def ms(iso: str) -> int:
    return int(datetime.fromisoformat(iso).replace(tzinfo=timezone.utc).timestamp() * 1000)


CAL_LO, CAL_HI = ms("2025-12-17T00:00"), ms("2026-06-02T00:00")
OOT_HI = ms("2025-12-17T00:00")
CUT = ms("2026-10-01T00:00")
_last = [0.0]


def bounds_ok(phase: str, lo_ms: int, hi_ms: int) -> bool:
    """True when [lo, hi) is inside the phase's allowed range (checked before every request)."""
    if hi_ms <= lo_ms or hi_ms > CUT:
        return False
    if phase == "cal":
        return CAL_LO <= lo_ms and hi_ms <= CAL_HI
    if phase == "oot":
        return hi_ms <= OOT_HI
    return False


def _get(url: str, tries: int = 6):
    err = ""
    for k in range(tries):
        wait = _last[0] + MIN_GAP - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read(), dict(r.headers), r.status
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}"
            if e.code not in (429, 500, 502, 503, 504):
                raise RuntimeError(f"{url}: {err}")
            time.sleep(5 * 2 ** k)
        except (urllib.error.URLError, TimeoutError) as e:
            err = repr(e)[:120]
            time.sleep(3)
    raise RuntimeError(f"{url}: {err}")


def _log(rec: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as h:
        h.write(json.dumps(rec, sort_keys=True) + "\n")


def _store(path: Path, raw: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with gzip.open(tmp, "wb") as h:
        h.write(raw)
    tmp.rename(path)
    return hashlib.sha256(raw).hexdigest()


def window_dir(sym: str, lo_ms: int) -> Path:
    stamp = datetime.fromtimestamp(lo_ms / 1000, timezone.utc).strftime("%Y%m%dT%H%M")
    return OUT / "orders" / sym / stamp


def fetch_orders(sym: str, lo_ms: int, hi_ms: int, phase: str, max_pages: int = 80) -> dict:
    """All order events in [lo, hi) ascending, raw pages stored as orders/<sym>/<lo>/p<k>.json.gz."""
    d = window_dir(sym, lo_ms)
    done = d / "done.json"
    if done.exists():
        return json.loads(done.read_text())
    if not bounds_ok(phase, lo_ms, hi_ms):
        raise ValueError(f"window {sym} [{lo_ms}, {hi_ms}) outside phase {phase}")
    token, k, n_el, capped = "", 0, 0, False
    while True:
        q = {"since": lo_ms, "before": hi_ms, "sort": "asc", "count": 1000}
        if token:
            q["continuation_token"] = token
        url = f"{KBASE}/{urllib.parse.quote(sym)}/orders?{urllib.parse.urlencode(q)}"
        raw, headers, status = _get(url)
        sha = _store(d / f"p{k:03d}.json.gz", raw)
        body = json.loads(raw)
        els = body.get("elements") or []
        n_el += len(els)
        _log({"what": "orders", "phase": phase, "symbol": sym, "since": lo_ms, "before": hi_ms, "page": k,
              "n": len(els), "status": status, "sha256": sha, "url": url,
              "utc": datetime.now(timezone.utc).isoformat()})
        k += 1
        token = headers.get("Next-Continuation-Token") or body.get("continuationToken") or ""
        if len(els) < 1000 or not token:
            break
        if k >= max_pages:
            capped = True
            break
    rec = {"symbol": sym, "since": lo_ms, "before": hi_ms, "pages": k, "n": n_el, "capped": capped, "phase": phase}
    done.write_text(json.dumps(rec))
    return rec


def fetch_spot_1m(sym: str, lo_ms: int, hi_ms: int, phase: str) -> dict:
    """1m index candles with starts in [lo, hi), stored as spot_1m/<sym>/<lo>.json.gz (2000 a page)."""
    if not bounds_ok(phase, lo_ms, hi_ms):
        raise ValueError(f"spot {sym} [{lo_ms}, {hi_ms}) outside phase {phase}")
    out, start = [], lo_ms
    while start < hi_ms:
        end = min(hi_ms, start + 2000 * 60_000)
        p = OUT / "spot_1m" / sym / f"{start}.json.gz"
        if not p.exists():
            url = f"{KCHART}/{urllib.parse.quote(sym)}/1m?from={start // 1000}&to={(end - 60_000) // 1000}"
            raw, _, status = _get(url)
            body = json.loads(raw)
            bad = [c for c in body.get("candles", []) if int(c["time"]) >= hi_ms]
            if bad:                                    # the API returned more than asked: refuse to keep it
                raise ValueError(f"spot {sym}: candle at or after the bound {hi_ms}")
            sha = _store(p, raw)
            _log({"what": "spot_1m", "phase": phase, "symbol": sym, "from_ms": start, "to_ms": end - 60_000,
                  "n": len(body.get("candles", [])), "status": status, "sha256": sha, "url": url,
                  "utc": datetime.now(timezone.utc).isoformat()})
        out.append(p)
        start = end
    return {"files": [str(x.relative_to(OUT)) for x in out]}


def plan(phase: str) -> list[dict]:
    """The sample's windows from the lane's design file (experiments/x_thinbook_v1/design.json)."""
    des = json.loads((ROOT / "experiments" / "x_thinbook_v1" / "design.json").read_text())
    wins = []
    warm, meas = des["warm_min"] * 60_000, des["measure_min"] * 60_000
    for sym in des["contracts"]:
        for hour_iso in des[f"{phase}_hours"].get(sym, []):
            h = ms(hour_iso)
            wins.append({"symbol": sym, "lo": h - warm, "hi": h + meas, "hour": hour_iso})
    return wins


def run(phase: str, budget_s: float) -> int:
    t0 = time.time()
    wins = plan(phase)
    todo = [w for w in wins if not (window_dir(w["symbol"], w["lo"]) / "done.json").exists()]
    print(f"{phase}: {len(wins)} windows, {len(todo)} to fetch")
    for w in todo:
        if time.time() - t0 > budget_s:
            print("budget reached; rerun to resume")
            return 0
        fetch_spot_1m(w["symbol"], w["lo"], w["hi"], phase)
        r = fetch_orders(w["symbol"], w["lo"], w["hi"], phase)
        print(w["symbol"], w["hour"], r["pages"], r["n"], "capped" if r["capped"] else "")
    return 0


def manifest() -> int:
    files = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "manifest.json")
    rows = [{"path": str(p.relative_to(OUT)), "bytes": p.stat().st_size,
             "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
    comb = hashlib.sha256("".join(r["path"] + r["sha256"] for r in rows).encode()).hexdigest()
    (OUT / "manifest.json").write_text(json.dumps({"files": len(rows), "bytes": sum(r["bytes"] for r in rows),
                                                   "combined_sha256": comb, "file_hashes": rows}, indent=1))
    print(len(rows), comb)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    w = sp.add_parser("window")
    w.add_argument("--sym", required=True)
    w.add_argument("--start", required=True)
    w.add_argument("--minutes", type=int, required=True)
    w.add_argument("--phase", choices=("cal", "oot"), required=True)
    p = sp.add_parser("plan")
    p.add_argument("--phase", choices=("cal", "oot"), required=True)
    r = sp.add_parser("run")
    r.add_argument("--phase", choices=("cal", "oot"), required=True)
    r.add_argument("--budget", type=float, default=840.0)
    sp.add_parser("manifest")
    a = ap.parse_args(argv)
    if a.cmd == "window":
        lo = ms(a.start)
        hi = lo + a.minutes * 60_000
        print(fetch_spot_1m(a.sym, lo, hi, a.phase))
        print(fetch_orders(a.sym, lo, hi, a.phase))
        return 0
    if a.cmd == "plan":
        wins = plan(a.phase)
        print(json.dumps({"windows": len(wins), "first": wins[:3]}, indent=1))
        return 0
    if a.cmd == "run":
        return run(a.phase, a.budget)
    return manifest()


if __name__ == "__main__":
    sys.exit(main())
