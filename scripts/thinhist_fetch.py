"""Fetch Kraken Futures charts v1 1h candles for THINHIST (experiments/x_thinhist_v1, R925): the ``trade`` candles of
CARRY_KHL's Kraken contracts (experiments/xfund_eea_v1/symbols.csv) for the calibration window and the out-of-time
window, and the ``mark`` and ``spot`` (index) candles of the contracts KRAKENHIST did not fetch (never admitted).
KRAKENHIST's pattern (scripts/krakenhist_fetch.py, used read-only: its throttled ``get`` and ``windows``).

Data rule (bounded at request time, never load-then-drop):
- ``calib``: trade candles whose start is in [2025-12-16 22:00, 2026-06-01 22:00] UTC, so every request ends before
  2026-06-02 (the pre-change regime n = 24, KRAKENHIST step 1); a candle starting at or after 2026-06-01 23:00 is
  refused (never written).
- ``oot``: trade candles (all contracts) and mark/spot candles (contracts missing from data/kraken_hist_20261223)
  whose start is in [2024-01-01, or a day before the contract's first daily bar, 2025-12-16 22:00] UTC, so every
  request ends before 2025-12-17; a candle starting at or after 2025-12-16 23:00 is refused.
At most 2 requests a second (KRAKENHIST's 0.55 s gap, back-off on 429/5xx); resumable (a finished file is skipped).
Every response body is hashed (sha256) in fetch_log.jsonl with its URL and UTC time.

    $PY scripts/thinhist_fetch.py calib [--budget-s S]
    $PY scripts/thinhist_fetch.py oot [--budget-s S]
    $PY scripts/thinhist_fetch.py manifest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import krakenhist_fetch as kf  # noqa: E402  (read-only reuse: get, windows, symbols, first_bar_s)

OUT = ROOT / "data" / "thin_hist_20261223"
KH = ROOT / "data" / "kraken_hist_20261223"
BASE_URL = kf.BASE_URL
STEP_S = kf.STEP_S


def _s(day: str, hour: int = 0) -> int:
    return int(datetime.fromisoformat(day).replace(hour=hour, tzinfo=timezone.utc).timestamp())


CAL_FIRST_S, CAL_LAST_S = _s("2025-12-16", 22), _s("2026-06-01", 22)   # candle starts (inclusive)
CAL_CUT_S = _s("2026-06-01", 23)                                        # refuse any candle starting here or later
OOT_FIRST_S, OOT_LAST_S = _s("2024-01-01"), _s("2025-12-16", 22)
OOT_CUT_S = _s("2025-12-16", 23)
assert CAL_LAST_S + 3600 <= _s("2026-06-02") and OOT_LAST_S + 3600 <= _s("2025-12-17")


def fetch_one(tick: str, symbol: str, log, first_s: int, last_s: int, cut_s: int, folder: str) -> int:
    dest = OUT / folder / f"{symbol}.json"
    if dest.exists():
        return -1
    candles = []
    for s, e in kf.windows(first_s, last_s, STEP_S):
        assert e <= last_s and e + 3600 <= cut_s + 3600
        url = BASE_URL.format(tick=tick, symbol=symbol, start=s, end=e)
        body = kf.get(url, ua="T-lab-thinhist/1.0")
        d = json.loads(body)
        got = d.get("candles", [])
        if any(int(c["time"]) // 1000 >= cut_s for c in got):
            raise RuntimeError(f"{symbol} {tick}: candle at or after the bound")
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


def manifest() -> None:
    files = {}
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            files[str(p.relative_to(OUT))] = hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT / "manifest.json").write_text(json.dumps({"files": files}, indent=1))
    print(len(files), "files")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["calib", "oot", "manifest"])
    ap.add_argument("--budget-s", type=float, default=840.0, help="stop starting new symbols after this many seconds")
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if a.cmd == "manifest":
        manifest()
        return 0
    t0 = time.monotonic()
    with open(OUT / "fetch_log.jsonl", "a") as log:
        for r in kf.symbols():
            sym = r["kraken"]
            if a.cmd == "calib":
                jobs = [("trade", CAL_FIRST_S, CAL_LAST_S, CAL_CUT_S, "kraken_trade_1h_cal")]
            else:
                fb = kf.first_bar_s(sym)
                if fb is None or fb >= OOT_CUT_S:
                    print(f"SKIP {sym}: no daily trade bar before the out-of-time bound", flush=True)
                    continue
                start = max(OOT_FIRST_S, fb - 86_400)
                start -= start % 3600
                jobs = [("trade", start, OOT_LAST_S, OOT_CUT_S, "kraken_trade_1h_oot")]
                if not (KH / "kraken_spot_1h" / f"{sym}.json").exists():
                    jobs += [(t, start, OOT_LAST_S, OOT_CUT_S, f"kraken_{t}_1h_oot") for t in ("spot", "mark")]
            for tick, s, e, cut, folder in jobs:
                if time.monotonic() - t0 > a.budget_s:
                    print("BUDGET reached; rerun to resume", flush=True)
                    return 0
                try:
                    n = fetch_one(tick, sym, log, s, e, cut, folder)
                except Exception as ex:  # keep going; retried on the next run
                    print(f"ERR {tick} {sym}: {ex}", flush=True)
                    continue
                if n >= 0:
                    print(f"{folder} {sym} {n}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
