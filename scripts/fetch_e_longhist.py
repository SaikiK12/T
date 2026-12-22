"""Fetch long daily price history for the e_tsmom_long lane (unit CLASSICS, wave 2): data/e_longhist/.

Sources, all public and keyless (2 requests per second at most, timeout on every call):
  - Bitstamp v2 OHLC (BTC/USD from 2011-08, ETH/USD from 2017-08), 1000 bars per request;
  - Coinbase Exchange candles (BTC-USD from 2015-07, ETH-USD from 2016-05), 300 bars per request;
  - Yahoo chart API (BTC-USD from 2014-09, ETH-USD from 2017-11), one request each;
  - Binance spot klines from data-api.binance.vision (the public market-data host; api.binance.com answers 451 here),
    1000 bars per request, for the fixed coin list below.

Every response is saved raw under data/e_longhist/raw/ (the bytes the parquet files are built from) and hashed in
docs/provenance/e_longhist.json. Bars are UTC days: the bar labelled D covers D 00:00 to D+1 00:00 UTC.
The reserved 2020 crypto sample (docs/GATES.md) is downloaded with the rest because the venues serve continuous
ranges, but the lane's runner drops every 2020 row before computing anything (see the PREREG).

Usage: python scripts/fetch_e_longhist.py [--end 2026-12-21]
"""
import argparse
import hashlib
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "e_longhist"
RAW = OUT / "raw"
UA = {"User-Agent": "Mozilla/5.0 (research; lab e_tsmom_long)"}

# Fixed before any price statistic: BTC, ETH and 18 large non-stablecoin coins with a Binance spot USDT pair listed
# before 2020 and still listed in December 2026. Current-survivor list (bias disclosed in the PREREG).
BINANCE = ["BTC", "ETH", "BNB", "XRP", "ADA", "DOGE", "TRX", "LINK", "BCH", "XLM", "LTC", "HBAR", "ETC", "ATOM",
           "ALGO", "VET", "XTZ", "NEO", "ZEC", "DASH"]

_last = [0.0]


def get(url: str, name: str, tries: int = 4) -> bytes:
    """GET with throttle (>= 0.55 s between calls), back-off on 429/5xx, raw bytes saved to RAW/name."""
    for k in range(tries):
        wait = 0.55 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
            (RAW / name).write_bytes(body)
            return body
        except urllib.error.HTTPError as e:
            if e.code in (429, 418) or e.code >= 500:
                time.sleep(5 * (k + 1))
                continue
            raise
        except Exception:
            time.sleep(3 * (k + 1))
    raise RuntimeError(f"failed after {tries} tries: {url}")


def ts(day: str) -> int:
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())


def bitstamp(pair: str, start: str, end: str) -> pd.DataFrame:
    rows, t, end_t = [], ts(start), ts(end)
    while t <= end_t:
        body = get(f"https://www.bitstamp.net/api/v2/ohlc/{pair}/?step=86400&limit=1000&start={t}",
                   f"bitstamp_{pair}_{t}.json")
        bars = json.loads(body)["data"]["ohlc"]
        if not bars:
            break
        rows += bars
        last = int(bars[-1]["timestamp"])
        if last + 86400 <= t:
            break
        t = last + 86400
    df = pd.DataFrame(rows).astype({"timestamp": int, "open": float, "high": float, "low": float, "close": float,
                                    "volume": float})
    df["day"] = pd.to_datetime(df["timestamp"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    return df.drop(columns="timestamp").drop_duplicates("day").query("day <= @end")


def coinbase(product: str, start: str, end: str) -> pd.DataFrame:
    rows, t, end_t = [], ts(start), ts(end)
    while t <= end_t:
        t2 = min(t + 299 * 86400, end_t)
        a = datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        b = datetime.fromtimestamp(t2, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        body = get(f"https://api.exchange.coinbase.com/products/{product}/candles?granularity=86400&start={a}&end={b}",
                   f"coinbase_{product}_{t}.json")
        rows += json.loads(body)
        t = t2 + 86400
    df = pd.DataFrame(rows, columns=["t", "low", "high", "open", "close", "volume"])
    df["day"] = pd.to_datetime(df["t"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    return df.drop(columns="t").drop_duplicates("day").sort_values("day").query("day <= @end")


def yahoo(symbol: str, end: str) -> pd.DataFrame:
    body = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1=0&period2={ts(end) + 86400}"
               f"&interval=1d", f"yahoo_{symbol}.json")
    r = json.loads(body)["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({"t": r["timestamp"], "open": q["open"], "high": q["high"], "low": q["low"],
                       "close": q["close"], "volume": q["volume"]})
    df["day"] = pd.to_datetime(df["t"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    return df.drop(columns="t").dropna(subset=["close"]).drop_duplicates("day").query("day <= @end")


def binance(sym: str, end: str) -> pd.DataFrame:
    rows, t, end_ms = [], ts("2017-01-01") * 1000, ts(end) * 1000
    while t <= end_ms:
        body = get(f"https://data-api.binance.vision/api/v3/klines?symbol={sym}&interval=1d&limit=1000&startTime={t}",
                   f"binance_{sym}_{t}.json")
        bars = json.loads(body)
        if not bars:
            break
        rows += bars
        t = int(bars[-1][0]) + 86400 * 1000
    df = pd.DataFrame(rows, columns=["t", "open", "high", "low", "close", "volume", "close_t", "quote_volume",
                                     "trades", "tb_base", "tb_quote", "ignore"])
    for c in ("open", "high", "low", "close", "volume", "quote_volume"):
        df[c] = df[c].astype(float)
    df["day"] = pd.to_datetime(df["t"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    return df[["day", "open", "high", "low", "close", "volume", "quote_volume", "trades"]].drop_duplicates("day") \
        .query("day <= @end")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--end", default="2026-12-21")
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    jobs = [("bitstamp_BTCUSD", lambda: bitstamp("btcusd", "2011-08-01", a.end)),
            ("bitstamp_ETHUSD", lambda: bitstamp("ethusd", "2017-08-01", a.end)),
            ("coinbase_BTCUSD", lambda: coinbase("BTC-USD", "2015-07-20", a.end)),
            ("coinbase_ETHUSD", lambda: coinbase("ETH-USD", "2016-05-18", a.end)),
            ("yahoo_BTCUSD", lambda: yahoo("BTC-USD", a.end)),
            ("yahoo_ETHUSD", lambda: yahoo("ETH-USD", a.end))]
    jobs += [(f"binance_{c}USDT", (lambda c=c: binance(f"{c}USDT", a.end))) for c in BINANCE]
    log = {}
    for name, fn in jobs:
        p = OUT / f"{name}.parquet"
        if p.exists():
            log[name] = "cached"
            continue
        try:
            df = fn()
            df.to_parquet(p, index=False)
            log[name] = f"{len(df)} bars {df['day'].min()}..{df['day'].max()}"
        except Exception as e:  # a blocked source is recorded, not fatal
            log[name] = f"FAILED {type(e).__name__}: {e}"
        print(name, log[name], flush=True)
    files = sorted(x for x in OUT.rglob("*") if x.is_file())
    hashes = [{"path": str(x.relative_to(OUT)), "bytes": x.stat().st_size,
               "sha256": hashlib.sha256(x.read_bytes()).hexdigest()} for x in files]
    combined = hashlib.sha256("".join(h["path"] + h["sha256"] for h in hashes).encode()).hexdigest()
    prov = {"folder": "data/e_longhist", "script": "scripts/fetch_e_longhist.py",
            "recorded_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "www.bitstamp.net/api/v2/ohlc (btcusd, ethusd); api.exchange.coinbase.com candles (BTC-USD, "
                      "ETH-USD); query1.finance.yahoo.com v8 chart (BTC-USD, ETH-USD); data-api.binance.vision "
                      "/api/v3/klines 1d (spot USDT pairs). Daily UTC bars; raw responses kept in raw/.",
            "coins_binance": BINANCE, "end_day": a.end, "jobs": log,
            "reserved_note": "2020 rows are present in the files; the e_tsmom_long runner drops them before any "
                             "statistic (docs/GATES.md reserved 2020 crypto sample).",
            "files": len(hashes), "bytes": sum(h["bytes"] for h in hashes), "combined_sha256": combined,
            "file_hashes": hashes}
    (ROOT / "docs" / "provenance" / "e_longhist.json").write_text(json.dumps(prov, indent=1) + "\n")
    print("files", len(hashes), "bytes", prov["bytes"], "combined", combined)


if __name__ == "__main__":
    main()
