#!/usr/bin/env python3
"""
Bounded public-API data fetcher for the Deepened EEA 4-Venue x 12-Coin Perpetual Carry Lab:
  Venues (all 100% France/EEA-accessible):
    1. Hyperliquid (HL)        — maker 1.5 bp / taker 4.5 bp
    2. Kraken Futures EEA (KF) — maker 2.0 bp / taker 5.0 bp
    3. Lighter (LT)            — maker 0.0 bp / taker 0.0 bp (verified live)
    4. dYdX v4 (DX)            — maker 1.0 bp / taker 5.0 bp

  Coins (12 liquid majors & L1/DeFi):
    BTC, ETH, SOL, XRP, DOGE, LINK, AVAX, SUI, ADA, LTC, UNI, AAVE

Window: Full 2026 (2026-01-01 .. 2026-12-08 UTC) aggregated to exact 8-hour UTC grid
(00:00, 08:00, 16:00 UTC) with exact R526 unit/sign audit stored alongside every venue.

Read-only public endpoints. No credentials. REAL_ORDERS_ENABLED = False.
"""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import json
import os
import time
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
CACHE_PATH = REPO_ROOT / "paper_ledger" / "deepened_4venue_cache.json"

COINS_12: list[dict[str, Any]] = [
    {"coin": "BTC",  "lt_id": 1,  "kf": "PF_XBTUSD",  "dx": "BTC-USD"},
    {"coin": "ETH",  "lt_id": 0,  "kf": "PF_ETHUSD",  "dx": "ETH-USD"},
    {"coin": "SOL",  "lt_id": 2,  "kf": "PF_SOLUSD",  "dx": "SOL-USD"},
    {"coin": "XRP",  "lt_id": 7,  "kf": "PF_XRPUSD",  "dx": "XRP-USD"},
    {"coin": "DOGE", "lt_id": 3,  "kf": "PF_DOGEUSD", "dx": "DOGE-USD"},
    {"coin": "LINK", "lt_id": 8,  "kf": "PF_LINKUSD", "dx": "LINK-USD"},
    {"coin": "AVAX", "lt_id": 9,  "kf": "PF_AVAXUSD", "dx": "AVAX-USD"},
    {"coin": "SUI",  "lt_id": 16, "kf": "PF_SUIUSD",  "dx": "SUI-USD"},
    {"coin": "ADA",  "lt_id": 39, "kf": "PF_ADAUSD",  "dx": "ADA-USD"},
    {"coin": "LTC",  "lt_id": 35, "kf": "PF_LTCUSD",  "dx": "LTC-USD"},
    {"coin": "UNI",  "lt_id": 30, "kf": "PF_UNIUSD",  "dx": "UNI-USD"},
    {"coin": "AAVE", "lt_id": 27, "kf": "PF_AAVEUSD", "dx": "AAVE-USD"},
]

START_UTC = dt.datetime(2026, 1, 1, 0, 0, tzinfo=dt.timezone.utc)
END_UTC = dt.datetime(2026, 12, 8, 16, 0, tzinfo=dt.timezone.utc)
START_S = int(START_UTC.timestamp())
END_S = int(END_UTC.timestamp())
START_MS = START_S * 1000
END_MS = END_S * 1000
STEP_8H_S = 8 * 3600


import threading

LT_LOCK = threading.Lock()


def _http_json(url: str, method: str = "GET", body: dict[str, Any] | None = None, retries: int = 5) -> Any:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url,
                method=method,
                data=(json.dumps(body).encode("utf-8") if body is not None else None),
                headers={
                    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=22) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:
            last_err = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"HTTP failed {url}: {last_err}")


def bucket_8h_ts(ts_s: int) -> int:
    """Align any timestamp in seconds to the closing 8h boundary (or containing 8h bar start)."""
    return (ts_s // STEP_8H_S) * STEP_8H_S


def fetch_hl_coin(coin: str) -> dict[str, Any]:
    """Fetch Hyperliquid 1h funding history + 8h candles for 2026 -> 8h-bucketed {ts_s: {c, f8h}}."""
    # 1. Candles (8h)
    candles = _http_json(
        "https://api.hyperliquid.xyz/info",
        method="POST",
        body={"type": "candleSnapshot", "req": {"coin": coin, "interval": "8h", "startTime": START_MS, "endTime": END_MS}},
    )
    price_map: dict[int, float] = {}
    for c in candles:
        ts_s = int(c["t"]) // 1000
        price_map[bucket_8h_ts(ts_s)] = float(c["c"])

    # 2. Funding history (1h rates, paginated in ~20d chunks of 500)
    f_hourly: dict[int, float] = {}
    cur = START_MS
    while cur < END_MS:
        rows = _http_json(
            "https://api.hyperliquid.xyz/info",
            method="POST",
            body={"type": "fundingHistory", "coin": coin, "startTime": cur, "endTime": END_MS},
        )
        if not rows:
            break
        for r in rows:
            ts_s = int(r["time"]) // 1000
            if START_S <= ts_s < END_S:
                f_hourly[ts_s] = float(r["fundingRate"])
        last_ms = int(rows[-1]["time"])
        if last_ms <= cur:
            break
        cur = last_ms + 1
        if len(rows) < 400:
            break

    f8h: dict[int, float] = {}
    for ts_s, rate in f_hourly.items():
        b = bucket_8h_ts(ts_s)
        f8h[b] = f8h.get(b, 0.0) + rate
    return {"price": price_map, "f8h": f8h, "n_hourly": len(f_hourly)}


def fetch_kf_coin(kf_sym: str) -> dict[str, Any]:
    """Fetch Kraken Futures EEA historical 1h funding + 4h/1d candles aggregated to 8h."""
    # 1. Funding rates (returns full history in one call!)
    fr_resp = _http_json(f"https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol={kf_sym}")
    f8h: dict[int, float] = {}
    n_hr = 0
    for r in fr_resp.get("rates", []):
        ts_str = r.get("timestamp", "")
        if not ts_str:
            continue
        ts_s = int(dt.datetime.fromisoformat(ts_str.replace("Z", "+00:00")).timestamp())
        if START_S <= ts_s < END_S:
            # relativeFundingRate is 1-hour fractional funding rate (verified in R526)
            rate = float(r.get("relativeFundingRate", 0.0))
            b = bucket_8h_ts(ts_s)
            f8h[b] = f8h.get(b, 0.0) + rate
            n_hr += 1

    # 2. Mark price candles (4h -> aggregate to 8h close)
    price_map: dict[int, float] = {}
    cur = START_S
    while cur < END_S:
        nxt = min(END_S, cur + 80 * 86400)
        url = f"https://futures.kraken.com/api/charts/v1/mark/{kf_sym}/4h?from={cur}&to={nxt}"
        c_resp = _http_json(url)
        for c in c_resp.get("candles", []):
            ts_s = int(c["time"]) // 1000
            if START_S <= ts_s < END_S:
                price_map[bucket_8h_ts(ts_s)] = float(c["close"])
        cur = nxt + 1
    return {"price": price_map, "f8h": f8h, "n_hourly": n_hr}


def fetch_lt_coin(lt_id: int) -> dict[str, Any]:
    """Fetch Lighter 0%-fee 1h signed funding + 4h candles aggregated to 8h for 2026."""
    price_map: dict[int, float] = {}
    f_hourly: dict[int, float] = {}
    with LT_LOCK:
        # 1. Candles (/api/v1/candles, 4h resolution in 60-day chunks)
        cur = START_S
        while cur < END_S:
            nxt = min(END_S, cur + 60 * 86400)
            url = (
                f"https://mainnet.zklighter.elliot.ai/api/v1/candles?"
                f"market_id={lt_id}&resolution=4h&start_timestamp={cur}&end_timestamp={nxt}&count_back=500"
            )
            resp = _http_json(url)
            for c in resp.get("c", []):
                ts_s = int(c["t"])
                if ts_s > 10_000_000_000:
                    ts_s //= 1000
                if START_S <= ts_s < END_S:
                    price_map[bucket_8h_ts(ts_s)] = float(c["c"])
            cur = nxt + 1
            time.sleep(0.08)

        # 2. 1h signed funding: exact verified formula (+1 if long else -1) * (float(rate) / 100.0)
        cur = START_S
        while cur < END_S:
            nxt = min(END_S, cur + 18 * 86400)
            url = (
                f"https://mainnet.zklighter.elliot.ai/api/v1/fundings?"
                f"market_id={lt_id}&resolution=1h&start_timestamp={cur}&end_timestamp={nxt}&count_back=500"
            )
            resp = _http_json(url)
            for r in resp.get("fundings", []):
                ts_s = int(r["timestamp"])
                if ts_s > 10_000_000_000:
                    ts_s //= 1000
                if START_S <= ts_s < END_S:
                    sign = 1.0 if r.get("direction") == "long" else -1.0
                    f_hourly[ts_s] = sign * (float(r["rate"]) / 100.0)
            cur = nxt + 1
            time.sleep(0.08)

    f8h: dict[int, float] = {}
    for ts_s, rate in f_hourly.items():
        b = bucket_8h_ts(ts_s)
        f8h[b] = f8h.get(b, 0.0) + rate
    return {"price": price_map, "f8h": f8h, "n_hourly": len(f_hourly)}


def fetch_dx_coin(dx_sym: str) -> dict[str, Any]:
    """Fetch dYdX v4 1h historicalFunding (contains BOTH hourly rate and mark price!) for 2026."""
    f_hourly: dict[int, float] = {}
    price_map: dict[int, float] = {}
    cursor_iso = END_UTC.strftime("%Y-%m-%dT%H:%M:%SZ")
    # Paginate backwards from END_UTC to START_UTC in pages of 100 (~4.1 days/page -> ~83 pages)
    for _ in range(110):
        url = f"https://indexer.dydx.trade/v4/historicalFunding/{dx_sym}?effectiveBeforeOrAt={cursor_iso}&limit=100"
        resp = _http_json(url)
        rows = resp.get("historicalFunding", [])
        if not rows:
            break
        earliest_ts = None
        for r in rows:
            ts_s = int(dt.datetime.fromisoformat(r["effectiveAt"].replace("Z", "+00:00")).timestamp())
            if earliest_ts is None or ts_s < earliest_ts:
                earliest_ts = ts_s
            if START_S <= ts_s < END_S:
                f_hourly[ts_s] = float(r["rate"])
                price_map[bucket_8h_ts(ts_s)] = float(r["price"])
        if earliest_ts is None or earliest_ts <= START_S:
            break
        cursor_iso = dt.datetime.fromtimestamp(earliest_ts - 1, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if len(rows) < 100:
            break

    f8h: dict[int, float] = {}
    for ts_s, rate in f_hourly.items():
        b = bucket_8h_ts(ts_s)
        f8h[b] = f8h.get(b, 0.0) + rate
    return {"price": price_map, "f8h": f8h, "n_hourly": len(f_hourly)}


def fetch_all_for_coin(spec: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    coin = spec["coin"]
    hl = fetch_hl_coin(coin)
    kf = fetch_kf_coin(spec["kf"])
    lt = fetch_lt_coin(spec["lt_id"])
    dx = fetch_dx_coin(spec["dx"])
    return coin, {"HL": hl, "KF": kf, "LT": lt, "DX": dx}


def main() -> None:
    t0 = time.time()
    print(f"Fetching 12-coin x 4-venue EEA perpetual panel (HL, KF, LT, DX) for full 2026...")
    data: dict[str, Any] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(fetch_all_for_coin, spec) for spec in COINS_12]
        for fut in concurrent.futures.as_completed(futs):
            coin, bundle = fut.result()
            data[coin] = bundle
            parts = " | ".join(
                f"{v}:p={len(bundle[v]['price']):4d},f8={len(bundle[v]['f8h']):4d},hr={bundle[v]['n_hourly']:4d}"
                for v in ("HL", "KF", "LT", "DX")
            )
            print(f"  {coin:5s} -> {parts}")

    # Convert int dict keys to sorted compact arrays on common 8h grid
    grid_8h = list(range(START_S, END_S, STEP_8H_S))
    compact: dict[str, Any] = {}
    for spec in COINS_12:
        coin = spec["coin"]
        compact[coin] = {}
        for v in ("HL", "KF", "LT", "DX"):
            p_m = data[coin][v]["price"]
            f_m = data[coin][v]["f8h"]
            compact[coin][v] = {
                "price": [p_m.get(t, None) for t in grid_8h],
                "f8h": [f_m.get(t, None) for t in grid_8h],
                "n_hourly_raw": data[coin][v]["n_hourly"],
            }

    payload = {
        "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "venues": {
            "HL": {"name": "Hyperliquid", "maker_bp": 1.5, "taker_bp": 4.5, "eea_accessible": True},
            "KF": {"name": "Kraken Futures EEA", "maker_bp": 2.0, "taker_bp": 5.0, "eea_accessible": True},
            "LT": {"name": "Lighter", "maker_bp": 0.0, "taker_bp": 0.0, "eea_accessible": True},
            "DX": {"name": "dYdX v4", "maker_bp": 1.0, "taker_bp": 5.0, "eea_accessible": True},
        },
        "coins": [s["coin"] for s in COINS_12],
        "grid_8h_ts": grid_8h,
        "panel": compact,
    }
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload), encoding="utf-8")
    os.replace(tmp, CACHE_PATH)
    size_mb = CACHE_PATH.stat().st_size / (1024 * 1024)
    print(f"Saved {CACHE_PATH} ({size_mb:.2f} MB, {len(grid_8h)} 8h bars) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
