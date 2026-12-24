#!/usr/bin/env python3
"""Fetch daily executable quotes and redemption values of 12 LSTs/LRTs on Ethereum L1 (REDEEMDATA, 2026-12-24)
into data/redeem_20261224. Every block read is at or before ANCHOR_BLOCK (timestamp 2026-09-30T00:03:35Z), so no
request touches a block at or after the 2026-10-01 00:00 UTC cut.

Sources: free archive JSON-RPC https://cloudflare-eth.com (primary, batches of 10) and https://eth.drpc.org (second
source, batches of 3, the free plan's limit); at most 2 requests a second per host; read methods only
(eth_getBlockByNumber, eth_call). Quotes and rates of one token-day are packed into one Multicall3 aggregate3 eth_call
(allowFailure = true per quote). Every HTTP response is hashed (sha256) in manifest.jsonl and stored gzipped in raw/.

Steps (each resumable): blocks | discover | rank | quotes | rates | xcheck | xdirect | waitcheck | checks | docs
Usage: redeem_fetch.py STEP [--budget SECONDS]
No discount statistic is computed anywhere in this script.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import json
import random
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import redeem as R  # noqa: E402
from lab.waitprice import selector  # noqa: E402

OUT = ROOT / "data/redeem_20261224"
RAW = OUT / "raw"
CUT_TS = int(dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc).timestamp())
START, LAST = "2022-05-01", "2026-09-30"
ANCHOR_BLOCK, ANCHOR_TS = 26_086_587, 1_790_726_615      # header read 2026-12-24: 2026-09-30T00:03:35Z
MERGE_BLOCK, MERGE_TS = 15_537_394, 1_663_224_179
EARLY_BLOCK, EARLY_TS = 14_650_000, 1_650_837_755
HOSTS = {"cf": {"url": "https://cloudflare-eth.com", "batch": 10}, "drpc": {"url": "https://eth.drpc.org", "batch": 3}}
UA = {"user-agent": "Mozilla/5.0 (research; REDEEMDATA)", "content-type": "application/json"}
SEED = 20261224
WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
ETH = "0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE"
UNI_FACTORY = "0x1F98431c8aD98523631AE4a59f267346ea31F984"
QUOTER_V2 = "0x61fFE014bA17989E743c5F6cB21bF9697530B21e"
BAL_VAULT = "0xBA12222222228d8Ba445958a75a0704d566BF2C8"
CURVE_METAREGISTRY = "0xF98B45FA17DE75FB1aD0e7aFD971b0ca00e379fC"
CURVE_FACTORIES = {"stableswap_ng": "0x6A8cbed756804B16E05E741eDaBd5cB544AE21bf",
                   "twocrypto_ng": "0x98EE851a00abeE0d95D08cF4CA2BdCE32aeaAF7F",
                   "factory_v1": "0xB9fC157394Af804a3578134A6585C0dc9cc990d4",
                   "crypto_factory": "0xF18056Bbd320E96A48e3Fbf8bC061322531aac99"}
UNCOVERED = {"uniswap_v4_poolmanager": "0x000000000004444c5dc75cB358380D2e3dE08A90",
             "balancer_v3_vault": "0xbA1333333333a1BA1108E8412f11850A5C319bA9",
             "balancer_v2_vault_total": BAL_VAULT,
             "fluid_liquidity_upper_bound": "0x52Aa899454998Be5b000Ad077a46Bbe360F4e497"}
E18 = "%064x" % 10**18
TOKENS = {  # token: (address, rate target, rate calldata, rate function label)
    "stETH": ("0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84", "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84",
              selector("getPooledEthByShares(uint256)") + E18, "getPooledEthByShares(1e18) (share rate; 1 stETH redeems 1 ETH)"),
    "wstETH": ("0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0", "0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0",
               selector("stEthPerToken()"), "stEthPerToken()"),
    "rETH": ("0xae78736Cd615f374D3085123A210448E74Fc6393", "0xae78736Cd615f374D3085123A210448E74Fc6393",
             selector("getExchangeRate()"), "getExchangeRate()"),
    "cbETH": ("0xBe9895146f7AF43049ca1c1AE358B0541Ea49704", "0xBe9895146f7AF43049ca1c1AE358B0541Ea49704",
              selector("exchangeRate()"), "exchangeRate()"),
    "ETHx": ("0xA35b1B31Ce002FBF2058D22F30f95D405200A15b", "0xcf5EA1b38380f6aF39068375516Daf40Ed70D299",
             selector("getExchangeRate()"), "StaderStakePoolsManager.getExchangeRate()"),
    "osETH": ("0xf1C9acDc66974dFB6dEcB12aA385b9cD01190E38", "0x2A261e60FB14586B474C208b1B7AC6D0f5000306",
              selector("convertToAssets(uint256)") + E18, "OsTokenVaultController.convertToAssets(1e18)"),
    "weETH": ("0xCd5fE23C85820F7B72D0926FC9b05b43E359b7ee", "0xCd5fE23C85820F7B72D0926FC9b05b43E359b7ee",
              selector("getRate()"), "getRate()"),
    "ezETH": ("0xbf5495Efe5DB9ce00f80364C8B423567e58d2110", "0x387dBc0fB00b26fb085aa658527D5BE98302c84C",
              selector("getRate()"), "Renzo rate provider getRate()"),
    "rsETH": ("0xA1290d69c65A6Fe4DF752f95823fae25cB99e5A7", "0x349A73444b1a310BAe67ef67973022020d70020d",
              selector("rsETHPrice()"), "Kelp LRTOracle.rsETHPrice()"),
    "pufETH": ("0xD9A442856C234a39a81a089C06451EBAa4306a72", "0xD9A442856C234a39a81a089C06451EBAa4306a72",
               selector("convertToAssets(uint256)") + E18, "PufferVault ERC-4626 convertToAssets(1e18)"),
    "rswETH": ("0xFAe103DC9cf190eD75350761e95403b7b8aFa6c0", "0xFAe103DC9cf190eD75350761e95403b7b8aFa6c0",
               selector("rswETHToETHRate()"), "rswETHToETHRate()"),
    "mETH": ("0xd5F7838F5C461fEFF7FE49ea5ebaF7728bB0ADfa", "0xe3cBd06D7dadB3F4e6557bAb7EdD924CD1489E8f",
             selector("mETHToETH(uint256)") + E18, "Mantle Staking.mETHToETH(1e18)"),
}
# Balancer V2 WETH pool ids (public API unreachable on 2026-12-24, HTTP 522): candidates from the radar (M1218) and
# the Balancer UI, each verified on-chain by getPoolTokens (token and WETH present) before use; the Vault's total
# balance of each token bounds what unknown V2 pools hold (coverage audit).
BAL_CANDIDATES = [
    "0x32296969ef14eb0c6d29669c550d4a0449130230000200000000000000000080",  # B-stETH-STABLE wstETH/WETH
    "0x93d199263632a4ef4bb438f1feb99e57b4b5f0bd0000000000000000000005c2",  # wstETH-WETH-BPT
    "0x1e19cf2d73a72ef1332c882f20534b6519be0276000200000000000000000112",  # B-rETH-STABLE rETH/WETH
    "0xdacf5fa19b1f720111609043ac67a9818262850c000000000000000000000635",  # osETH/WETH
    "0x596192bb6e41802428ac943d2f1476c1af25cc0e000000000000000000000659",  # ezETH/WETH (radar)
    "0x58aadfb1afac0ad7fca1148f3cde6aedf5236b6d00000000000000000000067f",  # rsETH/WETH (radar)
    "0x05ff47afada98a98982113758878f9a8b9fdda0a000000000000000000000645",  # weETH/rETH (expected rejected: no WETH)
    "0x63e0d47a6964ad1565345da9bfa66659f4983f02000000000000000000000681",  # pufETH/wstETH (expected rejected)
    "0x9c6d47ff73e0f5e51be5fd53236e3f595c5793f200020000000000000000042c",  # cbETH/wstETH (expected rejected)
]
MIN_DEPTH_ETH = 100        # a pool is eligible when it holds >= 100 ETH-equivalent of the token at the ranking block
BUY_ETH = (1, 10, 100)
SELL_ETH = 10
LOG_LOCK = {"seq": 0}
HOST = {"main": "cf"}      # host for discover/rank (--host); quotes use cf, xcheck drpc


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def days() -> list[str]:
    d0, d1 = dt.date.fromisoformat(START), dt.date.fromisoformat(LAST)
    return [(d0 + dt.timedelta(i)).isoformat() for i in range((d1 - d0).days + 1)]


def day_ts(d: str) -> int:
    return int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp())


_LAST = {}


def post(host: str, payload: list, step: str, meta: dict) -> list:
    """One JSON-RPC batch, <= 2 requests/s per host, backoff on 429/5xx/rate-limit errors; logged and stored."""
    url = HOSTS[host]["url"]
    body = json.dumps(payload).encode()
    for k in range(6):
        wait = 0.55 - (time.time() - _LAST.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        _LAST[host] = time.time()
        st, resp = 0, b""
        try:
            req = urllib.request.Request(url, data=body, headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                st, resp = r.status, r.read()
        except urllib.error.HTTPError as e:
            st, resp = e.code, e.read()
        except Exception as e:  # noqa: BLE001
            st, resp = 0, str(e).encode()
        ok = False
        if st == 200:
            try:
                res = json.loads(resp)
                res = res if isinstance(res, list) else [res]
                errs = [x.get("error") for x in res if "error" in x]
                limited = any(any(w in json.dumps(e).lower() for w in ("rate", "limit", "too many", "timeout"))
                              for e in errs)
                ok = len(res) == len(payload) and not limited
            except ValueError:
                ok = False
        log(host, step, payload, body, st, resp, meta, k)
        if ok:
            got = {x.get("id"): x for x in res}
            return [got.get(i, {"error": "missing"}) for i in range(len(payload))]
        time.sleep(2 ** (k + 1))
    raise RuntimeError(f"{host} failed after retries ({step})")


def log(host, step, payload, body, st, resp, meta, attempt):
    RAW.mkdir(parents=True, exist_ok=True)
    LOG_LOCK["seq"] += 1
    rawf = RAW / f"{step}_{host}.jsonl.gz"
    rec = {"utc": now(), "host": HOSTS[host]["url"], "step": step, "attempt": attempt, "status": st,
           "bytes": len(resp), "sha256": sha(resp), "request_sha256": sha(body),
           "calls": [{"method": c["method"], "block": c["params"][-1] if c["method"] == "eth_call" else c["params"][0],
                      **({"to": c["params"][0]["to"], "data_sha256": sha(c["params"][0]["data"].encode()),
                          "data_len": len(c["params"][0]["data"])} if c["method"] == "eth_call" else {})}
                     for c in payload], "raw": str(rawf.relative_to(OUT)), **meta}
    with gzip.open(rawf, "at") as f:
        f.write(json.dumps({"sha256": rec["sha256"], "request": payload, "response": resp.decode("utf-8", "replace")})
                + "\n")
    with open(OUT / "manifest.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def eth_call(to: str, data: str, block: int, i: int) -> dict:
    if block > ANCHOR_BLOCK:
        raise ValueError(f"block {block} after the anchor {ANCHOR_BLOCK}")
    return {"jsonrpc": "2.0", "id": i, "method": "eth_call", "params": [{"to": to, "data": data}, hex(block)]}


def calls_at(host: str, items: list[tuple[str, str, int]], step: str, meta: dict | None = None) -> list[dict]:
    """[(to, data, block)] -> responses, batched per host limit."""
    out = []
    n = HOSTS[host]["batch"]
    for k in range(0, len(items), n):
        part = items[k:k + n]
        out += post(host, [eth_call(t, d, b, j) for j, (t, d, b) in enumerate(part)], step, meta or {})
    return out


def agg_at(host: str, block: int, calls: list[tuple[str, str]], step: str) -> list[tuple[bool, str]]:
    r = calls_at(host, [(R.MULTICALL3, R.enc_aggregate3(calls), block)], step)[0]
    if "result" not in r:
        raise RuntimeError(f"aggregate3 failed at {block}: {str(r)[:200]}")
    return R.dec_aggregate3(r["result"])


# ---------------- blocks ----------------
def guess_block(t: int) -> tuple[int, float]:
    if t >= MERGE_TS:
        return MERGE_BLOCK + int((t - MERGE_TS) / ((ANCHOR_TS - MERGE_TS) / (ANCHOR_BLOCK - MERGE_BLOCK))), 12.0
    return EARLY_BLOCK + int((t - EARLY_TS) / ((MERGE_TS - EARLY_TS) / (MERGE_BLOCK - EARLY_BLOCK))), 13.5


def blocks(budget: float):
    cache_p = OUT / "headers.jsonl"
    ts = {}
    if cache_p.exists():
        for ln in cache_p.read_text().splitlines():
            r = json.loads(ln)
            ts[r["block"]] = r["ts"]
    state = {}
    for d in days():
        t = day_ts(d)
        g, bt = guess_block(t)
        state[d] = {"t": t, "lo": None, "hi": None, "g": min(g, ANCHOR_BLOCK), "bt": bt}
    t0 = time.time()
    for _ in range(60):
        # advance every day with cached timestamps
        progressed = True
        while progressed:
            progressed = False
            for s in state.values():
                while s["g"] is not None and s["g"] in ts:
                    s["lo"], s["hi"], s["g"] = R.search_step(s["t"], s["lo"], s["hi"], s["g"], ts[s["g"]], s["bt"],
                                                             ANCHOR_BLOCK)
                    progressed = True
        need = sorted({s["g"] for s in state.values() if s["g"] is not None})
        if not need:
            break
        if time.time() - t0 > budget:
            print(f"blocks: budget reached, {len(need)} lookups pending; rerun to resume", flush=True)
            return False
        for k in range(0, len(need), 10):
            part = need[k:k + 10]
            res = post("cf", [{"jsonrpc": "2.0", "id": j, "method": "eth_getBlockByNumber",
                               "params": [hex(b), False]} for j, b in enumerate(part)], "blocks", {})
            with open(cache_p, "a") as f:
                for b, r in zip(part, res):
                    h = r.get("result")
                    if h:
                        tsb = int(h["timestamp"], 16)
                        if tsb >= CUT_TS:
                            raise RuntimeError("header at or after the cut")
                        ts[b] = tsb
                        f.write(json.dumps({"block": b, "ts": tsb, "hash": h["hash"]}) + "\n")
    with open(OUT / "blocks.csv", "w") as f:
        f.write("date,block,ts,prev_ts,lag_s\n")
        for d, s in state.items():
            b = s["hi"]
            assert s["lo"] == b - 1 and ts[b] >= s["t"] > ts[b - 1]
            f.write(f"{d},{b},{ts[b]},{ts[b - 1]},{ts[b] - s['t']}\n")
    print("blocks ok", len(state))
    return True


def load_blocks() -> dict[str, int]:
    return {r["date"]: int(r["block"]) for r in csv.DictReader(open(OUT / "blocks.csv"))}


# ---------------- discover ----------------
def discover(budget: float):
    B = ANCHOR_BLOCK
    pools = []
    # Uniswap v3: factory getPool(token, WETH, fee)
    keys, calls = [], []
    for n, (a, *_r) in TOKENS.items():
        for fee in (100, 500, 3000, 10000):
            keys.append((n, fee))
            calls.append((UNI_FACTORY, selector("getPool(address,address,uint24)") + R.addr_word(a)
                          + R.addr_word(WETH) + R.word(fee)))
    for (n, fee), (ok, ret) in zip(keys, agg_at(HOST["main"], B, calls, "discover")):
        p = R.dec_address(ret) if ok else "0x" + "0" * 40
        if int(p, 16):
            pools.append({"token": n, "venue": "uniswap_v3", "pool": p, "fee": fee, "quote_asset": "WETH",
                          "source": "UniswapV3Factory.getPool"})
    # Curve: MetaRegistry.find_pools_for_coins (direct calls: heavy) and factories' find_pool_for_coins
    found = {}
    items = []
    for n, (a, *_r) in TOKENS.items():
        for q in (WETH, ETH):
            items.append((n, q))
    res = calls_at(HOST["main"], [(CURVE_METAREGISTRY, selector("find_pools_for_coins(address,address)") + R.addr_word(TOKENS[n][0])
                           + R.addr_word(q), B) for n, q in items], "discover")
    for (n, q), r in zip(items, res):
        if r.get("result") and len(r["result"]) > 2:
            for p in R.dec_address_array(r["result"]):
                found.setdefault((n, p.lower()), set()).add("MetaRegistry")
        else:
            print("metaregistry no result", n, q, str(r)[:120])
    keys, calls = [], []
    for n, (a, *_r) in TOKENS.items():
        for fn, f in CURVE_FACTORIES.items():
            for q in (WETH, ETH):
                for i in range(4):
                    keys.append((n, fn))
                    calls.append((f, selector("find_pool_for_coins(address,address,uint256)") + R.addr_word(a)
                                  + R.addr_word(q) + R.word(i)))
    for k in range(0, len(calls), 100):
        for (n, fn), (ok, ret) in zip(keys[k:k + 100], agg_at(HOST["main"], B, calls[k:k + 100], "discover")):
            if ok and len(ret) >= 66:
                p = R.dec_address(ret)
                if int(p, 16):
                    found.setdefault((n, p.lower()), set()).add(fn)
    # Curve pool layout: coins(i) with uint256 then int128 argument
    cpools = sorted(found)
    calls = []
    for n, p in cpools:
        for i in range(8):
            calls.append((p, selector("coins(uint256)") + R.word(i)))
            calls.append((p, selector("coins(int128)") + R.word(i)))
    res = []
    for k in range(0, len(calls), 120):
        res += agg_at(HOST["main"], B, calls[k:k + 120], "discover")
    for idx, (n, p) in enumerate(cpools):
        coins = []
        for i in range(8):
            a1, a2 = res[idx * 16 + 2 * i], res[idx * 16 + 2 * i + 1]
            c = R.dec_address(a1[1]) if a1[0] and len(a1[1]) >= 66 else (
                R.dec_address(a2[1]) if a2[0] and len(a2[1]) >= 66 else None)
            if c is None:
                break
            coins.append(c.lower())
        tok = TOKENS[n][0].lower()
        q = next((c for c in coins if c in (WETH.lower(), ETH.lower())), None)
        if tok in coins and q:
            pools.append({"token": n, "venue": "curve", "pool": p, "i_quote": coins.index(q), "j_token": coins.index(tok),
                          "coins": coins, "quote_asset": "ETH" if q == ETH.lower() else "WETH",
                          "source": "+".join(sorted(found[(n, p)]))})
    # Curve get_dy kind by trial at the anchor block
    cps = [p for p in pools if p["venue"] == "curve"]
    calls = []
    for p in cps:
        for kind in ("int128", "uint256"):
            calls.append((p["pool"], R.enc_get_dy(p["i_quote"], p["j_token"], 10**16, kind)))
    res = agg_at(HOST["main"], B, calls, "discover") if calls else []
    for k, p in enumerate(cps):
        a, b = res[2 * k], res[2 * k + 1]
        p["dy_kind"] = "int128" if a[0] and len(a[1]) >= 66 else ("uint256" if b[0] and len(b[1]) >= 66 else None)
    # Balancer V2 candidates verified by getPoolTokens
    res = agg_at(HOST["main"], B, [(BAL_VAULT, R.enc_get_pool_tokens(pid)) for pid in BAL_CANDIDATES], "discover")
    rejected = []
    for pid, (ok, ret) in zip(BAL_CANDIDATES, res):
        toks = R.dec_pool_tokens(ret)[0] if ok else []
        hits = [n for n, (a, *_r) in TOKENS.items() if a.lower() in toks]
        if WETH.lower() in toks and hits:
            for n in hits:
                pools.append({"token": n, "venue": "balancer_v2", "pool": pid, "quote_asset": "WETH", "tokens": toks,
                              "source": "candidate id verified by Vault.getPoolTokens"})
        else:
            rejected.append({"pool": pid, "tokens": toks, "why": "no WETH or no universe token"})
    pools = [p for p in pools if p["venue"] != "curve" or p.get("dy_kind")]
    for k, p in enumerate(pools):
        p["key"] = f"{p['token']}:{p['venue']}:{p['pool'][:10]}" + (f":{p['fee']}" if p.get("fee") else "")
    json.dump({"anchor_block": B, "utc": now(), "pools": pools, "balancer_rejected": rejected},
              open(OUT / "pools.json", "w"), indent=1)
    print("discover ok", len(pools), {n: sum(p["token"] == n for p in pools) for n in TOKENS})
    return True


# ---------------- rank ----------------
def pool_balance_call(p: dict) -> tuple[str, str]:
    if p["venue"] == "balancer_v2":
        return BAL_VAULT, R.enc_get_pool_tokens(p["pool"])
    return TOKENS[p["token"]][0], R.enc_balance_of(p["pool"])


def dec_pool_balance(p: dict, ok: bool, ret: str) -> int:
    if not ok or len(ret) < 66:
        return 0
    if p["venue"] == "balancer_v2":
        toks, bals = R.dec_pool_tokens(ret)
        a = TOKENS[p["token"]][0].lower()
        return bals[toks.index(a)] if a in toks else 0
    return R.dec_uint(ret)


def balances_at(block: int, pools: list[dict]) -> tuple[dict, dict, dict]:
    calls = [pool_balance_call(p) for p in pools]
    calls += [(TOKENS[n][1], TOKENS[n][2]) for n in TOKENS]
    unc = [(n, u, a) for n in TOKENS for u, a in UNCOVERED.items()]
    calls += [(TOKENS[n][0], R.enc_balance_of(a)) for n, u, a in unc]
    res = agg_at(HOST["main"], block, calls, "rank")
    bal = {p["key"]: dec_pool_balance(p, *res[k]) for k, p in enumerate(pools)}
    off = len(pools)
    rate = {}
    for k, n in enumerate(TOKENS):
        ok, ret = res[off + k]
        rate[n] = R.dec_uint(ret) if ok and len(ret) >= 66 else None
    off += len(TOKENS)
    ub = {}
    for k, (n, u, a) in enumerate(unc):
        ok, ret = res[off + k]
        ub[(n, u)] = R.dec_uint(ret) if ok and len(ret) >= 66 else 0
    return bal, rate, ub


def eth_eq(n: str, amount: int, rate: int | None) -> float:
    if n == "stETH" or not rate:
        return amount / 1e18
    return amount * rate / 1e36


def rank(budget: float):
    pools = json.load(open(OUT / "pools.json"))["pools"]
    bl = load_blocks()
    periods = R.period_starts(START, LAST)
    rows, cov = [], []
    sel = {}
    for k, ps in enumerate(periods):
        pe = periods[k + 1] if k + 1 < len(periods) else None
        # ranking dates: the period start, then month starts inside the period for tokens with no eligible pool
        mdates = [ps] + [d for d in sorted({x[:8] + "01" for x in bl if ps < x and (pe is None or x < pe)}) if d != ps]
        pending = set(TOKENS)
        for d in mdates:
            if not pending:
                break
            bal, rate, ub = balances_at(bl[d], pools)
            for n in sorted(pending):
                mine = [p for p in pools if p["token"] == n]
                elig = {p["key"]: bal[p["key"]] for p in mine
                        if eth_eq(n, bal[p["key"]], rate[n] if n != "stETH" else None) >= MIN_DEPTH_ETH}
                top = R.rank_pools(elig, 3)
                for p in mine:
                    rows.append({"period": ps, "rank_date": d, "block": bl[d], "token": n, "pool_key": p["key"],
                                 "balance_raw": bal[p["key"]], "eth_eq": round(eth_eq(n, bal[p["key"]], rate[n]), 6),
                                 "eligible": p["key"] in elig, "selected_rank": top.index(p["key"]) + 1
                                 if p["key"] in top else ""})
                if top:
                    pending.discard(n)
                    sel[(ps, n)] = {"from": d, "pools": top, "rate_raw": rate[n] if n != "stETH" else None,
                                    "block": bl[d]}
                q = sum(bal[x] for x in top)
                other = sum(bal[p["key"]] for p in mine if p["key"] not in top)
                bal_cov = sum(bal[p["key"]] for p in mine if p["venue"] == "balancer_v2")
                u = {kk: ub[(n, kk)] for kk in UNCOVERED}
                v2_unknown = max(u["balancer_v2_vault_total"] - bal_cov, 0)
                unc = other + u["uniswap_v4_poolmanager"] + u["balancer_v3_vault"] + v2_unknown
                cov.append({"period": ps, "rank_date": d, "block": bl[d], "token": n, "quoted_raw": q,
                            "other_candidates_raw": other, "uniswap_v4_poolmanager_raw": u["uniswap_v4_poolmanager"],
                            "balancer_v3_vault_raw": u["balancer_v3_vault"],
                            "balancer_v2_unlisted_raw": v2_unknown,
                            "fluid_liquidity_upper_bound_raw": u["fluid_liquidity_upper_bound"],
                            "coverage_share": R.coverage_share(q, unc), "n_selected": len(top)})
    with open(OUT / "pool_rank.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(OUT / "coverage_liquidity.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=list(cov[0]))
        w.writeheader()
        w.writerows(cov)
    json.dump({"periods": periods, "min_depth_eth": MIN_DEPTH_ETH,
               "selection": [{"period": ps, "token": n, **v} for (ps, n), v in sorted(sel.items())]},
              open(OUT / "selection.json", "w"), indent=1)
    print("rank ok", len(sel), "token-periods selected")
    return True


# ---------------- quotes ----------------
def quote_calls(p: dict, sell_raw: int) -> list[tuple[str, str, str, int]]:
    """[(side, target, calldata, amount_in)] for one pool: buy 1/10/100 ETH, sell 10 ETH-equivalent."""
    tok = TOKENS[p["token"]][0]
    out = []
    for side, amt in [(f"buy{e}", e * 10**18) for e in BUY_ETH] + [(f"sell{SELL_ETH}", sell_raw)]:
        buy = side.startswith("buy")
        if p["venue"] == "curve":
            i, j = (p["i_quote"], p["j_token"]) if buy else (p["j_token"], p["i_quote"])
            out.append((side, p["pool"], R.enc_get_dy(i, j, amt, p["dy_kind"]), amt))
        elif p["venue"] == "uniswap_v3":
            a, b = (WETH, tok) if buy else (tok, WETH)
            out.append((side, QUOTER_V2, R.enc_quote_v2(a, b, amt, p["fee"]), amt))
        else:
            a, b = (WETH, tok) if buy else (tok, WETH)
            out.append((side, BAL_VAULT, R.enc_query_batch_swap(p["pool"], a, b, amt), amt))
    return out


def plan() -> list[dict]:
    pools = {p["key"]: p for p in json.load(open(OUT / "pools.json"))["pools"]}
    sel = json.load(open(OUT / "selection.json"))
    periods = sel["periods"]
    bl = load_blocks()
    jobs = []
    for s in sel["selection"]:
        k = periods.index(s["period"])
        pe = periods[k + 1] if k + 1 < len(periods) else "9999"
        sell_raw = R.sell_amount(s["rate_raw"], SELL_ETH)
        for d in sorted(bl):
            if s["from"] <= d < pe:
                n = s["token"]
                qs = []
                for key in s["pools"]:
                    for side, tgt, data, amt in quote_calls(pools[key], sell_raw):
                        qs.append({"pool_key": key, "venue": pools[key]["venue"], "side": side, "target": tgt,
                                   "data": data, "amount_in": amt})
                jobs.append({"date": d, "block": bl[d], "token": n, "period": s["period"], "quotes": qs})
    return jobs


def job_calls(j: dict) -> list[tuple[str, str]]:
    n = j["token"]
    return [(TOKENS[n][1], TOKENS[n][2])] + [(q["target"], q["data"]) for q in j["quotes"]]


def quotes(budget: float, host: str = "cf"):
    jobs = plan()
    cache = OUT / "quotes_raw.jsonl"
    done = set()
    if cache.exists():
        for ln in cache.read_text().splitlines():
            r = json.loads(ln)
            done.add((r["date"], r["token"]))
    todo = [j for j in jobs if (j["date"], j["token"]) not in done]
    print(f"quotes: {len(jobs)} token-days, {len(todo)} to fetch", flush=True)
    t0 = time.time()
    n = HOSTS[host]["batch"]
    for k in range(0, len(todo), n):
        part = todo[k:k + n]
        res = post(host, [eth_call(R.MULTICALL3, R.enc_aggregate3(job_calls(j)), j["block"], i)
                          for i, j in enumerate(part)], "quotes", {})
        with open(cache, "a") as f:
            for j, r in zip(part, res):
                f.write(json.dumps({"date": j["date"], "token": j["token"], "block": j["block"],
                                    "result": r.get("result"), "error": r.get("error")}) + "\n")
        if time.time() - t0 > budget:
            print(f"quotes: budget reached after {k + len(part)} of {len(todo)}; rerun to resume", flush=True)
            return False
    build_tables(jobs)
    return True


def build_tables(jobs: list[dict] | None = None):
    jobs = jobs or plan()
    raw = {}
    for ln in (OUT / "quotes_raw.jsonl").read_text().splitlines():
        r = json.loads(ln)
        raw[(r["date"], r["token"])] = r
    qf = open(OUT / "quotes.csv", "w")
    rf = open(OUT / "rates.csv", "w")
    qw = csv.writer(qf)
    rw = csv.writer(rf)
    qw.writerow(["date", "block", "token", "period", "pool_key", "venue", "side", "amount_in_raw", "amount_out_raw",
                 "ok", "price_out_per_in"])
    rw.writerow(["date", "block", "token", "function", "ok", "rate_raw", "redeem_value_eth"])
    missing = 0
    for j in jobs:
        r = raw.get((j["date"], j["token"]))
        if r is None or not r.get("result"):
            missing += 1
            continue
        res = R.dec_aggregate3(r["result"])
        n = j["token"]
        ok, ret = res[0]
        rr = R.dec_uint(ret) if ok and len(ret) >= 66 else ""
        val = 1.0 if n == "stETH" else (rr / 1e18 if rr != "" else "")
        rw.writerow([j["date"], j["block"], n, TOKENS[n][3], int(ok and rr != ""), rr, val])
        for q, (ok, ret) in zip(j["quotes"], res[1:]):
            out = ""
            if ok and len(ret) >= 66:
                try:
                    out = R.dec_amount_out(q["venue"], ret)
                except ValueError:
                    out = ""
            qw.writerow([j["date"], j["block"], n, j["period"], q["pool_key"], q["venue"], q["side"], q["amount_in"],
                         out, int(out != ""), repr(R.quote_price(q["amount_in"], out)) if out != "" else ""])
    qf.close()
    rf.close()
    print("tables built; token-days without a response:", missing)


# ---------------- second source ----------------
def xcheck(budget: float):
    jobs = plan()
    raw = {}
    for ln in (OUT / "quotes_raw.jsonl").read_text().splitlines():
        r = json.loads(ln)
        raw[(r["date"], r["token"])] = r
    have = [j for j in jobs if raw.get((j["date"], j["token"]), {}).get("result")]
    rng = random.Random(SEED)
    sample = rng.sample(have, max(1, round(0.02 * len(have))))
    direct = rng.sample(sample, min(20, len(sample)))
    out = {"seed": SEED, "token_days": len(have), "aggregate_sample": len(sample), "aggregate_mismatch": [],
           "direct_sample": len(direct), "direct_mismatch": [], "rate_days": 0, "rate_mismatch": []}
    t0 = time.time()
    for k in range(0, len(sample), 3):
        part = sample[k:k + 3]
        res = post("drpc", [eth_call(R.MULTICALL3, R.enc_aggregate3(job_calls(j)), j["block"], i)
                            for i, j in enumerate(part)], "xcheck", {})
        for j, r in zip(part, res):
            if r.get("result") != raw[(j["date"], j["token"])]["result"]:
                out["aggregate_mismatch"].append({"date": j["date"], "token": j["token"], "drpc": str(r)[:200]})
    for j in direct:  # each quote and the rate by its own eth_call, no Multicall3
        prim = R.dec_aggregate3(raw[(j["date"], j["token"])]["result"])
        res = calls_at("drpc", [(t, d, j["block"]) for t, d in job_calls(j)], "xcheck_direct")
        for (t, d), (ok, ret), r in zip(job_calls(j), prim, res):
            mine = ret if ok else None
            theirs = r.get("result") if "result" in r else None
            if (mine or None) != (theirs or None) and not (not ok and theirs in (None, "0x")):
                out["direct_mismatch"].append({"date": j["date"], "token": j["token"], "to": t,
                                               "cf": (mine or "")[:80], "drpc": str(theirs)[:80]})
    rates = {(r["date"], r["token"]): r for r in csv.DictReader(open(OUT / "rates.csv"))}
    rdays = sorted({d for d, _ in rates})
    pick = rng.sample(rdays, min(50, len(rdays)))
    out["rate_days"] = len(pick)
    items = [(d, n) for d in pick for n in TOKENS if (d, n) in rates]
    res = calls_at("drpc", [(TOKENS[n][1], TOKENS[n][2], int(rates[(d, n)]["block"])) for d, n in items], "xcheck_rates")
    for (d, n), r in zip(items, res):
        v = R.dec_uint(r["result"]) if r.get("result") and len(r["result"]) >= 66 else ""
        if str(v) != rates[(d, n)]["rate_raw"]:
            out["rate_mismatch"].append({"date": d, "token": n, "cf": rates[(d, n)]["rate_raw"], "drpc": str(v)})
    out["rate_calls"] = len(items)
    out["seconds"] = round(time.time() - t0)
    json.dump(out, open(OUT / "xcheck.json", "w"), indent=1)
    print("xcheck", {k: (len(v) if isinstance(v, list) else v) for k, v in out.items()})
    return True


def xdirect(budget: float):
    """Offline re-read of the stored direct (no Multicall3) drpc responses: compare the decoded amount out of each
    quote and the full rate word. QuoterV2's 4th return word (gasEstimate) depends on the calling context and is not
    a quote, so byte equality of the whole return is not required for it."""
    jobs = {(j["date"], j["token"]): j for j in plan()}
    raw = {}
    for ln in (OUT / "quotes_raw.jsonl").read_text().splitlines():
        r = json.loads(ln)
        raw[(r["date"], r["token"])] = r
    recs = [json.loads(ln) for ln in gzip.open(RAW / "xcheck_direct_drpc.jsonl.gz", "rt")]
    by_block = {}
    for rec in recs:
        resp = {x["id"]: x for x in json.loads(rec["response"])}
        for i, c in enumerate(rec["request"]):
            by_block[(int(c["params"][1], 16), c["params"][0]["to"].lower(), c["params"][0]["data"])] = resp.get(i)
    n_cmp, bad = 0, []
    for key, j in jobs.items():
        if key not in raw or not raw[key].get("result"):
            continue
        calls = job_calls(j)
        if (j["block"], calls[0][0].lower(), calls[0][1]) not in by_block:
            continue
        prim = R.dec_aggregate3(raw[key]["result"])
        kinds = ["rate"] + [q["venue"] for q in j["quotes"]]
        for (t, d), (ok, ret), kind in zip(calls, prim, kinds):
            r = by_block.get((j["block"], t.lower(), d)) or {}
            theirs = r.get("result")
            if kind == "rate":
                a = R.dec_uint(ret) if ok and len(ret) >= 66 else None
                b = R.dec_uint(theirs) if theirs and len(theirs) >= 66 else None
            else:
                try:
                    a = R.dec_amount_out(kind, ret) if ok and len(ret) >= 66 else None
                except ValueError:
                    a = None
                try:
                    b = R.dec_amount_out(kind, theirs) if theirs and len(theirs) >= 66 else None
                except ValueError:
                    b = None
            n_cmp += 1
            if a != b:
                bad.append({"date": key[0], "token": key[1], "to": t, "kind": kind, "cf": a, "drpc": b})
    x = json.load(open(OUT / "xcheck.json"))
    x["direct_bytes_mismatch_note"] = ("byte mismatches come from QuoterV2's gasEstimate word; compared on decoded "
                                       "amounts instead")
    x["direct_bytes_mismatch"] = len(x.pop("direct_mismatch", []))
    x["direct_compared"] = n_cmp
    x["direct_amount_mismatch"] = bad
    json.dump(x, open(OUT / "xcheck.json", "w"), indent=1)
    print("xdirect compared", n_cmp, "amount mismatches", len(bad))
    return True


def rates(budget: float):
    """Every token's rate function on every day (one aggregate3 per day), so redemption values exist on days with
    no quoted pool too."""
    bl = load_blocks()
    names = list(TOKENS)
    cache = OUT / "rates_all_raw.jsonl"
    done = set()
    if cache.exists():
        done = {json.loads(ln)["date"] for ln in cache.read_text().splitlines()}
    todo = [d for d in sorted(bl) if d not in done]
    t0 = time.time()
    for k in range(0, len(todo), 10):
        part = todo[k:k + 10]
        res = post("cf", [eth_call(R.MULTICALL3, R.enc_aggregate3([(TOKENS[n][1], TOKENS[n][2]) for n in names]),
                                   bl[d], i) for i, d in enumerate(part)], "rates_all", {})
        with open(cache, "a") as f:
            for d, r in zip(part, res):
                f.write(json.dumps({"date": d, "block": bl[d], "result": r.get("result"), "error": r.get("error")})
                        + "\n")
        if time.time() - t0 > budget:
            print("rates: budget reached; rerun to resume")
            return False
    with open(OUT / "rates_all.csv", "w") as f:
        w = csv.writer(f)
        w.writerow(["date", "block", "token", "function", "ok", "rate_raw", "redeem_value_eth"])
        for ln in sorted(cache.read_text().splitlines()):
            r = json.loads(ln)
            res = R.dec_aggregate3(r["result"]) if r.get("result") else [(False, "0x")] * len(names)
            for n, (ok, ret) in zip(names, res):
                v = R.dec_uint(ret) if ok and len(ret) >= 66 else ""
                w.writerow([r["date"], r["block"], n, TOKENS[n][3], int(v != ""), v,
                            "" if v == "" else (1.0 if n == "stETH" else v / 1e18)])
    print("rates_all ok", len(bl), "days")
    return True


# ---------------- WAITPRICE comparison ----------------
WAIT_POOLS = {"curve_old_buy": "0xdc24316b9ae028f1497c275eb9192a3ea0f67022",
              "curve_ng_buy": "0x21e27a5e5513d6e65c4f830167390997aa84843a"}


def waitcheck(budget: float):
    wp = [r for r in csv.DictReader(open(ROOT / "data/wait_price_20261223/onchain.csv")) if r["name"] in WAIT_POOLS]
    rng = random.Random(SEED + 1)
    sample = rng.sample(wp, 40)
    res = calls_at(HOST["main"], [(WAIT_POOLS[r["name"]], R.enc_get_dy(0, 1, 10**18), int(r["block"]))
                                  for r in sample],
                   "waitcheck")
    exact = 0
    bad = []
    for r, x in zip(sample, res):
        v = R.dec_uint(x["result"]) / 1e18 if x.get("result") and len(x["result"]) >= 66 else float("nan")
        if repr(v) == repr(float(r["value"])):
            exact += 1
        else:
            bad.append({"date": r["date"], "name": r["name"], "block": r["block"], "held": r["value"], "now": repr(v)})
    # same pools at this dataset's exact 00:00 blocks (different blocks from WAITPRICE's interpolated ones)
    mine = {}
    for r in csv.DictReader(open(OUT / "quotes.csv")):
        if r["token"] == "stETH" and r["side"] == "buy1" and r["ok"] == "1":
            pool = r["pool_key"].split(":")[2]
            for nm, a in WAIT_POOLS.items():
                if a.startswith(pool):
                    mine[(r["date"], nm)] = (int(r["block"]), int(r["amount_out_raw"]) / 1e18)
    both = [(r, mine[(r["date"], r["name"])]) for r in wp if (r["date"], r["name"]) in mine]
    rel = [abs(m[1] - float(r["value"])) / float(r["value"]) for r, m in both if float(r["value"]) == float(r["value"])]
    out = {"same_block_sample": len(sample), "same_block_exact": exact, "same_block_mismatch": bad,
           "overlap_pool_days": len(both), "same_block_days_in_overlap": sum(int(r["block"]) == m[0] for r, m in both),
           "within_1e-4_rel": sum(x <= 1e-4 for x in rel), "within_1e-3_rel": sum(x <= 1e-3 for x in rel),
           "note": "WAITPRICE blocks are interpolated (nearest 00:00 UTC); ours are the first block at or after "
                   "00:00 UTC, so different-block pairs differ by pool activity between the two blocks"}
    json.dump(out, open(OUT / "waitcheck.json", "w"), indent=1)
    print("waitcheck", {k: v if not isinstance(v, list) else len(v) for k, v in out.items()})
    return True


# ---------------- checks ----------------
def checks(budget: float):
    rates = list(csv.DictReader(open(OUT / "rates.csv")))
    by = {}
    for r in rates:
        if r["ok"] == "1":
            by.setdefault(r["token"], []).append((r["date"], int(r["rate_raw"])))
    drops = []
    for n, s in by.items():
        s.sort()
        for (d0, a), (d1, b) in zip(s, s[1:]):
            if b < a:
                drops.append({"token": n, "date": d1, "prev": a, "rate": b, "rel": (b - a) / a})
    cnt = {}
    for r in csv.DictReader(open(OUT / "quotes.csv")):
        q = r["date"][:4] + "Q" + str((int(r["date"][5:7]) - 1) // 3 + 1)
        c = cnt.setdefault((r["token"], q), {"token_days": set(), "quotes": 0, "quotes_ok": 0, "pools": set()})
        c["token_days"].add(r["date"])
        c["quotes"] += 1
        c["quotes_ok"] += int(r["ok"])
        c["pools"].add(r["pool_key"])
    with open(OUT / "coverage_counts.csv", "w") as f:
        f.write("token,quarter,token_days,quotes,quotes_ok,pools\n")
        for (n, q), c in sorted(cnt.items()):
            f.write(f"{n},{q},{len(c['token_days'])},{c['quotes']},{c['quotes_ok']},{len(c['pools'])}\n")
    rate_ok = {n: len(s) for n, s in by.items()}
    json.dump({"rate_days_ok": rate_ok, "rate_decreases": drops,
               "first_quote_day": {n: min(d for (m, _q), c in cnt.items() if m == n for d in c["token_days"])
                                   for n in {m for m, _ in cnt}}},
              open(OUT / "checks.json", "w"), indent=1)
    print("checks: rate decreases", len(drops), "token-quarters", len(cnt))
    return True


# ---------------- static docs ----------------
DOCS = {  # name: (url, tokens whose addresses are looked for in the body)
    "lido_deployed": ("https://docs.lido.fi/deployed-contracts/", ["stETH", "wstETH"]),
    "lido_withdrawal_queue": ("https://docs.lido.fi/contracts/withdrawal-queue-erc721/", []),
    "lido_wsteth": ("https://docs.lido.fi/contracts/wsteth/", []),
    "rocketpool_contracts": ("https://docs.rocketpool.net/overview/contracts-integrations", ["rETH"]),
    "rocketpool_staking": ("https://docs.rocketpool.net/guides/staking/overview", []),
    "coinbase_cbeth_repo": ("https://raw.githubusercontent.com/coinbase/cbeth/main/README.md", ["cbETH"]),
    "coinbase_cbeth_faq": ("https://help.coinbase.com/en/coinbase/trading-and-funding/staking-and-inflation/cbeth-faq",
                           []),
    "stader_contracts": ("https://www.staderlabs.com/docs-v1/Ethereum/smart-contracts", ["ETHx"]),
    "stakewise_mainnet": ("https://docs.stakewise.io/for-developers/networks/mainnet", ["osETH"]),
    "etherfi_contracts": ("https://etherfi.gitbook.io/etherfi/contracts-and-integrations/deployed-contracts",
                          ["weETH"]),
    "renzo_contracts": ("https://docs.renzoprotocol.com/docs/contracts/ethereum-mainnet-addresses", ["ezETH"]),
    "renzo_withdrawals": ("https://docs.renzoprotocol.com/docs/product/withdrawals", []),
    "kelp_contracts": ("https://kelp.gitbook.io/kelp/contract-addresses", ["rsETH"]),
    "puffer_contracts": ("https://docs.puffer.fi/protocol/contracts", ["pufETH"]),
    "swell_contracts": ("https://docs.swellnetwork.io/developers/deployed-contracts", ["rswETH"]),
    "mantle_meth_contracts": ("https://docs.mantle.xyz/meth/introduction/contracts", ["mETH"]),
    "uniswap_v3_deployments": ("https://docs.uniswap.org/contracts/v3/reference/deployments/ethereum-deployments",
                               []),
    "sourcify_check": ("https://sourcify.dev/server/check-all-by-addresses?chainIds=1&addresses="
                       + ",".join(sorted({a for t in TOKENS.values() for a in t[:2]} | {QUOTER_V2, UNI_FACTORY,
                                                                                         BAL_VAULT, R.MULTICALL3,
                                                                                         CURVE_METAREGISTRY})), []),
}


def docs(budget: float):
    rows = []
    (RAW / "docs").mkdir(parents=True, exist_ok=True)
    for name, (url, toks) in DOCS.items():
        st, body = 0, b""
        try:
            req = urllib.request.Request(url, headers={"user-agent": UA["user-agent"]})
            with urllib.request.urlopen(req, timeout=40) as r:
                st, body = r.status, r.read()
        except urllib.error.HTTPError as e:
            st, body = e.code, e.read()
        except Exception as e:  # noqa: BLE001
            st, body = 0, str(e).encode()
        time.sleep(1.0)
        low = body.decode("utf-8", "replace").lower()
        found = {}
        for n in toks:
            for role, a in (("token", TOKENS[n][0]), ("rate_target", TOKENS[n][1])):
                found[f"{n}:{role}"] = a.lower()[2:] in low
        with gzip.open(RAW / "docs" / f"{name}.gz", "wb") as f:
            f.write(body)
        rows.append({"name": name, "url": url, "utc": now(), "status": st, "bytes": len(body), "sha256": sha(body),
                     "addresses_found": json.dumps(found), "raw": f"raw/docs/{name}.gz"})
        with open(OUT / "manifest.jsonl", "a") as f:
            f.write(json.dumps({"utc": rows[-1]["utc"], "host": url, "step": "docs", "status": st,
                                "bytes": len(body), "sha256": rows[-1]["sha256"], "raw": rows[-1]["raw"]}) + "\n")
    with open(OUT / "docs_index.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("docs", [(r["name"], r["status"]) for r in rows])
    return True


STEPS = {"blocks": blocks, "discover": discover, "rank": rank, "quotes": quotes, "xcheck": xcheck,
         "waitcheck": waitcheck, "checks": checks, "docs": docs, "xdirect": xdirect, "rates": rates}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=list(STEPS) + ["tables"])
    ap.add_argument("--budget", type=float, default=780)
    ap.add_argument("--host", choices=list(HOSTS), default="cf")
    a = ap.parse_args()
    HOST["main"] = a.host
    OUT.mkdir(parents=True, exist_ok=True)
    if a.step == "tables":
        build_tables()
        sys.exit(0)
    ok = STEPS[a.step](a.budget)
    print("ok" if ok else "partial")
    sys.exit(0 if ok else 3)
