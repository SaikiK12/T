#!/usr/bin/env python3
"""Fetch the WAITPRICE inputs (R885-R889) into data/wait_price_20261223; every point at or after 2026-10-01 is dropped
in memory before anything is written.

Sources
- validatorqueue history: https://raw.githubusercontent.com/etheralpha/validatorqueue-com/main/historical_data.json
- Ethereum archive state via the free JSON-RPC https://cloudflare-eth.com (batches of at most 10 calls), at the block
  nearest 00:00 UTC of each day (block numbers interpolated between fetched block headers):
  Curve stETH pools get_dy (1 ETH -> stETH, executable buy price incl. pool fee), wstETH stEthPerToken, weETH getRate,
  sUSDe convertToAssets(1e18), Kelp LRTOracle rsETHPrice, Renzo ezETH rate provider getRate.
- DefiLlama coins chart (coins.llama.fi/chart, request windows end before the cut) for sUSDe, USDe, USDC, rsETH, ezETH,
  HYPE, kHYPE, USDf.
- Static docs (withdrawal waits): URL, UTC, HTTP status, sha256.

Usage: waitprice_fetch.py queue|blocks|onchain|prices|docs|manifest|all
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.waitprice import selector  # noqa: E402

OUT = ROOT / "data/wait_price_20261223"
CUT = "2026-10-01"
CUT_TS = int(dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc).timestamp())
START = "2023-05-21"
RPC = "https://cloudflare-eth.com"
QUEUE_URL = "https://raw.githubusercontent.com/etheralpha/validatorqueue-com/main/historical_data.json"
UA = {"user-agent": "Mozilla/5.0 (research; WAITPRICE)", "content-type": "application/json"}
LOG: list = []

CONTRACTS = {  # name: (address, calldata); all verified on block 23,000,000 (2025-07-26) before the run
    "curve_old_buy": ("0xDC24316b9AE028F1497c275EB9192a3Ea0f67022",
                      selector("get_dy(int128,int128,uint256)") + "%064x" % 0 + "%064x" % 1 + "%064x" % 10**18),
    "curve_ng_buy": ("0x21E27a5E5513D6e65C4f830167390997aA84843a",
                     selector("get_dy(int128,int128,uint256)") + "%064x" % 0 + "%064x" % 1 + "%064x" % 10**18),
    "wsteth_rate": ("0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0", selector("stEthPerToken()")),
    "weeth_rate": ("0xCd5fE23C85820F7B72D0926FC9b05b43E359b7ee", selector("getRate()")),
    "susde_rate": ("0x9D39A5DE30e57443BfF2A8307A4256c8797A3497",
                   selector("convertToAssets(uint256)") + "%064x" % 10**18),
    "rseth_rate": ("0x349A73444b1a310BAe67ef67973022020d70020d", selector("rsETHPrice()")),
    "ezeth_rate": ("0x387dBc0fB00b26fb085aa658527D5BE98302c84C", selector("getRate()")),
}
DAILY = ("curve_old_buy", "curve_ng_buy")       # every day
RATES_EVERY = 3                                 # rates every 3rd day, interpolated in the runner

COINS = {
    "SUSDE": "coingecko:ethena-staked-usde",
    "USDE": "coingecko:ethena-usde",
    "USDC": "coingecko:usd-coin",
    "RSETH": "coingecko:kelp-dao-restaked-eth",
    "EZETH": "coingecko:renzo-restaked-eth",
    "HYPE": "coingecko:hyperliquid",
    "KHYPE": "hyperliquid:0xfD739d4e423301CE9385c1fb8850539D657C296D",
    "USDF": "ethereum:0xFa2B947eEc368f42195f24F36d2aF29f7c24CeC2",
}
DOCS = {
    "lido_withdrawals": "https://help.lido.fi/en/articles/7858315-how-long-does-it-take-to-withdraw-steth",
    "lido_docs_withdrawals": "https://docs.lido.fi/contracts/withdrawal-queue-erc721/",
    "ethena_susde": "https://docs.ethena.fi/solution-overview/usde-overview/staked-usde",
    "etherfi_withdrawals": "https://etherfi.gitbook.io/etherfi/getting-started/faq",
    "kelp_withdrawals": "https://kelp.gitbook.io/kelp/rseth-withdrawals",
    "renzo_withdrawals": "https://docs.renzoprotocol.com/docs/product/withdrawals",
    "kinetiq_unstake": "https://kinetiq.xyz/docs",
    "falcon_redemptions": "https://docs.falcon.finance/mechanism/redemptions/",
    "eigenlayer_withdrawal_delay": "https://docs.eigencloud.xyz/products/eigenlayer/restakers/restaking-guides/testnet/withdrawal-delay",
}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def http(url, data=None, tries=4, timeout=90):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(2 ** (k + 1))
                continue
            return e.code, b""
        except Exception:  # noqa: BLE001
            time.sleep(2 ** (k + 1))
    return 0, b""


def rpc(calls):
    """One JSON-RPC batch (<= 10 calls), throttled to 2 requests a second."""
    for k in range(5):
        st, body = http(RPC, json.dumps(calls).encode())
        time.sleep(0.5)
        if st == 200:
            r = json.loads(body)
            if isinstance(r, list) and all(("result" in x or "error" in x) for x in r):
                if not any("error" in x and "rate" in json.dumps(x).lower() for x in r):
                    return {x["id"]: x.get("result") for x in r}
        time.sleep(2 ** (k + 1))
    raise RuntimeError("rpc failed")


def days():
    d0 = dt.date.fromisoformat(START)
    d1 = dt.date.fromisoformat(CUT)
    return [d0 + dt.timedelta(i) for i in range((d1 - d0).days)]


def queue():
    st, body = http(QUEUE_URL)
    rows = [r for r in json.loads(body) if r["date"] < CUT]  # cut in memory
    keys = ["date", "validators", "exit_queue", "exit_wait", "entry_queue", "entry_wait"]
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "queue.csv", "w") as f:
        f.write(",".join(keys) + "\n")
        for r in rows:
            f.write(",".join("" if r.get(k) is None else str(r.get(k)) for k in keys) + "\n")
    LOG.append({"what": "queue", "url": QUEUE_URL, "utc": now(), "status": st, "bytes": len(body), "sha256": sha(body),
                "rows_kept": len(rows), "first": rows[0]["date"], "last": rows[-1]["date"]})


def blocks():
    """Block headers every 100k blocks from 17.2M; daily 00:00 UTC block by linear interpolation."""
    anchors = []
    nums = list(range(17_200_000, 26_600_000, 100_000))
    for i in range(0, len(nums), 10):
        part = nums[i:i + 10]
        res = rpc([{"jsonrpc": "2.0", "id": j, "method": "eth_getBlockByNumber", "params": [hex(b), False]}
                   for j, b in enumerate(part)])
        for j, b in enumerate(part):
            h = res.get(j)
            if h and int(h["timestamp"], 16) < CUT_TS + 3 * 86400:
                anchors.append((b, int(h["timestamp"], 16)))
    anchors.sort()
    out = []
    for d in days():
        t = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())
        for (b0, t0), (b1, t1) in zip(anchors, anchors[1:]):
            if t0 <= t <= t1:
                out.append((d.isoformat(), int(b0 + (t - t0) * (b1 - b0) / (t1 - t0))))
                break
    with open(OUT / "blocks.csv", "w") as f:
        f.write("date,block\n")
        for d, b in out:
            f.write(f"{d},{b}\n")
    LOG.append({"what": "blocks", "url": RPC, "utc": now(), "anchors": len(anchors), "days": len(out)})


def onchain():
    """Resumable: appends to onchain_raw.csv in the cache and rewrites onchain.csv at the end."""
    bl = [ln.split(",") for ln in (OUT / "blocks.csv").read_text().splitlines()[1:]]
    cache = OUT / "onchain_raw.csv"
    done = set()
    if cache.exists():
        done = {tuple(ln.split(",")[:2]) for ln in cache.read_text().splitlines()}
    jobs = []
    for k, (d, b) in enumerate(bl):
        names = list(DAILY) + ([n for n in CONTRACTS if n not in DAILY] if k % RATES_EVERY == 0 or k == len(bl) - 1
                               else [])
        jobs += [(d, n, int(b)) for n in names if (d, n) not in done]
    t0 = time.time()
    with open(cache, "a") as f:
        for i in range(0, len(jobs), 10):
            part = jobs[i:i + 10]
            res = rpc([{"jsonrpc": "2.0", "id": j, "method": "eth_call",
                        "params": [{"to": CONTRACTS[n][0], "data": CONTRACTS[n][1]}, hex(b)]}
                       for j, (d, n, b) in enumerate(part)])
            for j, (d, n, b) in enumerate(part):
                v = res.get(j)
                val = int(v[:66], 16) / 1e18 if v and v != "0x" and len(v) >= 66 else float("nan")
                f.write(f"{d},{n},{b},{val!r}\n")
            f.flush()
            if time.time() - t0 > 780:
                print("chunk time limit; rerun to resume", flush=True)
                return False
    LOG.append({"what": "onchain", "url": RPC, "utc": now(), "calls": len(jobs),
                "contracts": {n: c[0] for n, c in CONTRACTS.items()}})
    return True


def prices():
    rows = []
    t_start = int(dt.datetime(2023, 5, 1, tzinfo=dt.timezone.utc).timestamp())
    for sym, coin in COINS.items():
        t = t_start
        while t < CUT_TS:
            span = min(400, (CUT_TS - t) // 86400)
            if span <= 0:
                break
            url = f"https://coins.llama.fi/chart/{coin}?start={t}&span={span}&period=1d"
            st, body = http(url)
            time.sleep(0.5)
            pts = []
            if st == 200 and body:
                c = json.loads(body).get("coins", {})
                for v in c.values():
                    pts = [p for p in v.get("prices", []) if p["timestamp"] < CUT_TS]  # cut in memory
            rows += [(sym, p["timestamp"], p["price"]) for p in pts]
            LOG.append({"what": "price", "symbol": sym, "url": url, "utc": now(), "status": st, "bytes": len(body),
                        "sha256": sha(body), "points_kept": len(pts)})
            t += span * 86400
    with open(OUT / "prices.csv", "w") as f:
        f.write("symbol,ts,date,price\n")
        for sym, ts, p in sorted(set(rows)):
            f.write(f"{sym},{ts},{dt.datetime.fromtimestamp(ts, dt.timezone.utc).date()},{p!r}\n")


def docs():
    for name, url in DOCS.items():
        st, body = http(url, tries=2, timeout=40)
        time.sleep(0.6)
        LOG.append({"what": "doc", "name": name, "url": url, "utc": now(), "status": st, "bytes": len(body),
                    "sha256": sha(body)})
        if st == 200 and body:
            (OUT / "docs").mkdir(exist_ok=True)
            (OUT / "docs" / f"{name}.html").write_bytes(body)


def manifest():
    files = {}
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name not in ("manifest.json",):
            files[str(p.relative_to(OUT))] = sha(p.read_bytes())
    old = {}
    if (OUT / "fetch_log.json").exists():
        old = json.loads((OUT / "fetch_log.json").read_text())
    (OUT / "manifest.json").write_text(json.dumps({"cut_utc": CUT + "T00:00:00Z", "rule": "points at or after the cut "
                                       "dropped in memory before writing", "files": files,
                                       "fetch_log_entries": len(old.get("log", []))}, indent=1) + "\n")


def save_log():
    p = OUT / "fetch_log.json"
    old = json.loads(p.read_text()) if p.exists() else {"log": []}
    old["log"] += LOG
    p.write_text(json.dumps(old, indent=1) + "\n")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    ok = True
    for s in (["queue", "blocks", "prices", "docs", "onchain"] if step == "all" else [step]):
        r = globals()[s]()
        ok = ok and (r is not False)
        save_log()
        LOG.clear()
    if step in ("manifest", "all") and ok:
        manifest()
    print("ok" if ok else "partial")
