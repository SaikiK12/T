"""Kraken staking list 2023-2025 from Wayback snapshots, for HEDGEMAP (R868, 2026-12-23).

Extends STAKEHEDGE's history (data/stake_hedge_20261223, 2025-10..2026-09) backward. Kraken's staking page was
https://www.kraken.com/features/staking-coins until 2025-04 and https://www.kraken.com/features/staking after it.
The CDX query lists 200 captures of both URLs from 2023-01 to 2025-09 (one per month, `collapse=timestamp:6`); every
capture is fetched raw (`id_`) at most once per 1.1 s. Parsing reuses STAKEHEDGE's parser
(scripts/stake_hedge_fetch.py `strategies`, the dehydrated EARN_STRATEGIES state) and reads the CMS coin
records of the page's __NEXT_DATA__ JSON (`next_records`, field_staking_type "On-chain" = staked) on every capture. Every request's URL, UTC time, status, byte count and sha256
go to data/hedge_map_20261223/fetch_log.jsonl. Only captures before 2026-10-01 exist in the window.

usage: python scripts/hedge_map_fetch.py fetch
       python scripts/hedge_map_fetch.py parse
"""
import argparse
import csv
import gzip
import hashlib
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import stake_hedge_fetch as shf  # noqa: E402

OUT = ROOT / "data" / "hedge_map_20261223"
PAGES = ["kraken.com/features/staking-coins", "kraken.com/features/staking"]
CDX = "https://web.archive.org/cdx/search/cdx?url={u}&output=json&from=202301&to=20250930" \
      "&filter=statuscode:200&collapse=timestamp:6"
CUT_TS = "20261001000000"
shf.UA = "Mozilla/5.0 (research; SaikiK12/T HEDGEMAP)"


def log(rec):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")


def fetch():
    (OUT / "cdx").mkdir(parents=True, exist_ok=True)
    (OUT / "wayback").mkdir(parents=True, exist_ok=True)
    have = {json.loads(x)["url"] for x in open(OUT / "fetch_log.jsonl")} if (OUT / "fetch_log.jsonl").exists() else set()
    todo = []
    for u in PAGES:
        url = CDX.format(u=u)
        time.sleep(shf.SLEEP)
        status, body, t0 = shf._get(url)
        log({"url": url, "utc": t0, "status": status, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()})
        body = gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body
        if status != 200 or not body.strip().startswith(b"["):
            print(f"CDX failed for {u}: {status}")
            continue
        (OUT / "cdx" / f"{u.split('/')[-1]}_2023_2025.json").write_bytes(body)
        todo += [(r[1], r[2]) for r in json.loads(body)[1:] if r[1] < CUT_TS]
    n = 0
    for ts, orig in todo:
        url = f"https://web.archive.org/web/{ts}id_/{orig}"
        dest = OUT / "wayback" / f"{orig.rstrip('/').split('/')[-1]}_{ts}.bin"
        if dest.exists() and url in have:
            continue
        time.sleep(shf.SLEEP)
        status, body, t0 = shf._get(url)
        log({"url": url, "utc": t0, "status": status, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
             "snapshot": ts})
        if status == 200:
            dest.write_bytes(body)
            n += 1
    print(f"{len(todo)} captures listed, {n} fetched")


def _range(x):
    """'1-4%' -> (1.0, 4.0); '5%' -> (5.0, 5.0); {low, high} -> floats; else (None, None)."""
    if isinstance(x, dict):
        return shf._f(x, "low"), shf._f(x, "high")
    if not isinstance(x, str):
        return None, None
    v = [float(z) for z in re.findall(r"[0-9]+(?:\.[0-9]+)?", x)]
    return (v[0], v[-1]) if v else (None, None)


def next_records(html):
    """The CMS coin records of the page's __NEXT_DATA__ JSON: dicts with field_crypto_shortcode and field_apy
    (field_staking_type "On-chain" for staked coins, "Off-chain" for opt-in rewards), first record per shortcode."""
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.S)
    if not m:
        return []
    acc = []

    def walk(o):
        if isinstance(o, dict):
            if "field_crypto_shortcode" in o and "field_apy" in o:
                acc.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(json.loads(m.group(1)))
    out, seen = [], set()
    for o in acc:
        code = o.get("field_crypto_shortcode")
        if code in seen:
            continue
        seen.add(code)
        out.append(o)
    return out


def parse():
    """staking_snapshots_2023_2025.csv: one row per capture and coin from __NEXT_DATA__ (source next_data, the
    treatment) and, where present, from STAKEHEDGE's EARN_STRATEGIES state (source earn_state, a cross-check)."""
    rows, empty = [], []
    for p in sorted((OUT / "wayback").glob("*.bin")):
        ts = p.stem.split("_")[-1]
        if ts >= CUT_TS:
            continue
        html = shf._text(p.read_bytes())
        base = {"snapshot": ts, "date": f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}", "page": p.stem.rsplit("_", 1)[0]}
        recs = next_records(html)
        if not recs:
            empty.append(p.name)
        for o in recs:
            fl, fh = _range(o.get("field_apy"))
            bl, bh = _range(o.get("field_bonded_apy"))
            rows.append({**base, "source": "next_data", "country": None, "query": "cms",
                         "shortcode": o.get("field_crypto_shortcode"), "name": o.get("title") or o.get("name"),
                         "staking_type": o.get("field_staking_type") or "", "flex_low": fl, "flex_high": fh,
                         "bonded_low": bl, "bonded_high": bh, "available": None})
        for country, query, arr in shf.strategies(html):
            for o in arr:
                fa, ba = o.get("field_apy") or {}, o.get("field_bonded_apy") or {}
                rows.append({**base, "source": "earn_state", "country": country, "query": query,
                             "shortcode": o.get("shortcode"), "name": o.get("name"),
                             "staking_type": o.get("field_staking_type") or "",
                             "flex_low": shf._f(fa, "low"), "flex_high": shf._f(fa, "high"),
                             "bonded_low": shf._f(ba, "low"), "bonded_high": shf._f(ba, "high"),
                             "available": o.get("isAvailableForCountryCode")})
    cols = ["snapshot", "date", "page", "source", "country", "query", "shortcode", "name", "staking_type",
            "flex_low", "flex_high", "bonded_low", "bonded_high", "available"]
    with open(OUT / "staking_snapshots_2023_2025.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows from {len({r['snapshot'] for r in rows})} captures; no __NEXT_DATA__: {empty}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "parse"])
    a = ap.parse_args(argv)
    fetch() if a.cmd == "fetch" else parse()


if __name__ == "__main__":
    main()
