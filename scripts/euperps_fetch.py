"""EUPERPS fetcher (x_euperps_v1, R878): EU-regulated perp venues as the next instance of CARRY_KHL (2026-12-23).

Writes data/euperps_20261223/ (raw/<name> as served; URL, parameters, UTC time, HTTP status and sha256 of every
response in fetch_log.jsonl):
- static: docs, contract specs, fee pages, FAQ and market lists of Bitstamp, One Trading and Coinbase EU (read live;
  pages that carry a live funding or price value are not fetched);
- bitstamp_probe: one funding_rate_history request per market bounded to end before 2026-10-01 (since/until), to
  learn how far back the venue serves (its docs say 30 days at most);
- onetrading: One Trading's public funding-rate history, bounded by `to` (exclusive) <= 2026-10-01 at request time,
  in windows of at most 7 days (the docs' default window).

Data rule (w6_common): no venue row at or after 2026-10-01 is requested. Every time-series request carries an end
bound before CUT_S. As a second line of defence, a response that still holds a row stamped at or after the cut is not
written: only its status and row count are logged (`bound_violated`), so nothing past the cut is stored or used.

- bitstamp_funding / bitstamp_ohlc: every crypto perp's settled funding (30-day windows) and daily candles, all
  bounded before 2026-10-01; t0: writes experiments/x_euperps_v1/t0_feasibility.json from the log;
- forward (T2, from 2027-07-01 only): the window 2026-10-01..2027-06-30 into data/euperps_fwd_20270701/.

usage: python scripts/euperps_fetch.py static|bitstamp_probe|bitstamp_funding|bitstamp_ohlc|onetrading|t0|forward
"""
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "euperps_20261223"
RAW = OUT / "raw"
LOG = OUT / "fetch_log.jsonl"
UA = "Mozilla/5.0 (X11; Linux x86_64) research-lab static-facts fetch"
CUT = datetime(2026, 10, 1, tzinfo=timezone.utc)
CUT_S = int(CUT.timestamp())                    # 1790812800

STATIC = {
    # Bitstamp by Robinhood (Bitstamp Financial Services, MiFID II MTF)
    "bs_api_docs.html": "https://www.bitstamp.net/api/",
    "bs_trading_information.html": "https://www.bitstamp.net/derivatives/perpetual-futures/trading-information/",
    "bs_contract_specifications.html":
        "https://www.bitstamp.net/derivatives/perpetual-futures/contract-specifications/",
    "bs_faq_pricing_index_funding.html": "https://www.bitstamp.net/faq/pricing-index-and-funding-mechanism/",
    "bs_faq_funding_calc.html": "https://www.bitstamp.net/faq/how-is-the-funding-rate-calculated/",
    "bs_perpetual_futures.html": "https://www.bitstamp.net/perpetual-futures/",
    "bs_fee_schedule.html": "https://www.bitstamp.net/fee-schedule/",
    "bs_launch_blog.html": "https://blog.bitstamp.net/post/bitstamp-by-robinhood-announces-general-launch-for-"
                           "crypto-perpetual-futures-for-institutional-and-retail-investors/",
    "bs_markets.json": "https://www.bitstamp.net/api/v2/markets/",
    # One Trading (ONEX futures; docs served as markdown for LLM readers)
    "ot_llms.txt": "https://docs.onetrading.com/llms.txt",
    "ot_funding_methodology.md": "https://docs.onetrading.com/llms.mdx/docs/exchange/funding-rate-methodology.md",
    "ot_funding_rate_history.md":
        "https://docs.onetrading.com/llms.mdx/docs/exchange/rest/futures/funding-rate-history.md",
    "ot_funding_schedule.md": "https://docs.onetrading.com/llms.mdx/docs/exchange/rest/futures/funding-schedule.md",
    "ot_futures_positions.md": "https://docs.onetrading.com/llms.mdx/docs/exchange/rest/futures/positions.md",
    "ot_futures_introduction.md": "https://docs.onetrading.com/llms.mdx/docs/exchange/futures-introduction.md",
    "ot_faq_perp_to_dated.html": "https://support.onetrading.com/hc/en-gb/articles/"
                                 "45990421711505-FAQs-From-Perpetual-Futures-to-Dated-Futures",
    "ot_faq_five_year.html": "https://support.onetrading.com/hc/en-gb/articles/"
                             "34862729268241-What-are-5-Year-Crypto-Dated-Futures",
    # Coinbase (EU perpetual-style futures via its MiFID entity)
    "cb_blog_eu_futures.html": "https://www.coinbase.com/blog/futures-contracts-europe",
    "cb_help_funding_rate.html": "https://help.coinbase.com/derivatives/perpetual-style-futures/funding-rate",
}
_last = {}


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url, name, params=None, timeout=60, store=True, check=None):
    """GET url?params, throttled to <= 2 requests/s per host, backing off on 429; log URL/params/UTC/status/sha256.

    check(body) -> (ok, info): when given and ok is False, the body is not written (bound violated)."""
    full = url + ("?" + urllib.parse.urlencode(params) if params else "")
    host = url.split("/")[2]
    wait = 0.6 - (time.time() - _last.get(host, 0.0))
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(full, headers={"User-Agent": UA, "Accept": "*/*"})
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
        except Exception as e:                   # network error: log and move on
            status, body = f"error:{type(e).__name__}", str(e).encode()
            time.sleep(2)
    _last[host] = time.time()
    rec = {"utc": _now(), "url": url, "params": params or {}, "file": f"raw/{name}", "status": status,
           "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
    if check is not None:
        ok, info = check(body)
        rec.update(info)
        if not ok:
            store = False
            rec["file"] = None
            rec["bound_violated"] = True
    if store:
        (RAW / name).parent.mkdir(parents=True, exist_ok=True)
        (RAW / name).write_bytes(body)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(rec["status"], rec["bytes"], name, {k: v for k, v in rec.items() if k in ("rows", "max_ts", "bound_violated")})
    return status, body if store else b""


def _stamps_before_cut(body, rows_key, ts_key, scale):
    """(ok, info) for a JSON body whose rows carry a timestamp; ok only if every stamp is before the cut."""
    try:
        d = json.loads(body)
    except Exception:
        return True, {"rows": 0, "json": False}
    rows = d.get(rows_key, []) if isinstance(d, dict) else (d if isinstance(d, list) else [])
    ts = []
    for r in rows if isinstance(rows, list) else []:
        v = r.get(ts_key) if isinstance(r, dict) else None
        if v is None:
            continue
        try:
            ts.append(float(v) / scale)
        except (TypeError, ValueError):
            ts.append(datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp())
    bad = sum(t >= CUT_S for t in ts)
    info = {"rows": len(ts)}
    if ts and not bad:
        info["min_ts"], info["max_ts"] = int(min(ts)), int(max(ts))
    return bad == 0, info


def static():
    for name, url in STATIC.items():
        get(url, name)


BS_COINS = ["btc", "eth", "sol", "xrp", "doge", "ada", "link", "hype", "sui", "avax", "near", "ena", "tao", "zec",
            "aster", "paxg", "lit"]


def bitstamp_probe():
    """One bounded request per crypto perp: since 2026-04-01, until 2026-09-30 23:59:59 (both before the cut)."""
    since = int(datetime(2026, 4, 1, tzinfo=timezone.utc).timestamp())
    until = CUT_S - 1
    for c in BS_COINS:
        sym = f"{c}usd-perp"
        get(f"https://www.bitstamp.net/api/v2/funding_rate_history/{sym}/", f"bs_frh_probe_{sym}.json",
            params={"since_timestamp": since, "until_timestamp": until, "limit": 1000},
            check=lambda b: _stamps_before_cut(b, "funding_rate_history", "timestamp", 1.0))


BS_START = datetime(2025, 1, 1, tzinfo=timezone.utc)


def bitstamp_funding():
    """Every crypto perp's settled funding, BS_START..2026-09-30 23:59:59, in 30-day windows (the API's maximum
    span; limit 100 >= 90 settlements per window). until_timestamp < cut on every request."""
    chk = lambda b: _stamps_before_cut(b, "funding_rate_history", "timestamp", 1.0)
    for c in BS_COINS:
        sym = f"{c}usd-perp"
        a = BS_START
        while a < CUT:
            b = min(a + timedelta(days=30), CUT)
            until = int(b.timestamp()) - 1
            assert until < CUT_S
            get(f"https://www.bitstamp.net/api/v2/funding_rate_history/{sym}/", f"bs_frh/{sym}_{a:%Y%m%d}.json",
                params={"since_timestamp": int(a.timestamp()), "until_timestamp": until, "limit": 100}, check=chk)
            a = b


def bitstamp_ohlc():
    """Daily candles (open time stamps) of every crypto perp, the last one opening 2026-09-30 00:00 and closing at
    the cut; `end` is the bound (the docs: with start and end, end is used and `limit` candles are returned)."""
    end = CUT_S - 86400
    chk = lambda b: _stamps_before_cut(json.dumps(json.loads(b).get("data", {})).encode() if b[:1] == b"{" else b,
                                       "ohlc", "timestamp", 1.0)
    for c in BS_COINS:
        sym = f"{c}usd-perp"
        get(f"https://www.bitstamp.net/api/v2/ohlc/{sym}/", f"bs_ohlc/{sym}_1d.json",
            params={"step": 86400, "limit": 1000, "end": end, "exclude_current_candle": "true"}, check=chk)


OT_BASE = "https://api.onetrading.com/fast/v1"
OT_CODES = ["BTC_USD_P", "ETH_USD_P", "XRP_USD_P", "SOL_USD_P", "LTC_USD_P", "SUI_USD_P", "TAO_USD_P",
            "DOGE_USD_P", "LINK_USD_P", "ADA_USD_P", "BTC_EUR_P", "ETH_EUR_P", "SOL_EUR_P", "XRP_EUR_P"]


def onetrading():
    """Settled funding per instrument, 2024-01-01..2026-10-01 (`to` exclusive), in ranges of at most 366 days,
    paged with the opaque cursor (limit 100, ascending)."""
    edges = ["2024-01-01T00:00:00Z", "2025-01-01T00:00:00Z", "2026-01-01T00:00:00Z", "2026-10-01T00:00:00Z"]
    for code in OT_CODES:
        for a, b in zip(edges[:-1], edges[1:]):
            assert datetime.fromisoformat(b.replace("Z", "+00:00")) <= CUT
            cursor, page = None, 0
            while True:
                params = {"instrument_code": code, "from": a, "to": b, "limit": 100, "order": "ASC"}
                if cursor:
                    params["cursor"] = cursor
                st, body = get(f"{OT_BASE}/funding-rate/history", f"ot_frh/{code}_{a[:10]}_p{page:03d}.json",
                               params=params, check=_ot_check)
                try:
                    cursor = json.loads(body).get("cursor") if st == 200 and body else None
                except Exception:
                    cursor = None
                page += 1
                if not cursor or page > 200:
                    break


def _ot_check(body):
    """One Trading rows: find the list and its time key whatever the envelope; ok only if all stamps < cut."""
    try:
        d = json.loads(body)
    except Exception:
        return True, {"rows": 0, "json": False}
    rows = d
    if isinstance(d, dict):
        rows = next((v for v in d.values() if isinstance(v, list)), [])
    ts = []
    for r in rows:
        if not isinstance(r, dict):
            continue
        for k in ("time", "timestamp", "funding_time", "period_end", "settled_at", "end_time"):
            if k in r:
                v = r[k]
                try:
                    x = float(v)
                    x = x / 1e9 if x > 1e17 else x / 1e6 if x > 1e14 else x / 1e3 if x > 1e11 else x
                except (TypeError, ValueError):
                    x = datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
                ts.append(x)
                break
    bad = sum(t >= CUT_S for t in ts)
    info = {"rows": len(rows)}
    if ts and not bad:
        info["min_ts"], info["max_ts"] = int(min(ts)), int(max(ts))
    return bad == 0, info


T0_FACTS = {
    "bitstamp": {
        "entity": "Bitstamp Financial Services (BFS), MiFID II MTF; Bitstamp Europe S.A. (CSSF) for crypto custody",
        "product": "perpetual (no expiry), linear, USD-settled; 24 perps: 17 crypto (market_type PERPETUAL, "
                   "has_market_hours false) and 7 FX/ETF/commodity (has_market_hours true)",
        "funding_interval": "8 h, settlements stamped 00:00, 08:00, 16:00 UTC (FAQ; the stamps of the history)",
        "formula": "premium of the perp over the index plus an interest term (FAQ 'How is the funding rate "
                   "calculated?'); index = median of several index providers (trading information); clamp and cap "
                   "not read (pages behind an Incapsula wall for scripts, Wayback holds only the wall)",
        "not_applied": "trading information section 1.5: funding frequency 'every 8 hours (see Section 1.5 for "
                       "applicability outside of Index Publishing Hours)': payments are not applied outside index "
                       "publishing hours, i.e. on the market-hours perps (FX, ETF, commodities); the 17 crypto perps "
                       "have 24/7 indices (has_market_hours false)",
        "fees_eea_retail": "-0.5 bp maker (rebate) / 1.5 bp taker, no tiers (perpetual-futures page, search extract)",
        "leverage": "max_leverage 10 on BTC/ETH in api/v2/markets; up to 10x depending on contract",
        "france": "general launch 2026-04-09 for EU retail and institutions under MiFID II (launch blog); "
                  "French residency not checked against a register",
        "history_endpoint": "GET /api/v2/funding_rate_history/{market}/?since_timestamp&until_timestamp&limit; span "
                            "per request at most 30 days (docs: 'max 30 days'), limit <= 100 (1000 -> HTTP 400); "
                            "full history served in 30-day windows (BTC/ETH/SOL/XRP from 2025-02-21); bounded by "
                            "until_timestamp",
    },
    "onetrading": {
        "entity": "One Trading (ONEX), EU-regulated; 'Countries' API: France allowedResidency true, retail products "
                  "SPOT, EQUITY_FUTURE, EQUITY_INDEX_FUTURE, DATED_FUTURE",
        "product": "five-year dated futures with funding (expiry 2031-04-20) on 10 crypto coins; positions opened "
                   "before 2026-04-23 11:00 UTC are legacy PERP; EUR perps BTC/ETH/SOL/XRP_EUR_P CLOSED",
        "funding_interval": "4 h (00, 04, 08, 12, 16, 20 UTC), 24/7",
        "formula": "fr = (pd/480) [Pbar + clamp(r' - Pbar, -beta, beta)], Pbar = linearly time-weighted 1-minute "
                   "premium (settlement - index)/index, r = per-market annual interest differential converted to the "
                   "period, final cap +-tau (funding-rate methodology doc)",
        "fees_eea_retail": "futures tier 0 (< $10k 30-day volume): maker 10 bp, taker 20 bp; 4/8 bp from $10k",
        "history_endpoint": "GET /fast/v1/funding-rate/history?instrument_code&from&to&limit<=100&cursor&order; "
                            "public (security: []); from >= 2024-01-01, to exclusive, span <= 366 days",
    },
    "coinbase_eu": {
        "entity": "Coinbase's MiFID entity, Coinbase Advanced users in 26 European countries incl. France "
                  "(blog 2026-03-09)",
        "product": "perpetual-style futures: 5-year expiry, hourly funding, settled once per day; also dated futures",
        "leverage": "up to 10x on BTC, ETH and equity indices, 4-5x on others",
        "fees": "as low as 0.02% per contract, exclusive of NFA, exchange and clearing fees",
        "history_endpoint": "Coinbase Derivatives Exchange GET /rest/funding-rate (api.exchange.fairx.net) needs "
                            "CB-ACCESS-KEY/TIMESTAMP/PASSPHRASE/SIGNATURE headers: no credentials, not called; "
                            "no public bounded history found",
    },
}


def t0_record():
    """experiments/x_euperps_v1/t0_feasibility.json: the facts above with every source's URL, UTC and sha256."""
    L = [json.loads(x) for x in LOG.read_text().splitlines()]
    src = [{k: r.get(k) for k in ("utc", "url", "status", "bytes", "sha256", "file")} for r in L
           if r.get("file") and "/" not in r["file"][4:] and not r["file"].startswith(("raw/bs_frh", "raw/ot_frh"))]
    extra = [{"utc": "2026-12-23T14:43Z", "url": "https://www.coinbase.com/en-es/blog/futures-contracts-europe",
              "via": "web fetch tool (text extract)", "note": "urllib got HTTP 403"},
             {"utc": "2026-12-23T14:35Z", "url": "https://www.bitstamp.net/perpetual-futures/",
              "via": "web search extract", "note": "fees, funding, leverage lines; script fetch HTTP 200 Incapsula stub"},
             {"utc": "2026-12-23T14:36Z",
              "url": "https://www.bitstamp.net/derivatives/perpetual-futures/trading-information/",
              "via": "web search extract", "note": "section 1.5 lines; script and fetch tool blocked"}]
    out = {"made_utc": _now(), "venues": T0_FACTS, "sources": src, "sources_not_hashable": extra}
    p = ROOT / "experiments" / "x_euperps_v1" / "t0_feasibility.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1) + "\n")
    print(p, len(src), "sources")


FWD_START = datetime(2026, 10, 1, tzinfo=timezone.utc)
FWD_END = datetime(2027, 7, 1, tzinfo=timezone.utc)   # exclusive; R569's reservation ends 2027-06-30
FWD_OUT = ROOT / "data" / "euperps_fwd_20270701"
HL_COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "LINK", "HYPE", "SUI", "AVAX", "ENA", "TAO", "ASTER", "PAXG",
            "NEAR", "ZEC", "LIT"]


def _post(url, payload, name):
    """POST JSON (Hyperliquid info), throttled and logged like get()."""
    host = url.split("/")[2]
    wait = 0.6 - (time.time() - _last.get(host, 0.0))
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"User-Agent": UA,
                                 "Content-Type": "application/json"})
    status, body = None, b""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                status, body = r.status, r.read()
            break
        except urllib.error.HTTPError as e:
            status, body = e.code, e.read() if hasattr(e, "read") else b""
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            break
        except Exception as e:
            status, body = f"error:{type(e).__name__}", str(e).encode()
            time.sleep(2)
    _last[host] = time.time()
    rec = {"utc": _now(), "url": url, "params": payload, "file": f"raw/{name}", "status": status,
           "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    return status, body


def forward():
    """T2's window [2026-10-01, 2027-07-01), fetched once from 2027-07-01 with requests bounded to end before
    2027-07-01: Bitstamp funding (30-day windows) and daily candles, Hyperliquid fundingHistory and 1d candles."""
    global OUT, RAW, LOG, CUT, CUT_S
    if datetime.now(timezone.utc) < FWD_END:
        raise SystemExit("the forward window is read from 2027-07-01 (R569 reserves Kraken/HL rows until 2027-06-30)")
    OUT, CUT = FWD_OUT, FWD_END
    RAW, LOG, CUT_S = OUT / "raw", OUT / "fetch_log.jsonl", int(FWD_END.timestamp())
    end_ms = CUT_S * 1000 - 1
    chk = lambda b: _stamps_before_cut(b, "funding_rate_history", "timestamp", 1.0)
    for c in BS_COINS:
        sym = f"{c}usd-perp"
        a = FWD_START
        while a < CUT:
            b = min(a + timedelta(days=30), CUT)
            get(f"https://www.bitstamp.net/api/v2/funding_rate_history/{sym}/", f"bs_frh/{sym}_{a:%Y%m%d}.json",
                params={"since_timestamp": int(a.timestamp()), "until_timestamp": int(b.timestamp()) - 1,
                        "limit": 100}, check=chk)
            a = b
        get(f"https://www.bitstamp.net/api/v2/ohlc/{sym}/", f"bs_ohlc/{sym}_1d.json",
            params={"step": 86400, "limit": 1000, "end": CUT_S - 86400, "exclude_current_candle": "true"})
    url = "https://api.hyperliquid.xyz/info"
    for c in HL_COINS:
        rows, start = [], int(FWD_START.timestamp() * 1000) - 30 * 86_400_000
        while start < end_ms:
            st, body = _post(url, {"type": "fundingHistory", "coin": c, "startTime": start, "endTime": end_ms},
                             f"hl_funding/{c}_{start}.json")
            page = json.loads(body) if st == 200 else []
            page = [r for r in page if int(r["time"]) <= end_ms]
            if not page:
                break
            rows += page
            start = int(page[-1]["time"]) + 1
        (RAW / "hl_funding").mkdir(parents=True, exist_ok=True)
        (RAW / "hl_funding" / f"{c}.json").write_text(json.dumps(rows))
        st, body = _post(url, {"type": "candleSnapshot", "req": {"coin": c, "interval": "1d",
                               "startTime": int(FWD_START.timestamp() * 1000) - 30 * 86_400_000,
                               "endTime": end_ms}}, f"hl_candles/{c}.json")
        (RAW / "hl_candles").mkdir(parents=True, exist_ok=True)
        cand = [r for r in (json.loads(body) if st == 200 else []) if int(r["t"]) + 86_400_000 <= end_ms + 1]
        (RAW / "hl_candles" / f"{c}.json").write_text(json.dumps(cand))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "static"
    {"static": static, "bitstamp_probe": bitstamp_probe, "bitstamp_funding": bitstamp_funding,
     "bitstamp_ohlc": bitstamp_ohlc, "onetrading": onetrading, "forward": forward, "t0": t0_record}[mode]()
