"""Daily recorder of Pendle V2 markets for the PT-held-to-maturity question (register row GE2; method M508).

M508 found that Pendle's API lists expired markets with their daily history, but drops failed ones, so a rule read on
the API's history is not survivorship-free. A daily snapshot taken from today on keeps every market that is listed now,
including the ones that later fail or vanish from the list. That is the forward, survivorship-free record a paper rule
needs. Public data, no key, no order, no wallet. Stdlib only, so it runs on a bare GitHub runner.

Each run writes, under OUT, for the UTC day of the run (skipped when that day's snapshot exists, unless --force):
- snapshots/YYYY-MM-DD.csv: one row per active market (SNAP_COLS), from /core/v1/markets/all?isActive=true, joined
  with each market's /core/v2/{chain}/markets/{address}/data (pt_discount, liquidity at the hour) and the chain's
  /core/v1/{chain}/assets/prices for its PT, underlying and accounting asset (USD marks).
- raw/YYYY-MM-DD/*.json.gz: the responses as received (active list, inactive list, prices by chain, market data), so
  a later reader can recover a field this recorder did not flatten.
- listing/YYYY-MM-DD.csv: every market the API lists, active or not (LIST_COLS). A market present one day and gone the
  next is the survivorship signal M508 describes.
- last_run.json.

usage: python scripts/record_pendle_pt.py --out DIR [--pause S] [--force]
"""
import argparse
import csv
import gzip
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://api-v2.pendle.finance/core"
SNAP_COLS = ["snapshot_utc", "chain_id", "market", "name", "protocol", "expiry", "days_left", "categories", "pt",
             "underlying", "accounting", "liquidity_usd", "total_tvl_usd", "volume_usd", "implied_apy",
             "underlying_apy", "fee_rate", "total_pt", "pt_usd", "underlying_usd", "accounting_usd", "pt_discount",
             "data_liquidity_usd", "data_ts"]
LIST_COLS = ["chain_id", "market", "name", "expiry", "is_active"]
PRICE_BATCH = 20


def get(path, tries=5, pause=1.0):
    """GET API+path as JSON with backoff; None on a 4xx other than 429 or after the last try."""
    delay = 5.0
    for _ in range(tries):
        try:
            req = urllib.request.Request(API + path, headers={"User-Agent": "lab-research/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.loads(r.read())
            time.sleep(pause)
            return out
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500 and e.code != 429:
                print(f"GET {path}: HTTP {e.code}", file=sys.stderr)
                return None
        except (OSError, ValueError) as e:
            print(f"GET {path}: {e}", file=sys.stderr)
        time.sleep(delay)
        delay *= 2
    return None


def bare(addr):
    """'1-0xabc' -> '0xabc' (the API's chain-prefixed ids); '' stays ''."""
    return (addr or "").split("-", 1)[-1].lower()


def days_left(expiry, now):
    t = datetime.fromisoformat(expiry.replace("Z", "+00:00"))
    return round((t - now).total_seconds() / 86400.0, 3)


def snap_row(m, data, prices, now):
    """One snapshot row from a market of the active list, its /data response (or None) and its chain's prices."""
    d = m.get("details") or {}
    data = data or {}
    pt, und, acc = bare(m.get("pt")), bare(m.get("underlyingAsset")), bare(m.get("accountingAsset"))
    liq = data.get("liquidity") or {}
    return {
        "snapshot_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "chain_id": m.get("chainId"),
        "market": (m.get("address") or "").lower(),
        "name": m.get("name", ""),
        "protocol": m.get("protocol", ""),
        "expiry": m.get("expiry", ""),
        "days_left": days_left(m["expiry"], now) if m.get("expiry") else "",
        "categories": ";".join(m.get("categoryIds") or []),
        "pt": pt, "underlying": und, "accounting": acc,
        "liquidity_usd": d.get("liquidity", ""),
        "total_tvl_usd": d.get("totalTvl", ""),
        "volume_usd": d.get("tradingVolume", ""),
        "implied_apy": d.get("impliedApy", ""),
        "underlying_apy": d.get("underlyingApy", ""),
        "fee_rate": d.get("feeRate", ""),
        "total_pt": d.get("totalPt", ""),
        "pt_usd": prices.get(pt, ""),
        "underlying_usd": prices.get(und, ""),
        "accounting_usd": prices.get(acc, ""),
        "pt_discount": data.get("ptDiscount", ""),
        "data_liquidity_usd": liq.get("usd", "") if isinstance(liq, dict) else "",
        "data_ts": data.get("timestamp", ""),
    }


def write_csv(path, cols, rows):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def write_gz(path, obj):
    tmp = path.with_suffix(".tmp")
    with gzip.open(tmp, "wt") as f:
        json.dump(obj, f, separators=(",", ":"))
    tmp.replace(path)


def record(out, pause=1.0, force=False, now=None, fetch=get):
    now = now or datetime.now(timezone.utc)
    day = now.strftime("%Y-%m-%d")
    out = Path(out)
    snap = out / "snapshots" / f"{day}.csv"
    if snap.exists() and not force:
        print(f"{snap} exists; nothing to do")
        return 0
    active = fetch("/v1/markets/all?isActive=true", pause=pause)
    if not active or not active.get("markets"):
        print("no active market list", file=sys.stderr)
        return 1
    inactive = fetch("/v1/markets/all?isActive=false", pause=pause) or {"markets": []}
    markets = active["markets"]
    by_chain = {}
    for m in markets:
        by_chain.setdefault(m.get("chainId"), set()).update(
            a for a in (bare(m.get("pt")), bare(m.get("underlyingAsset")), bare(m.get("accountingAsset"))) if a)
    prices, raw_prices = {}, {}
    for cid, addrs in sorted(by_chain.items()):
        addrs = sorted(addrs)
        raw_prices[str(cid)], prices[cid] = [], {}
        for i in range(0, len(addrs), PRICE_BATCH):       # the endpoint answers 400 above 20 addresses
            r = fetch(f"/v1/{cid}/assets/prices?addresses={','.join(addrs[i:i + PRICE_BATCH])}", pause=pause) or {}
            raw_prices[str(cid)].append(r)
            prices[cid].update({k.lower(): v for k, v in (r.get("prices") or {}).items()})
    data = {}
    for m in markets:
        key = f"{m.get('chainId')}-{(m.get('address') or '').lower()}"
        data[key] = fetch(f"/v2/{m.get('chainId')}/markets/{m.get('address')}/data", pause=pause)
    rows = [snap_row(m, data[f"{m.get('chainId')}-{(m.get('address') or '').lower()}"], prices.get(m.get("chainId"), {}),
                     now) for m in markets]
    rows.sort(key=lambda r: (str(r["chain_id"]), r["market"]))
    listing = [{"chain_id": m.get("chainId"), "market": (m.get("address") or "").lower(), "name": m.get("name", ""),
                "expiry": m.get("expiry", ""), "is_active": flag}
               for flag, ms in ((1, markets), (0, inactive.get("markets") or [])) for m in ms]
    listing.sort(key=lambda r: (str(r["chain_id"]), r["market"]))
    raw = out / "raw" / day
    for p in (snap.parent, raw, out / "listing"):
        p.mkdir(parents=True, exist_ok=True)
    write_gz(raw / "markets_active.json.gz", active)
    write_gz(raw / "markets_inactive.json.gz", inactive)
    write_gz(raw / "prices.json.gz", raw_prices)
    write_gz(raw / "market_data.json.gz", data)
    write_csv(out / "listing" / f"{day}.csv", LIST_COLS, listing)
    write_csv(snap, SNAP_COLS, rows)
    missing = sum(1 for v in data.values() if v is None)
    (out / "last_run.json").write_text(json.dumps(
        {"utc": rows[0]["snapshot_utc"] if rows else now.isoformat(), "active": len(markets),
         "inactive": len(inactive.get("markets") or []), "data_missing": missing}, indent=1) + "\n")
    print(f"{day}: {len(markets)} active, {len(inactive.get('markets') or [])} inactive, {missing} without /data")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--pause", type=float, default=1.0, help="seconds between calls")
    ap.add_argument("--force", action="store_true", help="rewrite today's snapshot")
    a = ap.parse_args(argv)
    return record(a.out, a.pause, a.force)


if __name__ == "__main__":
    sys.exit(main())
