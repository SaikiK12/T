"""Kraken staking list and rates over time from Wayback snapshots (STAKEHEDGE unit, 2026-12-23).

Kraken's staking page https://www.kraken.com/features/staking (target of the 308 from /features/staking-coins since
2025-04) embeds a dehydrated react-query state "EARN_STRATEGIES_SUBSCRIBER" with one record per Earn asset:
shortcode, name, field_staking_type ("staking" for staked coins, "" for the 0.1% opt-in rewards), field_apy
{low, high} (flexible, % per year), field_bonded_apy {low, high} and field_bonded_lockup_period (s), plus the
crawler's countryCode and isAvailableForCountryCode.

Only snapshots dated before 2026-10-01 are listed (CDX `to=20260930`) and fetched. Every request's URL, UTC time,
HTTP status, byte count and sha256 go to data/stake_hedge_20261223/fetch_log.jsonl; raw bytes are kept as served.
At most one request per 1.1 s (brief: <= 2/s), timeout 60 s, three tries with backoff on 429/5xx.

usage: python scripts/stake_hedge_fetch.py fetch [--from 20251101]
       python scripts/stake_hedge_fetch.py parse
"""
import argparse
import csv
import gzip
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "stake_hedge_20261223"
PAGE = "https://www.kraken.com/features/staking"
CDX = "https://web.archive.org/cdx/search/cdx?url=kraken.com/features/staking&output=json&from={frm}&to=20260930" \
      "&filter=statuscode:200&collapse=timestamp:6"
CUT_TS = "20261001000000"
UA = "Mozilla/5.0 (research; SaikiK12/T STAKEHEDGE)"
SLEEP = 1.1


def _get(url, tries=3):
    last = None
    for k in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
        t0 = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                return r.status, body, t0
        except urllib.error.HTTPError as e:
            last = (e.code, e.read() if hasattr(e, "read") else b"", t0)
            if e.code not in (429, 500, 502, 503, 504):
                return last
        except Exception as e:  # network error: retry
            last = (0, str(e).encode(), t0)
        time.sleep(5 * (k + 1))
    return last


def log(rec):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")


def fetch(frm):
    status, body, t0 = _get(CDX.format(frm=frm))
    url = CDX.format(frm=frm)
    log({"url": url, "utc": t0, "status": status, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()})
    body = gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body
    if status != 200 or not body.strip().startswith(b"["):
        sys.exit(f"CDX failed: {status} {body[:200]!r}")
    rows = json.loads(body)
    (OUT / "cdx").mkdir(parents=True, exist_ok=True)
    (OUT / "cdx" / f"features_staking_from{frm}.json").write_bytes(body)
    snaps = [r[1] for r in rows[1:] if r[1] < CUT_TS]
    have = {json.loads(l)["url"] for l in open(OUT / "fetch_log.jsonl")} if (OUT / "fetch_log.jsonl").exists() else set()
    raw = OUT / "wayback"
    raw.mkdir(parents=True, exist_ok=True)
    n = 0
    for ts in snaps:
        url = f"https://web.archive.org/web/{ts}id_/{PAGE}"
        dest = raw / f"features_staking_{ts}.bin"
        if dest.exists() and url in have:
            continue
        time.sleep(SLEEP)
        status, body, t0 = _get(url)
        log({"url": url, "utc": t0, "status": status, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
             "snapshot": ts})
        if status == 200:
            dest.write_bytes(body)
            n += 1
    print(f"{len(snaps)} snapshots listed, {n} fetched")


def _text(body):
    return (gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body).decode("utf-8", "replace")


def strategies(html):
    """[(country, query, [records])] from the page's dehydrated react-query state.

    V1 (to 2026-03): EARN_STRATEGIES_SUBSCRIBER -> data.allEarnStrategies, a list of records with field_apy
    {low, high} (flexible, %/yr), field_bonded_apy, field_bonded_lockup_period (s), field_staking_type.
    V2 (2026-04 on): EARN_STRATEGIES_V2_SUBSCRIBER ... "earnStrategies" -> data, a dict keyed by asset with
    stakingFlexibleRaw, stakingBondedRaw (%/yr), stakingBondedLockupDays, autoEarnRaw. V2 records are mapped onto
    the V1 fields (low = high = the raw rate; staking_type "staking" when a staking rate is present).
    """
    dec = json.JSONDecoder()
    out = []
    for m in re.finditer(r'\{"dehydratedAt":\d+,"state":', html):
        try:
            obj, _ = dec.raw_decode(html, m.start())
        except ValueError:
            continue
        qk = obj.get("queryKey") or []
        if not qk or not isinstance(qk[0], str) or not qk[0].startswith("EARN_STRATEGIES"):
            continue
        opts = qk[1] if len(qk) > 1 and isinstance(qk[1], dict) else {}
        data = (obj.get("state") or {}).get("data")
        if qk[0] == "EARN_STRATEGIES_SUBSCRIBER" and isinstance(data, dict) and "allEarnStrategies" in data:
            q = "staking_only" if opts.get("yieldSourceTypes") == ["staking"] else "all"
            out.append((opts.get("countryCode"), q, data["allEarnStrategies"]))
        elif qk[0] == "EARN_STRATEGIES_V2_SUBSCRIBER" and isinstance(data, dict) and opts.get("limit") is None:
            recs = []
            for code, o in data.items():
                fl, bo = o.get("stakingFlexibleRaw"), o.get("stakingBondedRaw")
                lock = o.get("stakingBondedLockupDays")
                recs.append({"shortcode": o.get("shortcode", code), "name": o.get("name"),
                             "field_staking_type": "staking" if (fl is not None or bo is not None) else "",
                             "field_apy": {"low": fl, "high": fl} if fl is not None else {},
                             "field_bonded_apy": {"low": bo, "high": bo} if bo is not None else {},
                             "field_bonded_lockup_period": int(lock) * 86400 if lock is not None else None,
                             "isAvailableForCountryCode": True, "auto_earn": o.get("autoEarnRaw")})
            out.append((opts.get("countryCode"), "v2_all", recs))
    return out


def _f(d, k):
    try:
        return float(d[k]) if d and d.get(k) not in (None, "") else None
    except (TypeError, ValueError):
        return None


def parse():
    rows = []
    for p in sorted((OUT / "wayback").glob("features_staking_*.bin")):
        ts = p.stem.split("_")[-1]
        if ts >= CUT_TS:
            continue
        html = _text(p.read_bytes())
        for country, query, arr in strategies(html):
            for o in arr:
                fa, ba = o.get("field_apy") or {}, o.get("field_bonded_apy") or {}
                rows.append({"snapshot": ts, "date": f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}", "country": country,
                             "query": query,
                             "shortcode": o.get("shortcode"), "name": o.get("name"),
                             "staking_type": o.get("field_staking_type") or "",
                             "flex_low": _f(fa, "low"), "flex_high": _f(fa, "high"),
                             "bonded_low": _f(ba, "low"), "bonded_high": _f(ba, "high"),
                             "bonded_lockup_s": o.get("field_bonded_lockup_period"),
                             "available": o.get("isAvailableForCountryCode")})
    cols = list(rows[0]) if rows else []
    with open(OUT / "staking_snapshots.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    snaps = sorted({r["snapshot"] for r in rows})
    print(f"{len(rows)} rows from {len(snaps)} snapshots; countries "
          f"{sorted({str(r['country']) for r in rows})}")


# P2 native yields: DefiLlama LST pools (ids from data/defi_yields/raw/pools_2026-12-21.json) for coins Kraken did not
# stake in part of 2026-01..09. ETH/SOL LSTs (lido, jito, ...) are YIELDTRI's and are not refetched here.
def llama(sel_path):
    sel = json.loads(Path(sel_path).read_text())
    dest = OUT / "defillama"
    dest.mkdir(parents=True, exist_ok=True)
    kept = []
    for ent in sel:
        url = f"https://yields.llama.fi/chart/{ent['pool']}"
        time.sleep(SLEEP)
        status, body, t0 = _get(url)
        log({"url": url, "utc": t0, "status": status, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()})
        if status != 200:
            continue
        body = gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body
        ch = json.loads(body)
        pts = [p for p in ch.get("data", []) if p.get("timestamp", "9999") < "2026-10-01"]
        dropped = len(ch.get("data", [])) - len(pts)
        (dest / f"chart_{ent['pool']}.json").write_text(json.dumps({"status": ch.get("status"), "data": pts}))
        kept.append({**ent, "points": len(pts), "dropped_at_or_after_cut": dropped,
                     "first": pts[0]["timestamp"] if pts else None, "last": pts[-1]["timestamp"] if pts else None})
    (dest / "pools.json").write_text(json.dumps(kept, indent=1) + "\n")
    print(json.dumps(kept, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "parse", "llama"])
    ap.add_argument("--sel", default=None)
    ap.add_argument("--from", dest="frm", default="20251101")
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        fetch(a.frm)
    elif a.cmd == "llama":
        llama(a.sel)
    else:
        parse()


if __name__ == "__main__":
    main()
