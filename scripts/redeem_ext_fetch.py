#!/usr/bin/env python3
"""Quote Balancer V3, Fluid DEX and Uniswap v4 for the 12 LSTs/LRTs of REDEEMDATA on its exact daily blocks
(REDEEMEXT, 2026-12-25), retry REDEEMDATA's failed rows with smaller batches, recompute the coverage audit, and
fetch the static sources of the redemption-path verification. Output: data/redeem_ext_20261225 (REDEEMDATA's
data/redeem_20261224 is only read).

Every block read is at or before REDEEMDATA's ANCHOR_BLOCK 26,086,587 (2026-09-30T00:03:35Z), every log range ends
there, so no request touches 2026-10-01 or later. Read methods only (eth_getLogs, eth_getCode, eth_call,
eth_getBlockByNumber), free public RPCs https://cloudflare-eth.com (primary) and https://eth.drpc.org (second
source), at most 2 requests a second per host. Every HTTP response is hashed (sha256) in manifest.jsonl and kept
gzipped in raw/. Balancer V3 queries need tx.origin == 0, so every eth_call is sent from the zero address.

Steps (each resumable): logs | discover | rank | quotes | retry | coverage | xcheck | deploys | docs | checks
Usage: redeem_ext_fetch.py STEP [--budget SECONDS]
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
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import redeem as R  # noqa: E402
from lab import redeem_ext as X  # noqa: E402
from lab.waitprice import selector  # noqa: E402
import redeem_fetch as RF  # noqa: E402  (constants only: TOKENS, WETH, BUY_ETH, SELL_ETH, MIN_DEPTH_ETH)

SRC = ROOT / "data/redeem_20261224"
OUT = ROOT / "data/redeem_ext_20261225"
RAW = OUT / "raw"
ANCHOR_BLOCK = RF.ANCHOR_BLOCK
CUT_TS = RF.CUT_TS
HOSTS = {"cf": {"url": "https://cloudflare-eth.com", "batch": 10, "logs_span": 800},
         "drpc": {"url": "https://eth.drpc.org", "batch": 3, "logs_span": 100},
         # log discovery only: cloudflare answered HTTP 429 after ~200 eth_getLogs calls (2026-12-24T22:58Z) and drpc's
         # free plan caps a range at 100 blocks; mevblocker's free endpoint allows 10,000 blocks. Its windows are
         # checked against the cloudflare windows (step logcheck) and every pool it finds is verified on-chain.
         "mev": {"url": "https://rpc.mevblocker.io", "batch": 1, "logs_span": 10000}}
UA = {"user-agent": "Mozilla/5.0 (research; REDEEMEXT)", "content-type": "application/json"}
SEED = 20261225
ZERO = "0x0000000000000000000000000000000000000000"
WETH = RF.WETH.lower()
TOKENS = RF.TOKENS
TOK_ADDR = {n: v[0].lower() for n, v in TOKENS.items()}
ADDR_TOK = {a: n for n, a in TOK_ADDR.items()}
# Contracts (deployment blocks found by eth_getCode bisection on 2026-12-24, recorded in deploys.json)
V4_PM = "0x000000000004444c5dc75cB358380D2e3dE08A90"
V4_QUOTER = "0x52F0E24D1c21C8A0cB1e5a5dD6198556BD9E1203"
V4_STATEVIEW = "0x7fFE42C4a5DEeA5b0feC41C94C136Cf115597227"
BAL3_VAULT = "0xbA1333333333a1BA1108E8412f11850A5C319bA9"
BAL3_ROUTER = "0x5C6fb490BDFD3246EB0bB062c168DeCAF4bD9FDd"
FLUID_FACTORY = "0x91716C4EDA1Fb55e84Bf8b4c7085f84285c19085"
FLUID_RESOLVER = "0x11D80CfF056Cef4F9E6d23da8672fE9873e5cC07"
FLUID_RES_RESOLVER = "0x05Bd8269A20C472b148246De20E6852091BF16Ff"
FLUID_LIQUIDITY = "0x52Aa899454998Be5b000Ad077a46Bbe360F4e497"
DEPLOY = {"fluid_factory": 21_015_648, "bal3_vault": 21_332_121, "bal3_router": 21_339_371, "v4_pm": 21_688_329,
          "v4_quoter": 21_689_090, "v4_stateview": 21_689_091, "fluid_resolver": 23_881_747,
          "fluid_reserves_resolver": 23_881_741}
LOG_LOCK = {"seq": 0}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


_LAST: dict = {}


def post(host: str, payload: list, step: str, meta: dict | None = None) -> list:
    """One JSON-RPC batch, <= 2 requests/s per host, backoff on 429/5xx/rate-limit errors; logged and stored."""
    url = HOSTS[host]["url"]
    body = json.dumps(payload).encode()
    res: list = []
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
                limited = any(any(w in json.dumps(e).lower() for w in ("rate", "limit", "too many", "timeout",
                                                                       "range too large"))
                              for e in errs)
                ok = len(res) == len(payload) and not limited
            except ValueError:
                ok = False
        log(host, step, payload, body, st, resp, meta or {}, k)
        if ok:
            got = {x.get("id"): x for x in res}
            return [got.get(i, {"error": "missing"}) for i in range(len(payload))]
        time.sleep(2 ** (k + 1))
    raise RuntimeError(f"{host} failed after retries ({step})")


def _call_meta(c: dict) -> dict:
    p = c["params"]
    if c["method"] == "eth_call":
        return {"method": "eth_call", "block": p[-1], "to": p[0]["to"], "data_sha256": sha(p[0]["data"].encode()),
                "data_len": len(p[0]["data"])}
    if c["method"] == "eth_getLogs":
        return {"method": "eth_getLogs", "fromBlock": p[0]["fromBlock"], "toBlock": p[0]["toBlock"]}
    return {"method": c["method"], "block": p[-1] if c["method"] == "eth_getCode" else p[0]}


def log(host, step, payload, body, st, resp, meta, attempt):
    RAW.mkdir(parents=True, exist_ok=True)
    LOG_LOCK["seq"] += 1
    rawf = RAW / f"{step}_{host}.jsonl.gz"
    rec = {"utc": now(), "host": HOSTS[host]["url"], "step": step, "attempt": attempt, "status": st,
           "bytes": len(resp), "sha256": sha(resp), "request_sha256": sha(body),
           "calls": [_call_meta(c) for c in payload], "raw": str(rawf.relative_to(OUT)), **meta}
    with gzip.open(rawf, "at") as f:
        f.write(json.dumps({"sha256": rec["sha256"], "request": payload, "response": resp.decode("utf-8", "replace")})
                + "\n")
    with open(OUT / "manifest.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def check_block(block: int):
    if block > ANCHOR_BLOCK:
        raise ValueError(f"block {block} after the anchor {ANCHOR_BLOCK}")


def eth_call(to: str, data: str, block: int, i: int) -> dict:
    check_block(block)
    return {"jsonrpc": "2.0", "id": i, "method": "eth_call",
            "params": [{"from": ZERO, "to": to, "data": data}, hex(block)]}


def calls_at(host: str, items: list[tuple[str, str, int]], step: str) -> list[dict]:
    out = []
    n = HOSTS[host]["batch"]
    for k in range(0, len(items), n):
        part = items[k:k + n]
        out += post(host, [eth_call(t, d, b, j) for j, (t, d, b) in enumerate(part)], step)
    return out


def agg_at(host: str, block: int, calls: list[tuple[str, str]], step: str) -> list[tuple[bool, str]]:
    r = calls_at(host, [(R.MULTICALL3, R.enc_aggregate3(calls), block)], step)[0]
    if "result" not in r:
        raise RuntimeError(f"aggregate3 failed at {block}: {str(r)[:200]}")
    return R.dec_aggregate3(r["result"])


def load_blocks() -> dict[str, int]:
    return {r["date"]: int(r["block"]) for r in csv.DictReader(open(SRC / "blocks.csv"))}


# ---------------- logs (discovery scan) ----------------
def log_queries(host: str = "mev") -> list[dict]:
    """Every 800-block window from each contract's deployment to ANCHOR_BLOCK: (a) v4 Initialize with currency0 in
    {ETH, WETH, tokens} and currency1 in {WETH, tokens}; (b) Balancer V3 PoolRegistered and Fluid DexT1Deployed."""
    c0 = [X.topic_addr(a) for a in [ZERO, WETH] + list(TOK_ADDR.values())]
    c1 = [X.topic_addr(a) for a in [WETH] + list(TOK_ADDR.values())]
    span = HOSTS[host]["logs_span"]
    qs = []
    for kind, start, flt in (("v4", DEPLOY["v4_pm"], {"address": V4_PM, "topics": [X.T_V4_INIT, None, c0, c1]}),
                             ("bal3_fluid", DEPLOY["fluid_factory"],
                              {"address": [BAL3_VAULT, FLUID_FACTORY], "topics": [[X.T_BAL3_REG, X.T_FLUID_DT1]]})):
        for lo in range(start, ANCHOR_BLOCK + 1, span):
            hi = min(lo + span - 1, ANCHOR_BLOCK)
            qs.append({"kind": kind, "lo": lo, "hi": hi, "filter": {**flt, "fromBlock": hex(lo), "toBlock": hex(hi)}})
    return qs


def logs(budget: float, host: str = "mev"):
    cache = OUT / f"logs_{host}.jsonl"
    done = set()
    if cache.exists():
        for ln in cache.read_text().splitlines():
            r = json.loads(ln)
            done.add((r["kind"], r["lo"]))
    todo = [q for q in log_queries(host) if (q["kind"], q["lo"]) not in done]
    print(f"logs: {len(todo)} windows to fetch", flush=True)
    t0 = time.time()
    n = HOSTS[host]["batch"]
    for k in range(0, len(todo), n):
        part = todo[k:k + n]
        for q in part:
            check_block(q["hi"])
        res = post(host, [{"jsonrpc": "2.0", "id": i, "method": "eth_getLogs", "params": [q["filter"]]}
                          for i, q in enumerate(part)], "logs")
        bad = [r for r in res if "result" not in r]
        if bad:
            raise RuntimeError(f"getLogs error {str(bad[0])[:200]}")
        with open(cache, "a") as f:
            for q, r in zip(part, res):
                f.write(json.dumps({"kind": q["kind"], "lo": q["lo"], "hi": q["hi"], "logs": r["result"]}) + "\n")
        if time.time() - t0 > budget:
            print(f"logs: budget reached after {k + len(part)} of {len(todo)}; rerun to resume", flush=True)
            return False
    print("logs ok", flush=True)
    return True


# ---------------- discover (on-chain registries at ANCHOR_BLOCK) ----------------
V4_FEES = (1, 5, 10, 20, 25, 30, 40, 50, 70, 80, 90, 100, 150, 200, 250, 300, 400, 450, 500, 1000, 2500, 3000, 5000,
           10000)
V4_SPACINGS = (1, 2, 4, 5, 10, 20, 50, 60, 100, 200)
QUOTE_SIDES = {"eth": ZERO, "weth": WETH}


def bal3_factories() -> list[tuple[str, str]]:
    d = json.load(open(RAW / "docs/balancer_deployments_mainnet.json"))
    out = []
    for k, v in d.items():
        if "-v3-" not in k:
            continue
        for c in v.get("contracts", []):
            if c["name"].endswith("Factory") and c["name"] not in ("VaultFactory",):
                out.append((k, c["address"]))
    return out


def discover(budget: float):
    B = ANCHOR_BLOCK
    found = []
    tok_set = set(TOK_ADDR.values())
    # Fluid: DexFactory registry, tokens from the DexReservesResolver
    n = R.dec_uint(agg_at("cf", B, [(FLUID_FACTORY, selector("totalDexes()"))], "discover")[0][1])
    res = agg_at("cf", B, [(FLUID_FACTORY, selector("getDexAddress(uint256)") + R.word(i)) for i in range(1, n + 1)],
                 "discover")
    dexes = [R.dec_address(r) for ok, r in res]
    res = agg_at("cf", B, [(FLUID_RES_RESOLVER, selector("getDexTokens(address)") + R.addr_word(d)) for d in dexes],
                 "discover")
    for i, (d, (ok, r)) in enumerate(zip(dexes, res), 1):
        if not ok:
            continue
        w = R.words(r)
        t0, t1 = X._addr(w[0]), X._addr(w[1])
        for tok, q, s01_buy in ((t0, t1, False), (t1, t0, True)):
            if tok in tok_set and q in (X.NATIVE_FLUID, WETH):
                found.append({"venue": "fluid", "token": ADDR_TOK[tok], "pool": d.lower(), "dex_id": i,
                              "token0": t0, "token1": t1, "quote_asset": "ETH" if q == X.NATIVE_FLUID else "WETH",
                              "buy_swap0to1": s01_buy, "source": "DexFactory.getDexAddress + DexReservesResolver."
                                                                  "getDexTokens"})
    # Balancer V3: factories' getPoolCount/getPoolsInRange, tokens from Vault.getPoolTokens
    facs = bal3_factories()
    res = agg_at("cf", B, [(a, selector("getPoolCount()")) for _, a in facs], "discover")
    pools = []
    for (k, a), (ok, r) in zip(facs, res):
        if not ok or len(r) < 66:
            continue
        cnt = R.dec_uint(r)
        for s in range(0, cnt, 1000):
            ok2, r2 = agg_at("cf", B, [(a, selector("getPoolsInRange(uint256,uint256)") + R.word(s)
                                        + R.word(min(1000, cnt - s)))], "discover")[0]
            if ok2:
                pools += [(k, a, p.lower()) for p in R.dec_address_array(r2)]
    for s in range(0, len(pools), 120):     # cloudflare caps return data at 100,000 bytes
        part = pools[s:s + 120]
        res = agg_at("cf", B, [(BAL3_VAULT, selector("getPoolTokens(address)") + R.addr_word(p)) for _, _, p in part],
                     "discover")
        for (k, a, p), (ok, r) in zip(part, res):
            toks = R.dec_address_array(r) if ok and len(r) > 2 else []
            hits = [t for t in toks if t in tok_set]
            for t in hits:
                found.append({"venue": "balancer_v3", "token": ADDR_TOK[t], "pool": p, "factory": a,
                              "factory_deployment": k, "tokens": toks,
                              "quote_asset": "WETH" if WETH in toks else None,
                              "source": "factory getPoolsInRange + Vault.getPoolTokens"})
    # Uniswap v4: PoolIds of hook-free keys on a fee x tickSpacing grid, kept when StateView.getSlot0 is non-zero;
    # plus every pool of the (partial) Initialize-log scan, with its hooks
    keys = []
    for nme, ta in TOK_ADDR.items():
        for qn, qa in QUOTE_SIDES.items():
            c0, c1 = sorted([qa, ta], key=lambda x: int(x, 16))
            for fee in V4_FEES:
                for sp in V4_SPACINGS:
                    keys.append((nme, qn, c0, c1, fee, sp, ZERO))
    seen_logs = {}
    for f in OUT.glob("logs_*.jsonl"):
        for ln in f.read_text().splitlines():
            r = json.loads(ln)
            if r["kind"] == "v4":
                for lg in r["logs"]:
                    p = X.dec_v4_initialize(lg)
                    seen_logs[p["pool_id"]] = {**p, "log_host": f.stem[5:]}
    for pid, p in seen_logs.items():
        for nme, ta in TOK_ADDR.items():
            if ta in (p["currency0"], p["currency1"]):
                q = p["currency0"] if p["currency1"] == ta else p["currency1"]
                if q in (ZERO, WETH):
                    keys.append((nme, "eth" if q == ZERO else "weth", p["currency0"], p["currency1"], p["fee"],
                                 p["tick_spacing"], p["hooks"]))
    keys = sorted(set(keys))
    ids = [X.v4_pool_id(c0, c1, fee, sp, hk) for _, _, c0, c1, fee, sp, hk in keys]
    live = []
    for s in range(0, len(keys), 150):
        res = agg_at("cf", B, [(V4_STATEVIEW, X.enc_v4_slot0(i)) for i in ids[s:s + 150]], "discover")
        for key, pid, (ok, r) in zip(keys[s:s + 150], ids[s:s + 150], res):
            if ok and len(r) >= 66 and R.words(r)[0]:
                live.append((key, pid))
    for (nme, qn, c0, c1, fee, sp, hk), pid in live:
        lg = seen_logs.get(pid)
        found.append({"venue": "uniswap_v4", "token": nme, "pool": pid, "currency0": c0, "currency1": c1, "fee": fee,
                      "tick_spacing": sp, "hooks": hk, "hook_flags": X.v4_hook_flags(hk),
                      "eligible_hook": X.v4_swap_pricing_unchanged(hk, fee),
                      "quote_asset": "ETH" if ZERO in (c0, c1) else "WETH",
                      "init_block": lg["block"] if lg else None,
                      "source": ("Initialize log + " if lg else "PoolId grid + ") + "StateView.getSlot0"})
    for p in found:
        p["key"] = f"{p['token']}:{p['venue']}:{p['pool'][:10]}"
    v4_hooked = [{"pool_id": pid, **{k: v for k, v in p.items() if k != "pool_id"}} for pid, p in seen_logs.items()
                 if int(p["hooks"], 16)]
    json.dump({"anchor_block": B, "utc": now(), "pools": found, "fluid_dexes": len(dexes),
               "bal3_factories": facs, "bal3_pools_scanned": len(pools), "v4_keys_checked": len(keys),
               "v4_log_pools_seen": len(seen_logs), "v4_log_hooked": v4_hooked},
              open(OUT / "pools_ext.json", "w"), indent=1)
    print("discover ok", len(found), {v: sum(p["venue"] == v for p in found) for v in
                                      ("fluid", "balancer_v3", "uniswap_v4")},
          "bal3 pools scanned", len(pools), "v4 keys", len(keys))
    return True


def deploy_blocks(addrs: list[str], lo: int, hi: int) -> dict[str, int]:
    """First block with code for each address (eth_getCode bisection, all addresses advanced together)."""
    L = {a: lo for a in addrs}
    H = {a: hi for a in addrs}
    while any(H[a] - L[a] > 1 for a in addrs):
        ks = [a for a in addrs if H[a] - L[a] > 1]
        for s in range(0, len(ks), 10):
            part = ks[s:s + 10]
            res = post("cf", [{"jsonrpc": "2.0", "id": i, "method": "eth_getCode",
                               "params": [a, hex((L[a] + H[a]) // 2)]} for i, a in enumerate(part)], "deploys")
            for a, r in zip(part, res):
                m = (L[a] + H[a]) // 2
                if len(r.get("result", "0x")) > 2:
                    H[a] = m
                else:
                    L[a] = m
    return H


def fluid(budget: float):
    """Fluid DEX pools from the DexFactory's DexT1Deployed logs, read at each DEX's deployment block (found by
    eth_getCode bisection; the factory's registry getDexAddress enumerates the DEXes)."""
    B = ANCHOR_BLOCK
    n = R.dec_uint(agg_at("cf", B, [(FLUID_FACTORY, selector("totalDexes()"))], "fluid")[0][1])
    res = agg_at("cf", B, [(FLUID_FACTORY, selector("getDexAddress(uint256)") + R.word(i)) for i in range(1, n + 1)],
                 "fluid")
    dexes = [R.dec_address(r) for ok, r in res]
    dep = deploy_blocks(dexes, DEPLOY["fluid_factory"] - 1, B)
    got = {}
    for s in range(0, len(dexes), 10):
        part = dexes[s:s + 10]
        res = post("cf", [{"jsonrpc": "2.0", "id": i, "method": "eth_getLogs",
                           "params": [{"address": FLUID_FACTORY, "fromBlock": hex(dep[d]), "toBlock": hex(dep[d]),
                                       "topics": [X.T_FLUID_DT1]}]} for i, d in enumerate(part)], "fluid")
        for d, r in zip(part, res):
            for lg in r.get("result", []):
                x = X.dec_fluid_dex_deployed(lg)
                if x["dex"] == d.lower():
                    got[d.lower()] = x
    tok_set = set(TOK_ADDR.values())
    pools = []
    for d, x in got.items():
        for tok, q, s01_buy in ((x["token0"], x["token1"], False), (x["token1"], x["token0"], True)):
            if tok in tok_set and q in (X.NATIVE_FLUID, WETH):
                pools.append({"venue": "fluid", "token": ADDR_TOK[tok], "pool": d, "dex_id": x["dex_id"],
                              "token0": x["token0"], "token1": x["token1"], "deploy_block": x["block"],
                              "quote_asset": "ETH" if q == X.NATIVE_FLUID else "WETH", "buy_swap0to1": s01_buy,
                              "source": "DexFactory DexT1Deployed log at the deployment block",
                              "key": f"{ADDR_TOK[tok]}:fluid:{d[:10]}"})
    pe = json.load(open(OUT / "pools_ext.json"))
    pe["pools"] = [p for p in pe["pools"] if p["venue"] != "fluid"] + pools
    pe["fluid_dexes"] = len(dexes)
    pe["fluid_deploy_logs"] = sorted(got.values(), key=lambda x: x["dex_id"])
    json.dump(pe, open(OUT / "pools_ext.json", "w"), indent=1)
    print("fluid ok", len(dexes), "dexes,", len(got), "deploy logs,", len(pools), "LST pools",
          sorted(p["key"] for p in pools))
    return True


def bal3_wrappers(budget: float):
    """For Balancer V3 candidates without WETH: which pool tokens are ERC-4626 wrappers of WETH (asset() == WETH),
    so a WETH quote can go through the Vault's buffer (BatchRouter path: buffer step, then the pool)."""
    pe = json.load(open(OUT / "pools_ext.json"))
    cands = sorted({t for p in pe["pools"] if p["venue"] == "balancer_v3" for t in p["tokens"]
                    if t not in TOK_ADDR.values() and t != WETH})
    res = agg_at("cf", ANCHOR_BLOCK, [(t, selector("asset()")) for t in cands], "wrappers")
    wr = {t: R.dec_address(r) for t, (ok, r) in zip(cands, res) if ok and len(r) >= 66}
    for p in pe["pools"]:
        if p["venue"] == "balancer_v3":
            w = [t for t in p["tokens"] if wr.get(t) == WETH]
            p["weth_wrapper"] = w[0] if (w and WETH not in p["tokens"]) else None
            p["quotable"] = bool(WETH in p["tokens"] or p["weth_wrapper"])
    pe["erc4626_assets"] = wr
    json.dump(pe, open(OUT / "pools_ext.json", "w"), indent=1)
    print("wrappers", {t[:10]: a[:10] for t, a in wr.items()},
          [p["key"] for p in pe["pools"] if p["venue"] == "balancer_v3" and p["quotable"]])
    return True


# ---------------- rank (quarter starts) ----------------
FIRST_EXT = "2024-10-01"      # Fluid's first DEX is block 21,016,132 (2024-10-19); quarters before hold no candidate


def load_rates() -> dict[tuple[str, str], int]:
    return {(r["date"], r["token"]): int(r["rate_raw"]) for r in csv.DictReader(open(SRC / "rates_all.csv"))
            if r["ok"] == "1"}


def ext_pools() -> list[dict]:
    pe = json.load(open(OUT / "pools_ext.json"))
    out = []
    for p in pe["pools"]:
        if p["venue"] == "uniswap_v4" and not p["eligible_hook"]:
            continue
        if p["venue"] == "balancer_v3" and WETH not in p["tokens"]:
            continue                           # boosted pools (WETH only through an ERC-4626 buffer): not quoted
        out.append(p)
    return out


def balance_call(p: dict) -> tuple[str, str] | None:
    if p["venue"] == "balancer_v3":
        return BAL3_VAULT, X.enc_bal3_pool_token_info(p["pool"])
    if p["venue"] == "uniswap_v4":
        return V4_STATEVIEW, X.enc_v4_liquidity(p["pool"])
    return None


def rank(budget: float):
    pools = ext_pools()
    allp = json.load(open(OUT / "pools_ext.json"))["pools"]
    bl = load_blocks()
    rates = load_rates()
    periods = [d for d in R.period_starts("2022-05-01", "2026-09-30") if d >= FIRST_EXT]
    rows, sel = [], {}
    for ps in periods:
        b = bl[ps]
        calls, idx = [], []
        for p in allp:
            c = balance_call(p)
            if c:
                calls.append(c)
                idx.append((p["key"], "bal"))
            if p["venue"] == "uniswap_v4":
                calls.append((V4_STATEVIEW, X.enc_v4_slot0(p["pool"])))
                idx.append((p["key"], "slot0"))
        res = []
        for s in range(0, len(calls), 150):
            res += agg_at("cf", b, calls[s:s + 150], "rank")
        got = {k: (ok, r) for k, (ok, r) in zip(idx, res)}
        for p in allp:
            n = p["token"]
            rate = rates.get((ps, n)) if n != "stETH" else None
            bal = 0.0
            measure = ""
            if p["venue"] == "balancer_v3":
                ok, r = got[(p["key"], "bal")]
                if ok and len(r) > 2:
                    toks, bals = X.dec_bal3_pool_token_info(r)
                    bal = float(bals[toks.index(TOK_ADDR[n])]) if TOK_ADDR[n] in toks else 0.0
                measure = "Vault.getPoolTokenInfo balancesRaw"
            elif p["venue"] == "uniswap_v4":
                okl, rl = got[(p["key"], "bal")]
                oks, rs = got[(p["key"], "slot0")]
                if okl and oks and len(rs) >= 66 and R.words(rs)[0]:
                    L, sp = R.dec_uint(rl), R.words(rs)[0] / X.Q96
                    bal = L * sp if p["currency1"] == TOK_ADDR[n] else L / sp
                measure = "in-range virtual reserve of the token (StateView getLiquidity, getSlot0)"
            else:
                bal = None                     # Fluid: one ETH pool per token, quoted from its deployment day
                measure = "not ranked (one Fluid ETH pool per token)"
            eq = (bal / 1e18 if n == "stETH" or not rate else bal * rate / 1e36) if bal is not None else None
            rows.append({"period": ps, "rank_date": ps, "block": b, "token": n, "pool_key": p["key"],
                         "venue": p["venue"], "quoted_venue_path": p in pools, "balance_raw": "" if bal is None
                         else int(bal), "eth_eq": "" if eq is None else round(eq, 6), "measure": measure})
        for n in TOKENS:
            mine = [r for r in rows if r["period"] == ps and r["token"] == n and r["quoted_venue_path"]]
            top = []
            for v in ("balancer_v3", "uniswap_v4"):
                elig = {r["pool_key"]: r["eth_eq"] for r in mine if r["venue"] == v and r["eth_eq"] != ""
                        and r["eth_eq"] >= RF.MIN_DEPTH_ETH}
                top += R.rank_pools(elig, 3)
            top += [r["pool_key"] for r in mine if r["venue"] == "fluid"]
            if top:
                sel[(ps, n)] = {"pools": top, "rate_raw": rates.get((ps, n)) if n != "stETH" else None, "block": b}
    with open(OUT / "pool_rank_ext.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    json.dump({"periods": periods, "min_depth_eth": RF.MIN_DEPTH_ETH,
               "rule": "top 3 per venue by its measure (>= 100 ETH-eq) for Balancer V3 and Uniswap v4; every Fluid "
                       "LST/ETH pool from its deployment day",
               "selection": [{"period": ps, "token": n, **v} for (ps, n), v in sorted(sel.items())]},
              open(OUT / "selection_ext.json", "w"), indent=1)
    print("rank ok", len(sel), "token-periods")
    return True


# ---------------- quotes ----------------
def quote_calls_ext(p: dict, sell_raw: int) -> list[tuple[str, str, str, int]]:
    tok = TOK_ADDR[p["token"]]
    out = []
    for side, amt in [(f"buy{e}", e * 10**18) for e in RF.BUY_ETH] + [(f"sell{RF.SELL_ETH}", sell_raw)]:
        buy = side.startswith("buy")
        if p["venue"] == "balancer_v3":
            a, b = (WETH, tok) if buy else (tok, WETH)
            out.append((side, BAL3_ROUTER, X.enc_bal3_query_exact_in(p["pool"], a, b, amt), amt))
        elif p["venue"] == "uniswap_v4":
            zf = (p["currency0"] != tok) if buy else (p["currency0"] == tok)
            out.append((side, V4_QUOTER, X.enc_v4_quote(p["currency0"], p["currency1"], p["fee"], p["tick_spacing"],
                                                         p["hooks"], zf, amt), amt))
        else:
            s01 = p["buy_swap0to1"] if buy else not p["buy_swap0to1"]
            out.append((side, p["pool"], X.enc_fluid_swap_in_dead(s01, amt), amt))
    return out


def dec_out(venue: str, ok: bool, ret: str) -> int | str:
    try:
        if venue == "fluid":
            return X.dec_fluid_swap_result(ret) if not ok else ""
        if not ok or len(ret) < 66:
            return ""
        return X.dec_v4_quote(ret) if venue == "uniswap_v4" else R.dec_uint(ret)
    except ValueError:
        return ""


def plan_ext() -> list[dict]:
    pools = {p["key"]: p for p in json.load(open(OUT / "pools_ext.json"))["pools"]}
    sel = json.load(open(OUT / "selection_ext.json"))
    periods = sel["periods"]
    bl = load_blocks()
    jobs = []
    for s in sel["selection"]:
        k = periods.index(s["period"])
        pe = periods[k + 1] if k + 1 < len(periods) else "9999"
        sell_raw = R.sell_amount(s["rate_raw"], RF.SELL_ETH)
        for d in sorted(bl):
            if s["period"] <= d < pe:
                qs = []
                for key in s["pools"]:
                    p = pools[key]
                    if p["venue"] == "fluid" and bl[d] < p["deploy_block"]:
                        continue
                    for side, tgt, data, amt in quote_calls_ext(p, sell_raw):
                        qs.append({"pool_key": key, "venue": p["venue"], "side": side, "target": tgt, "data": data,
                                   "amount_in": amt})
                if qs:
                    jobs.append({"date": d, "block": bl[d], "token": s["token"], "period": s["period"], "quotes": qs})
    return jobs


def job_calls(j: dict) -> list[tuple[str, str]]:
    return [(q["target"], q["data"]) for q in j["quotes"]]


def quotes(budget: float, host: str = "cf"):
    jobs = plan_ext()
    cache = OUT / "quotes_ext_raw.jsonl"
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
                          for i, j in enumerate(part)], "quotes_ext")
        with open(cache, "a") as f:
            for j, r in zip(part, res):
                f.write(json.dumps({"date": j["date"], "token": j["token"], "block": j["block"],
                                    "result": r.get("result"), "error": r.get("error")}) + "\n")
        if time.time() - t0 > budget:
            print(f"quotes: budget reached after {k + len(part)} of {len(todo)}; rerun to resume", flush=True)
            return False
    tables(jobs)
    return True


def tables(jobs: list[dict] | None = None):
    jobs = jobs or plan_ext()
    raw = {}
    for ln in (OUT / "quotes_ext_raw.jsonl").read_text().splitlines():
        r = json.loads(ln)
        raw[(r["date"], r["token"])] = r
    with open(OUT / "quotes_ext.csv", "w") as f:
        w = csv.writer(f)
        w.writerow(["date", "block", "token", "period", "pool_key", "venue", "side", "amount_in_raw", "amount_out_raw",
                    "ok", "price_out_per_in"])
        missing = 0
        for j in jobs:
            r = raw.get((j["date"], j["token"]))
            if r is None or not r.get("result"):
                missing += 1
                continue
            for q, (ok, ret) in zip(j["quotes"], R.dec_aggregate3(r["result"])):
                out = dec_out(q["venue"], ok, ret)
                w.writerow([j["date"], j["block"], j["token"], j["period"], q["pool_key"], q["venue"], q["side"],
                            q["amount_in"], out, int(out != ""),
                            repr(R.quote_price(q["amount_in"], out)) if out != "" else ""])
    print("quotes_ext.csv built; token-days without a response:", missing)


# ---------------- second source ----------------
def xcheck(budget: float):
    jobs = plan_ext()
    raw = {}
    for ln in (OUT / "quotes_ext_raw.jsonl").read_text().splitlines():
        r = json.loads(ln)
        raw[(r["date"], r["token"])] = r
    have = [j for j in jobs if raw.get((j["date"], j["token"]), {}).get("result")]
    rng = random.Random(SEED)
    sample = rng.sample(have, max(1, round(0.02 * len(have))))
    out = {"seed": SEED, "token_days": len(have), "sample": len(sample), "calls": sum(len(j["quotes"]) for j in sample),
           "mismatch": []}
    for k in range(0, len(sample), 3):
        part = sample[k:k + 3]
        res = post("drpc", [eth_call(R.MULTICALL3, R.enc_aggregate3(job_calls(j)), j["block"], i)
                            for i, j in enumerate(part)], "xcheck_ext")
        for j, r in zip(part, res):
            if r.get("result") != raw[(j["date"], j["token"])]["result"]:
                out["mismatch"].append({"date": j["date"], "token": j["token"], "drpc": str(r)[:200]})
    out["venues"] = {v: sum(q["venue"] == v for j in sample for q in j["quotes"]) for v in
                     ("balancer_v3", "uniswap_v4", "fluid")}
    json.dump(out, open(OUT / "xcheck_ext.json", "w"), indent=1)
    print("xcheck", {k: (len(v) if isinstance(v, list) else v) for k, v in out.items()})
    return True


# ---------------- retry REDEEMDATA's failed rows ----------------
def retry(budget: float):
    """REDEEMDATA token-days whose aggregate3 failed (e.g. out of gas) and rows with ok = 0, re-quoted with one
    aggregate3 per pool (rate + that pool's 4 quotes) on the same block and host. Output: quotes_retry.csv (same
    columns as data/redeem_20261224/quotes.csv plus status) and rates_retry.csv."""
    jobs = {(j["date"], j["token"]): j for j in RF.plan()}
    raw = {}
    for ln in (SRC / "quotes_raw.jsonl").read_text().splitlines():
        r = json.loads(ln)
        raw[(r["date"], r["token"])] = r
    failed_days = sorted(k for k, j in jobs.items() if not raw.get(k, {}).get("result"))
    bad_rows = set()
    for r in csv.DictReader(open(SRC / "quotes.csv")):
        if r["ok"] == "0":
            bad_rows.add((r["date"], r["token"], r["pool_key"]))
    items = []
    for k in failed_days:
        j = jobs[k]
        for key in sorted({q["pool_key"] for q in j["quotes"]}):
            items.append((k, key))
    for d, n, key in sorted(bad_rows):
        if (d, n) not in failed_days:
            items.append(((d, n), key))
    calls = []
    for (d, n), key in items:
        j = jobs[(d, n)]
        qs = [q for q in j["quotes"] if q["pool_key"] == key]
        calls.append((R.MULTICALL3, R.enc_aggregate3([(TOKENS[n][1], TOKENS[n][2])] + [(q["target"], q["data"])
                                                                                        for q in qs]), j["block"]))
    res = calls_at("cf", calls, "retry")
    qf = open(OUT / "quotes_retry.csv", "w")
    qw = csv.writer(qf)
    qw.writerow(["date", "block", "token", "period", "pool_key", "venue", "side", "amount_in_raw", "amount_out_raw",
                 "ok", "price_out_per_in", "retry_of"])
    rates = {}
    for ((d, n), key), r in zip(items, res):
        j = jobs[(d, n)]
        qs = [q for q in j["quotes"] if q["pool_key"] == key]
        why = "token-day without a response" if (d, n) in failed_days else "row ok = 0"
        if not r.get("result"):
            for q in qs:
                qw.writerow([d, j["block"], n, j["period"], key, q["venue"], q["side"], q["amount_in"], "", 0, "",
                             why + "; retry error " + str(r.get("error"))[:80]])
            continue
        dec = R.dec_aggregate3(r["result"])
        ok, ret = dec[0]
        if ok and len(ret) >= 66:
            rates[(d, n)] = (j["block"], R.dec_uint(ret))
        for q, (ok, ret) in zip(qs, dec[1:]):
            out = ""
            if ok and len(ret) >= 66:
                try:
                    out = R.dec_amount_out(q["venue"], ret)
                except ValueError:
                    out = ""
            qw.writerow([d, j["block"], n, j["period"], key, q["venue"], q["side"], q["amount_in"], out,
                         int(out != ""), repr(R.quote_price(q["amount_in"], out)) if out != "" else "", why])
    qf.close()
    with open(OUT / "rates_retry.csv", "w") as f:
        w = csv.writer(f)
        w.writerow(["date", "block", "token", "function", "ok", "rate_raw", "redeem_value_eth"])
        for (d, n), (b, v) in sorted(rates.items()):
            if (d, n) in failed_days:
                w.writerow([d, b, n, TOKENS[n][3], 1, v, 1.0 if n == "stETH" else v / 1e18])
    print("retry: failed token-days", len(failed_days), "row groups", len(items))
    return True


# ---------------- coverage audit (local files only) ----------------
def coverage(budget: float):
    """Quoted share of measured DEX liquidity per token and quarter start, REDEEMDATA's denominator (its candidates,
    the v4 PoolManager and Balancer V3 Vault token balances, unlisted Balancer V2). Per-pool token holdings of v4
    pools are not measured here (the ranking used in-range virtual reserves), so the share is a bound: low counts
    the quoted v4 pools as 0, high counts the whole PoolManager balance as quoted when a v4 pool is selected. Fluid
    is outside REDEEMDATA's denominator (its Liquidity layer mixes lending) and is flagged, not counted."""
    old = [r for r in csv.DictReader(open(SRC / "coverage_liquidity.csv"))]
    sel = {(s["period"], s["token"]): s["pools"] for s in json.load(open(OUT / "selection_ext.json"))["selection"]}
    rank_rows = {(r["period"], r["pool_key"]): r for r in csv.DictReader(open(OUT / "pool_rank_ext.csv"))}
    by_period = {}
    for r in old:
        by_period.setdefault((r["period"], r["token"]), r)   # first ranking date of the period
    rows = []
    for (ps, n), r in sorted(by_period.items()):
        q_old = int(r["quoted_raw"])
        den = (q_old + int(r["other_candidates_raw"]) + int(r["uniswap_v4_poolmanager_raw"])
               + int(r["balancer_v3_vault_raw"]) + int(r["balancer_v2_unlisted_raw"]))
        new = sel.get((ps, n), [])
        b3 = sum(int(rank_rows[(ps, k)]["balance_raw"] or 0) for k in new if ":balancer_v3:" in k)
        v4 = any(":uniswap_v4:" in k for k in new)
        fl = any(":fluid:" in k for k in new)
        lo = (q_old + b3) / den if den else None
        hi = (q_old + b3 + (int(r["uniswap_v4_poolmanager_raw"]) if v4 else 0)) / den if den else None
        rows.append({"period": ps, "token": n, "old_share": r["coverage_share"], "share_low": "" if lo is None
                     else round(lo, 4), "share_high": "" if hi is None else round(hi, 4),
                     "old_pools": r["n_selected"], "new_pools": len(new), "v4_selected": v4, "fluid_selected": fl,
                     "status": ("no measured liquidity" if lo is None else "ok >= 0.8" if lo >= 0.8 else
                                "under 0.8" if hi < 0.8 else "undetermined (v4 per-pool holdings not measured)")})
    with open(OUT / "coverage_ext.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    under = [r for r in rows if r["status"] != "ok >= 0.8" and r["status"] != "no measured liquidity"]
    print("coverage rows", len(rows), "under or undetermined", len(under))
    return True


def checks(budget: float):
    out = {}
    for f in ("quotes_ext.csv", "quotes_retry.csv"):
        rows = list(csv.DictReader(open(OUT / f)))
        c = {}
        for r in rows:
            k = (r["token"], R.quarter(r["date"]) if hasattr(R, "quarter") else X.quarter(r["date"]), r["venue"])
            c.setdefault(k, [0, 0])
            c[k][0] += 1
            c[k][1] += int(r["ok"])
        out[f] = {"rows": len(rows), "ok": sum(int(r["ok"]) for r in rows),
                  "by_token_quarter_venue": {"|".join(k): v for k, v in sorted(c.items())}}
    blocks = [int(r["block"]) for r in csv.DictReader(open(OUT / "quotes_ext.csv"))]
    out["max_block"] = max(blocks)
    out["max_block_le_anchor"] = max(blocks) <= ANCHOR_BLOCK
    json.dump(out, open(OUT / "checks_ext.json", "w"), indent=1)
    print("checks", {k: (v["rows"], v["ok"]) if isinstance(v, dict) else v for k, v in out.items()})
    return True


# ---------------- redemption paths: on-chain state on every daily block (task 3) ----------------
# Withdrawal contracts, each resolved on-chain at ANCHOR_BLOCK from the token's own contracts (2026-12-24):
# Lido WithdrawalQueueERC721 (docs.lido.fi deployed-contracts, REDEEMDATA docs_index), StaderStakePoolsManager
# .staderConfig().getUserWithdrawManager(), weETH.liquidityPool() and LiquidityPool.withdrawRequestNFT(), Renzo
# WithdrawQueue.restakeManager() == ezETH rate provider's restakeManager(), Kelp LRTOracle.lrtConfig().getContract(
# keccak("LRT_WITHDRAW_MANAGER" / "LRT_DEPOSIT_POOL")), rswETH.AccessControlManager(), Mantle Staking.pauser() and
# .unstakeRequestsManager(), EigenLayer DelegationManager / StrategyManager (M1).
STATE_CALLS = [  # (series, contract, signature, decoder)
    ("lido_wq_isPaused", "0x889edC2eDab5f40e902b864aD4d7AdE8E412F9B1", "isPaused()", "bool"),
    ("steth_isStopped", "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84", "isStopped()", "bool"),
    ("reth_totalCollateral", "0xae78736Cd615f374D3085123A210448E74Fc6393", "getTotalCollateral()", "uint"),
    ("cbeth_paused", "0xBe9895146f7AF43049ca1c1AE358B0541Ea49704", "paused()", "bool"),
    ("stader_uwm_paused", "0x9F0491B32DBce587c50c4C43AB303b06478193A7", "paused()", "bool"),
    ("stader_sspm_paused", "0xcf5EA1b38380f6aF39068375516Daf40Ed70D299", "paused()", "bool"),
    ("etherfi_lp_paused", "0x308861A430be4cce5502d0A12724771Fc6DaF216", "paused()", "bool"),
    ("etherfi_wrnft_paused", "0x7d5706f6ef3F89B3951E23e557CDFBC3239D4E2c", "paused()", "bool"),
    ("renzo_wq_paused", "0x5efc9D10E42FB517456f4ac41EB5e2eBe42C8918", "paused()", "bool"),
    ("renzo_wq_coolDownPeriod_s", "0x5efc9D10E42FB517456f4ac41EB5e2eBe42C8918", "coolDownPeriod()", "uint"),
    ("renzo_rm_paused", "0x74a09653A083691711cF8215a6ab074bB4e99ef5", "paused()", "bool"),
    ("kelp_wm_paused", "0x62De59c08eB5dAE4b7E6F7a8cAd3006d6965ec16", "paused()", "bool"),
    ("kelp_wm_withdrawalDelayBlocks", "0x62De59c08eB5dAE4b7E6F7a8cAd3006d6965ec16", "withdrawalDelayBlocks()", "uint"),
    ("kelp_dp_paused", "0x036676389e48133B63a802f8635AD39E752D375D", "paused()", "bool"),
    ("rseth_paused", "0xA1290d69c65A6Fe4DF752f95823fae25cB99e5A7", "paused()", "bool"),
    ("pufeth_exitFeeBps", "0xD9A442856C234a39a81a089C06451EBAa4306a72", "getExitFeeBasisPoints()", "uint"),
    ("swell_acm_withdrawalsPaused", "0x796592b2092F7E150C48643dA19Dd2F28be3333F", "withdrawalsPaused()", "bool"),
    ("swell_acm_coreMethodsPaused", "0x796592b2092F7E150C48643dA19Dd2F28be3333F", "coreMethodsPaused()", "bool"),
    ("mantle_unstake_paused", "0x29Ab878aEd032e2e2c86FF4A9a9B05e3276cf1f8", "isUnstakeRequestsAndClaimsPaused()",
     "bool"),
    ("mantle_urm_blocksToFinalize", "0x38fDF7b489316e03eD8754ad339cb5c4483FDcf9", "numberOfBlocksToFinalize()",
     "uint"),
    ("eigen_dm_minWithdrawalDelayBlocks", "0x39053D51B77DC0d36036Fc1fCc8Cb819df8Ef37A", "minWithdrawalDelayBlocks()",
     "uint"),
    ("eigen_dm_paused_bitmap", "0x39053D51B77DC0d36036Fc1fCc8Cb819df8Ef37A", "paused()", "uint"),
    ("eigen_sm_withdrawalDelayBlocks", "0x858646372CC42E1A627fcE94aa7A7033e7CF075A", "withdrawalDelayBlocks()", "uint"),
    ("eigen_sm_paused_bitmap", "0x858646372CC42E1A627fcE94aa7A7033e7CF075A", "paused()", "uint"),
    # request counters: the first day a holder had actually requested a withdrawal
    ("lido_wq_lastRequestId", "0x889edC2eDab5f40e902b864aD4d7AdE8E412F9B1", "getLastRequestId()", "uint"),
    ("stader_uwm_nextRequestId", "0x9F0491B32DBce587c50c4C43AB303b06478193A7", "nextRequestId()", "uint"),
    ("etherfi_wrnft_nextRequestId", "0x7d5706f6ef3F89B3951E23e557CDFBC3239D4E2c", "nextRequestId()", "uint"),
    ("kelp_wm_nextUnusedNonce_eth", "0x62De59c08eB5dAE4b7E6F7a8cAd3006d6965ec16",
     "nextUnusedNonce(address)|" + RF.ETH, "uint"),
    ("mantle_urm_nextRequestId", "0x38fDF7b489316e03eD8754ad339cb5c4483FDcf9", "nextRequestId()", "uint"),
]
COUNTERS = {"reth_totalCollateral", "lido_wq_lastRequestId", "stader_uwm_nextRequestId", "etherfi_wrnft_nextRequestId",
            "kelp_wm_nextUnusedNonce_eth", "mantle_urm_nextRequestId"}


def state_data(sig: str) -> str:
    """'f(address)|0xabc' -> selector + one address word; plain signatures have no argument."""
    if "|" in sig:
        f, arg = sig.split("|")
        return selector(f) + R.addr_word(arg)
    return selector(sig)


def dec_state(kind: str, ok: bool, ret: str):
    """'' when the call fails or the contract/function does not exist yet (empty return)."""
    if not ok or len(ret) < 66:
        return ""
    v = R.dec_uint(ret)
    return int(bool(v)) if kind == "bool" else v


def state(budget: float):
    """Every series of STATE_CALLS on every REDEEMDATA daily block (one aggregate3 per day) -> state_daily.csv."""
    bl = load_blocks()
    cache = OUT / "state_raw.jsonl"
    done = set()
    if cache.exists():
        done = {json.loads(ln)["date"] for ln in cache.read_text().splitlines()}
    todo = [d for d in sorted(bl) if d not in done]
    calls = [(a, state_data(s)) for _, a, s, _ in STATE_CALLS]
    t0 = time.time()
    for k in range(0, len(todo), 10):
        part = todo[k:k + 10]
        res = post("cf", [eth_call(R.MULTICALL3, R.enc_aggregate3(calls), bl[d], i) for i, d in enumerate(part)],
                   "state")
        with open(cache, "a") as f:
            for d, r in zip(part, res):
                f.write(json.dumps({"date": d, "block": bl[d], "result": r.get("result"), "error": r.get("error")})
                        + "\n")
        if time.time() - t0 > budget:
            print("state: budget reached; rerun to resume")
            return False
    with open(OUT / "state_daily.csv", "w") as f:
        w = csv.writer(f)
        w.writerow(["date", "block"] + [n for n, *_ in STATE_CALLS])
        for ln in sorted(cache.read_text().splitlines()):
            r = json.loads(ln)
            dec = R.dec_aggregate3(r["result"]) if r.get("result") else [(False, "0x")] * len(STATE_CALLS)
            w.writerow([r["date"], r["block"]] + [dec_state(kind, ok, ret)
                                                  for (_, _, _, kind), (ok, ret) in zip(STATE_CALLS, dec)])
    print("state ok", len(bl), "days")
    return True


def transitions(budget: float):
    """Each change of a STATE_CALLS series between consecutive daily blocks, located to its exact block by
    eth_call bisection (first block showing the new value), with that block's timestamp -> state_transitions.csv."""
    rows = list(csv.DictReader(open(OUT / "state_daily.csv")))
    spec = {n: (a, s, kind) for n, a, s, kind in STATE_CALLS}
    jobs = []
    for n in spec:
        if n in COUNTERS:
            continue
        for r0, r1 in zip(rows, rows[1:]):
            if r0[n] != r1[n]:
                jobs.append({"series": n, "d0": r0["date"], "d1": r1["date"], "lo": int(r0["block"]),
                             "hi": int(r1["block"]), "v0": r0[n], "v1": r1[n]})
    # bisection on the predicate value(block) == v0 (lo keeps v0, hi shows the new value)
    while any(j["hi"] - j["lo"] > 1 for j in jobs):
        act = [j for j in jobs if j["hi"] - j["lo"] > 1]
        for s in range(0, len(act), 10):
            part = act[s:s + 10]
            res = post("cf", [eth_call(spec[j["series"]][0], state_data(spec[j["series"]][1]),
                                       (j["lo"] + j["hi"]) // 2, i) for i, j in enumerate(part)], "transitions")
            for j, r in zip(part, res):
                m = (j["lo"] + j["hi"]) // 2
                ret = r.get("result") or "0x"
                v = dec_state(spec[j["series"]][2], "result" in r, ret)
                if str(v) == j["v0"]:
                    j["lo"] = m
                else:
                    j["hi"] = m
    blocks = sorted({j["hi"] for j in jobs})
    ts = {}
    for s in range(0, len(blocks), 10):
        part = blocks[s:s + 10]
        res = post("cf", [{"jsonrpc": "2.0", "id": i, "method": "eth_getBlockByNumber", "params": [hex(b), False]}
                          for i, b in enumerate(part)], "transitions")
        for b, r in zip(part, res):
            t = int(r["result"]["timestamp"], 16)
            if t >= CUT_TS:
                raise RuntimeError("block at or after the cut")
            ts[b] = t
    with open(OUT / "state_transitions.csv", "w") as f:
        w = csv.writer(f)
        w.writerow(["series", "contract", "function", "day_before", "day_after", "value_before", "value_after",
                    "first_block_new_value", "utc"])
        for j in jobs:
            a, s, _ = spec[j["series"]]
            w.writerow([j["series"], a, s, j["d0"], j["d1"], j["v0"], j["v1"], j["hi"],
                        dt.datetime.fromtimestamp(ts[j["hi"]], dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")])
    print("transitions", len(jobs))
    return True


RSETH_OFT_ADAPTER = "0x85d456b2dff1fd8245387c0bfb64dfb700e98ef3"   # sender of the 116,500 rsETH drain (block 24,908,285)
DROPS = [("cbETH", "2022-06-22"), ("ezETH", "2024-12-11"), ("ETHx", "2024-08-22"), ("ETHx", "2024-08-01"),
         ("ezETH", "2024-04-14"), ("ezETH", "2024-12-18")]


def events(budget: float):
    """(1) First block of each listed rate decrease (bisection between the two daily blocks on rate below the
    midpoint of the two daily values);
    (2) the rsETH OFT adapter's rsETH balance on every day 2026-04-10..2026-06-10; (3) rsETH Transfer logs into the
    adapter on 2026-05-25 (800-block windows); (4) timestamps of the drain and pause blocks -> events.json."""
    bl = load_blocks()
    days = sorted(bl)
    rates = {(r["date"], r["token"]): int(r["rate_raw"]) for r in csv.DictReader(open(SRC / "rates_all.csv"))
             if r["ok"] == "1"}
    out = {"drops": [], "adapter_balance": [], "adapter_inflows_2026_05_25": []}
    jobs = []
    for n, d in DROPS:
        d0 = days[days.index(d) - 1]
        jobs.append({"token": n, "d0": d0, "d1": d, "lo": bl[d0], "hi": bl[d], "v0": rates[(d0, n)], "v1": rates[(d, n)]})
    while any(j["hi"] - j["lo"] > 1 for j in jobs):
        act = [j for j in jobs if j["hi"] - j["lo"] > 1]
        res = post("cf", [eth_call(TOKENS[j["token"]][1], TOKENS[j["token"]][2], (j["lo"] + j["hi"]) // 2, i)
                          for i, j in enumerate(act)], "events")
        for j, r in zip(act, res):
            m = (j["lo"] + j["hi"]) // 2
            v = R.dec_uint(r["result"]) if r.get("result") and len(r["result"]) >= 66 else None
            # midpoint threshold: ezETH's rate moves every block, so equality with the day-before value is not usable
            if v is not None and v > (j["v0"] + j["v1"]) // 2:
                j["lo"] = m
            else:
                j["hi"] = m
    probe = sorted({j["hi"] for j in jobs} | {j["hi"] - 1 for j in jobs} | {24_908_285, 24_908_516})
    ts = {}
    for s in range(0, len(probe), 10):
        res = post("cf", [{"jsonrpc": "2.0", "id": i, "method": "eth_getBlockByNumber", "params": [hex(b), False]}
                          for i, b in enumerate(probe[s:s + 10])], "events")
        for b, r in zip(probe[s:s + 10], res):
            ts[b] = int(r["result"]["timestamp"], 16)
    res = post("cf", [eth_call(TOKENS[j["token"]][1], TOKENS[j["token"]][2], j["hi"], i) for i, j in enumerate(jobs)],
               "events")
    for j, r in zip(jobs, res):
        v_new = R.dec_uint(r["result"])
        out["drops"].append({"token": j["token"], "day": j["d1"], "first_block_new_rate": j["hi"],
                             "utc": dt.datetime.fromtimestamp(ts[j["hi"]], dt.timezone.utc).isoformat(),
                             "rate_before": j["v0"], "rate_at_block": v_new, "rate_next_day": j["v1"],
                             "change_bp_at_block": round((v_new - j["v0"]) / j["v0"] * 1e4, 3)})
    win = [d for d in days if "2026-04-10" <= d <= "2026-06-10"]
    res = []
    for s in range(0, len(win), 10):
        res += post("cf", [eth_call(TOKENS["rsETH"][0], R.enc_balance_of(RSETH_OFT_ADAPTER), bl[d], i)
                           for i, d in enumerate(win[s:s + 10])], "events")
    out["adapter_balance"] = [{"date": d, "block": bl[d], "rseth": R.dec_uint(r["result"]) / 1e18}
                              for d, r in zip(win, res)]
    T = X.topic("Transfer(address,address,uint256)")
    lo, hi = bl["2026-05-25"], bl["2026-05-26"] - 1
    qs = [(a, min(a + 799, hi)) for a in range(lo, hi + 1, 800)]
    for s in range(0, len(qs), 10):
        res = post("cf", [{"jsonrpc": "2.0", "id": i, "method": "eth_getLogs",
                           "params": [{"address": TOKENS["rsETH"][0], "fromBlock": hex(a), "toBlock": hex(b),
                                       "topics": [T, None, X.topic_addr(RSETH_OFT_ADAPTER)]}]}
                          for i, (a, b) in enumerate(qs[s:s + 10])], "events")
        for r in res:
            for lg in r.get("result", []):
                out["adapter_inflows_2026_05_25"].append({"block": int(lg["blockNumber"], 16),
                                                          "from": "0x" + lg["topics"][1][26:],
                                                          "rseth": int(lg["data"], 16) / 1e18,
                                                          "tx": lg["transactionHash"]})
    out["drain_block"] = {"block": 24_908_285, "utc": dt.datetime.fromtimestamp(ts[24_908_285], dt.timezone.utc)
                          .isoformat(), "rseth": 116500.0, "from": RSETH_OFT_ADAPTER,
                          "tx": "0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222"}
    out["pause_block"] = {"block": 24_908_516, "utc": dt.datetime.fromtimestamp(ts[24_908_516], dt.timezone.utc)
                          .isoformat()}
    json.dump(out, open(OUT / "events.json", "w"), indent=1)
    print("events", json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in out.items()})[:600])
    return True


# static sources: last Wayback capture before 2026-10-01 when one exists, else the live page (only pre-cut facts
# are taken from a live page)
DOCS_EXT = {
    "eigenlayer_withdrawal_delay": "https://docs.eigencloud.xyz/products/eigenlayer/restakers/restaking-guides/testnet/withdrawal-delay",
    "renzo_withdrawals": "https://docs.renzoprotocol.com/docs/product/withdrawals",
    "kelp_withdrawals": "https://kelp.gitbook.io/kelp/rseth-withdrawals",
    "kelp_docs_home": "https://kelp.gitbook.io/kelp",
    "lido_withdrawals_faq": "https://help.lido.fi/en/articles/7858315-how-do-i-unstake-my-steth",
    "rocketpool_staking": "https://docs.rocketpool.net/guides/staking/overview",
    "coinbase_cbeth_faq": "https://help.coinbase.com/en/coinbase/trading-and-funding/staking-and-inflation/cbeth-faq",
    "stader_withdrawal": "https://www.staderlabs.com/docs-v1/Ethereum/withdrawal",
    "stakewise_osETH": "https://docs.stakewise.io/osETH",
    "etherfi_faq": "https://etherfi.gitbook.io/etherfi/getting-started/faq",
    "puffer_withdrawals": "https://docs.puffer.fi/protocol/withdrawals",
    "swell_rsweth_withdrawals": "https://docs.swellnetwork.io/swell-staking/rsweth-liquid-restaking/rsweth-withdrawals",
    "mantle_meth_unstake": "https://docs.mantle.xyz/meth/components/unstaking",
    "credshields_kelp_incident": "https://discover.credshields.com/incident-report-kelp-dao-rseth-bridge-exploit/",
    "cryptobriefing_rseth_recovery": "https://cryptobriefing.com/rseth-recovery-plan-completed/",
    "daotimes_rseth_withdrawals": "https://daotimes.com/kelp-dao-reopens-rseth-withdrawals-after-27-days-of-frozen-funds/",
}


def _get(url: str, timeout: int = 30) -> tuple[int, bytes]:
    try:
        req = urllib.request.Request(url, headers={"user-agent": UA["user-agent"]})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode()


def docs_ext(budget: float):
    (RAW / "docs").mkdir(parents=True, exist_ok=True)
    rows = []
    t0 = time.time()
    for name, url in DOCS_EXT.items():
        if time.time() - t0 > budget:
            break
        cdx = ("https://web.archive.org/cdx/search/cdx?url=" + urllib.parse.quote(url, safe="")
               + "&to=20260930235959&filter=statuscode:200&output=json&limit=-1")
        st, body = _get(cdx)
        time.sleep(1.0)
        cap = None
        try:
            js = json.loads(body)
            if len(js) > 1:
                cap = js[-1][1]
        except ValueError:
            pass
        src = f"https://web.archive.org/web/{cap}id_/{url}" if cap else url
        st, body = _get(src)
        time.sleep(1.0)
        f = RAW / "docs" / f"{name}.gz"
        with gzip.open(f, "wb") as g:
            g.write(body)
        rows.append({"name": name, "url": url, "fetched_from": src, "wayback_capture": cap or "",
                     "utc": now(), "status": st, "bytes": len(body), "sha256": sha(body),
                     "raw": str(f.relative_to(OUT))})
        with open(OUT / "manifest.jsonl", "a") as m:
            m.write(json.dumps({"utc": rows[-1]["utc"], "host": src.split("/")[2], "step": "docs_ext", "status": st,
                                "bytes": len(body), "sha256": rows[-1]["sha256"], "raw": rows[-1]["raw"]}) + "\n")
        print(name, st, cap, len(body), flush=True)
    with open(OUT / "docs_index_ext.csv", "w") as fo:
        w = csv.DictWriter(fo, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return True


# ---------------- redemption_paths_verified.csv ----------------
VERIFIED_COLS = ["token", "item", "start", "end", "value", "outcome", "permanent_haircut", "verification",
                 "source_url", "source_utc", "source_sha256", "change", "note"]


def paths_verified(budget: float):
    """Rebuild REDEEMDATA's redemption_paths.csv from primary evidence: contract state on every daily block and
    its exact transition blocks (state_daily.csv, state_transitions.csv), event blocks (events.json), Fluid's error
    list and fetched docs (docs_index_ext.csv, Wayback captures before 2026-10-01 where they exist). A fact without
    primary evidence is 'unverified'; the lane treats such token-days as not redeemable."""
    tr = list(csv.DictReader(open(OUT / "state_transitions.csv")))
    daily = list(csv.DictReader(open(OUT / "state_daily.csv")))
    ev = json.load(open(OUT / "events.json"))
    docs = {r["name"]: r for r in csv.DictReader(open(OUT / "docs_index_ext.csv"))}
    docs0 = {r["name"]: r for r in csv.DictReader(open(SRC / "docs_index.csv"))}
    h = {f: sha((OUT / f).read_bytes()) for f in ("state_transitions.csv", "state_daily.csv", "events.json")}
    fluid_err = RAW / "docs/fluid_contracts_protocols_dex_errorTypes.sol"
    rows = []

    def t(series, after, k=0):
        x = [r for r in tr if r["series"] == series and r["value_after"] == after][k]
        return x["utc"], (f"eth_call {HOSTS['cf']['url']} {x['contract']}.{x['function']} first block "
                          f"{x['first_block_new_value']} (state_transitions.csv)")

    def first_above(series):
        vals = [(r["date"], r[series]) for r in daily if r[series] != ""]
        v0 = vals[0][1]
        return next((d for d, v in vals if v != v0), None), v0

    def add(token, item, start, end, value, verification, src, change, note="", outcome="", haircut=""):
        url, utc, hs = src
        rows.append(dict(zip(VERIFIED_COLS, [token, item, start, end, value, outcome, haircut, verification, url, utc,
                                             hs, change, note])))

    def onchain(series, after, k=0, file="state_transitions.csv"):
        utc, url = t(series, after, k)
        return url, utc, h[file]

    def doc(name):
        d = docs[name]
        return d["fetched_from"], d["utc"] + (f" (capture {d['wayback_capture']})" if d["wayback_capture"] else
                                               " (live page)"), d["sha256"]

    def doc0(name):
        d = docs0[name]
        return d["url"], d["utc"] + " (REDEEMDATA fetch)", d["sha256"]

    daily_src = lambda s: (f"eth_call {HOSTS['cf']['url']} on every daily block, series {s} (state_daily.csv)",  # noqa
                           "daily blocks 2022-05-01..2026-09-30", h["state_daily.csv"])
    none_src = ("", "", "")
    # ---- Lido ----
    u, s, x = onchain("lido_wq_isPaused", "0")
    for tok in ("stETH", "wstETH"):
        add(tok, "withdrawals_enabled", s[:19], "", "Lido WithdrawalQueueERC721 0x889e...F9B1 isPaused() = false "
            "(request, then claim when finalized)" + ("; wstETH unwraps to stETH first" if tok == "wstETH" else ""),
            "verified_onchain", (u, s, x), "changed: exact block; the 2023-05-15 00:00 block is before it, so the "
            "first redeemable daily block is 2023-05-16", "first request ids on 2023-05-16: 53 (getLastRequestId)")
        add(tok, "pause", "", "", "isPaused() false on every daily block 2023-05-16..2026-09-30; stETH isStopped() "
            "false on every daily block", "verified_onchain", daily_src("lido_wq_isPaused"), "new",
            "daily resolution: a pause shorter than a day between two 00:00 blocks would not show")
    add("stETH", "wait", "2024-04-19", "", "stated 1-5 days under normal circumstances", "verified_doc",
        doc("lido_withdrawals_faq"), "new: stated wait from Lido's help center (article dated 2024-04-19)",
        "REDEEMDATA's measured exit_wait proxy (WAITPRICE) stays the measured series")
    add("stETH", "fees_minimums", "2023-05-15", "", "min 100 wei and max 1000 stETH per request (doc wording: 1000 eth)", "verified_doc",
        doc0("lido_withdrawal_queue"), "unchanged", "REDEEMDATA doc fetch, re-read here")
    add("stETH", "impairment", "2022-06-01", "2023-05-15", "market discount before withdrawals existed", "unverified",
        none_src, "unverified: no primary source fetched for the episode; on-chain: no withdrawal path before "
        "2023-05-15T15:15:59Z and no share-rate decrease (REDEEMDATA rates_all.csv)", outcome="parity after "
        "withdrawals (not verified)", haircut="no (rate series)")
    add("stETH", "impairment", "2023-10-11", "2023-10-11", "20 validators of one node operator slashed",
        "unverified", none_src, "unverified: no primary source fetched; the share rate shows no decrease that day",
        haircut="no (rate series)")
    # ---- Rocket Pool ----
    zero = [r["date"] for r in daily if r["reth_totalCollateral"] == "0"]
    add("rETH", "withdrawals_enabled", "2022-05-01", "", "rETH burn() against getTotalCollateral() (rETH contract "
        "balance plus excess deposit pool); no queue", "verified_onchain", daily_src("reth_totalCollateral"),
        "changed: the 2021-11-09 start is before this dataset; burn capacity is now a daily series",
        f"getTotalCollateral() = 0 on {len(zero)} daily blocks ({zero[0]}..{zero[-1]}): not redeemable those days; "
        "on other days only up to that amount")
    add("rETH", "wait", "", "", "none when collateral is available; no queue otherwise", "verified_onchain",
        daily_src("reth_totalCollateral"), "changed: source is the on-chain collateral series")
    add("rETH", "fees_minimums", "", "", "no burn fee (0.05% deposit fee on mint only)", "unverified",
        doc("rocketpool_staking"), "unverified: Wayback capture fetched (5,326 bytes, a shell page) but the fee is "
        "not in it")
    # ---- Coinbase ----
    add("cbETH", "withdrawals_enabled", "", "", "custodial only (unwrap and unstake through a Coinbase account); no "
        "on-chain redemption function", "unverified", doc("coinbase_cbeth_faq"), "unverified: Coinbase FAQ "
        "returned HTTP 403", "the lane treats cbETH as not redeemable; paused() false on every daily block")
    add("cbETH", "wait", "", "", "Ethereum exit queue plus Coinbase processing", "unverified",
        doc("coinbase_cbeth_faq"), "unverified: HTTP 403")
    # ---- Stader ----
    u, s, x = onchain("stader_uwm_paused", "0")
    d1, _ = first_above("stader_uwm_nextRequestId")
    add("ETHx", "withdrawals_enabled", s[:19], "", "Stader UserWithdrawManager 0x9F04...93A7 (request, then "
        "claim); address from StaderStakePoolsManager.staderConfig().getUserWithdrawManager()", "verified_onchain",
        (u, s, x), f"changed: 2023-07-10 (memory) -> contract live and unpaused {s[:10]}; first request on the "
        f"{d1} daily block (nextRequestId)")
    add("ETHx", "pause", "", "", "paused() false on every daily block after deployment (UserWithdrawManager and "
        "StaderStakePoolsManager)", "verified_onchain", daily_src("stader_uwm_paused"), "new")
    add("ETHx", "wait", "", "", "stated 3-10 days", "unverified", doc("stader_withdrawal"),
        "unverified: Stader docs page returned 404")
    # ---- StakeWise ----
    add("osETH", "withdrawals_enabled", "", "", "StakeWise V3: a minter burns osETH and exits its vault; no "
        "redemption path for other holders checked", "unverified", doc("stakewise_osETH"),
        "unverified: StakeWise docs page returned 404; no withdrawal contract state read",
        "the lane treats osETH as not redeemable")
    # ---- ether.fi ----
    d1, _ = first_above("etherfi_wrnft_nextRequestId")
    u, s, x = onchain("etherfi_lp_paused", "0")
    add("weETH", "withdrawals_enabled", s[:19], "", "unwrap to eETH, then LiquidityPool 0x3088...F216 request "
        "through WithdrawRequestNFT 0x7d57...4E2c (request, then claim)", "verified_onchain", (u, s, x),
        f"changed: 2024-01-01 (memory) -> LiquidityPool unpaused {s[:19]}; first request on the {d1} daily block "
        "(WithdrawRequestNFT.nextRequestId)", "LiquidityPool was deployed paused 2023-11-09T22:40:35Z")
    add("weETH", "pause", "", "", "LiquidityPool paused() false on every daily block after 2023-11-10; "
        "WithdrawRequestNFT paused() readable from 2025-03-26 and false on every daily block", "verified_onchain",
        daily_src("etherfi_lp_paused"), "new")
    add("weETH", "wait", "", "", "not stated in the FAQ capture", "unverified", doc("etherfi_faq"),
        "unchanged: still unverified (Wayback capture 2026-08-15 fetched; no wait found)")
    add("weETH", "instant_option", "", "", "instant redemption against the liquidity pool for a fee", "unverified",
        doc("etherfi_faq"), "unverified: not checked in the capture")
    # ---- Renzo ----
    u, s, x = onchain("renzo_wq_paused", "0")
    add("ezETH", "withdrawals_enabled", s[:19], "", "Renzo WithdrawQueue 0x5efc...8918 (restakeManager() equals the "
        "rate provider's), request then claim after the cooldown", "verified_onchain", (u, s, x),
        "changed: 2024-07-08 (memory) -> unpaused 2024-06-11T13:39:59Z", "deployed paused 2024-06-08T12:55:47Z")
    for k, (after, lab) in enumerate((("86400", "1 day"), ("259200", "3 days"), ("604800", "7 days"),
                                      ("1209600", "14 days"))):
        u, s, x = onchain("renzo_wq_coolDownPeriod_s", after)
        nxt = [r for r in tr if r["series"] == "renzo_wq_coolDownPeriod_s"]
        end = nxt[k + 1]["utc"][:19] if k + 1 < len(nxt) else ""
        add("ezETH", "wait", s[:19], end, f"WithdrawQueue coolDownPeriod() = {lab}; plus EigenLayer escrow when the "
            "buffer cannot pay", "verified_onchain", (u, s, x),
            "changed: 'stated 7-15 days' (memory) -> on-chain cooldown series" if k == 0 else "new")
    add("ezETH", "wait_doc", "2025-04-26", "", "docs: cooldown currently 3 days, to rise to at least 7 days before "
        "EigenLayer slashing; withdrawal buffer 10,000 ETH", "verified_doc", doc("renzo_withdrawals"),
        "new: Wayback capture 2025-04-26 agrees with the on-chain 3-day cooldown")
    add("ezETH", "impairment", "2024-04-24", "2024-04-25", "market crash before withdrawals existed",
        "verified_onchain", onchain("renzo_wq_paused", "1"), "changed: 'no redemption path' now verified (the "
        "WithdrawQueue did not exist before 2024-06-08); the crash itself stays sourced to WAITPRICE (repo)",
        outcome="rate unchanged (REDEEMDATA rates_all.csv)", haircut="no")
    add("ezETH", "pause", "", "", "WithdrawQueue paused() false on every daily block after 2024-06-11; "
        "RestakeManager paused() false on every daily block", "verified_onchain", daily_src("renzo_wq_paused"), "new")
    # ---- Kelp ----
    u, s, x = onchain("kelp_wm_paused", "0", 0)
    d1, _ = first_above("kelp_wm_nextUnusedNonce_eth")
    add("rsETH", "withdrawals_enabled", s[:19], "", "Kelp LRTWithdrawalManager 0x62De...ec16 (from LRTOracle."
        "lrtConfig().getContract(LRT_WITHDRAW_MANAGER)), request then claim", "verified_onchain", (u, s, x),
        f"changed: 2024-07-01 (memory) -> unpaused {s[:19]}; first ETH request on the {d1} daily block "
        "(nextUnusedNonce(ETH))", "deployed paused 2024-04-25T06:03:11Z")
    kd = [r for r in tr if r["series"] == "kelp_wm_withdrawalDelayBlocks"]
    for k, r in enumerate(kd):
        end = kd[k + 1]["utc"][:19] if k + 1 < len(kd) else ""
        b = int(r["value_after"])
        add("rsETH", "wait", r["utc"][:19], end, f"LRTWithdrawalManager withdrawalDelayBlocks() = {b} blocks "
            f"(about {b * 12 / 86400:.2f} days); plus Kelp's unlock of the queue and the EigenLayer escrow when "
            "assets are unstaked", "verified_onchain", (f"eth_call {HOSTS['cf']['url']} {r['contract']}."
            f"{r['function']} first block {r['first_block_new_value']} (state_transitions.csv)", r["utc"],
                                                        h["state_transitions.csv"]),
            "changed: 'stated 7-10 days' (memory) -> on-chain delay series" if k == 0 else "new",
            "the operator unlock step is not measured")
    add("rsETH", "pause", "2025-04-30T07:51:59", "2025-05-01T07:48:59", "LRTWithdrawalManager and LRTDepositPool "
        "paused", "verified_onchain", onchain("kelp_wm_paused", "1", 1), "new: cause not documented here",
        outcome="unpaused after 24 hours")
    e = ev["drain_block"]
    add("rsETH", "impairment", e["utc"][:19], "2026-05-25", "bridge exploit: 116,500 rsETH sent out of the LayerZero "
        f"OFT adapter {RSETH_OFT_ADAPTER} at block {e['block']} (tx {e['tx'][:12]}...); about 18% of the "
        "~630,000 supply (CredShields)", "verified_onchain",
        (f"eth_getLogs {HOSTS['cf']['url']} rsETH Transfer from the adapter (events.json; manifest step rseth_drain)",
         e["utc"], h["events.json"]), "changed: start time and amount verified on-chain; timeline matches the "
        "CredShields report (17:35 UTC drain, 18:21 pauseAll)", outcome="backing restored by refills of the "
        "adapter; final 20,373.72 rsETH on 2026-05-25", haircut="no visible L1 rate change (rsETHPrice); full "
        "backing not computed here")
    add("rsETH", "incident_report", "2026-04-18T17:35", "", "drain 17:35 UTC; pauseAll 18:21 UTC; two follow-up "
        "drains (~40,000 rsETH each) reverted at 18:26 and 18:28", "verified_doc", doc("credshields_kelp_incident"),
        "new: Wayback capture 2026-05-15 of the CredShields incident report")
    u1, s1, x1 = onchain("rseth_paused", "1")
    u2, s2, x2 = onchain("kelp_wm_paused", "0", 2)
    add("rsETH", "pause", s1[:19], s2[:19], "rsETH token, LRTWithdrawalManager and LRTDepositPool paused at block "
        "24,908,516 (46 minutes after the drain); rsETH token unpaused 2026-05-14T17:18:11Z, withdrawals "
        "2026-05-14T17:18:47Z, deposits 2026-05-15T14:44:59Z", "verified_onchain", (u2, s2, x2), "new: "
        "not redeemable on the 2026-04-19..2026-05-14 daily blocks (26 days)", outcome="withdrawals reopened "
        "2026-05-14T17:18:47Z")
    inflow = ev["adapter_inflows_2026_05_25"][0]
    add("rsETH", "backing_restored", "2026-05-25", "", f"final {inflow['rseth']:.4f} rsETH sent to the OFT "
        f"adapter at block {inflow['block']} (tx {inflow['tx'][:12]}...)", "verified_onchain",
        (f"eth_getLogs {HOSTS['cf']['url']} rsETH Transfer to the adapter, 2026-05-25 (events.json)", "2026-05-25",
         h["events.json"]), "changed: date verified on-chain; matches the 20,373.72 rsETH final tranche reported "
        "by Kelp (cryptobriefing, live page)", "adapter balance: 116,718.74 (2026-04-18 00:00), 40,373.72 "
        "(04-19), 0 (05-01), 105,212.96 (05-26); the '100% backing' claim is not computed here")
    add("rsETH", "recovery_report", "2026-05-25", "", "Kelp: final 20,373.72 rsETH to the OFT adapter; mints, "
        "redemptions and rewards normal since the unpause", "verified_doc", doc("cryptobriefing_rseth_recovery"),
        "new: press report (live page; only pre-cut facts used)")
    add("rsETH", "dex_pause", "2026-04-19", "2026-05-25", "Fluid rsETH/ETH DEX 0x2760...8452 reverts every quote "
        "with FluidDexError(51043) = DexT1__SwapAndArbitragePaused", "verified_onchain",
        ("Fluid errorTypes.sol, https://raw.githubusercontent.com/Instadapp/fluid-contracts-public/main/contracts/"
         "protocols/dex/errorTypes.sol line 104; quotes in quotes_ext_raw.jsonl", "2026-12-24T23:49:20Z (fetch)",
         sha(fluid_err.read_bytes())), "new: venue pause decoded", "Panic(0x4e487b71) on 6 days to early June "
        "not decoded")
    # ---- Puffer ----
    u, s, x = onchain("pufeth_exitFeeBps", "100")
    u0, s0, x0 = onchain("pufeth_exitFeeBps", "0", 1)
    add("pufETH", "withdrawals_enabled", "", "", "PufferVault ERC-4626 withdraw/redeem with an exit fee and a daily "
        "limit", "unverified", doc("puffer_withdrawals"), "unverified: Puffer docs page returned 404; the "
        "on-chain enable date is not established (getExitFeeBasisPoints() exists from 2024-05-07)",
        "the lane treats pufETH as not redeemable")
    add("pufETH", "fees_minimums", s[:19], s0[:19], "exit fee 100 bp (getExitFeeBasisPoints())",
        "verified_onchain", (u, s, x), "new", "0 bp before 2024-10-14 and from 2025-08-22T03:13:47Z")
    # ---- Swell ----
    u, s, x = onchain("swell_acm_withdrawalsPaused", "0")
    add("rswETH", "withdrawals_enabled", s[:19], "", "Swell AccessControlManager 0x7965...333F (from "
        "rswETH.AccessControlManager()) withdrawalsPaused() = false", "verified_onchain", (u, s, x),
        "changed: 2024-04-01 (memory) -> withdrawals unpaused 2024-07-24T02:35:59Z",
        "withdrawals paused from deployment (2024-01-26T03:40:59Z); request through the exit NFT not read")
    add("rswETH", "wait", "", "", "not stated", "unverified", doc("swell_rsweth_withdrawals"),
        "unverified: Swell docs page returned 404")
    # ---- Mantle ----
    u, s, x = onchain("mantle_unstake_paused", "0", 0)
    d1, _ = first_above("mantle_urm_nextRequestId")
    add("mETH", "withdrawals_enabled", s[:19], "", "Mantle Staking unstakeRequest then claim (Pauser "
        "isUnstakeRequestsAndClaimsPaused() = false)", "verified_onchain", (u, s, x),
        f"changed: 2023-12-04 (memory) -> live and unpaused {s[:19]}; first request on the {d1} daily block")
    for k in range(3):
        u1, s1, x1 = onchain("mantle_unstake_paused", "1", k)
        u2, s2, x2 = onchain("mantle_unstake_paused", "0", k + 1)
        add("mETH", "pause", s1[:19], s2[:19], "unstake requests and claims paused", "verified_onchain",
            (u1, s1, x1), "new" + (": during the rsETH crisis" if k == 2 else ": cause not documented here"))
    mb = [r for r in tr if r["series"] == "mantle_urm_blocksToFinalize"]
    for k, r in enumerate(mb):
        add("mETH", "wait", r["utc"][:19], mb[k + 1]["utc"][:19] if k + 1 < len(mb) else "",
            f"numberOfBlocksToFinalize() = {r['value_after']} blocks after the request is funded; plus the "
            "Ethereum exit queue", "verified_onchain", (f"eth_call {HOSTS['cf']['url']} {r['contract']}."
            f"{r['function']} first block {r['first_block_new_value']} (state_transitions.csv)", r["utc"],
                                                        h["state_transitions.csv"]),
            "changed: 'stated 12 hours to 40+ days' (memory) -> on-chain finalization lag" if k == 0 else "new")
    # ---- EigenLayer ----
    u, s, x = onchain("eigen_sm_withdrawalDelayBlocks", "50400", 0)
    add("EigenLayer", "escrow", s[:19], "2024-04-08T16:35:59", "M1 StrategyManager withdrawalDelayBlocks() = "
        "50,400 blocks (7 days)", "verified_onchain", (u, s, x), "new", "10 blocks between 2023-06-13T19:56:23Z "
        "and 2023-06-14T18:53:47Z")
    u, s, x = onchain("eigen_dm_minWithdrawalDelayBlocks", "50400")
    add("EigenLayer", "escrow", s[:19], "2025-04-17T22:30:11", "DelegationManager minWithdrawalDelayBlocks() = "
        "50,400 blocks (7 days); DelegationManager unpaused at the same block (M2)", "verified_onchain", (u, s, x),
        "changed: 2024-04-09 (memory) -> exact block 19,612,172")
    u, s, x = onchain("eigen_dm_minWithdrawalDelayBlocks", "100800")
    add("EigenLayer", "escrow", s[:19], "", "minWithdrawalDelayBlocks() = 100,800 blocks (14 days), the slashing "
        "upgrade", "verified_onchain", (u, s, x), "changed: '14 days after the slashing upgrade' now dated")
    add("EigenLayer", "pause", "", "", "StrategyManager paused() bitmap = 1 (only bit 0 set) 2023-08-22..12-18, "
        "2024-01-03..02-05, 2024-02-09..04-16; no other bit set at a daily block", "verified_onchain",
        daily_src("eigen_sm_paused_bitmap"), "new", "bit 0 is PAUSED_DEPOSITS in EigenLayer's StrategyManager "
        "source (from memory; source not fetched), so these were deposit pauses")
    # ---- rate decreases ----
    for d in ev["drops"]:
        add(d["token"], "rate_decrease", d["utc"][:19], "", f"rate function moved {d['change_bp_at_block']} bp at "
            f"block {d['first_block_new_rate']} (day {d['day']})", "verified_onchain",
            (f"eth_call {HOSTS['cf']['url']} rate function bisection (events.json)", d["utc"], h["events.json"]),
            "new: no documented event found", "cbETH: oracle-set rate, before the first quoted cbETH day "
            "(2022-09-01)" if d["token"] == "cbETH" else "")
    with open(OUT / "redemption_paths_verified.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=VERIFIED_COLS)
        w.writeheader()
        w.writerows(rows)
    print("redemption_paths_verified.csv", len(rows), "rows;",
          {v: sum(r["verification"] == v for r in rows) for v in ("verified_onchain", "verified_doc", "unverified")})
    return True


STEPS = {"logs": logs, "discover": discover, "fluid": fluid, "wrappers": bal3_wrappers, "rank": rank,
         "quotes": quotes, "xcheck": xcheck, "retry": retry, "coverage": coverage, "checks": checks,
         "state": state, "transitions": transitions, "events": events, "docs_ext": docs_ext,
         "verified": paths_verified}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=list(STEPS))
    ap.add_argument("--budget", type=float, default=780)
    ap.add_argument("--host", choices=list(HOSTS), default=None)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    ok = STEPS[a.step](a.budget, **({"host": a.host} if a.host else {}))
    print("ok" if ok else "partial")
    sys.exit(0 if ok else 3)
