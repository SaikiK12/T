"""Daily median transaction cost in USD on Ethereum, Arbitrum and Base from growthepie (lane d_defi_yield_v1, R752:
the gas paid when a stablecoin lending position is moved).

Source: https://api.growthepie.com/v1/metrics/chains/<chain>/txcosts.json, field details.timeseries.daily.data, rows
[unix ms, usd, eth]: the median fee of the chain's transactions that day, in USD and ETH (growthepie, "Transaction
Costs", metric key txcosts_median_usd). The shorter https://api.growthepie.xyz/v1/fundamentals.json holds 90 days only;
the per-metric files on api.growthepie.xyz answer 403. A lending supply or withdraw uses more gas than the median
transaction; the multiple is set by the lane, not here.

Files (gitignored) in data/gas_costs/: raw/<chain>.json (each body; a body present is not fetched again), gas.csv
(chain, date, median_usd, median_eth), manifest.json. Data collection only.

usage: python scripts/fetch_gas_costs.py
"""
import hashlib
import json
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "gas_costs"
URL = "https://api.growthepie.com/v1/metrics/chains/{chain}/txcosts.json"
CHAINS = ("ethereum", "arbitrum", "base")
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def http(url, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8.5.0", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def parse(chain, body):
    """Rows (chain, date, median_usd, median_eth) of one body; raises on anything but the expected layout."""
    d = json.loads(body)["details"]["timeseries"]["daily"]
    if d["types"][:3] != ["unix", "usd", "eth"]:
        raise ValueError(f"{chain}: unexpected columns {d['types']}")
    df = pd.DataFrame([r[:3] for r in d["data"]], columns=["unix", "median_usd", "median_eth"])
    df.insert(0, "date", pd.to_datetime(df.pop("unix"), unit="ms").dt.normalize())
    df.insert(0, "chain", chain)
    if df["date"].duplicated().any():
        raise ValueError(f"{chain}: duplicated dates")
    return df.sort_values("date").reset_index(drop=True)


def main(out=OUT, get=http):
    t0 = time.time()
    man = {"fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "requests": 0, "chains": {}}
    frames = []
    for c in CHAINS:
        path = out / "raw" / f"{c}.json"
        if path.exists():
            body = path.read_bytes()
        else:
            body = get(URL.format(chain=c))
            man["requests"] += 1
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        df = parse(c, body)
        frames.append(df)
        man["chains"][c] = {"url": URL.format(chain=c), "sha256": hashlib.sha256(body).hexdigest(), "rows": len(df),
                            "first": str(df.date.min().date()), "last": str(df.date.max().date()),
                            "last_updated_utc": json.loads(body).get("last_updated_utc")}
    gas = pd.concat(frames, ignore_index=True)
    gas.to_csv(out / "gas.csv", index=False, date_format="%Y-%m-%d")
    man["seconds"] = round(time.time() - t0, 1)
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    log({c: (v["rows"], v["first"], v["last"]) for c, v in man["chains"].items()})
    return man


if __name__ == "__main__":
    main()
