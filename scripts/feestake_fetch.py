"""FEESTAKE (R867) data fetch -> data/fee_stake_20261223. Static facts and DefiLlama charts only; every DefiLlama
chart is cut in memory to points before 2026-10-01 before anything is written (the raw body's sha256 is logged, the
body is not stored). stkAAVE state is read by eth_call at blocks before 2026-10-01. Docs pages are static facts (URL,
UTC, sha256). Throttle: <= 1 request per second per host.
Usage: python scripts/feestake_fetch.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "fee_stake_20261223"
CUT_S = 1_790_812_800          # 2026-10-01 00:00 UTC
UA = {"User-Agent": "Mozilla/5.0 (research; kiro FEESTAKE)", "Accept": "*/*"}
LOG = OUT / "fetch_log.jsonl"
FEES = {"dydx-v4": "dYdX V4", "gmx": "GMX (parent)", "gmx-v1-perps": "GMX V1 EVM", "gmx-v2-perps": "GMX EVM (V2)",
        "aave": "Aave (parent)", "jupiter": "Jupiter (parent)"}
DTYPES = ("dailyFees", "dailyRevenue", "dailyHoldersRevenue")
STAKING_TVL = {"gmx": ("Arbitrum-staking", "Avalanche-staking"), "aave": ("staking",)}
DOCS = {
    "dydx_staking_rewards": "https://docs.dydx.xyz/concepts/trading/rewards/staking-rewards",
    "dydx_staking_faq": "https://docs.dydx.exchange/concepts-trading/rewards_fees_and_parameters",
    "gmx_rewards": "https://docs.gmx.io/docs/tokenomics/rewards",
    "gmx_token": "https://docs.gmx.io/docs/tokenomics/gmx-token",
    "aave_safety_module": "https://aave.com/docs/primitives/safety-module",
    "aave_umbrella": "https://aave.com/docs/primitives/umbrella",
    "jup_asr": "https://support.jup.ag/hc/en-us/articles/18735045234588-What-is-ASR",
    "jup_staking": "https://station.jup.ag/guides/jup/staking",
}
DYDX_REST = "https://dydx-api.polkachu.com"
ETH_RPC = "https://cloudflare-eth.com"
STKAAVE = "0x4da27a545c0c5b758a6ba100e3a049001de870f5"
SEL_ASSETS = "0xf11b8188"      # assets(address) -> (emissionPerSecond, lastUpdateTimestamp, index)
SEL_SUPPLY = "0x18160ddd"      # totalSupply()
MONTH_STARTS = [f"{y}-{m:02d}-15" for y in (2024, 2025, 2026) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-09"]


def log(rec):
    with LOG.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def get(url, data=None, headers=None, timeout=90):
    h = dict(UA)
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h)
    t = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read()
            st = r.status
    except urllib.error.HTTPError as e:
        b, st = e.read() if hasattr(e, "read") else b"", e.code
    except Exception as e:  # noqa: BLE001
        log({"url": url, "utc": t, "status": None, "error": str(e)[:200]})
        return None, None
    log({"url": url, "utc": t, "status": st, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(),
         "post": data.decode()[:300] if data else None})
    time.sleep(1.0)
    return st, b


def fees():
    rows = ["slug,data_type,day_utc,ts,value_usd"]
    meth = {}
    for slug in FEES:
        for dt in DTYPES:
            st, b = get(f"https://api.llama.fi/summary/fees/{slug}?dataType={dt}")
            if st != 200:
                continue
            j = json.loads(b)
            for ts, v in j.get("totalDataChart", []):
                if int(ts) < CUT_S:                                  # cut in memory before writing
                    rows.append(f"{slug},{dt},{time.strftime('%Y-%m-%d', time.gmtime(int(ts)))},{int(ts)},{v}")
            meth[f"{slug}:{dt}"] = {"name": j.get("name"), "methodology": j.get("methodology"),
                                    "breakdownMethodology": j.get("breakdownMethodology"),
                                    "hasLabelBreakdown": j.get("hasLabelBreakdown"),
                                    "childProtocols": [c.get("displayName") for c in (j.get("childProtocols") or [])
                                                       if isinstance(c, dict)]}
    (OUT / "defillama_fees.csv").write_text("\n".join(rows) + "\n")
    (OUT / "defillama_fees_methodology.json").write_text(json.dumps(meth, indent=1) + "\n")


def staking_tvl():
    rows = ["slug,key,day_utc,ts,tvl_usd"]
    for slug, keys in STAKING_TVL.items():
        st, b = get(f"https://api.llama.fi/protocol/{slug}")
        if st != 200:
            continue
        j = json.loads(b)
        for k in keys:
            for p in j.get("chainTvls", {}).get(k, {}).get("tvl", []):
                if int(p["date"]) < CUT_S:                           # cut in memory before writing
                    rows.append(f"{slug},{k},{time.strftime('%Y-%m-%d', time.gmtime(int(p['date'])))},"
                                f"{int(p['date'])},{p['totalLiquidityUSD']}")
    (OUT / "defillama_staking_tvl.csv").write_text("\n".join(rows) + "\n")


def docs():
    d = OUT / "docs"
    d.mkdir(exist_ok=True)
    for name, url in DOCS.items():
        st, b = get(url)
        if st == 200 and b:
            (d / f"{name}.html").write_bytes(b)


def dydx_live():
    out = {}
    for path in ("/cosmos/staking/v1beta1/pool", "/cosmos/staking/v1beta1/params",
                 "/dydxprotocol/revshare/unconditional_rev_share", "/dydxprotocol/revshare/params",
                 "/cosmos/distribution/v1beta1/params"):
        st, b = get(DYDX_REST + path)
        out[path] = {"status": st, "body": json.loads(b) if st == 200 else (b or b"")[:300].decode("utf8", "ignore")}
    (OUT / "dydx_chain_live.json").write_text(json.dumps(out, indent=1) + "\n")


def rpc(method, params):
    st, b = get(ETH_RPC, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                headers={"Content-Type": "application/json"})
    if st != 200:
        return None
    return json.loads(b).get("result")


def stkaave():
    head = rpc("eth_getBlockByNumber", ["latest", False])
    if not head:
        return
    b0, t0 = int(head["number"], 16), int(head["timestamp"], 16)
    rows = ["date,block,block_ts,emission_per_second,total_supply"]
    for ds in MONTH_STARTS:
        ts = int(time.mktime(time.strptime(ds, "%Y-%m-%d"))) - time.timezone
        blk = b0 - (t0 - ts) // 12
        for _ in range(3):                                         # walk to the last block at or before ts
            bb = rpc("eth_getBlockByNumber", [hex(blk), False])
            if not bb:
                break
            bt = int(bb["timestamp"], 16)
            if bt <= ts and ts - bt < 600:
                break
            blk -= max(1, (bt - ts) // 12 + (1 if bt > ts else 0))
        bt = int(bb["timestamp"], 16) if bb else None
        if bt is None or bt >= CUT_S:
            continue
        a = rpc("eth_call", [{"to": STKAAVE, "data": SEL_ASSETS + STKAAVE[2:].rjust(64, "0")}, hex(blk)])
        s = rpc("eth_call", [{"to": STKAAVE, "data": SEL_SUPPLY}, hex(blk)])
        if a and s and len(a) >= 2 + 64 * 3:
            eps = int(a[2:66], 16)
            rows.append(f"{ds},{blk},{bt},{eps},{int(s, 16)}")
    (OUT / "stkaave_onchain.csv").write_text("\n".join(rows) + "\n")


def main(argv=None):
    OUT.mkdir(parents=True, exist_ok=True)
    steps = (argv or sys.argv[1:]) or ["fees", "tvl", "docs", "dydx", "stkaave"]
    for s in steps:
        {"fees": fees, "tvl": staking_tvl, "docs": docs, "dydx": dydx_live, "stkaave": stkaave}[s]()
        print("done", s, flush=True)


if __name__ == "__main__":
    main()
