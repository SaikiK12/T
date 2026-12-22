"""DefiLlama daily yield history for a rule-defined set of blue-chip USD stablecoin lending pools, their peg prices, and
the 3-month T-bill (lane d_defi_yield_v1, R752: stablecoin lending against cash and the 1.52 bp/day bar).

Selection rule (fixed before any apy history was read; it uses only the current /pools snapshot fields named here):
- stablecoin is true, exposure is 'single', chain in {Ethereum, Arbitrum, Base}, current tvlUsd >= 50e6;
- project in {aave-v3, compound-v3, sparklend, spark-savings, sky-lending, morpho-blue, fluid-lending} (DefiLlama
  slugs of Aave v3, Compound v3, Spark, Sky, Morpho and Fluid lending);
- exactly one underlying token, and it is the chain's native USDC, USDT, DAI or USDS (addresses in NATIVE below; so
  bridged USDC.e and every other stablecoin are out);
- symbol in {USDC, USDT, DAI, USDS, SDAI, SUSDS}, except morpho-blue, whose pools are curated vaults named by their
  curator (STEAKUSDC, GTUSDCP, ...): those pass on the underlying-token test alone.
Reference rows, fetched whatever the rule says and marked role 'reference': Ethena sUSDe (pool
66985a81-9c51-46ca-9977-42b4fe7bc6df) and the largest Aave v3 USDC pool on Ethereum.
Survivorship: /pools lists live pools only, so a pool that died or shrank below the TVL floor before today is missing.

Sources: https://yields.llama.fi/pools and https://yields.llama.fi/chart/<pool> (daily timestamp, tvlUsd, apy, apyBase,
apyReward); https://coins.llama.fi/chart/<chain:address>?start=..&span=..&period=1d (at most 500 points a request);
ALFRED https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DGS3MO&vintage_date=<today> (FRED fredgraph.csv
answered HTTP 200 with an 'Access Denied' HTML body on 2026-12-21, so every body is checked to be CSV).

Files (gitignored) in data/defi_yields/: raw/ (every response body; a chart file present is not fetched again),
pools.csv (the selection with all snapshot metadata, role, raw sha256), panel.parquet (pool, date, tvlUsd, apy,
apyBase, apyReward), prices.parquet (symbol, coin, date, price), dgs3mo.csv, manifest.json. Data collection only.

usage: python scripts/fetch_defi_yields.py [--workers 4] [--start 2020-01-01]
"""
import argparse
import hashlib
import io
import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "defi_yields"
POOLS_URL = "https://yields.llama.fi/pools"
CHART_URL = "https://yields.llama.fi/chart/{pool}"
PRICE_URL = "https://coins.llama.fi/chart/{coin}?start={start}&span={span}&period=1d"
TBILL_URL = "https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=DGS3MO&vintage_date={day}"
CHAINS = {"Ethereum", "Arbitrum", "Base"}
PROJECTS = {"aave-v3", "compound-v3", "sparklend", "spark-savings", "sky-lending", "morpho-blue", "fluid-lending"}
SYMBOLS = {"USDC", "USDT", "DAI", "USDS", "SDAI", "SUSDS"}
TVL_MIN = 50e6
NATIVE = {  # chain -> native stablecoin addresses (lower case)
    "Ethereum": {"0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": "USDC", "0xdac17f958d2ee523a2206206994597c13d831ec7": "USDT",
                 "0x6b175474e89094c44da98b954eedeac495271d0f": "DAI", "0xdc035d45d973e3ec169d2276ddab16f1e407384f": "USDS"},
    "Arbitrum": {"0xaf88d065e77c8cc2239327c5edb3a432268e5831": "USDC", "0xfd086bc7cd5c481dcc9c85ebe478a1c0b69fcbb9": "USDT",
                 "0xda10009cbd5d07dd0cecc66161fc93d7c9000da1": "DAI", "0x6491c05a82219b8d1479057361ff1654749b876b": "USDS"},
    "Base": {"0x833589fcd6edb6e08f4c7c32d4f71b54bda02913": "USDC", "0x50c5725949a6f0c72e6c4a641f24049a917db0cb": "DAI",
             "0x820c137fa70c8691f0e44dc420a5e53c168921dc": "USDS"},
}
SUSDE_POOL = "66985a81-9c51-46ca-9977-42b4fe7bc6df"
PEGS = {"USDC": "ethereum:0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "USDT": "ethereum:0xdAC17F958D2ee523a2206206994597C13D831ec7",
        "DAI": "ethereum:0x6B175474E89094C44Da98b954EedeAC495271d0F",
        "USDS": "ethereum:0xdC035D45d973E3EC169d2276DDab16f1e407384F",
        "USDe": "ethereum:0x4c9EDD5852cd905f086C759E8383e09bff1E68B3"}
PANEL_COLS = ["pool", "date", "tvlUsd", "apy", "apyBase", "apyReward"]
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


def sha(b):
    return hashlib.sha256(b).hexdigest()


def save(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(body)
    tmp.replace(path)


def is_json_ok(body):
    try:
        d = json.loads(body)
    except ValueError:
        return False
    return isinstance(d, dict) and d.get("status", "success") == "success"


def selected(p):
    """True when a /pools row passes the selection rule in the module docstring."""
    if not (p.get("stablecoin") and p.get("exposure") == "single" and p.get("chain") in CHAINS):
        return False
    if (p.get("tvlUsd") or 0) < TVL_MIN or p.get("project") not in PROJECTS:
        return False
    under = [u.lower() for u in (p.get("underlyingTokens") or [])]
    if len(under) != 1 or under[0] not in NATIVE[p["chain"]]:
        return False
    return p["project"] == "morpho-blue" or str(p.get("symbol", "")).upper() in SYMBOLS


def select(pools):
    """The selection plus reference rows, each with a role."""
    rows = {}
    for p in pools:
        if selected(p):
            rows[p["pool"]] = dict(p, role="selected")
    aave = [p for p in pools if p.get("project") == "aave-v3" and p.get("chain") == "Ethereum"
            and str(p.get("symbol", "")).upper() == "USDC"]
    refs = [p for p in pools if p.get("pool") == SUSDE_POOL]
    if aave:
        refs.append(max(aave, key=lambda p: p.get("tvlUsd") or 0))
    for p in refs:
        rows[p["pool"]] = dict(p, role=("selected+reference" if p["pool"] in rows else "reference"))
    return list(rows.values())


def chart(pool, out=OUT, get=http):
    """Raw /chart body of one pool (cached) and its rows."""
    path = out / "raw" / f"chart_{pool}.json"
    if path.exists():
        body = path.read_bytes()
    else:
        body = get(CHART_URL.format(pool=pool))
        if not is_json_ok(body):
            raise ValueError(f"chart {pool}: unexpected body {body[:80]!r}")
        save(path, body)
    return body, json.loads(body)["data"]


def panel(pool, data):
    df = pd.DataFrame(data)
    if df.empty:
        return pd.DataFrame(columns=PANEL_COLS)
    for c in ("tvlUsd", "apy", "apyBase", "apyReward"):
        if c not in df:
            df[c] = float("nan")
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["date"] = pd.to_datetime(df["timestamp"], utc=True).dt.tz_localize(None).dt.normalize()
    df["pool"] = pool
    return df.sort_values("timestamp").drop_duplicates("date", keep="last")[PANEL_COLS].reset_index(drop=True)


def prices(symbol, coin, start, end, out=OUT, get=http):
    """Daily USD prices of one coin from start to end, 500 days a request, each body cached."""
    rows, n, t = [], 0, pd.Timestamp(start)
    while t <= end:
        path = out / "raw" / f"price_{symbol}_{t:%Y%m%d}.json"
        if path.exists():
            body = path.read_bytes()
        else:
            body = get(PRICE_URL.format(coin=coin, start=int(t.timestamp()), span=500))
            n += 1
            if not is_json_ok(body) or "coins" not in json.loads(body):
                raise ValueError(f"price {symbol}: unexpected body {body[:80]!r}")
            save(path, body)
        for v in json.loads(body)["coins"].values():
            # points sit near midnight UTC on either side (23:5x or 00:0x), so round to the nearest day
            rows += [(symbol, coin, pd.Timestamp(x["timestamp"], unit="s").round("D"), float(x["price"]))
                     for x in v.get("prices", [])]
        t += pd.Timedelta(days=500)
    df = pd.DataFrame(rows, columns=["symbol", "coin", "date", "price"])
    return df.drop_duplicates(["symbol", "date"], keep="last").sort_values("date"), n


def tbill(day, out=OUT, get=http):
    body = get(TBILL_URL.format(day=day))
    if not body.startswith(b"observation_date,"):
        raise ValueError(f"DGS3MO: body is not CSV: {body[:80]!r}")
    df = pd.read_csv(io.BytesIO(body), na_values=["."])
    df.columns = ["date", "dgs3mo"]
    save(out / "raw" / f"dgs3mo_{day}.csv", body)
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "dgs3mo.csv", index=False)
    return body, df


def main(argv=None, out=OUT, get=http):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--start", default="2020-01-01")
    a = ap.parse_args(argv)
    t0 = time.time()
    today = time.strftime("%Y-%m-%d", time.gmtime())
    man = {"fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "requests": {}, "failures": []}
    snap = out / "raw" / f"pools_{today}.json"
    if snap.exists():
        body = snap.read_bytes()
    else:
        body = get(POOLS_URL)
        if not is_json_ok(body):
            raise ValueError(f"/pools: unexpected body {body[:80]!r}")
        save(snap, body)
        man["requests"]["pools"] = 1
    pools = json.loads(body)["data"]
    man["pools_snapshot"] = {"file": snap.name, "sha256": sha(body), "pools_listed": len(pools)}
    sel = select(pools)
    log(f"/pools: {len(pools)} listed, {len(sel)} kept ({sum(r['role'] != 'reference' for r in sel)} by the rule)")

    def one(p):
        try:
            b, data = chart(p["pool"], out, get)
            return p["pool"], sha(b), panel(p["pool"], data)
        except Exception as e:  # noqa: BLE001 - recorded; the pool is retried on the next run
            man["failures"].append({"url": CHART_URL.format(pool=p["pool"]), "error": f"{type(e).__name__}: {e}",
                                    "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
            return p["pool"], "", pd.DataFrame(columns=PANEL_COLS)

    had = {p["pool"] for p in sel if (out / "raw" / f"chart_{p['pool']}.json").exists()}
    with ThreadPoolExecutor(a.workers) as ex:
        got = list(ex.map(one, sel))
    man["requests"]["chart"] = len(sel) - len(had)
    shas = {pool: s for pool, s, _ in got}
    frames = [f for _, _, f in got if not f.empty]
    pn = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=PANEL_COLS)
    meta = pd.DataFrame(sel)
    for c in meta.columns:
        if meta[c].map(lambda v: isinstance(v, (list, dict))).any():
            meta[c] = meta[c].map(json.dumps)
    meta["chart_sha256"] = meta["pool"].map(shas)
    cover = pn.groupby("pool")["date"].agg(["min", "max", "count"]) if len(pn) else pd.DataFrame()
    for k, c in (("first_date", "min"), ("last_date", "max"), ("days", "count")):
        meta[k] = meta["pool"].map(cover[c]) if len(cover) else None
    out.mkdir(parents=True, exist_ok=True)
    meta.sort_values(["role", "chain", "project", "symbol"]).to_csv(out / "pools.csv", index=False)
    pn.to_parquet(out / "panel.parquet", index=False)
    end = pd.Timestamp(today)
    pr, n = [], 0
    for s, coin in PEGS.items():
        try:
            df, k = prices(s, coin, a.start, end, out, get)
            pr.append(df)
            n += k
        except Exception as e:  # noqa: BLE001 - recorded
            man["failures"].append({"url": PRICE_URL.format(coin=coin, start="..", span=500),
                                    "error": f"{type(e).__name__}: {e}", "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ")})
    man["requests"]["prices"] = n
    prices_df = pd.concat(pr, ignore_index=True) if pr else pd.DataFrame(columns=["symbol", "coin", "date", "price"])
    prices_df.to_parquet(out / "prices.parquet", index=False)
    try:
        b, tb = tbill(today, out, get)
        man["requests"]["dgs3mo"] = 1
        man["dgs3mo"] = {"url": TBILL_URL.format(day=today), "sha256": sha(b), "rows": int(tb.dgs3mo.notna().sum()),
                         "first": str(tb.date.iloc[0]), "last": str(tb.dropna().date.iloc[-1])}
    except Exception as e:  # noqa: BLE001 - recorded
        man["failures"].append({"url": TBILL_URL.format(day=today), "error": f"{type(e).__name__}: {e}",
                                "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    man["panel"] = {"rows": len(pn), "pools": int(pn.pool.nunique()) if len(pn) else 0,
                    "first": str(pn.date.min()) if len(pn) else None, "last": str(pn.date.max()) if len(pn) else None}
    man["prices"] = {s: {"rows": int((prices_df.symbol == s).sum()),
                         "first": str(prices_df[prices_df.symbol == s].date.min()),
                         "last": str(prices_df[prices_df.symbol == s].date.max())} for s in PEGS}
    man["seconds"] = round(time.time() - t0, 1)
    (out / "manifest.json").write_text(json.dumps(man, indent=1, default=str))
    log(f"panel {man['panel']}, prices {sum(v['rows'] for v in man['prices'].values())} rows, "
        f"{len(man['failures'])} failures, {man['seconds']} s")
    return man


if __name__ == "__main__":
    main()
