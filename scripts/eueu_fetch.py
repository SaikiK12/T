"""x_eueu_v1 (R924) T3: fetch the forward window once, on or after 2027-06-30T01:00Z, with bounded requests.

Window: signals from 2026-11-20 (R275's 30-day return-correlation guard and 14-day lookback), scored intervals 2026-12-24 .. 2027-06-29, last day instant
2027-06-30 00:00 UTC (END). Every request ends at or before END; rows after END are refused by the reader
(scripts/run_x_eueu.py Forward). Nothing here runs before 2027-06-30T01:00Z.

- Bitstamp `funding_rate_history` (30-day windows, the API's maximum span; until_timestamp <= END) and daily `ohlc`
  (end = END - 1 day: the last candle opens 2027-06-29 and closes at END). Bitstamp keeps its full history
  (R878 T0), so no recorder is needed.
- One Trading `funding-rate/history` (from/to, `to` exclusive = END + 1 s, cursor pages); the 00:00 marks give the
  book's prices, as in R878. History is served from 2024-01-01 (R878 T0).
- Kraken: `historicalfundingrates` (no date bound in the API: it serves the last year; rows outside
  [START, END] are dropped before anything is written, the body's sha256 is logged) and charts v1 trade 1d candles
  (from/to bounded). Alternative: R509's forward root in its carrylane layout (`run_x_eueu.py read --kraken-root`),
  see campaign/handoffs/SHORTSEL.md question 1.

URL, parameters, UTC, HTTP status and sha256 of every response go to data/eueu_fwd_20270630/fetch_log.jsonl.

usage: python scripts/eueu_fetch.py forward [--pair kraken_bitstamp|kraken_onetrading|both] | plan
"""
import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "eueu_fwd_20270630"
UA = "Mozilla/5.0 (X11; Linux x86_64) research-lab forward read (R924)"
START = datetime(2026, 11, 20, tzinfo=timezone.utc)
END = datetime(2027, 6, 30, tzinfo=timezone.utc)          # the window's last day instant (included)
READ_FROM = datetime(2027, 6, 30, 1, 0, tzinfo=timezone.utc)
BS_COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LINK", "HYPE", "SUI", "AVAX", "ENA", "TAO", "ASTER", "PAXG",
            "NEAR", "ZEC"]
OT_COINS = ["BTC", "ETH", "XRP", "SOL", "LTC", "SUI", "TAO", "DOGE", "LINK", "ADA"]
KRAKEN = "https://futures.kraken.com"
OT_BASE = "https://api.onetrading.com/fast/v1"
_last = {}


def kraken_symbol(coin):
    c = pd.read_csv(ROOT / "data" / "allvenue_funding" / "kraken" / "contracts.csv")
    c = c[c.asset == f"{coin}USDT"]
    return None if c.empty else str(c.symbol.iloc[0])


def plan(pair="both"):
    """Every request of the forward fetch as (kind, url, params, file); no network."""
    coins = {"kraken_bitstamp": BS_COINS, "kraken_onetrading": OT_COINS}
    pairs = list(coins) if pair == "both" else [pair]
    s, e = int(START.timestamp()), int(END.timestamp())
    reqs = []
    for c in sorted({c for p in pairs for c in coins[p]}):
        sym = kraken_symbol(c)
        if sym:
            reqs.append(("kraken_funding", f"{KRAKEN}/derivatives/api/v4/historicalfundingrates", {"symbol": sym},
                         f"kraken_funding/{sym}.json"))
            reqs.append(("kraken_bars", f"{KRAKEN}/api/charts/v1/trade/{sym}/1d", {"from": s, "to": e},
                         f"kraken_bars/{sym}.json"))
    if "kraken_bitstamp" in pairs:
        for c in BS_COINS:
            sym = f"{c.lower()}usd-perp"
            a = START
            while a < END:
                b = min(a + timedelta(days=30), END)
                until = int(b.timestamp()) - (0 if b == END else 1)
                reqs.append(("bs_funding", f"https://www.bitstamp.net/api/v2/funding_rate_history/{sym}/",
                             {"since_timestamp": int(a.timestamp()), "until_timestamp": until, "limit": 100},
                             f"bs_frh/{sym}_{a:%Y%m%d}.json"))
                a = b
            reqs.append(("bs_bars", f"https://www.bitstamp.net/api/v2/ohlc/{sym}/",
                         {"step": 86400, "limit": 1000, "end": e - 86400, "exclude_current_candle": "true"},
                         f"bs_ohlc/{sym}_1d.json"))
    if "kraken_onetrading" in pairs:
        for c in OT_COINS:
            reqs.append(("ot_funding", f"{OT_BASE}/funding-rate/history",
                         {"instrument_code": f"{c}_USD_P", "from": f"{START:%Y-%m-%dT%H:%M:%SZ}",
                          "to": f"{END + timedelta(seconds=1):%Y-%m-%dT%H:%M:%SZ}", "limit": 100, "order": "ASC"},
                         f"ot_frh/{c}_USD_P"))
    return reqs


def bounds_ok(req):
    """True if a planned request cannot ask for a row after END (Kraken funding is bounded at parse, see keep_kraken)."""
    kind, _, q, _ = req
    e = int(END.timestamp())
    if kind == "bs_funding":
        return q["until_timestamp"] <= e
    if kind == "bs_bars":
        return q["end"] + 86400 <= e
    if kind == "kraken_bars":
        return q["to"] <= e
    if kind == "ot_funding":
        return datetime.fromisoformat(q["to"].replace("Z", "+00:00")) <= END + timedelta(seconds=1)
    return kind == "kraken_funding"


def keep_kraken(rows):
    """Kraken historicalfundingrates rows inside [START, END] (ISO timestamps); the rest is never written."""
    lo, hi = START, END
    out = []
    for r in rows:
        t = datetime.fromisoformat(str(r["timestamp"]).replace("Z", "+00:00"))
        if lo <= t <= hi:
            out.append({"timestamp": r["timestamp"], "relativeFundingRate": r["relativeFundingRate"]})
    return out


def keep_candles(candles):
    """Kraken 1d candles that open on or after START and close at or before END (finished bars only)."""
    lo, hi = int(START.timestamp() * 1000), int(END.timestamp() * 1000)
    return [c for c in candles if lo <= int(c["time"]) and int(c["time"]) + 86_400_000 <= hi]


def get(url, params, timeout=60):
    host = url.split("/")[2]
    wait = 0.6 - (time.time() - _last.get(host, 0.0))       # at most 2 requests a second per host
    if wait > 0:
        time.sleep(wait)
    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full, headers={"User-Agent": UA, "Accept": "application/json"})
    status, body = None, b""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                status, body = r.status, r.read()
            break
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read() if hasattr(e, "read") else b""
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            break
        except Exception as e:                               # network error: log and move on
            status, body = f"error:{type(e).__name__}", str(e).encode()
            time.sleep(2)
    _last[host] = time.time()
    return status, body


def log(rec):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def write(name, obj):
    p = OUT / "raw" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj))


def forward(pair="both", now=None):
    now = now or datetime.now(timezone.utc)
    if now < READ_FROM:
        raise SystemExit(f"the T3 window is fetched on or after {READ_FROM:%Y-%m-%dT%H:%MZ}; now {now:%Y-%m-%dT%H:%MZ}")
    reqs = plan(pair)
    assert all(bounds_ok(r) for r in reqs)
    for kind, url, q, name in reqs:
        if kind == "ot_funding":
            cursor, page = None, 0
            while True:
                qq = dict(q, **({"cursor": cursor} if cursor else {}))
                st, body = get(url, qq)
                log({"utc": f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}", "url": url, "params": qq,
                     "status": st, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()})
                d = json.loads(body) if st == 200 and body else {}
                write(f"{name}_{page:03d}.json", d)
                cursor, page = d.get("cursor"), page + 1
                if not cursor or page > 200:
                    break
            continue
        st, body = get(url, q)
        log({"utc": f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}", "url": url, "params": q, "status": st,
             "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()})
        d = json.loads(body) if st == 200 and body else {}
        if kind == "kraken_funding":
            write(name, keep_kraken(d.get("rates") or []))
        elif kind == "kraken_bars":
            write(name, {"candles": keep_candles(d.get("candles") or [])})
        else:
            write(name, d)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["forward", "plan"])
    ap.add_argument("--pair", default="both", choices=["both", "kraken_bitstamp", "kraken_onetrading"])
    a = ap.parse_args()
    if a.mode == "plan":
        for r in plan(a.pair):
            print(r[0], r[1], json.dumps(r[2]), "bounded" if bounds_ok(r) else "UNBOUNDED")
    else:
        forward(a.pair)
