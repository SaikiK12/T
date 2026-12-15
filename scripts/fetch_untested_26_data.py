#!/usr/bin/env python3
"""
Bounded public-market data fetcher for all 26 UNTESTED methods (M001-M014, M025,
M029-M031, M039-M046) from docs/archive/METHODS_QUEUE.md.

Fetches ONLY public, unauthenticated market endpoints and caches deterministically
to paper_ledger/untested_26_cache.json:
  - 30-coin USDT perpetual cross-section (10 large-caps, 10 mid-caps, 10 smaller/illiquid alts):
      * 3-year daily klines (2024-01-01 .. 2026-12-08) with OHLC + quote_volume + taker_buy_quote_vol
      * 2-year 4h klines (2025-01-01 .. 2026-12-08) for 4h TA / SMT / tail-breach tests
      * 180-day 1h klines (2026-06-11 .. 2026-12-08) for 1h lead-lag / MTF / round-number tests
      * 3-year 8h funding rates (2024-01-01 .. 2026-12-08)
      * 30-day 1h Binance Futures positioning ratios (topLongShortPositionRatio,
        globalLongShortAccountRatio, openInterestHist) for M001
  - 5 Binance TRADIFI_PERPETUAL 1h klines (XAUUSDT, XAGUSDT, TSLAUSDT, NVDAUSDT, CLUSDT) for M004
  - 300 live Binance Copy-Trade leaders (ROI-ranked + PnL-ranked) for M025

Strict safety: READ-ONLY public endpoints. No credentials. No trading.
"""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
CACHE_PATH = REPO_ROOT / "paper_ledger" / "untested_26_cache.json"

# 30-coin USDT perpetual universe spanning large-cap, mid-cap, and smaller/illiquid tiers
# (All pre-2024 onboarded on Binance Futures so zero mid-sample missingness/survivorship bias within 2024-2026)
UNIVERSE_30: list[str] = [
    # Tier 1: Large-cap majors (10)
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT",
    "DOGEUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT", "LTCUSDT",
    # Tier 2: Mid-cap L1/L2/DeFi (10)
    "DOTUSDT", "UNIUSDT", "ATOMUSDT", "NEARUSDT", "APTUSDT",
    "ARBUSDT", "OPUSDT", "SUIUSDT", "INJUSDT", "AAVEUSDT",
    # Tier 3: Smaller / lower-liquidity alts (10)
    "CRVUSDT", "LDOUSDT", "FILUSDT", "ICPUSDT", "ALGOUSDT",
    "SANDUSDT", "MANAUSDT", "DYDXUSDT", "SUSHIUSDT", "COMPUSDT",
]

TRADFI_5: list[str] = ["XAUUSDT", "XAGUSDT", "TSLAUSDT", "NVDAUSDT", "CLUSDT"]

START_3Y_MS = int(dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
START_2Y_MS = int(dt.datetime(2025, 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
START_180D_MS = int(dt.datetime(2026, 6, 11, tzinfo=dt.timezone.utc).timestamp() * 1000)
END_MS = int(dt.datetime(2026, 12, 8, 12, 0, tzinfo=dt.timezone.utc).timestamp() * 1000)


def _http_json(url: str, method: str = "GET", body: dict[str, Any] | None = None, retries: int = 3) -> Any:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url,
                method=method,
                data=(json.dumps(body).encode("utf-8") if body is not None else None),
                headers={"User-Agent": "QuantLabResearch/1.0", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            last_err = exc
            time.sleep(0.4 * (attempt + 1))
    raise RuntimeError(f"HTTP failed for {url}: {last_err}")


def fetch_klines_range(symbol: str, interval: str, start_ms: int, end_ms: int) -> list[list[float]]:
    """Fetch paginated Binance Futures klines -> compact [ts_ms, o, h, l, c, qvol, tb_qvol]."""
    out: list[list[float]] = []
    cur = start_ms
    step_ms = {"1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}[interval]
    while cur < end_ms:
        url = (
            f"https://fapi.binance.com/fapi/v1/klines?"
            f"symbol={symbol}&interval={interval}&startTime={cur}&endTime={end_ms}&limit=1500"
        )
        rows = _http_json(url)
        if not rows:
            break
        for r in rows:
            ts = int(r[0])
            if ts >= end_ms:
                continue
            out.append([
                ts,
                float(r[1]),
                float(r[2]),
                float(r[3]),
                float(r[4]),
                float(r[7]),   # quoteAssetVolume
                float(r[10]),  # takerBuyQuoteAssetVolume
            ])
        last_ts = int(rows[-1][0])
        if last_ts <= cur:
            break
        cur = last_ts + step_ms
        if len(rows) < 1500:
            break
    # Deduplicate by timestamp
    seen: dict[int, list[float]] = {}
    for row in out:
        seen[int(row[0])] = row
    return [seen[k] for k in sorted(seen)]


def fetch_funding_range(symbol: str, start_ms: int, end_ms: int) -> list[list[float]]:
    """Fetch paginated Binance Futures funding rates -> [ts_ms, rate]."""
    out: list[list[float]] = []
    cur = start_ms
    while cur < end_ms:
        url = (
            f"https://fapi.binance.com/fapi/v1/fundingRate?"
            f"symbol={symbol}&startTime={cur}&endTime={end_ms}&limit=1000"
        )
        rows = _http_json(url)
        if not rows:
            break
        for r in rows:
            ts = int(r["fundingTime"])
            if ts >= end_ms:
                continue
            out.append([ts, float(r["fundingRate"])])
        last_ts = int(rows[-1]["fundingTime"])
        if last_ts <= cur:
            break
        cur = last_ts + 1
        if len(rows) < 1000:
            break
    seen: dict[int, float] = {}
    for ts, rate in out:
        seen[int(ts)] = rate
    return [[ts, seen[ts]] for ts in sorted(seen)]


def fetch_positioning_30d(symbol: str) -> dict[str, list[list[float]]]:
    """Fetch max available (last 30d = 500x2 or 500 bars) 1h top position & global account L/S ratios."""
    result: dict[str, list[list[float]]] = {"top_pos": [], "global_acc": [], "oi": []}
    endpoints = [
        ("top_pos", "topLongShortPositionRatio", "longShortRatio"),
        ("global_acc", "globalLongShortAccountRatio", "longShortRatio"),
        ("oi", "openInterestHist", "sumOpenInterestValue"),
    ]
    for key, ep, field in endpoints:
        try:
            url = f"https://fapi.binance.com/futures/data/{ep}?symbol={symbol}&period=1h&limit=500"
            rows = _http_json(url)
            if isinstance(rows, list):
                pts = [[int(r["timestamp"]), float(r[field])] for r in rows if field in r]
                # Try one older page before earliest timestamp (Binance holds ~30d = 720h)
                if pts:
                    earliest = pts[0][0]
                    url2 = (
                        f"https://fapi.binance.com/futures/data/{ep}?"
                        f"symbol={symbol}&period=1h&endTime={earliest - 1}&limit=500"
                    )
                    rows2 = _http_json(url2)
                    if isinstance(rows2, list):
                        pts = [[int(r["timestamp"]), float(r[field])] for r in rows2 if field in r] + pts
                seen = {int(ts): val for ts, val in pts}
                result[key] = [[ts, seen[ts]] for ts in sorted(seen)]
        except Exception:
            result[key] = []
    return result


def fetch_binance_copy_leaders() -> dict[str, Any]:
    """Fetch 300 live Binance Copy-Trade leaders (top 200 by ROI + top 100 by PnL) for M025."""
    url = "https://www.binance.com/bapi/futures/v1/friendly/future/copy-trade/home-page/query-list"
    records: dict[str, dict[str, Any]] = {}
    roi_top_ids: list[str] = []
    pnl_top_ids: list[str] = []
    total_reported = 0

    for data_type, pages, bucket in [("ROI", 10, roi_top_ids), ("PNL", 5, pnl_top_ids)]:
        for page in range(1, pages + 1):
            payload = {
                "pageNumber": page,
                "pageSize": 20,
                "timeRange": "30D",
                "dataType": data_type,
                "favoriteOnly": False,
                "hideFull": False,
                "nickname": "",
                "order": "DESC",
                "userAsset": 0,
                "portfolioType": "ALL",
            }
            resp = _http_json(url, method="POST", body=payload)
            data = resp.get("data") or {}
            if not total_reported and data.get("total"):
                total_reported = int(data["total"])
            rows = data.get("list") or []
            for row in rows:
                pid = str(row.get("leadPortfolioId") or "")
                if not pid:
                    continue
                bucket.append(pid)
                records[pid] = {
                    "id": pid,
                    "roi": float(row.get("roi") or 0.0),
                    "pnl": float(row.get("pnl") or 0.0),
                    "aum": float(row.get("aum") or 0.0),
                    "copyAum": float(row.get("copyAum") or 0.0),
                    "copierPnl": float(row.get("copierPnl") or 0.0),
                    "mdd": float(row.get("mdd") or 0.0),
                    "winRate": float(row.get("winRate") or 0.0),
                    "currentCopyCount": int(row.get("currentCopyCount") or 0),
                    "tradFiTag": row.get("tradFiTag"),
                }
    return {
        "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "venue": "Binance Futures Copy Trading (30D)",
        "total_leaders_reported": total_reported,
        "unique_sampled": len(records),
        "roi_ranked_ids": roi_top_ids,
        "pnl_ranked_ids": pnl_top_ids,
        "leaders": records,
    }


def fetch_symbol_bundle(symbol: str) -> tuple[str, dict[str, Any]]:
    daily_3y = fetch_klines_range(symbol, "1d", START_3Y_MS, END_MS)
    k4h_2y = fetch_klines_range(symbol, "4h", START_2Y_MS, END_MS)
    k1h_180d = fetch_klines_range(symbol, "1h", START_180D_MS, END_MS)
    funding_3y = fetch_funding_range(symbol, START_3Y_MS, END_MS)
    pos_30d = fetch_positioning_30d(symbol)
    return symbol, {
        "daily_3y": daily_3y,
        "k4h_2y": k4h_2y,
        "k1h_180d": k1h_180d,
        "funding_3y": funding_3y,
        "pos_30d": pos_30d,
    }


def fetch_tradfi_bundle(symbol: str) -> tuple[str, list[list[float]]]:
    # TradFi perps launched Dec 2025..Apr 2026; fetch all available 1h bars from 2025-12-01
    start_ms = int(dt.datetime(2025, 12, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)
    return symbol, fetch_klines_range(symbol, "1h", start_ms, END_MS)


def main() -> None:
    t0 = time.time()
    print(f"Fetching 30-coin panel + 5 TradFi perps + Binance Copy-Trade leaders...")
    crypto: dict[str, Any] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_symbol_bundle, s) for s in UNIVERSE_30]
        for fut in concurrent.futures.as_completed(futs):
            sym, bundle = fut.result()
            crypto[sym] = bundle
            print(
                f"  {sym:10s}: 1d={len(bundle['daily_3y']):4d} 4h={len(bundle['k4h_2y']):4d} "
                f"1h={len(bundle['k1h_180d']):4d} fr={len(bundle['funding_3y']):4d} "
                f"top_pos={len(bundle['pos_30d']['top_pos']):3d}"
            )

    tradfi: dict[str, list[list[float]]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(fetch_tradfi_bundle, s) for s in TRADFI_5]
        for fut in concurrent.futures.as_completed(futs):
            sym, rows = fut.result()
            tradfi[sym] = rows
            print(f"  TradFi {sym:10s}: 1h={len(rows):4d}")

    copy_leaders = fetch_binance_copy_leaders()
    print(
        f"  Copy-Trade: reported={copy_leaders['total_leaders_reported']}, "
        f"sampled={copy_leaders['unique_sampled']}, roi_ids={len(copy_leaders['roi_ranked_ids'])}"
    )

    payload = {
        "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "universe_30": UNIVERSE_30,
        "tradfi_5": TRADFI_5,
        "crypto": crypto,
        "tradfi_1h": tradfi,
        "copy_leaders": copy_leaders,
    }
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload), encoding="utf-8")
    os.replace(tmp, CACHE_PATH)
    elapsed = time.time() - t0
    size_mb = CACHE_PATH.stat().st_size / (1024 * 1024)
    print(f"Saved {CACHE_PATH} ({size_mb:.2f} MB) in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
