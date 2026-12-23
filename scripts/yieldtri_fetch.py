"""Fetch the yield-triangle inputs (YIELDTRI, R884): LST and underlying daily prices and LST staking-yield charts.

Sources (public, no key):
- https://coins.llama.fi/chart/coingecko:<id>?start=..&span=..&period=1d (at most 500 points a request);
- https://yields.llama.fi/chart/<pool> (whole history, no end-date filter).

Data rule (research/discovery/radar/denylist.csv): neither API has an end-date filter that covers every case, so each
body is parsed in memory and every point at or after 2026-10-01 00:00 UTC is dropped BEFORE anything is written
(VENUEHAZ2's method). The sha256 of the body as received and of the cut file as written are both recorded.

Writes data/yield_tri_20261223/{raw/*.json, prices.parquet, yields.parquet, fetch_log.json, manifest.json}.
Usage: python scripts/yieldtri_fetch.py [--out data/yield_tri_20261223]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

CUT_S = 1_790_812_800                      # 2026-10-01 00:00 UTC
START = pd.Timestamp("2021-01-01")
END = pd.Timestamp("2026-09-30")
PRICE_URL = "https://coins.llama.fi/chart/{coin}?start={start}&span={span}&period=1d"
CHART_URL = "https://yields.llama.fi/chart/{pool}"
COINS = {                                  # symbol -> coingecko id
    "ETH": "ethereum", "SOL": "solana",
    "WSTETH": "wrapped-steth", "STETH": "staked-ether", "WEETH": "wrapped-eeth", "RETH": "rocket-pool-eth",
    "CBETH": "coinbase-wrapped-staked-eth", "JITOSOL": "jito-staked-sol", "JUPSOL": "jupiter-staked-sol",
    "MSOL": "msol",
}
POOLS = {                                  # LST -> DefiLlama yields pool (pools_2026-12-21.json snapshot)
    "WSTETH": "747c1d2a-c668-4682-b9f9-296708a3dd90",   # lido STETH (wstETH wraps it)
    "WEETH": "46bd2bdf-6d92-4066-b482-e885ee172264",    # ether.fi-stake WEETH
    "RETH": "d4b3c522-6127-4b89-bedf-83641cdcd2eb",     # rocket-pool RETH
    "CBETH": "0f45d730-b279-4629-8e11-ccb5cc3038b4",    # coinbase-wrapped-staked-eth CBETH
    "JITOSOL": "0e7d0722-9054-4907-8593-567b353c0900",  # jito-liquid-staking JITOSOL
    "JUPSOL": "52bd72a7-9e81-4112-abb4-71673e8de9bf",   # jupiter-staked-sol JUPSOL
    "MSOL": "b3f93865-5ec8-4662-90a0-11808e0aa2bd",     # marinade-liquid-staking MSOL
}
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def http(url, tries=4, timeout=90):
    delay = 3.0
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "curl/8.5.0", "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404) or i == tries - 1:
                raise
        except OSError:
            if i == tries - 1:
                raise
        time.sleep(delay)
        delay *= 2


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def cut_prices(body: bytes) -> dict:
    """Parsed coins.llama.fi chart body with every price point at or after the cut removed."""
    d = json.loads(body)
    for v in d.get("coins", {}).values():
        v["prices"] = [p for p in v.get("prices", []) if int(p["timestamp"]) < CUT_S]
    return d


def cut_chart(body: bytes) -> dict:
    """Parsed yields.llama.fi chart body with every row at or after the cut removed."""
    d = json.loads(body)
    keep = []
    for r in d.get("data", []):
        ts = pd.Timestamp(r["timestamp"])
        ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
        if ts.timestamp() < CUT_S:
            keep.append(r)
    d["data"] = keep
    return d


def write(path: Path, obj) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    b = json.dumps(obj, sort_keys=True).encode()
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(b)
    tmp.replace(path)
    return sha(b)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/yield_tri_20261223")
    a = ap.parse_args(argv)
    out = Path(a.out)
    flog, prows, yrows = [], [], []
    for sym, cg in COINS.items():
        t = START
        while t <= END:
            span = min(500, (END - t).days + 1)
            url = PRICE_URL.format(coin=f"coingecko:{cg}", start=int(t.timestamp()), span=span)
            path = out / "raw" / f"price_{sym}_{t:%Y%m%d}.json"
            if not path.exists():
                body = http(url)
                d = cut_prices(body)
                if "coins" not in d:
                    raise ValueError(f"{sym}: unexpected body {body[:80]!r}")
                flog.append({"url": url, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                             "sha256_body": sha(body), "sha256_written": write(path, d), "file": path.name})
                time.sleep(0.6)
            for v in json.loads(path.read_bytes())["coins"].values():
                prows += [(sym, cg, int(p["timestamp"]), float(p["price"])) for p in v.get("prices", [])]
            t += pd.Timedelta(days=500)
        log(sym, "price points", sum(1 for r in prows if r[0] == sym))
    for sym, pool in POOLS.items():
        url = CHART_URL.format(pool=pool)
        path = out / "raw" / f"chart_{sym}_{pool}.json"
        if not path.exists():
            body = http(url)
            d = cut_chart(body)
            if d.get("status", "success") != "success":
                raise ValueError(f"{sym}: unexpected body {body[:80]!r}")
            flog.append({"url": url, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                         "sha256_body": sha(body), "sha256_written": write(path, d), "file": path.name})
            time.sleep(0.6)
        for r in json.loads(path.read_bytes())["data"]:
            yrows.append((sym, pool, r["timestamp"], r.get("tvlUsd"), r.get("apy"), r.get("apyBase"),
                          r.get("apyReward")))
        log(sym, "yield rows", sum(1 for r in yrows if r[0] == sym))
    p = pd.DataFrame(prows, columns=["symbol", "coin", "ts", "price"])
    # points sit near midnight UTC on either side (23:5x or 00:0x): round to the nearest day (fetch_defi_yields.py)
    p["date"] = pd.to_datetime(p.ts, unit="s").dt.round("D")
    p = p.sort_values("ts").drop_duplicates(["symbol", "date"], keep="last")
    p = p[p.date < pd.Timestamp("2026-10-01")]
    y = pd.DataFrame(yrows, columns=["symbol", "pool", "timestamp", "tvlUsd", "apy", "apyBase", "apyReward"])
    y["date"] = pd.to_datetime(y.timestamp, utc=True).dt.tz_localize(None).dt.normalize()
    y = y.sort_values("timestamp").drop_duplicates(["symbol", "date"], keep="last").drop(columns="timestamp")
    for c in ("tvlUsd", "apy", "apyBase", "apyReward"):
        y[c] = pd.to_numeric(y[c], errors="coerce")
    assert p.ts.max() < CUT_S and y.date.max() < pd.Timestamp("2026-10-01")
    p.reset_index(drop=True).to_parquet(out / "prices.parquet", index=False)
    y.reset_index(drop=True).to_parquet(out / "yields.parquet", index=False)
    old = json.loads((out / "fetch_log.json").read_text()) if (out / "fetch_log.json").exists() else []
    (out / "fetch_log.json").write_text(json.dumps(old + flog, indent=1))
    files = {f.relative_to(out).as_posix(): sha(f.read_bytes()) for f in sorted(out.rglob("*"))
             if f.is_file() and f.name != "manifest.json"}
    man = {"cut_utc": "2026-10-01T00:00:00Z", "rule": "points at or after the cut dropped in memory before writing",
           "prices": {s: {"rows": int((p.symbol == s).sum()), "first": str(p[p.symbol == s].date.min().date()),
                          "last": str(p[p.symbol == s].date.max().date())} for s in COINS},
           "yields": {s: {"rows": int((y.symbol == s).sum()), "first": str(y[y.symbol == s].date.min().date()),
                          "last": str(y[y.symbol == s].date.max().date()), "pool": POOLS[s]} for s in POOLS},
           "files": files}
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    log("done", len(p), "price rows", len(y), "yield rows")


if __name__ == "__main__":
    main()
