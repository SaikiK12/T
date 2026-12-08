"""Census of every Pendle V2 market created on Ethereum: the frozen universe for rungs a and b of
docs/methods/pendle_pt.md (GE2, M508).

A frame, not a measurement: it reads no price, rate or return. Per market it records the factory, PT, creation
block and time, whether Pendle's two market lists carry it (with name and expiry when they do), the PT token's
name and symbol from Blockscout when they do not, and what Pendle's history endpoint answers: HTTP status, its
message ("market is unsafe" is the API's flag), and the number of days and first and last date of the series.
The series itself is not kept.

Sources (keyless, checked 2026-12-09 in docs/methods/pendle_pt.md):
- factory addresses: pendle-core-v2-public deployments/1-core.json;
- creation events: Blockscout getLogs by factory and CreateNewMarket topic0;
- lists: api-v2.pendle.finance /core/v1/markets/all?isActive=true|false;
- history: /core/v2/1/markets/{market}/historical-data?time_frame=day;
- PT names: eth.blockscout.com /api/v2/tokens/{pt}.

Usage: python scripts/pendle_census.py --out data/pendle_census [--pause 1.0] [--limit N]
"""
import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BLOCKSCOUT = "https://eth.blockscout.com"
API = "https://api-v2.pendle.finance"
TOPIC_V3_V6 = "0xae811fae25e2770b6bd1dcb1475657e8c3a976f91d1ebf081271db08eef920af"
TOPIC_V1 = "0x166ae5f55615b65bbd9a2496e98d4e4d78ca15bd6127c0fe2dc27b76f6c03143"
FACTORIES = [
    ("v1", "0x27b1dAcd74688aF24a64BD3C9C1B143118740784", TOPIC_V1),
    ("v3", "0x1A6fCc85557BC4fB7B534ed835a03EF056552D52", TOPIC_V3_V6),
    ("v4", "0x3d75Bd20C983edb5fD218A1b7e0024F1056c7A2F", TOPIC_V3_V6),
    ("v5", "0x6fcf753f2C67b83f7B09746Bbc4FA0047b35D050", TOPIC_V3_V6),
    ("v6", "0x6d247b1c044fA1E22e6B04fA9F71Baf99EB29A9f", TOPIC_V3_V6),
]
LOG_CAP = 1000  # Blockscout's getLogs page size; a full page would mean rows were cut
COLS = ["market", "factory", "pt", "created_block", "created_utc", "tx", "listed", "list_name", "list_expiry",
        "pt_name", "pt_symbol", "hist_status", "hist_message", "hist_days", "hist_start", "hist_end"]


def fetch(url, tries=4, pause=1.0):
    """(status, parsed JSON or None). A 4xx other than 429 is returned at once, with its body."""
    delay = 5.0
    status, body = 0, None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "lab-research/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                status, body = r.status, json.loads(r.read())
            time.sleep(pause)
            return status, body
        except urllib.error.HTTPError as e:
            status = e.code
            try:
                body = json.loads(e.read())
            except ValueError:
                body = None
            if 400 <= e.code < 500 and e.code != 429:
                time.sleep(pause)
                return status, body
        except (OSError, ValueError) as e:
            print(f"GET {url}: {e}", file=sys.stderr)
        time.sleep(delay)
        delay *= 2
    return status, body


def addr(topic):
    return "0x" + topic[-40:].lower()


def parse_logs(version, rows):
    """CreateNewMarket rows -> market dicts (market and PT are the two indexed topics)."""
    if len(rows) >= LOG_CAP:
        raise RuntimeError(f"{version}: {len(rows)} rows, at Blockscout's page cap; page by block before trusting it")
    out = []
    for r in rows:
        t = r["topics"]
        ts = int(r["timeStamp"], 16)
        out.append({
            "market": addr(t[1]), "factory": version, "pt": addr(t[2]),
            "created_block": int(r["blockNumber"], 16),
            "created_utc": datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tx": r.get("transactionHash", ""),
        })
    return out


def hist_summary(status, body):
    body = body if isinstance(body, dict) else {}
    res = body.get("results") or []
    return {
        "hist_status": status,
        "hist_message": body.get("message", "") if status != 200 else "",
        "hist_days": body.get("total", len(res)) if status == 200 else "",
        "hist_start": (body.get("timestamp_start") or "")[:10] if status == 200 else "",
        "hist_end": (body.get("timestamp_end") or "")[:10] if status == 200 else "",
    }


def run(out, pause=1.0, limit=None, get=fetch):
    out.mkdir(parents=True, exist_ok=True)
    markets, raw_logs = [], {}
    for version, address, topic in FACTORIES:
        url = (f"{BLOCKSCOUT}/api?module=logs&action=getLogs&address={address}"
               f"&fromBlock=0&toBlock=latest&topic0={topic}")
        status, body = get(url, pause=pause)
        rows = (body or {}).get("result") if status == 200 else None
        if not isinstance(rows, list):
            raise RuntimeError(f"{version}: getLogs gave HTTP {status}: {str(body)[:200]}")
        raw_logs[version] = rows
        markets += parse_logs(version, rows)
    seen = {}
    for m in markets:
        if m["market"] in seen:
            raise RuntimeError(f"market {m['market']} created by two factories")
        seen[m["market"]] = m
    listed = {}
    for active in ("true", "false"):
        status, body = get(f"{API}/core/v1/markets/all?isActive={active}", pause=pause)
        if status != 200:
            raise RuntimeError(f"list isActive={active}: HTTP {status}")
        for x in (body or {}).get("markets") or []:
            if x.get("chainId") == 1:
                listed[(x.get("address") or "").lower()] = (active, x.get("name", ""), x.get("expiry", ""))
    todo = list(seen.values())[:limit] if limit else list(seen.values())
    for i, m in enumerate(todo):
        lst = listed.get(m["market"])
        m["listed"] = f"active={lst[0]}" if lst else "no"
        m["list_name"], m["list_expiry"] = (lst[1], lst[2]) if lst else ("", "")
        m["pt_name"] = m["pt_symbol"] = ""
        if not lst:
            s, b = get(f"{BLOCKSCOUT}/api/v2/tokens/{m['pt']}", pause=pause)
            if s == 200 and isinstance(b, dict):
                m["pt_name"], m["pt_symbol"] = b.get("name") or "", b.get("symbol") or ""
        s, b = get(f"{API}/core/v2/1/markets/{m['market']}/historical-data?time_frame=day", pause=pause)
        m.update(hist_summary(s, b))
        if i % 25 == 0:
            print(f"{i}/{len(todo)} {m['market']} {m['hist_status']}", flush=True)
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    path = out / f"census_{day}.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(todo, key=lambda r: (r["created_block"], r["market"])))
    (out / f"factory_logs_{day}.json").write_text(json.dumps(raw_logs, sort_keys=True))
    return path, todo


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pause", type=float, default=1.0)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    path, rows = run(a.out, a.pause, a.limit)
    by = {}
    for r in rows:
        k = (r["listed"] != "no", r["hist_status"], r["hist_message"])
        by[k] = by.get(k, 0) + 1
    print(f"{path}: {len(rows)} markets")
    for (lst, st, msg), n in sorted(by.items(), key=lambda kv: -kv[1]):
        print(f"  listed={lst} status={st} {msg!r}: {n}")


if __name__ == "__main__":
    main()
