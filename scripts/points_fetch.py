"""POINTS (R921) data acquisition: static facts and bounded series for the perp-DEX points-season base rate.

Every request's URL, UTC time, HTTP status, byte count and sha256 go to data/points_20261223/fetch_log.jsonl, and the
raw body is kept under data/points_20261223/raw/. Rules (UNIT_RULES section 1, AGENTS.md):
- the universe comes from Wayback captures (dated before 2026-10-01) of DefiLlama's airdrops page;
- docs pages (protocol docs, blogs, governance posts) are static facts read live, hashed;
- token prices come from coins.llama.fi point queries at timestamps before 2026-10-01 (bounded at request time);
- volumes come from Wayback captures of DefiLlama's derivatives summary API taken before 2026-10-01, so no row at or
  after the cut can be in the response.
At most 1 request per second per host.
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "points_20261223"
CUT = datetime(2026, 10, 1, tzinfo=timezone.utc)
UA = "Mozilla/5.0 (X11; Linux x86_64) research-lab/POINTS (static facts; contact: repo SaikiK12/T)"
_last = {}


def _host(url):
    return url.split("/")[2]


def get(url, name, timeout=60):
    """Fetch url once (throttled to 1/s per host), keep the body as raw/<name>, log URL/UTC/status/bytes/sha256."""
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    h = _host(url)
    wait = 1.05 - (time.monotonic() - _last.get(h, 0.0))
    if wait > 0:
        time.sleep(wait)
    t0 = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    status, body = 0, b""
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                status, body = r.status, r.read()
            break
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read() if hasattr(e, "read") else b""
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            break
        except Exception as e:  # network error: log it as status 0
            status, body = 0, repr(e).encode()
            time.sleep(2)
    _last[h] = time.monotonic()
    (OUT / "raw" / name).write_bytes(body)
    rec = {"url": url, "name": name, "utc": t0, "status": status, "bytes": len(body),
           "sha256": hashlib.sha256(body).hexdigest()}
    with open(OUT / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    return status, body


def wayback(ts, url, name):
    """Raw capture bytes (id_ suffix: no Wayback toolbar). The capture timestamp must be before the cut."""
    when = datetime.strptime(ts[:14], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    if when >= CUT:
        raise ValueError(f"capture {ts} is at or after 2026-10-01")
    return get(f"https://web.archive.org/web/{ts}id_/{url}", name)


def llama_price(coin, ts, name):
    """coins.llama.fi historical point price at unix ts (< cut), searchWidth 12h."""
    if datetime.fromtimestamp(ts, timezone.utc) >= CUT:
        raise ValueError(f"price timestamp {ts} is at or after 2026-10-01")
    return get(f"https://coins.llama.fi/prices/historical/{int(ts)}/{coin}?searchWidth=12h", name)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "wayback":
        st, b = wayback(sys.argv[2], sys.argv[3], sys.argv[4])
        print(st, len(b))
    elif cmd == "get":
        st, b = get(sys.argv[2], sys.argv[3])
        print(st, len(b))
    else:
        raise SystemExit(f"unknown command {cmd}")
