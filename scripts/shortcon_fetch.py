"""SHORTCON static facts (x_shortcon_v1, R895): where can an EU-regulated trader short a coin? (2026-12-23)

Static facts only (contract lists, support pages, archived API responses); no market row of any venue is read.
Writes data/short_con_20261223/:
- raw/<name>: every response body as served (sha256, URL, UTC time and HTTP status in fetch_log.jsonl);
- kraken_margin_pairs.csv: per Kraken spot pair of the live AssetPairs response and of each Wayback snapshot,
  base asset, quote, leverage_sell (empty = no margin short).

Sources:
- https://api.kraken.com/0/public/AssetPairs (live) and its Wayback snapshots (CDX, one per month 2025-06..2026-09,
  digest-collapsed; snapshot times are all before 2026-10-01);
- Kraken support pages on margin eligibility, EEA margin conversion, EEA changes, margin pairs and leverage limits;
- Bitstamp markets list (https://www.bitstamp.net/api/v2/markets/), contract specs only;
- CME press releases on its crypto futures (the coin list and launch dates).

usage: python scripts/shortcon_fetch.py
"""
import csv
import hashlib
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "short_con_20261223"
RAW = OUT / "raw"
LOG = OUT / "fetch_log.jsonl"
UA = "Mozilla/5.0 (X11; Linux x86_64) research-lab static-facts fetch"
CUT_TS = "20261001000000"                       # Wayback snapshots strictly before 2026-10-01

PAGES = {
    "kraken_assetpairs_live.json": "https://api.kraken.com/0/public/AssetPairs",
    "kraken_margin_eligibility.html":
        "https://support.kraken.com/articles/4402532394260-client-eligibility-for-margin-trading-services-",
    "kraken_margin_conversion_eea.html": "https://support.kraken.com/articles/margin-conversion-eea",
    "kraken_eea_changes.html": "https://support.kraken.com/articles/overview-of-changes-for-eea-clients",
    "kraken_margin_pairs_limits.html":
        "https://support.kraken.com/articles/227876608-margin-trading-pairs-and-leverage-limits",
    "bitstamp_markets.json": "https://www.bitstamp.net/api/v2/markets/",
    "cme_ada_link_xlm_announce.html": "https://www.cmegroup.com/media-room/press-releases/2026/1/15/"
                                      "cme_group_to_expandcryptoderivativessuitewithlaunchofcardanochai.html",
    "cme_ada_link_xlm_first_trades.html": "https://www.cmegroup.com/media-room/press-releases/2026/2/11/"
                                          "cme_group_announcesfirsttradesfornewcardanochainlinkandstellarcr.html",
}
_last = {}


def get(url, name, timeout=30):
    host = url.split("/")[2]
    wait = 0.6 - (time.time() - _last.get(host, 0.0))
    if wait > 0:
        time.sleep(wait)                         # <= 2 requests per second per host
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    status, body = None, b""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                status, body = r.status, r.read()
            break
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read() if hasattr(e, "read") else b""
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            break
        except Exception as e:                   # network error: log and move on
            status, body = f"error:{type(e).__name__}", str(e).encode()
            time.sleep(2)
    _last[host] = time.time()
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / name).write_bytes(body)
    rec = {"utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "url": url, "file": f"raw/{name}",
           "status": status, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(rec["status"], rec["bytes"], name)
    return status, body


def margin_rows(body, source):
    """One row per spot pair: base, quote, leverage_sell (';'-joined, empty when the pair has no margin short)."""
    try:
        res = json.loads(body)["result"]
    except Exception:
        return []
    rows = []
    for pair, p in res.items():
        rows.append({"source": source, "pair": pair, "altname": p.get("altname", ""), "wsname": p.get("wsname", ""),
                     "base": p.get("base", ""), "quote": p.get("quote", ""),
                     "leverage_sell": ";".join(str(x) for x in p.get("leverage_sell", []) or []),
                     "leverage_buy": ";".join(str(x) for x in p.get("leverage_buy", []) or []),
                     "status": p.get("status", "")})
    return rows


def wayback_assetpairs():
    """CDX listing of archived AssetPairs responses before 2026-10-01, then the first snapshot of each month."""
    cdx = ("https://web.archive.org/cdx/search/cdx?url=api.kraken.com/0/public/AssetPairs&matchType=prefix"
           "&from=20250101&to=20260930235959&output=json&fl=timestamp,original,statuscode,digest,length"
           "&filter=statuscode:200&limit=2000")
    st, body = get(cdx, "wayback_cdx_assetpairs.json", timeout=60)
    try:
        rows = json.loads(body)[1:]
    except Exception:
        return []
    by_month = {}
    for ts, orig, code, dig, ln in rows:
        if ts >= CUT_TS:
            continue
        by_month.setdefault(ts[:6], (ts, orig))
    out = []
    for ym, (ts, orig) in sorted(by_month.items()):
        name = f"wayback_assetpairs_{ts}.json"
        st2, b2 = get(f"https://web.archive.org/web/{ts}id_/{orig}", name, timeout=60)
        if st2 == 200:
            out.append((ts, orig, b2))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, url in PAGES.items():
        st, body = get(url, name)
        if name == "kraken_assetpairs_live.json" and st == 200:
            rows += margin_rows(body, "live")
    for ts, orig, body in wayback_assetpairs():
        rows += margin_rows(body, f"wayback:{ts}")
    with open(OUT / "kraken_margin_pairs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["source", "pair", "altname", "wsname", "base", "quote", "leverage_sell",
                                          "leverage_buy", "status"])
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "pair rows")


if __name__ == "__main__":
    main()
