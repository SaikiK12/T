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


STEPS = {"logs": logs, "discover": discover, "fluid": fluid, "wrappers": bal3_wrappers, "rank": rank,
         "quotes": quotes, "xcheck": xcheck, "retry": retry, "coverage": coverage, "checks": checks}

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
