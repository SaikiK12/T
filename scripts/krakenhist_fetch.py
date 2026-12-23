"""Fetch Kraken Futures charts v1 1h candles of the real-time index (tick type ``spot``) and the mark price for
CARRY_KHL's Kraken contracts (experiments/xfund_eea_v1/symbols.csv) over the out-of-time window 2024-01-01..2025-12-16,
for KRAKENHIST (experiments/x_krakenhist_v1, R920). INDEXGAP's pattern (scripts/indexgap_fetch.py), extended.

Data rule: every request ends before 2025-12-17 00:00 UTC (the overlap 2025-12-17..2026-09-30 is already held in
data/index_gap_20261223; Kraken is reserved from 2026-10-01 by R569). ``to`` is at most the start of the
2025-12-16 23:00 UTC candle and any candle at or after the cut is refused (never written).
At most 2 requests a second; resumable (a finished symbol file is skipped). Each response body is hashed (sha256)
in fetch_log.jsonl with its URL and UTC time.

The ``docs`` command saves Kraken's linear-perpetual specification pages (live, and Wayback ``id_`` captures since
2023) for the formula facts (static facts, read live; URL, UTC, sha256 in fetch_log.jsonl).

    $PY scripts/krakenhist_fetch.py docs
    $PY scripts/krakenhist_fetch.py fetch [--ticks spot,mark] [--limit N] [--budget-s S]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "kraken_hist_20261223"
SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
BARS = ROOT / "data" / "allvenue_funding" / "kraken" / "bars"
BASE_URL = "https://futures.kraken.com/api/charts/v1/{tick}/{symbol}/1h?from={start}&to={end}"
START_S = int(datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp())    # out-of-time window start (PREREG)
CUT_S = int(datetime(2025, 12, 17, tzinfo=timezone.utc).timestamp())    # first hour already held (INDEXGAP)
LAST_S = CUT_S - 3600                                                   # start of the last 1h candle requested
STEP_S = 2000 * 3600                                                    # the API returns at most 2000 candles
MIN_GAP_S = 0.55                                                        # <= 2 requests a second
SPEC_LIVE = ["https://support.kraken.com/gb/articles/4844359082772-linear-multi-collateral-derivatives-contract-"
             "specifications",
             "https://support.kraken.com/articles/perpetual-contract-specifications-for-clients-in-the-eea"]
SPEC_OLD = "https://support.kraken.com/hc/en-us/articles/4844359082772-Linear-Multi-Collateral-Perpetual-Contract-" \
           "Specifications"
SPEC_NEW = "https://support.kraken.com/hc/en-us/articles/4844359082772-linear-multi-collateral-derivatives-contract-" \
           "specifications"
WAYBACK = [("20231210001614", SPEC_OLD), ("20240417123420", SPEC_OLD), ("20241207021651", SPEC_OLD),
           ("20250321072328", SPEC_OLD), ("20250523021219", SPEC_NEW)]


def symbols(path: Path = SYMBOLS) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def first_bar_s(symbol: str, bars: Path = BARS) -> int | None:
    """First daily trade bar of the contract in the pool (seconds), or None: requests start a day before it."""
    import pyarrow.parquet as pq
    p = bars / f"{symbol}.parquet"
    if not p.exists():
        return None
    t = pq.read_table(p, columns=["t"], filters=[("t", "<", CUT_S * 1000)]).column("t").to_numpy()
    return int(t.min()) // 1000 if len(t) else None


def priority(rows: list[dict]) -> list[dict]:
    """PREREG order: R508's median daily Kraken USD volume (experiments/xfund_eea_v1/diagnostics/kraken_volume.csv,
    a frozen diagnostic) descending, then symbols.csv order."""
    vol = {}
    with open(ROOT / "experiments" / "xfund_eea_v1" / "diagnostics" / "kraken_volume.csv", newline="") as f:
        for r in csv.DictReader(f):
            vol[r["key"]] = float(r["kraken_median_daily_usd"] or 0)
    return [r for _, r in sorted(enumerate(rows), key=lambda z: (-vol.get(z[1]["key"], 0.0), z[0]))]


def ever_admitted(symbol: str) -> bool:
    """True when the contract's trailing 30-day median USD volume (the frozen admission rule) reaches V* on any day
    of the out-of-time window; only such contracts are fetched."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_x_krakenhist as rk
    v_star = json.loads((rk.LANE / "calibration.json").read_text())["admission"]["v_star"]
    v = rk.usd_volume_trailing(symbol, START_S * 1000, CUT_S * 1000)
    return bool(len(v) and (v >= v_star).any())


def windows(start_s: int = START_S, last_s: int = LAST_S, step_s: int = STEP_S) -> list[tuple[int, int]]:
    """[from, to] request windows (inclusive candle starts), all ending at or before the last pre-cut candle."""
    out, s = [], start_s
    while s <= last_s:
        e = min(s + step_s - 3600, last_s)
        out.append((s, e))
        s = e + 3600
    return out


_last = [0.0]


def get(url: str, ua: str = "T-lab-krakenhist/1.0") -> bytes:
    wait = MIN_GAP_S - (time.monotonic() - _last[0])
    if wait > 0:
        time.sleep(wait)
    for attempt in range(5):
        _last[0] = time.monotonic()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:   # back off on 429 / 5xx
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"failed after retries: {url}")


def fetch_one(tick: str, symbol: str, log, start_s: int) -> int:
    dest = OUT / f"kraken_{tick}_1h" / f"{symbol}.json"
    if dest.exists():
        return -1
    candles = []
    for s, e in windows(start_s):
        assert e <= LAST_S
        url = BASE_URL.format(tick=tick, symbol=symbol, start=s, end=e)
        body = get(url)
        d = json.loads(body)
        got = d.get("candles", [])
        if any(int(c["time"]) // 1000 >= CUT_S for c in got):
            raise RuntimeError(f"{symbol} {tick}: candle at or after the cut")
        candles.extend(got)
        log.write(json.dumps({"url": url, "utc": datetime.now(timezone.utc).isoformat(), "tick": tick,
                              "symbol": symbol, "n": len(got), "sha256": hashlib.sha256(body).hexdigest()}) + "\n")
        log.flush()
    seen, uniq = set(), []
    for c in candles:
        if c["time"] not in seen:
            seen.add(c["time"])
            uniq.append(c)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    tmp.write_text(json.dumps({"symbol": symbol, "tick": tick, "resolution": "1h", "candles": uniq}))
    tmp.replace(dest)
    return len(uniq)


def docs(log) -> None:
    d = OUT / "docs"
    d.mkdir(parents=True, exist_ok=True)
    jobs = [(f"live_{i}.html", u) for i, u in enumerate(SPEC_LIVE)]
    jobs += [(f"wb_{ts}.html", f"https://web.archive.org/web/{ts}id_/{u}") for ts, u in WAYBACK]
    for name, url in jobs:
        if (d / name).exists():
            continue
        try:
            body = get(url, ua="Mozilla/5.0 (T-lab-krakenhist/1.0)")
        except Exception as e:  # recorded, not fatal
            print(f"ERR {url}: {e}", flush=True)
            continue
        (d / name).write_bytes(body)
        log.write(json.dumps({"url": url, "utc": datetime.now(timezone.utc).isoformat(), "file": f"docs/{name}",
                              "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}) + "\n")
        log.flush()
        print(name, len(body), flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "docs"])
    ap.add_argument("--ticks", default="spot,mark")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--budget-s", type=float, default=840.0, help="stop starting new symbols after this many seconds")
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "fetch_log.jsonl", "a") as log:
        if a.cmd == "docs":
            docs(log)
            return 0
        t_start = time.monotonic()
        rows = priority(symbols())
        if a.limit:
            rows = rows[:a.limit]
        for r in rows:                                   # PREREG priority order (see priority())
            fb = first_bar_s(r["kraken"])
            if fb is None or fb >= CUT_S:
                print(f"SKIP {r['kraken']}: no daily trade bar before the cut", flush=True)
                continue
            if not ever_admitted(r["kraken"]):
                print(f"SKIP {r['kraken']}: never admitted (trailing 30-day median USD volume < V*)", flush=True)
                continue
            start = max(START_S, fb - 86_400)
            start -= start % 3600
            for tick in a.ticks.split(","):
                if time.monotonic() - t_start > a.budget_s:
                    print("BUDGET reached; rerun to resume", flush=True)
                    return 0
                try:
                    n = fetch_one(tick, r["kraken"], log, start)
                except Exception as e:  # keep going; the symbol is retried on the next run
                    print(f"ERR {tick} {r['kraken']}: {e}", flush=True)
                    continue
                if n >= 0:
                    print(f"{tick} {r['kraken']} {n}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
