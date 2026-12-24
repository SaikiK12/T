"""DYN2V1 (2026-12-24): GMX v1 Arbitrum position events from the public Arbitrum RPC, bounded before 2023-08-01.

Writes data/gmxv1_20261224 (new folder). Every request is a JSON-RPC POST to the keyless public endpoint
https://arb1.arbitrum.io/rpc (no credentials), throttled to at most 2 requests a second (one host), backing off on
HTTP 429; every response is sha256-hashed in manifest.jsonl with its parameters and stored gzipped under raw/.
Every block requested is before END_S = 2023-08-01T00:00:00Z (the `bounds` step finds the first block at or after it;
nothing at or after that block is ever requested). The fetch is resumable: rerun the same command.

  python scripts/gmxv1_fetch.py source       # Vault.sol from gmx-io/gmx-contracts (static source, hashed)
  python scripts/gmxv1_fetch.py bounds       # first blocks at/after 2021-08-01 and 2023-08-01 00:00Z (binary search)
  python scripts/gmxv1_fetch.py probe        # one unfiltered page (blocks 10,000,000..10,019,999): topic check
  python scripts/gmxv1_fetch.py logs [SEC]   # position-event pages, adaptive ranges, resumable (SEC: time budget)
  python scripts/gmxv1_fetch.py tsgrid [SEC] # sparse eth_getBlockByNumber grid for timestamp interpolation
  python scripts/gmxv1_fetch.py tssample     # exact timestamps of 120 random event blocks (interpolation check)
  python scripts/gmxv1_fetch.py receipts     # 20 random position changes: eth_getTransactionReceipt
  python scripts/gmxv1_fetch.py klines       # Binance USD-M 1h monthly zips 2021-08..2023-07, LINKUSDT and UNIUSDT
  python scripts/gmxv1_fetch.py boundaries [SEC]  # exact first block of every week boundary (resumable)
"""
import fcntl
import gzip
import hashlib
import json
import random
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import gmxv1 as g1  # noqa: E402

OUT = ROOT / "data" / "gmxv1_20261224"
RAW = OUT / "raw"
MANIFEST = OUT / "manifest.jsonl"
RPC = "https://arb1.arbitrum.io/rpc"
VAULT_SOL = "https://raw.githubusercontent.com/gmx-io/gmx-contracts/master/contracts/core/Vault.sol"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
START_S = 1627776000            # 2021-08-01T00:00:00Z (a month before GMX v1's Arbitrum launch, 2021-08-31)
END_S = 1690848000              # 2023-08-01T00:00:00Z: nothing at or after this block is requested
CUT_S = 1790812800              # 2026-10-01T00:00:00Z (lab cut; END_S is far before it)
NITRO_BLOCK = 22207818          # first Nitro block (Arbitrum docs); used only to space the timestamp grid
MIN_GAP_S = 0.55
SPAN0, SPAN_MAX = 20_000, 100_000   # the public RPC answers "only 100000 are allowed" above 100,000 blocks
GROW_BELOW, SHRINK_ABOVE = 3_000, 9_000
DISK_FLOOR = 2.5e9
SEED = 20261224
BOARD = Path("/projects/sandbox/campaign/BOARD.md")
assert END_S < CUT_S

_last = [0.0]
_id = [0]


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def disk_ok():
    free = shutil.disk_usage(str(ROOT)).free
    if free < DISK_FLOOR:
        with open(BOARD, "a") as f:
            f.write(f"{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')} DYN2V1 BLOCK disk free "
                    f"{free / 1e9:.2f} GB < 2.5 GB: GMX v1 fetch stopped (resume: scripts/gmxv1_fetch.py)\n")
        print(f"DISK FLOOR: free {free / 1e9:.2f} GB", flush=True)
        return False
    return True


def _throttle():
    """At most one request per MIN_GAP_S to the host across every process of this script (flock on a shared file)."""
    lock = OUT / ".throttle"
    with open(lock, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        txt = f.read().strip()
        last = float(txt) if txt else 0.0
        wait = last + MIN_GAP_S - time.time()
        if wait > 0:
            time.sleep(wait)
        f.seek(0)
        f.truncate()
        f.write(repr(time.time()))
        f.flush()
        fcntl.flock(f, fcntl.LOCK_UN)


def _log(rec):
    with open(MANIFEST, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(rec, sort_keys=True) + "\n")
        f.flush()
        fcntl.flock(f, fcntl.LOCK_UN)


def rpc(method, params, key, tries=6, timeout=120):
    """One logged JSON-RPC call. Returns (result, None) or (None, error string) for a JSON-RPC/size error that the
    caller should handle (e.g. by halving a range). Reads raw/<key>.json.gz when it exists."""
    path = RAW / (key + ".json.gz")
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))["result"], None
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(tries):
        _throttle()
        _id[0] += 1
        body = {"jsonrpc": "2.0", "id": _id[0], "method": method, "params": params}
        t0 = utc_now()
        try:
            r = requests.post(RPC, json=body, timeout=timeout, headers={"User-Agent": UA})
            data, status = r.content, r.status_code
        except requests.RequestException as exc:
            _log({"key": key, "method": method, "params": params, "utc": t0, "status": None,
                  "error": type(exc).__name__})
            print(f"  {key}: {type(exc).__name__}, retry {attempt + 1}", flush=True)
            if isinstance(exc, requests.Timeout):
                return None, "timeout"
            time.sleep(5 * (attempt + 1))
            continue
        rec = {"key": key, "method": method, "params": params, "utc": t0, "status": status, "bytes": len(data),
               "sha256": hashlib.sha256(data).hexdigest(), "file": None}
        if status == 429:
            rec["error"] = "HTTP 429"
            _log(rec)
            print(f"  {key}: HTTP 429, back off", flush=True)
            time.sleep(15 * (attempt + 1))
            continue
        try:
            d = json.loads(data)
        except ValueError:
            d = None
        if status == 200 and isinstance(d, dict) and "result" in d:
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_bytes(gzip.compress(data, mtime=0))
            rec["file"] = str(path.relative_to(OUT))
            if method == "eth_getLogs":
                rec["n_logs"] = len(d["result"])
            _log(rec)
            tmp.rename(path)                # a page file exists only once its manifest line is written
            return d["result"], None
        err = (d or {}).get("error") if isinstance(d, dict) else None
        rec["error"] = json.dumps(err)[:300] if err else data[:300].decode("utf-8", "replace")
        _log(rec)
        if status in (502, 503, 504) and not err:
            time.sleep(10 * (attempt + 1))
            continue
        return None, rec["error"]
    raise RuntimeError(f"{key}: gave up after {tries} tries")


def block_ts(n):
    res, err = rpc("eth_getBlockByNumber", [hex(n), False], f"blocks/b{n}")
    if err:
        raise RuntimeError(f"block {n}: {err}")
    return None if res is None else int(res["timestamp"], 16)


def first_block_at(ts, lo, hi):
    """Smallest block n in [lo, hi] with timestamp >= ts (block hi must satisfy it)."""
    while lo < hi:
        mid = (lo + hi) // 2
        if block_ts(mid) >= ts:
            hi = mid
        else:
            lo = mid + 1
    return lo


def cmd_source():
    t0 = utc_now()
    r = requests.get(VAULT_SOL, timeout=60, headers={"User-Agent": UA})
    data = r.content
    (OUT / "source").mkdir(parents=True, exist_ok=True)
    (OUT / "source" / "Vault.sol").write_bytes(data)
    _log({"key": "source/Vault.sol", "method": "GET", "url": VAULT_SOL, "utc": t0, "status": r.status_code,
          "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "file": "source/Vault.sol"})
    ev = g1.parse_events(data.decode())
    print(json.dumps({n: g1.topic0(g1.canonical(n, ev[n])) for n in g1.POSITION_EVENTS}, indent=1))


def cmd_bounds():
    head = int(rpc("eth_blockNumber", [], "bounds/head")[0], 16)
    assert block_ts(head) > END_S
    end_block = first_block_at(END_S, 1, head)
    assert block_ts(end_block) >= END_S > block_ts(end_block - 1)
    start_block = first_block_at(START_S, 1, end_block)
    out = {"start_s": START_S, "end_s": END_S, "start_block": start_block, "end_block": end_block,
           "last_block": end_block - 1, "ts_end_block": block_ts(end_block), "ts_last_block": block_ts(end_block - 1),
           "ts_start_block": block_ts(start_block)}
    (OUT / "bounds.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


def bounds():
    b = json.loads((OUT / "bounds.json").read_text())
    assert b["ts_last_block"] < END_S <= b["ts_end_block"]
    return b


SOURCES = ("Vault_65e62b62aade.sol", "Vault.sol")   # deployed version (2021-09-22 commit) first, then master


def topic_maps():
    """topic0 -> (name, fields) of the position events of both Vault.sol versions (the deployed contract emits the
    7-field UpdatePosition of commit 65e62b62aade; master's 8-field one, with markPrice, is kept in the filter so
    that its absence is observed, not assumed)."""
    tm = {}
    for s in SOURCES:
        ev = g1.parse_events((OUT / "source" / s).read_text())
        for n in g1.POSITION_EVENTS:
            tm.setdefault(g1.topic0(g1.canonical(n, ev[n])), (n, ev[n]))
    return tm


def topics():
    return sorted(topic_maps())


def cmd_probe():
    res, err = rpc("eth_getLogs", [{"address": g1.VAULT, "fromBlock": hex(10_000_000), "toBlock": hex(10_019_999)}],
                   "probe/logs_10000000_10019999")
    ev = g1.parse_events((OUT / "source" / SOURCES[0]).read_text())
    tm = g1.topic_map(ev)
    seen = {}
    for lg in res:
        seen[lg["topics"][0]] = seen.get(lg["topics"][0], 0) + 1
    print(json.dumps({"logs": len(res), "distinct_topic0": len(seen),
                      "named": {tm[t][0] if t in tm else t: n for t, n in sorted(seen.items(), key=lambda x: -x[1])},
                      "unmatched": [t for t in seen if t not in tm]}, indent=1))


def done_pages():
    """Successful log pages from the manifest: sorted [(from, to, n_logs, file)]."""
    pages = []
    if MANIFEST.exists():
        for line in MANIFEST.read_text().splitlines():
            r = json.loads(line)
            if (r.get("method") == "eth_getLogs" and r.get("file") and r["key"].startswith("logs/")
                    and (OUT / r["file"]).exists()):
                p = r["params"][0]
                pages.append((int(p["fromBlock"], 16), int(p["toBlock"], 16), r["n_logs"], r["file"]))
    return sorted(set(pages))


def cmd_logs(seconds="840"):
    t_stop = time.time() + float(seconds)
    b = bounds()
    tp = topics()
    pages = done_pages()
    cur = b["start_block"]
    for f, t, _, _ in pages:
        assert f == cur, ("gap or overlap in pages", f, cur)
        cur = t + 1
    span = SPAN0
    if pages:
        n_last = pages[-1][2]
        span = pages[-1][1] - pages[-1][0] + 1
        span = min(span * 2, SPAN_MAX) if n_last < GROW_BELOW else span
    k = 0
    while cur <= b["last_block"] and time.time() < t_stop:
        if k % 20 == 0 and not disk_ok():
            return
        k += 1
        to = min(cur + span - 1, b["last_block"])
        assert to < b["end_block"]
        res, err = rpc("eth_getLogs", [{"address": g1.VAULT, "topics": [tp], "fromBlock": hex(cur), "toBlock": hex(to)}],
                       f"logs/{cur}_{to}")
        if err:
            span = max(span // 2, 1)
            print(f"  {cur}..{to}: {err[:120]} -> span {span}", flush=True)
            continue
        n = len(res)
        if k % 10 == 1:
            print(f"  {cur}..{to} span {to - cur + 1} logs {n} free {shutil.disk_usage(str(ROOT)).free / 1e9:.2f} GB",
                  flush=True)
        cur = to + 1
        if n < GROW_BELOW:
            span = min(span * 2, SPAN_MAX)
        elif n > SHRINK_ABOVE:
            span = max(span // 2, 1)
    left = b["last_block"] - cur + 1
    print(json.dumps({"next_block": cur, "blocks_left": max(left, 0), "done": cur > b["last_block"]}))


def grid_blocks(b):
    """Timestamp grid: every 60,000 blocks before Nitro, every 280,000 after (about a day each), plus the bounds."""
    out = set(range(b["start_block"], min(NITRO_BLOCK, b["end_block"]), 60_000))
    out |= set(range(NITRO_BLOCK, b["end_block"], 280_000))
    out |= {b["start_block"], NITRO_BLOCK - 1, NITRO_BLOCK, b["last_block"], b["end_block"]}
    return sorted(out)


def cmd_tsgrid(seconds="840"):
    t_stop = time.time() + float(seconds)
    b = bounds()
    todo = [n for n in grid_blocks(b) if not (RAW / f"blocks/b{n}.json.gz").exists()]
    print(f"  grid {len(grid_blocks(b))} blocks, {len(todo)} to fetch", flush=True)
    for i, n in enumerate(todo):
        if time.time() >= t_stop or (i % 50 == 0 and not disk_ok()):
            break
        block_ts(n)
    left = [n for n in grid_blocks(b) if not (RAW / f"blocks/b{n}.json.gz").exists()]
    print(json.dumps({"grid": len(grid_blocks(b)), "left": len(left), "done": not left}))


def _event_blocks():
    import pyarrow.parquet as pq
    return pq.read_table(OUT / "decoded" / "position_changes.parquet", columns=["block"]).column(0).to_numpy()


def cmd_tssample():
    import numpy as np
    blocks = np.unique(_event_blocks())
    rng = random.Random(SEED)
    pick = sorted(rng.sample(sorted(int(x) for x in blocks), 120))
    for n in pick:
        block_ts(n)
    (OUT / "checks").mkdir(exist_ok=True)
    (OUT / "checks" / "ts_sample_blocks.json").write_text(json.dumps(pick))
    print(json.dumps({"sampled": len(pick)}))


def cmd_receipts():
    import pyarrow.parquet as pq
    t = pq.read_table(OUT / "decoded" / "position_changes.parquet", columns=["tx", "block", "log_index"]).to_pandas()
    pick = t.sample(20, random_state=SEED).sort_values(["block", "log_index"])
    for tx in pick.tx:
        res, err = rpc("eth_getTransactionReceipt", [tx], f"receipts/{tx}")
        assert not err, err
        assert int(res["blockNumber"], 16) < bounds()["end_block"]
    (OUT / "checks").mkdir(exist_ok=True)
    pick.to_json(OUT / "checks" / "receipt_sample.json", orient="records")
    print(json.dumps({"receipts": len(pick)}))


def cmd_boundaries(seconds="840"):
    """Exact first block at or after every week boundary of the v1 grid (binary search inside the grid bracket);
    resumable through the cached block files. Writes boundaries.json when every boundary is found."""
    import numpy as np
    t_stop = time.time() + float(seconds)
    b = bounds()
    gb = np.array(grid_blocks(b))
    gt = np.array([block_ts(int(n)) for n in gb])
    out = {}
    for T in range(1629158400 + 7 * 86400, END_S, 7 * 86400):
        if time.time() >= t_stop:
            break
        hi = int(gb[np.searchsorted(gt, T, side="left")])
        lo = int(gb[np.searchsorted(gt, T, side="left") - 1])
        out[T] = first_block_at(T, lo, hi)
    done = len(out) == len(range(1629158400 + 7 * 86400, END_S, 7 * 86400))
    if done:
        out[END_S] = b["end_block"]
        (OUT / "boundaries.json").write_text(json.dumps({str(k): v for k, v in out.items()}, indent=1))
    print(json.dumps({"found": len(out), "done": done}))


KLINE_ZIP = "https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{m}.zip"


def cmd_klines():
    """Binance USD-M 1h monthly zips 2021-08..2023-07 (every row < 2023-08-01) for the index tokens missing from the
    pool's klines_1h (LINK, UNI), each checked against its published .CHECKSUM."""
    months = [f"{y}-{m:02d}" for y in (2021, 2022, 2023) for m in range(1, 13)
              if "2021-08" <= f"{y}-{m:02d}" <= "2023-07"]
    for s in ("LINKUSDT", "UNIUSDT"):
        d = OUT / "klines" / s
        d.mkdir(parents=True, exist_ok=True)
        for m in months:
            path = d / f"{s}-1h-{m}.zip"
            if path.exists():
                continue
            url = KLINE_ZIP.format(s=s, m=m)
            got = {}
            for suffix in (".CHECKSUM", ""):
                time.sleep(MIN_GAP_S)
                t0 = utc_now()
                r = requests.get(url + suffix, timeout=60, headers={"User-Agent": UA})
                _log({"key": f"klines/{s}/{m}{suffix}", "method": "GET", "url": url + suffix, "utc": t0,
                      "status": r.status_code, "bytes": len(r.content), "sha256": hashlib.sha256(r.content).hexdigest(),
                      "file": f"klines/{s}/{s}-1h-{m}.zip" if not suffix else None})
                assert r.status_code == 200, (url + suffix, r.status_code)
                got[suffix] = r.content
            want = got[".CHECKSUM"].decode().split()[0]
            assert hashlib.sha256(got[""]).hexdigest() == want, (url, "checksum mismatch")
            path.write_bytes(got[""])
    print(json.dumps({"months": len(months), "symbols": 2}))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    OUT.mkdir(parents=True, exist_ok=True)
    {"source": cmd_source, "bounds": cmd_bounds, "probe": cmd_probe, "logs": cmd_logs, "tsgrid": cmd_tsgrid,
     "tssample": cmd_tssample, "receipts": cmd_receipts, "klines": cmd_klines, "boundaries": cmd_boundaries}[cmd](*args)
