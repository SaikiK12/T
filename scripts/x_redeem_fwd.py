#!/usr/bin/env python
"""R942 x_redeem_v1 T3 forward fetch and read (REDEEMLANE), window 2026-10-01..2027-06-29.

    .venv/bin/python scripts/x_redeem_fwd.py fetch     # refuses before 2027-06-30T01:00Z; resumable
    .venv/bin/python scripts/x_redeem_fwd.py read      # refuses before 2027-06-30T01:00Z; one shot

Both refuse before READ_FROM (the real clock; `now` is a test parameter only, never read from the command line or the
environment). The read also refuses a second run: its marker results/.fwd_read_started is created atomically after
the preflight (every fetched file present, at least 75% of the logged requests answered), so a missing or failed
fetch never burns the read (exit 3, nothing written).

The fetch reuses REDEEMDATA's and REDEEMEXT's own step functions (scripts/redeem_fetch.py and
scripts/redeem_ext_fetch.py, pinned in the PREREG) with their module paths and window set to the forward folder:
- blocks: exact 00:00 UTC blocks of 2026-10-01..2027-06-29, every header before 2027-06-30T00:00Z;
- rank: the frozen quarterly rules on the frozen candidate lists (pools.json, pools_ext.json copied from the gate-0
  folders; no new discovery), at 2026-10-01, 2027-01-01 and 2027-04-01, with REDEEMDATA's coverage measure;
- quotes, rates, the Fluid/Uniswap v4/Balancer V3 quotes, the withdrawal contracts' daily state, the coverage audit;
- the validatorqueue history and growthepie's txcosts (rows 2026-09-30..2027-06-29), WAITPRICE's and gas_costs' URLs.
Archive eth_call on https://cloudflare-eth.com, second source https://eth.drpc.org (REDEEMDATA's xcheck, 2%).
It was not run before the read date (it refuses), so its first live run is the forward fetch: a failing step leaves
the read in preflight (DATA_GAP until a fetch completes).
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import prereg  # noqa: E402
from lab import redeemlane as rl  # noqa: E402

LANE = ROOT / "experiments/x_redeem_v1"
PREREG = LANE / "PREREG.md"
RES = LANE / "results"
FWD = ROOT / "data/redeem_fwd_20270630"
OLD = ROOT / "data/redeem_20261224"
EXT = ROOT / "data/redeem_ext_20261225"
FWD_LO, FWD_HI = "2026-10-01", "2027-06-29"
END_TS = int(dt.datetime(2027, 6, 30, tzinfo=dt.timezone.utc).timestamp())          # exclusive window end
READ_FROM = int(dt.datetime(2027, 6, 30, 1, 0, tzinfo=dt.timezone.utc).timestamp())  # 2027-06-30T01:00Z
QUEUE_URL = "https://raw.githubusercontent.com/etheralpha/validatorqueue-com/main/historical_data.json"
GAS_URL = "https://api.growthepie.com/v1/metrics/chains/ethereum/txcosts.json"
MIN_SHARE = 0.75
PREFLIGHT_EXIT = 3
NEEDED = ["blocks.csv", "selection.json", "quotes.csv", "rates_all.csv", "state_daily.csv", "queue.csv", "gas.csv",
          "coverage_ext.csv", "fetch_log.jsonl"]
UA = {"user-agent": "Mozilla/5.0 (research; REDEEMLANE forward)"}


class Refused(SystemExit):
    pass


def guard_time(now: float | None = None) -> None:
    t = time.time() if now is None else now
    if t < READ_FROM:
        raise Refused(f"refused: the R942 forward window is read on or after 2027-06-30T01:00Z "
                      f"(now {dt.datetime.fromtimestamp(t, dt.timezone.utc):%Y-%m-%dT%H:%MZ})")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def log_http(url: str, status: int, body: bytes) -> None:
    FWD.mkdir(parents=True, exist_ok=True)
    with open(FWD / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps({"url": url, "status": status, "bytes": len(body), "sha256": sha(body),
                            "utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}) + "\n")


def http(url: str, tries: int = 4) -> tuple[int, bytes]:
    st, body = 0, b""
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                st, body = r.status, r.read()
        except Exception as e:  # noqa: BLE001
            st, body = getattr(e, "code", 0) or 0, str(e).encode()
        log_http(url, st, body)
        if st == 200:
            return st, body
        time.sleep(2 ** (k + 1))
    return st, body


def patch_modules():
    """Point REDEEMDATA's and REDEEMEXT's step functions at the forward folder and window."""
    import redeem_fetch as RF
    import redeem_ext_fetch as RE
    from lab import redeem as R
    RF.OUT, RF.RAW = FWD, FWD / "raw"
    RF.START, RF.LAST = FWD_LO, FWD_HI
    RF.CUT_TS = END_TS
    RE.SRC, RE.OUT, RE.RAW = FWD, FWD, FWD / "raw"
    RE.CUT_TS = END_TS
    orig = R.period_starts

    def fwd_periods(_a, _b):
        return orig(FWD_LO, FWD_HI)
    RE.R.period_starts = fwd_periods          # REDEEMEXT's rank and coverage name the gate-0 window literally
    RE.FIRST_EXT = FWD_LO
    return RF, RE


def set_anchor(RF, RE) -> None:
    """Anchor the block search on a header just after 2027-06-29T00:00Z and before the window's end."""
    t = int(dt.datetime(2027, 6, 29, 0, 10, tzinfo=dt.timezone.utc).timestamp())
    b = RF.MERGE_BLOCK + int((t - RF.MERGE_TS) / 12)
    for _ in range(40):
        h = RF.post("cf", [{"jsonrpc": "2.0", "id": 0, "method": "eth_getBlockByNumber",
                            "params": [hex(b), False]}], "anchor", {})[0].get("result")
        if h is None:
            b -= 300
            continue
        ts = int(h["timestamp"], 16)
        if ts >= END_TS:
            b -= (ts - END_TS) // 12 + 100
            continue
        if ts < t - 86400:
            b += (t - ts) // 12
            continue
        RF.ANCHOR_BLOCK, RF.ANCHOR_TS = b, ts
        RE.ANCHOR_BLOCK = b
        return
    raise RuntimeError("no anchor header found inside the forward window")


def fetch(now: float | None = None, budget: float = 780) -> int:
    guard_time(now)
    FWD.mkdir(parents=True, exist_ok=True)
    for src, name in ((OLD / "pools.json", "pools.json"), (EXT / "pools_ext.json", "pools_ext.json")):
        if not (FWD / name).exists():
            shutil.copyfile(src, FWD / name)       # the frozen candidate lists: no new discovery
    RF, RE = patch_modules()
    set_anchor(RF, RE)
    ok = True
    for step in (RF.blocks, RF.rank, RF.quotes, RF.rates, RF.xcheck, RE.rank, RE.quotes, RE.state, RE.coverage):
        try:
            done = step(budget)
        except Exception as e:  # noqa: BLE001
            print(f"fetch step {step.__module__}.{step.__name__} failed: {e}", flush=True)
            done = False
        ok = ok and bool(done)
    st, body = http(QUEUE_URL)
    if st == 200:
        rows = [r for r in json.loads(body) if "2026-09-30" <= r["date"] <= FWD_HI]
        keys = ["date", "validators", "exit_queue", "exit_wait", "entry_queue", "entry_wait"]
        with open(FWD / "queue.csv", "w") as f:
            f.write(",".join(keys) + "\n")
            for r in rows:
                f.write(",".join("" if r.get(k) is None else str(r.get(k)) for k in keys) + "\n")
    st, body = http(GAS_URL)
    if st == 200:
        d = json.loads(body)["details"]["timeseries"]["daily"]
        with open(FWD / "gas.csv", "w") as f:
            f.write("chain,date,median_usd,median_eth\n")
            for r in d["data"]:
                day = dt.datetime.fromtimestamp(r[0] / 1000, dt.timezone.utc).date().isoformat()
                if "2026-09-30" <= day <= FWD_HI:
                    f.write(f"ethereum,{day},{r[1]},{r[2]}\n")
    # the RPC manifest as fetch_log records (url = host, status), for kiro_forward_reads' preflight
    man = FWD / "manifest.jsonl"
    if man.exists():
        with open(FWD / "fetch_log.jsonl", "a") as f:
            for ln in man.read_text().splitlines():
                r = json.loads(ln)
                f.write(json.dumps({"url": r.get("host"), "status": r.get("status"), "sha256": r.get("sha256"),
                                    "step": r.get("step")}) + "\n")
    return 0 if ok else 3


def fetch_share(folder: Path) -> tuple[int, float]:
    p = folder / "fetch_log.jsonl"
    if not p.exists():
        return 0, 0.0
    recs = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    recs = [r for r in recs if "url" in r]
    if not recs:
        return 0, 0.0
    return len(recs), sum(r.get("status") == 200 for r in recs) / len(recs)


def preflight(folder: Path = FWD) -> list[str]:
    bad = [f"{folder}/{n} missing" for n in NEEDED if not (folder / n).exists()]
    n, share = fetch_share(folder)
    if n == 0 or share < MIN_SHARE:
        bad.append(f"{folder}: {n} logged requests, {share:.0%} answered (< {MIN_SHARE:.0%}): DATA_GAP")
    return bad


def read(now: float | None = None, folder: Path = FWD, res: Path = RES) -> int:
    guard_time(now)
    prereg.verify(PREREG)
    bad = preflight(folder)
    if bad:
        for b in bad:
            print("PREFLIGHT", b)
        print("R942 forward read not started: no marker written, the read stays available")
        return PREFLIGHT_EXIT
    res.mkdir(parents=True, exist_ok=True)
    marker = res / ".fwd_read_started"
    try:
        fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise Refused(f"{marker} exists: the R942 forward read already ran (one shot)")
    started = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    os.write(fd, started.encode())
    os.close(fd)
    import run_x_redeem as G
    blocks = G.load_blocks(folder, FWD_LO, FWD_HI)
    days = set(blocks)
    sel_old = G.load_selection(folder / "selection.json")
    sel_ext = G.load_selection(folder / "selection_ext.json") if (folder / "selection_ext.json").exists() else {}
    paths = [(folder / "quotes.csv", sel_old)]
    if (folder / "quotes_ext.csv").exists():
        paths.append((folder / "quotes_ext.csv", sel_ext))
    best = G.load_quotes(paths, None, days)
    rates = G.load_rates([folder / "rates_all.csv"], days)
    state = G.load_state(folder / "state_daily.csv", days)
    enabled = G.load_enabled(EXT / "redemption_paths_verified.csv")
    queue = G.load_queue(folder / "queue.csv", "2027-06-30")
    gas = G.load_gas(folder / "gas.csv", "2027-06-30")
    cov = G.load_coverage(folder / "coverage_ext.csv")
    panel = G.build_panel(blocks, best, rates, state, enabled, queue, gas, cov, FWD_HI)
    world = G.World(panel, state, rates, FWD_HI)
    years = max(len(blocks), 1) / 365.25
    out = {"rid": "R942", "test": "T3", "read_started_utc": started, "window": [FWD_LO, FWD_HI], "days": len(blocks),
           "decisive_tokens": G.T3_DECISIVE, "panel_token_days": len(panel),
           "code_sha256": {p: sha((ROOT / p).read_bytes()) for p in ("lab/redeemlane.py", "scripts/run_x_redeem.py",
                                                                     "scripts/x_redeem_fwd.py")}}
    _c, trades, eps = G.book(panel, world, 10.0, 2.0, True, tokens=set(G.T3_DECISIVE))
    out["T3"] = G.summarize(trades, eps, 10.0, years)
    labels = {}
    for c in G.COSTS:
        for cover in (True, False):
            for name, toks in (("decisive_tokens", set(G.T3_DECISIVE)), ("all_tokens", None)):
                _c2, tr2, ep2 = G.book(panel, world, 10.0, c, cover, tokens=toks)
                labels[f"c{int(c)}_{'cov' if cover else 'allcov'}_{name}"] = G.summarize(tr2, ep2, 10.0, years)
    for tok in ("stETH", "wstETH", "weETH"):
        _c3, tr3, ep3 = G.book(panel, world, 10.0, 2.0, False, tokens={tok})
        labels[f"label_{tok}"] = G.summarize(tr3, ep3, 10.0, years)
    out["labels"] = labels
    (res / "forward.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(json.dumps(out["T3"], indent=1))
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["fetch"]:
        return fetch()
    if argv[:1] == ["read"]:
        return read()
    raise SystemExit("usage: x_redeem_fwd.py fetch|read")


if __name__ == "__main__":
    sys.exit(main())
