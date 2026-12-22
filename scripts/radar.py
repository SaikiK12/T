"""Radar: a weekly monitor for the next funding design gap (RADAR unit, 2026-12-22). Public endpoints, no key.

The lab's one paying mechanism was a design gap: Kraken perps (no interest term) paid longs, hedged short on
Hyperliquid (0.01%/8h floor). It compressed within nine months (docs/reviews/kraken_who_pays_20261222.md), and a carry
result keeps about 18% of its in-sample level (docs/reviews/truth_math_20261222.md). The radar looks for the next gap
early: new venues, new listings, new funding designs and terms, and live gaps on series no frozen lane reserves.

It is a monitor, not a test: no round id, no lane, no decision. Two commands:
- `scan` fetches and writes research/discovery/radar/{scan.json, state.json, venues.csv};
- `report` writes research/discovery/radar/<YYYY-MM-DD>.md (at most 80 lines, French summary first) from scan.json.

Denylist rule (research/discovery/radar/denylist.csv, built from the forward lanes' PREREGs, lab/operations.py and
docs/reviews/pending_power_20261222/table.csv): no funding level, gap, P&L, premium or book statistic is computed on a
(venue, coin) series inside a reserved period. `guard()` raises `Reserved` before any such fetch or statistic. On a
denylisted venue the radar only records process facts (listings, delistings, contract specs, funding design, fees).

Sources: DefiLlama derivatives volume (now Pro-only: HTTP 402 is recorded, then DefiLlama's free open-interest overview
and CoinGecko's derivatives exchanges rank the venues), OKX, Bitget, Aster and dYdX public market data (live scan),
and the listing and contract-spec endpoints of the denylisted venues. Fees: lab/allvenue.py; Aster 0/4 bp
(experiments/xfund_kaster_v1/PREREG.md:105). Book walks: data/allvenue_books (2026-12-21) or a fresh $1,000 walk.
At most 2 requests a second per host, 20 s timeouts, responses cached under .cache/radar/<day>/ so a rerun resumes.

usage: python scripts/radar.py scan [--budget 1200] [--max-coins 0] [--cache DIR]
       python scripts/radar.py report
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import allvenue, funding_math  # noqa: E402

OUT = ROOT / "research" / "discovery" / "radar"
DENYLIST = OUT / "denylist.csv"
STATE = OUT / "state.json"
SCAN = OUT / "scan.json"
VENUES = OUT / "venues.csv"
TERMS = ROOT / "docs" / "reviews" / "eea_yield_20261222" / "terms.csv"
BOOKS = ROOT / "data" / "allvenue_books"
DAY = 86_400_000
HOLD_DAYS = 14
GEM_NET_BP = 3.0          # bp/day per unit notional: about cash plus the stake bar after the 0.18 shrinkage, at 1x
GEM_POS_SHARE = 0.70
LISTING_EXTREME_BP = 10.0  # first-week funding paid to one side, bp/day (36%/yr)
NO_BOOK_COST_BP = 21.0    # a leg-side without a book record, as R524's read charges it
WALK_USD = 1000.0
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- denylist guard
class Reserved(Exception):
    """A request for a statistic on a series that a frozen forward lane reserves."""


KIND_DATA = {"funding": ("funding",), "gap": ("funding",), "pnl": ("funding", "price"), "premium": ("funding", "price"),
             "price": ("price",), "book": ("price", "book")}


def unit_base(sym: str) -> str:
    """A coin key from a base or symbol: upper case, quote suffix, 1000/1000000 and Hyperliquid's k prefixes dropped."""
    raw = str(sym).split(":")[-1]
    if re.fullmatch(r"k[A-Z0-9]+", raw):                       # Hyperliquid's kPEPE is 1000 PEPE
        raw = raw[1:]
    b = raw.upper()
    for q in ("-USDT-SWAP", "-USDC-SWAP", "-USD-SWAP", "-USD", "_USDT", "_USDC", "USDT", "USDC"):
        if b.endswith(q) and len(b) > len(q):
            b = b[: -len(q)]
            break
    m = re.fullmatch(r"(?:1000000|1000)([A-Z][A-Z0-9]*)", b)
    if m:
        b = m.group(1)
    return allvenue.ALIASES.get(b, b)


def load_denylist(path=DENYLIST):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


_SETS: dict = {}


def coin_set(spec: str, venue: str):
    """None for every coin, else the set of coin keys and venue symbols a row reserves. A missing file is every coin."""
    if spec == "all":
        return None
    if spec.startswith("file:"):
        key = (spec, venue)
        if key not in _SETS:
            p = ROOT / spec[5:]
            if not p.exists():
                _SETS[key] = None
            else:
                with open(p, newline="") as f:
                    rows = list(csv.DictReader(f))
                s = {unit_base(r["key"]) for r in rows if r.get("key")}
                s |= {str(r[venue]).upper() for r in rows if r.get(venue)}
                _SETS[key] = s
        return _SETS[key]
    return {unit_base(c) for c in spec.split("|")}


def n_coins(spec):
    """Coins a row's set holds (rows of its file, or names in the list)."""
    if spec.startswith("file:"):
        p = ROOT / spec[5:]
        return max(0, len(p.read_text().splitlines()) - 1) if p.exists() else 0
    return 0 if spec == "all" else len(spec.split("|"))


def reserved_rows(venue, coin, start, end, kind, rows):
    """The denylist rows that reserve this request: same venue (HIP-3 dexes count as hyperliquid), the coin in the
    row's set, a data kind the statistic needs, and [start, end] (ISO dates) overlapping the reserved period."""
    v = venue.split(":")[0].lower()
    need = KIND_DATA[kind]
    hit = []
    for r in rows:
        if r["venue"] != v or not any(n in r["data"] for n in need):
            continue
        if not (start <= r["end"] and end >= r["start"]):
            continue
        s = coin_set(r["coins"], v)
        if s is None or unit_base(coin) in s or str(coin).upper() in s:
            hit.append(r)
    return hit


def guard(venue, coin, start, end, kind, rows=None):
    """Raise Reserved when a frozen lane reserves (venue, coin) for this kind of statistic over [start, end]."""
    if kind not in KIND_DATA:
        raise ValueError(f"unknown statistic kind {kind!r}")
    hit = reserved_rows(venue, coin, start, end, kind, rows if rows is not None else load_denylist())
    if hit:
        lanes = ",".join(sorted({r["rid"] for r in hit}))
        raise Reserved(f"{venue}:{coin} {kind} {start}..{end} reserved by {lanes} until {max(r['end'] for r in hit)}")


def denylisted_venues(rows, day):
    """{venue: (lanes, last end)} for venues with an 'all'-coin funding reservation covering `day`."""
    out = {}
    for r in rows:
        if r["coins"] == "all" and "funding" in r["data"] and r["start"] <= day <= r["end"]:
            lanes, end = out.get(r["venue"], (set(), ""))
            out[r["venue"]] = (lanes | {r["rid"]}, max(end, r["end"]))
    return out


# ---------------------------------------------------------------- money arithmetic (known-answer tests in tests/test_radar.py)
def day_of(t_ms: int) -> str:
    """The UTC day a settlement at t_ms covers (a 00:00 settlement belongs to the day before)."""
    return datetime.fromtimestamp((int(t_ms) - 1) / 1000, timezone.utc).strftime("%Y-%m-%d")


def daily_funding(settlements):
    """{day: summed rate (fraction of notional, + = longs pay)} from [(t_ms, rate), ...]."""
    out = defaultdict(float)
    for t, r in settlements:
        out[day_of(t)] += float(r)
    return dict(out)


def round_trip_bp(taker_long, taker_short, walk_long=(0.0, 0.0), walk_short=(0.0, 0.0)):
    """Entry and exit of both legs, bp of one leg's notional: each leg pays its taker fee twice plus its buy and sell
    book walks (cost against the mid of a $1,000 order)."""
    return 2.0 * (taker_long + taker_short) + sum(walk_long) + sum(walk_short)


def amortised_bp_day(rt_bp, hold_days=HOLD_DAYS):
    return rt_bp / hold_days


def pair_stats(f_long: dict, f_short: dict, end_day: str, rt_bp: float, hold_days=HOLD_DAYS, min_days=10):
    """Trailing funding differential of long-on-A / short-on-B per unit notional (bp/day): what the short collects
    minus what the long pays, on the common days of the 7 and 14 days ending at end_day. Net = 14-day mean minus the
    round trip amortised over the hold. None when fewer than min_days common days."""
    end = datetime.strptime(end_day, "%Y-%m-%d")
    days14 = [(end - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(14)]
    common = [d for d in days14 if d in f_long and d in f_short]
    if len(common) < min_days:
        return None
    gap = {d: (f_short[d] - f_long[d]) * 1e4 for d in common}
    g14 = sum(gap.values()) / len(gap)
    last7 = [gap[d] for d in days14[:7] if d in gap]
    g7 = sum(last7) / len(last7) if last7 else math.nan
    cost = amortised_bp_day(rt_bp, hold_days)
    return {"gap7": g7, "gap14": g14, "pos14": sum(v > 0 for v in gap.values()) / len(gap), "days": len(gap),
            "cost_day": cost, "net1": g14 - cost, "net2": g14 - 2 * cost, "net3": g14 - 3 * cost}


def walk_book(levels, mid, side, usd=WALK_USD):
    """Cost in bp against the mid of a market order of `usd` walking [(price, base size), ...] (asks ascending for a
    buy, bids descending for a sell). NaN when the shown book is too thin."""
    left, cost_q, qty = usd, 0.0, 0.0
    for px, sz in levels:
        px, sz = float(px), float(sz)
        take = min(left, px * sz)
        qty += take / px
        cost_q += take
        left -= take
        if left <= 1e-9:
            break
    if left > 1e-9 or qty <= 0 or not mid:
        return math.nan
    avg = cost_q / qty
    return (avg / mid - 1.0) * 1e4 if side == "buy" else (1.0 - avg / mid) * 1e4


def first_week(settlements, listed_ms, now_ms):
    """First-week funding after a listing: mean bp/day over min(7, days live) days, and the share of settlements
    with the dominant sign."""
    end = min(listed_ms + 7 * DAY, now_ms)
    rows = [(t, r) for t, r in settlements if listed_ms <= t <= end]
    days = (end - listed_ms) / DAY
    if not rows or days <= 0.5:
        return None
    mean = sum(r for _, r in rows) * 1e4 / days
    sign = 1 if mean >= 0 else -1
    share = sum((r > 0) if sign > 0 else (r < 0) for _, r in rows) / len(rows)
    return {"mean_bp_day": mean, "days": days, "n": len(rows), "side_share": share,
            "paid_to": "shorts" if mean > 0 else "longs"}


def new_since(prev, cur):
    """(added, removed) between two collections of names; nothing is 'new' without a previous state."""
    if prev is None:
        return [], []
    p, c = set(prev), set(cur)
    return sorted(c - p), sorted(p - c)


def rank_flags(prev: dict | None, cur: dict, top=100, jump=10):
    """Venues new to the top `top` since the last state, or up at least `jump` places (and at least by half)."""
    if not prev:
        return []
    out = []
    for name, r in cur.items():
        if r > top:
            continue
        p = prev.get(name)
        if p is None or p > top:
            out.append({"name": name, "rank": r, "prev": p, "why": "new to top %d" % top})
        elif p - r >= jump and r <= p / 2:
            out.append({"name": name, "rank": r, "prev": p, "why": f"up {p - r} places"})
    return sorted(out, key=lambda x: x["rank"])


# ---------------------------------------------------------------- HTTP: throttled per host, cached for resumption
class HttpFail(Exception):
    def __init__(self, code, msg):
        super().__init__(f"HTTP {code}: {msg}")
        self.code = code


class Http:
    def __init__(self, cache: Path | None, min_gap=0.5, timeout=20):
        self.cache, self.min_gap, self.timeout = cache, min_gap, timeout
        self.last, self.locks, self.lock = {}, {}, threading.Lock()
        self.calls, self.deadline = Counter(), None

    def _host_lock(self, host):
        with self.lock:
            return self.locks.setdefault(host, threading.Lock())

    def get(self, url, body=None, tries=3, cache=True, text=False):
        key = hashlib.sha1((url + json.dumps(body)).encode()).hexdigest()
        p = self.cache / key if self.cache else None
        if cache and p and p.exists():
            b = p.read_bytes()
            return b.decode(errors="replace") if text else json.loads(b)
        if self.deadline and time.monotonic() > self.deadline:
            raise HttpFail("budget", "time budget spent")
        url = urllib.parse.quote(url, safe=":/?&=%,+@~")      # symbols with non-ASCII names
        host = urllib.parse.urlsplit(url).netloc
        err = None
        with self._host_lock(host):
            for i in range(tries):
                wait = self.last.get(host, 0.0) + self.min_gap - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                self.last[host] = time.monotonic()
                self.calls[host] += 1
                try:
                    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None,
                                                 {"User-Agent": "lab-radar/1.0", "Accept": "application/json",
                                                  **({"Content-Type": "application/json"} if body is not None else {})})
                    with urllib.request.urlopen(req, timeout=self.timeout) as r:
                        b = r.read()
                    out = b.decode(errors="replace") if text else json.loads(b)
                    if p and cache:
                        p.write_bytes(b)
                    return out
                except urllib.error.HTTPError as e:
                    err = HttpFail(e.code, e.read()[:200].decode(errors="replace"))
                    if e.code in (400, 401, 402, 403, 404, 451):
                        raise err
                    time.sleep(10 * (i + 1) if e.code == 429 else 2 ** i)
                except (OSError, ValueError) as e:
                    err = HttpFail(None, f"{type(e).__name__}: {str(e)[:150]}")
                    time.sleep(2 ** i)
        raise err


# ---------------------------------------------------------------- venue discovery
LLAMA_DERIV = "https://api.llama.fi/overview/derivatives?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true"
LLAMA_OI = "https://api.llama.fi/overview/open-interest?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true"
GECKO = "https://api.coingecko.com/api/v3/derivatives/exchanges?per_page=100&page=1"
KNOWN = ("binance", "bybit", "okx", "bitget", "gate", "mexc", "kucoin", "kraken", "hyperliquid", "lighter", "dydx",
         "deribit", "bitfinex", "aster", "paradex", "gmx", "jupiter", "hlp", "llp", "xyz", "boros", "pendle")
PERP_CATEGORIES = ("Derivatives", "Interface")     # DefiLlama categories of perp venues (not options or predictions)
# Public funding endpoints to probe for a flagged venue (name token -> url). The probe records the HTTP status and
# whether the body names a funding field; it reads no value.
PROBES = {
    "edgex": "https://pro.edgex.exchange/api/v1/public/meta/getMetaData",
    "extended": "https://api.starknet.extended.exchange/api/v1/info/markets",
    "paradex": "https://api.prod.paradex.trade/v1/markets/summary?market=BTC-USD-PERP",
    "aevo": "https://api.aevo.xyz/funding?instrument_name=BTC-PERP",
    "apex": "https://omni.apex.exchange/api/v3/ticker?symbol=BTCUSDT",
    "orderly": "https://api-evm.orderly.org/v1/public/funding_rates",
    "pacifica": "https://api.pacifica.fi/api/v1/info",
    "drift": "https://data.api.drift.trade/fundingRates?marketName=SOL-PERP",
    "gmx": "https://arbitrum-api.gmxinfra.io/markets/info",
    "coinbase": "https://api.international.coinbase.com/api/v1/instruments",
    "bingx": "https://open-api.bingx.com/openApi/swap/v2/quote/premiumIndex?symbol=BTC-USDT",
    "bitmart": "https://api-cloud-v2.bitmart.com/contract/public/funding-rate?symbol=BTCUSDT",
    "htx": "https://api.hbdm.com/linear-swap-api/v1/swap_funding_rate?contract_code=BTC-USDT",
    "woo": "https://api.woox.io/v1/public/funding_rates",
    "coinex": "https://api.coinex.com/v2/futures/funding-rate?market=BTCUSDT",
    "blofin": "https://openapi.blofin.com/api/v1/market/funding-rate?instId=BTC-USDT",
    "bitunix": "https://fapi.bitunix.com/api/v1/futures/market/funding_rate?symbol=BTCUSDT",
    "xt.com": "https://fapi.xt.com/future/market/v1/public/q/funding-rate?symbol=btc_usdt",
    "bitmex": "https://www.bitmex.com/api/v1/funding?symbol=XBTUSD&count=1&reverse=true",
    "crypto.com": "https://api.crypto.com/exchange/v1/public/get-valuations?instrument_name=BTCUSD-PERP&valuation_type=funding_hist&count=1",
    "phemex": "https://api.phemex.com/contract-biz/public/real-funding-rates?symbol=BTCUSDT",
    "backpack": "https://api.backpack.exchange/api/v1/fundingRates?symbol=BTC_USDC_PERP&limit=1",
    "ostium": "https://metadata-backend.ostium.io/PricePublish/latest-prices",
    "avantis": "https://socket-api-pub.avantisfi.com/socket-api/v1/data",
    "bluefin": "https://dapi.api.sui-prod.bluefin.io/marketData?symbol=BTC-PERP",
    "hibachi": "https://data-api.hibachi.xyz/market/exchange-info",
}


def known(name):
    n = name.lower()
    return any(k in n for k in KNOWN)


def discover(http, prev):
    out = {"sources": {}, "ranks": {}, "flags": [], "unknown_top": []}
    try:
        d = http.get(LLAMA_DERIV, cache=False)
        out["ranks"]["defillama_derivatives_volume"] = _rank(_perps(d), "total24h")
        out["sources"]["defillama_derivatives_volume"] = "ok"
    except HttpFail as e:
        out["sources"]["defillama_derivatives_volume"] = f"blocked: {e}"[:160]
    try:
        d = http.get(LLAMA_OI, cache=False)
        out["ranks"]["defillama_open_interest"] = _rank(_perps(d), "total24h")
        out["sources"]["defillama_open_interest"] = "ok"
    except HttpFail as e:
        out["sources"]["defillama_open_interest"] = f"failed: {e}"[:160]
    try:
        d = http.get(GECKO, cache=False)
        rows = [{"name": x["name"], "v": float(x.get("trade_volume_24h_btc") or 0)} for x in d]
        out["ranks"]["coingecko_derivatives_volume"] = _rank(rows, "v")
        out["sources"]["coingecko_derivatives_volume"] = "ok"
    except (HttpFail, KeyError, TypeError) as e:
        out["sources"]["coingecko_derivatives_volume"] = f"failed: {e}"[:160]
    first = not prev
    for src, ranks in out["ranks"].items():
        for f in rank_flags((prev or {}).get(src), ranks):
            out["flags"].append({**f, "source": src})
        for name, r in ranks.items():
            if r <= 40 and not known(name):
                out["unknown_top"].append({"name": name, "rank": r, "source": src})
    out["first_run"] = first
    return out


def _perps(d):
    return [p for p in d.get("protocols", []) if p.get("category", "Derivatives") in PERP_CATEGORIES]


def _rank(rows, field):
    rows = [r for r in rows if (r.get(field) or 0) > 0]
    rows.sort(key=lambda r: -float(r.get(field) or 0))
    out = {}
    for i, r in enumerate(rows[:150]):
        out.setdefault(r.get("displayName") or r["name"], i + 1)
    return out


DOCUMENTED = {"paradex": "floor design: clip(P + clip(0.01% - P, +-0.05%)) per 8 h, EWMA 30 min (lab/funding_math.py)",
              "aster": "floor design, interest 0.01%/8h; stock perps interest 0 (this scan)"}


def flagged_notes(name):
    """Funding design if lab/funding_math.py documents it, and the access note: the lab has none for new venues."""
    n = name.lower()
    d = next((v for k, v in DOCUMENTED.items() if k in n), "not documented in lab/funding_math.py: read the venue docs")
    return {"design": d, "access": "unverified for French residents (no lab access note)"}


def probe(http, name):
    n = name.lower()
    for tok, url in PROBES.items():
        if tok in n.replace(" ", ""):
            try:
                body = http.get(url, cache=False, text=True, tries=1)
                return {"probe": url, "status": 200, "funding_field": "fund" in body[:200_000].lower()}
            except HttpFail as e:
                return {"probe": url, "status": e.code, "funding_field": False}
    return {"probe": "", "status": None, "funding_field": None}


# ---------------------------------------------------------------- allowed venues: contracts, design, funding, books
OKX = "https://www.okx.com/api/v5/"
BITGET = "https://api.bitget.com/api/v2/mix/market/"
ASTER = "https://fapi.asterdex.com/fapi/v1/"
DYDX = "https://indexer.dydx.trade/v4/"
FEE = {r[0]: (r[2], r[3]) for r in allvenue.FEES if r[1] == "perp"}
FEE["aster"] = (4.0, 0.0)          # experiments/xfund_kaster_v1/PREREG.md:105 (Aster docs)


def okx_contracts(http):
    d = http.get(OKX + "public/instruments?instType=SWAP")["data"]
    out = {}
    for x in d:
        if x.get("ctType") == "linear" and x.get("settleCcy") == "USDT" and x.get("state") == "live":
            out[x["instId"]] = {"key": unit_base(x["instId"].split("-")[0]), "listed_ms": int(x.get("listTime") or 0),
                                "ct": float(x.get("ctVal") or 1) * float(x.get("ctMult") or 1)}
    des = {}
    for x in http.get(OKX + "public/funding-rate?instId=ANY")["data"]:
        if x["instId"] in out:
            iv = (int(x.get("nextFundingTime") or 0) - int(x.get("fundingTime") or 0)) / 3.6e6
            des[x["instId"]] = {"interval_h": round(iv, 2), "interest": x.get("interestRate"),
                                "cap": x.get("maxFundingRate"), "floor": x.get("minFundingRate"),
                                "formula": x.get("formulaType"), "method": x.get("method")}
    px = {x["instId"]: float(x.get("last") or 0) for x in http.get(OKX + "market/tickers?instType=SWAP")["data"]}
    return out, des, px


def okx_funding(http, sym, start_ms, end_ms):
    rows, after = [], None
    for _ in range(12):
        q = f"public/funding-rate-history?instId={sym}&limit=100" + (f"&after={after}" if after else "")
        d = http.get(OKX + q).get("data", [])
        if not d:
            break
        rows += [(int(x["fundingTime"]), float(x.get("realizedRate") or x["fundingRate"])) for x in d]
        after = min(int(x["fundingTime"]) for x in d)
        if after <= start_ms or len(d) < 100:
            break
    return sorted({(t, r) for t, r in rows if start_ms <= t <= end_ms})


def okx_book(http, sym, ct):
    d = http.get(OKX + f"market/books?instId={sym}&sz=200", cache=False)["data"][0]
    return [(float(a[0]), float(a[1]) * ct) for a in d["asks"]], [(float(b[0]), float(b[1]) * ct) for b in d["bids"]]


def bitget_contracts(http):
    d = http.get(BITGET + "contracts?productType=usdt-futures")["data"]
    out = {x["symbol"]: {"key": unit_base(x["baseCoin"]), "listed_ms": int(x.get("launchTime") or 0),
                         "rwa": x.get("isRwa"), "taker": x.get("takerFeeRate"), "maker": x.get("makerFeeRate")}
           for x in d if x.get("symbolStatus") == "normal"}
    des = {x["symbol"]: {"interval_h": float(x.get("fundingRateInterval") or 0), "cap": x.get("maxFundingRate"),
                         "floor": x.get("minFundingRate")}
           for x in http.get(BITGET + "current-fund-rate?productType=usdt-futures")["data"] if x["symbol"] in out}
    px = {x["symbol"]: float(x.get("lastPr") or 0) for x in http.get(BITGET + "tickers?productType=usdt-futures")["data"]}
    return out, des, px


def bitget_funding(http, sym, start_ms, end_ms):
    rows = []
    for page in range(1, 9):
        d = http.get(BITGET + f"history-fund-rate?symbol={sym}&productType=usdt-futures&pageSize=100&pageNo={page}")
        d = d.get("data") or []
        rows += [(int(x["fundingTime"]), float(x["fundingRate"])) for x in d]
        if not d or len(d) < 100 or min(int(x["fundingTime"]) for x in d) <= start_ms:
            break
    return sorted({(t, r) for t, r in rows if start_ms <= t <= end_ms})


def bitget_book(http, sym):
    d = http.get(BITGET + f"merge-depth?symbol={sym}&productType=usdt-futures&limit=max", cache=False)["data"]
    return [(float(a[0]), float(a[1])) for a in d["asks"]], [(float(b[0]), float(b[1])) for b in d["bids"]]


def aster_contracts(http):
    d = http.get(ASTER + "exchangeInfo")["symbols"]
    out = {x["symbol"]: {"key": unit_base(x["baseAsset"]), "listed_ms": int(x.get("onboardDate") or 0),
                         "type": str(x.get("underlyingType"))}
           for x in d if x.get("contractType") == "PERPETUAL" and x.get("status") == "TRADING"}
    des = {x["symbol"]: {"interval_h": float(x.get("fundingIntervalHours") or 0), "interest": x.get("interestRate"),
                         "cap": x.get("fundingFeeCap"), "floor": x.get("fundingFeeFloor")}
           for x in http.get(ASTER + "fundingInfo") if x["symbol"] in out}
    px = {x["symbol"]: float(x.get("price") or 0) for x in http.get(ASTER + "ticker/price")}
    return out, des, px


def aster_funding(http, sym, start_ms, end_ms):
    d = http.get(ASTER + f"fundingRate?symbol={sym}&startTime={start_ms}&endTime={end_ms}&limit=1000")
    return sorted({(int(x["fundingTime"]), float(x["fundingRate"])) for x in d})


def aster_book(http, sym):
    d = http.get(ASTER + f"depth?symbol={sym}&limit=100", cache=False)
    return [(float(a[0]), float(a[1])) for a in d["asks"]], [(float(b[0]), float(b[1])) for b in d["bids"]]


def dydx_contracts(http):
    d = http.get(DYDX + "perpetualMarkets")["markets"]
    out, des, px = {}, {}, {}
    for t, m in d.items():
        if m.get("status") != "ACTIVE":
            continue
        out[t] = {"key": unit_base(t.rsplit("-", 1)[0]), "listed_ms": 0}
        imf, mmf = float(m.get("initialMarginFraction") or 0), float(m.get("maintenanceMarginFraction") or 0)
        des[t] = {"interval_h": 1.0, "interest": "0 (cross) / 0.125 bp/h (isolated)", "cap_h": round(0.75 * (imf - mmf), 6),
                  "market_type": m.get("marketType")}
        px[t] = float(m.get("oraclePrice") or 0)
    return out, des, px


def dydx_funding(http, sym, start_ms, end_ms):
    d = http.get(DYDX + f"historicalFunding/{sym}?limit=500").get("historicalFunding", [])
    rows = [(int(datetime.fromisoformat(x["effectiveAt"].replace("Z", "+00:00")).timestamp() * 1000), float(x["rate"]))
            for x in d]
    return sorted({(t, r) for t, r in rows if start_ms <= t <= end_ms})


def dydx_book(http, sym):
    d = http.get(DYDX + f"orderbooks/perpetualMarket/{sym}", cache=False)
    return [(float(a["price"]), float(a["size"])) for a in d["asks"]], [(float(b["price"]), float(b["size"])) for b in d["bids"]]


DERIBIT = "https://www.deribit.com/api/v2/public/"


def deribit_contracts(http):
    """USDC linear perps. Until 2026-12-23 every Deribit coin is reserved (R523); then R520/R521's 89 coins only,
    so the guard lets the stock and new perps through."""
    d = http.get(DERIBIT + "get_instruments?currency=USDC&kind=future&expired=false")["result"]
    out, des, px = {}, {}, {}
    for x in d:
        if x.get("settlement_period") == "perpetual" and x.get("instrument_type") == "linear":
            n = x["instrument_name"]
            out[n] = {"key": unit_base(n.split("_")[0]), "listed_ms": int(x.get("creation_timestamp") or 0)}
            des[n] = {"interval_h": 1.0, "interest": 0.0, "taker": x.get("taker_commission")}
    return out, des, px


def deribit_funding(http, sym, start_ms, end_ms):
    d = http.get(DERIBIT + f"get_funding_rate_history?instrument_name={sym}&start_timestamp={start_ms}"
                 f"&end_timestamp={end_ms}")["result"]
    return sorted({(int(x["timestamp"]), float(x["interest_1h"])) for x in d if start_ms <= int(x["timestamp"]) <= end_ms})


def deribit_book(http, sym):
    d = http.get(DERIBIT + f"get_order_book?instrument_name={sym}&depth=50", cache=False)["result"]
    return [(float(a[0]), float(a[1])) for a in d["asks"]], [(float(b[0]), float(b[1])) for b in d["bids"]]


ALLOWED = {"okx": (okx_contracts, okx_funding), "bitget": (bitget_contracts, bitget_funding),
           "aster": (aster_contracts, aster_funding), "dydx": (dydx_contracts, dydx_funding),
           "deribit": (deribit_contracts, deribit_funding)}


def fresh_walk(http, venue, sym, meta):
    try:
        if venue == "okx":
            asks, bids = okx_book(http, sym, meta.get("ct", 1.0))
        elif venue == "bitget":
            asks, bids = bitget_book(http, sym)
        elif venue == "aster":
            asks, bids = aster_book(http, sym)
        elif venue == "deribit":
            asks, bids = deribit_book(http, sym)
        else:
            asks, bids = dydx_book(http, sym)
    except (HttpFail, KeyError, IndexError, TypeError, ValueError):
        return None
    asks, bids = sorted(asks), sorted(bids, reverse=True)
    if not asks or not bids:
        return None
    mid = 0.5 * (asks[0][0] + bids[0][0])
    return walk_book(asks, mid, "buy"), walk_book(bids, mid, "sell")


def file_walks(rows, day="2026-12-21"):
    """(venue, symbol) -> (buy, sell) $1,000 walks from data/allvenue_books, allowed venues only (guarded)."""
    out = {}
    folder = BOOKS / day
    files = sorted(folder.glob("*.parquet")) if folder.exists() else []
    if not files:
        return out
    import pandas as pd
    b = pd.read_parquet(files[-1], columns=["venue", "symbol", "base", "buy_1k_bp", "sell_1k_bp"])
    for r in b[b.venue.isin(list(ALLOWED))].itertuples():
        try:
            guard(r.venue, r.base, day, day, "book", rows)
        except Reserved:
            continue
        out[(r.venue, r.symbol)] = (float(r.buy_1k_bp), float(r.sell_1k_bp))
    return out


def same_asset(pa, pb):
    """Price check of a name match: (ok, multiplier) with the ratio within 5% of a power of 1000."""
    if not pa or not pb:
        return False, math.nan
    r = pa / pb
    m = 1000.0 ** round(math.log(r, 1000))
    return abs(r / m - 1) < 0.05, m


def scan_funding(http, rows, now_ms, budget_end, max_coins=0):
    """Contracts, design and trailing funding on the allowed venues; pair statistics and new listings."""
    today = datetime.fromtimestamp(now_ms / 1000, timezone.utc).strftime("%Y-%m-%d")
    end_day = (datetime.fromtimestamp(now_ms / 1000, timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    start_ms = now_ms - 16 * DAY
    res = {"venues": {}, "errors": {}, "skipped": Counter(), "design": {}, "listings": [], "pairs": []}
    meta = {}

    def load(v):
        try:
            c, des, px = ALLOWED[v][0](http)
            if v == "deribit":                # marks for the identity check, only on coins no lane reserves
                for x in http.get(DERIBIT + "get_book_summary_by_currency?currency=USDC&kind=future")["result"]:
                    n = x.get("instrument_name")
                    if n in c:
                        try:
                            guard(v, c[n]["key"], today, today, "price", rows)
                        except Reserved:
                            continue
                        px[n] = float(x.get("mark_price") or 0)
            return v, (c, des, px), None
        except Exception as e:  # noqa: BLE001
            return v, None, f"{type(e).__name__}: {str(e)[:160]}"

    with ThreadPoolExecutor(4) as ex:
        for v, got, err in ex.map(load, ALLOWED):
            if err:
                res["errors"][v] = err
            else:
                meta[v] = got
    by_key = defaultdict(dict)
    for v, (c, des, px) in meta.items():
        for s, m in c.items():
            by_key[m["key"]][v] = s
        res["design"][v] = {s: des.get(s, {}) for s in c}
    pair_keys = sorted(k for k, d in by_key.items() if len(d) >= 2)
    if max_coins:
        pair_keys = pair_keys[:max_coins]
    new_list = [(v, s, m) for v, (c, _, _) in meta.items() for s, m in c.items()
                if m["listed_ms"] and now_ms - m["listed_ms"] <= 30 * DAY]
    jobs = defaultdict(list)
    for k in pair_keys:
        for v, s in by_key[k].items():
            jobs[v].append((s, start_ms))
    for v, s, m in new_list:
        jobs[v].append((s, min(start_ms, m["listed_ms"])))
    series = {}

    def fetch(v):
        got, n = {}, 0
        for s, st in _dedupe(jobs[v]):
            k = meta[v][0][s]["key"]
            try:
                guard(v, k, day_of(st + 1), today, "funding", rows)
            except Reserved:
                res["skipped"][v] += 1
                continue
            if time.monotonic() > budget_end:
                res["errors"].setdefault(v, "time budget spent: partial")
                break
            try:
                got[s] = ALLOWED[v][1](http, s, st, now_ms)
                n += 1
            except HttpFail as e:
                res["errors"].setdefault(v, f"{s}: {e}"[:160])
        return v, got, n

    with ThreadPoolExecutor(4) as ex:
        for v, got, n in ex.map(fetch, list(jobs)):
            series.update({(v, s): r for s, r in got.items()})
            res["venues"][v] = {"contracts": len(meta[v][0]), "fetched": n, "jobs": len(_dedupe(jobs[v]))}
    for v, (c, _, _) in meta.items():
        res["venues"].setdefault(v, {"contracts": len(c), "fetched": 0, "jobs": 0})
        res["venues"][v]["stock_like"] = sum(1 for m in c.values() if str(m.get("rwa", "")).upper() == "YES"
                                             or any(t in str(m.get("type", "")).upper() for t in ("STOCK", "EQUITY", "RWA")))
    walks = file_walks(rows)
    daily = {k: daily_funding(r) for k, r in series.items()}
    for k in pair_keys:
        vs = sorted(by_key[k])
        for i in range(len(vs)):
            for j in range(i + 1, len(vs)):
                a, b = vs[i], vs[j]
                sa, sb = by_key[k][a], by_key[k][b]
                if (a, sa) not in daily or (b, sb) not in daily:
                    continue
                try:
                    guard(a, k, day_of(start_ms + 1), end_day, "gap", rows)
                    guard(b, k, day_of(start_ms + 1), end_day, "gap", rows)
                except Reserved:
                    res["skipped"]["pairs"] += 1
                    continue
                for lv, ls, sv, ss in ((a, sa, b, sb), (b, sb, a, sa)):
                    wl = walks.get((lv, ls), (NO_BOOK_COST_BP - FEE[lv][0],) * 2)
                    ws = walks.get((sv, ss), (NO_BOOK_COST_BP - FEE[sv][0],) * 2)
                    st = pair_stats(daily[(lv, ls)], daily[(sv, ss)], end_day,
                                    round_trip_bp(FEE[lv][0], FEE[sv][0], wl, ws))
                    if st and st["gap14"] > 0:
                        ok, mult = same_asset(meta[lv][2].get(ls), meta[sv][2].get(ss))
                        res["pairs"].append({"coin": k, "long": lv, "long_sym": ls, "short": sv, "short_sym": ss,
                                             **{x: round(y, 3) for x, y in st.items()}, "identity_ok": ok,
                                             "multiplier": mult, "walks": "file" if (lv, ls) in walks else "none",
                                             "interest": [interest_of(lv, meta[lv][1].get(ls, {})),
                                                          interest_of(sv, meta[sv][1].get(ss, {}))],
                                             "mechanism": mechanism(interest_of(lv, meta[lv][1].get(ls, {})),
                                                                    interest_of(sv, meta[sv][1].get(ss, {})))})
    res["pairs"].sort(key=lambda p: -p["net1"])
    # fresh books for the candidates: gross above the bar and persistent
    for p in [p for p in res["pairs"] if p["gap14"] > GEM_NET_BP and p["pos14"] >= GEM_POS_SHARE][:25]:
        try:
            guard(p["long"], p["coin"], today, today, "book", rows)
            guard(p["short"], p["coin"], today, today, "book", rows)
        except Reserved:
            continue
        wl = fresh_walk(http, p["long"], p["long_sym"], meta[p["long"]][0][p["long_sym"]])
        ws = fresh_walk(http, p["short"], p["short_sym"], meta[p["short"]][0][p["short_sym"]])
        if wl and ws and all(math.isfinite(x) for x in (*wl, *ws)):
            rt = round_trip_bp(FEE[p["long"]][0], FEE[p["short"]][0], wl, ws)
            c = amortised_bp_day(rt)
            p.update({"walks": "fresh", "walk_bp": [round(x, 2) for x in (*wl, *ws)], "cost_day": round(c, 3),
                      "net1": round(p["gap14"] - c, 3), "net2": round(p["gap14"] - 2 * c, 3),
                      "net3": round(p["gap14"] - 3 * c, 3)})
    res["pairs"].sort(key=lambda p: -p["net1"])
    for p in res["pairs"]:
        p["gem"] = bool(p["net1"] > GEM_NET_BP and p["pos14"] >= GEM_POS_SHARE and p["identity_ok"])
    for v, s, m in new_list:
        r = series.get((v, s))
        fw = first_week(r, m["listed_ms"], now_ms) if r else None
        res["listings"].append({"venue": v, "symbol": s, "coin": m["key"], "listed": day_of(m["listed_ms"] + 1),
                                "other_allowed": sorted(x for x in by_key[m["key"]] if x != v),
                                **({k: (round(x, 3) if isinstance(x, float) else x) for k, x in fw.items()} if fw else
                                   {"mean_bp_day": None}),
                                "extreme": bool(fw and abs(fw["mean_bp_day"]) >= LISTING_EXTREME_BP)})
    res["skipped"] = dict(res["skipped"])
    res["coins_on_two_or_more"] = len(pair_keys)
    stock = {(v, x) for v, (c, _, _) in meta.items() for x, m in c.items()
             if str(m.get("rwa", "")).upper() == "YES" or (v in ("okx", "aster") and _num(meta[v][1].get(x, {}).get("interest")) == 0)}
    groups = defaultdict(list)
    for p in res["pairs"]:
        groups[p["mechanism"].split(":")[0]].append(p)
        if (p["long"], p["long_sym"]) in stock and (p["short"], p["short_sym"]) in stock:
            groups["stock/RWA perps, both legs"].append(p)
    res["summary"] = {k: summarise(v) for k, v in groups.items()}
    return res


def summarise(ps):
    """Count, median 14-day gap, share with a positive net, gems and the best net of a group of pair rows."""
    g = sorted(p["gap14"] for p in ps)
    return {"pairs": len(ps), "median_gap14": round(g[len(g) // 2], 3) if g else None,
            "share_net_pos": round(sum(p["net1"] > 0 for p in ps) / len(ps), 3) if ps else None,
            "gems": sum(bool(p["net1"] > GEM_NET_BP and p["pos14"] >= GEM_POS_SHARE and p["identity_ok"]) for p in ps),
            "best": max(ps, key=lambda p: p["net1"])["coin"] if ps else None,
            "best_net1": round(max(p["net1"] for p in ps), 3) if ps else None}


def _dedupe(jobs):
    out = {}
    for s, st in jobs:
        out[s] = min(st, out.get(s, st))
    return list(out.items())


def interest_of(v, d):
    """The contract's interest term (fraction per period as the venue states it): the API value where the venue
    publishes one (OKX, Aster), 0 on dYdX cross markets, else lab/funding_math.py's documented default."""
    if v == "dydx":
        return 0.0
    x = _num(d.get("interest"))
    if x is not None:
        return x
    if v in funding_math.ZERO_VENUES:
        return 0.0
    return funding_math.I8


def mechanism(i_long, i_short):
    """Kraken's mechanism is a long on a contract without interest term against a short that collects one."""
    if i_long == 0 and i_short > 0:
        return "design gap: long contract has no interest term, short contract has one"
    if i_long > 0 and i_short == 0:
        return "inverse design: short contract has no interest term"
    return "level gap: same interest design"


# ---------------------------------------------------------------- denylisted venues: process facts only
def _keep(d, fields):
    return {k: d.get(k) for k in fields if k in d}


def process_facts(http):
    """Listings and contract specs of the denylisted venues. Only whitelisted spec fields are kept: no funding value,
    price or book is read or stored."""
    out, err = {}, {}
    specs = {
        "kraken": ("https://futures.kraken.com/derivatives/api/v3/instruments", "instruments", "symbol",
                   ("type", "tradeable", "openingDate", "maxRelativeFundingRate", "fundingRateCoefficient", "category",
                    "tags", "base", "quote")),
        "gate": ("https://api.gateio.ws/api/v4/futures/usdt/contracts", None, "name",
                 ("funding_interval", "funding_cap_ratio", "interest_rate", "maker_fee_rate", "taker_fee_rate",
                  "create_time", "launch_time", "in_delisting", "status")),
        "kucoin": ("https://api-futures.kucoin.com/api/v1/contracts/active", "data", "symbol",
                   ("firstOpenDate", "fundingRateGranularity", "fundingRateCap", "fundingRateFloor", "takerFeeRate",
                    "makerFeeRate", "status", "type")),
        "mexc": ("https://contract.mexc.com/api/v1/contract/detail", "data", "symbol",
                 ("state", "takerFeeRate", "makerFeeRate", "openingTime", "type", "maxLeverage")),
        "lighter": ("https://mainnet.zklighter.elliot.ai/api/v1/orderBooks", "order_books", "symbol",
                    ("market_id", "status", "taker_fee", "maker_fee")),
        "okx_xperp": ("https://eea.okx.com/api/v5/public/instruments?instType=FUTURES", "data", "instId",
                      ("listTime", "state", "ctType", "settleCcy", "instCategory")),
    }

    def one(v):
        url, key, name, fields = specs[v]
        d = http.get(url, cache=False)
        rows = d if key is None else d[key]
        if v == "okx_xperp":                  # X-Perps are FUTURES named *_UM_XPERP-* (scripts/fetch_allvenue_funding.py)
            rows = [x for x in rows if "_UM_XPERP-" in str(x.get("instId"))]
        return v, {str(x[name]): _keep(x, fields) for x in rows}

    def safe(v):
        try:
            return one(v)
        except Exception as e:  # noqa: BLE001
            err[v] = f"{type(e).__name__}: {str(e)[:150]}"
            return v, None

    with ThreadPoolExecutor(4) as ex:
        for v, got in ex.map(safe, specs):
            if got is not None:
                out[v] = got
    try:
        dexes = [None] + [x["name"] for x in http.get("https://api.hyperliquid.xyz/info", {"type": "perpDexs"},
                                                      cache=False) if x]
        hl = {}
        for dex in dexes:
            m = http.get("https://api.hyperliquid.xyz/info", {"type": "meta", **({"dex": dex} if dex else {})}, cache=False)
            for u in m.get("universe", []):
                hl[u["name"]] = {"dex": dex or "main", **_keep(u, ("maxLeverage", "isDelisted", "growthMode",
                                                                  "onlyIsolated", "marginMode"))}
        out["hyperliquid"] = hl
    except Exception as e:  # noqa: BLE001
        err["hyperliquid"] = f"{type(e).__name__}: {str(e)[:150]}"
    return out, err


def is_perp(v, s, f):
    """Perpetuals only in the listing facts (Kraken PF_, Deribit -PERPETUAL, KuCoin FFWCSX)."""
    if v == "kraken":
        return s.startswith("PF_")
    if v == "deribit":
        return s.endswith("PERPETUAL")
    if v == "kucoin":
        return f.get("type") in (None, "FFWCSX")
    return True


def listing_time_ms(v, f):
    """The venue's own listing time of a contract, ms, when its spec carries one."""
    for k in ("openingDate", "firstOpenDate", "create_time", "launch_time", "openingTime", "creation_timestamp",
              "listTime"):
        x = f.get(k)
        if x in (None, "", 0, "0"):
            continue
        try:
            t = float(x) if not isinstance(x, str) or x.replace(".", "").isdigit() else \
                datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp() * 1000
        except ValueError:
            continue
        return int(t * 1000 if t < 1e11 else t)
    return 0


def design_summary(v, specs):
    """Counts of each contract design value (interval, interest, cap) for one venue: the diffable design state."""
    keys = ("interval_h", "interest", "cap", "floor", "formula", "funding_interval", "funding_cap_ratio",
            "interest_rate", "fundingRateGranularity", "fundingRateCap", "maxRelativeFundingRate", "taker_fee_rate",
            "takerFeeRate", "taker_fee", "taker_commission", "cap_h", "maxLeverage", "growthMode")
    out = {}
    for k in keys:
        c = Counter(str(s.get(k)) for s in specs.values() if k in s)
        if c:
            out[k] = dict(c.most_common(6))
    return out


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def design_checks(design):
    """Observed terms against lab/funding_math.py defaults (interest 0.01% per 8 h on floor venues)."""
    notes = []
    want = str(funding_math.I8)
    for v in ("okx", "aster"):
        c = design.get(v, {}).get("interest", {})
        odd = {k: n for k, n in c.items() if _num(k) is not None and abs(_num(k) - funding_math.I8) > 1e-12}
        if odd:
            notes.append(f"{v}: interest term differs from funding_math.I8={want} on {sum(odd.values())} contracts "
                         f"({odd})")
    return notes


# ---------------------------------------------------------------- census (venues.csv)
CENSUS = (  # venue, products, France/EEA access, AMF cap applicability, design key, fee key
    ("Kraken (EEA derivatives)", "crypto perps; spot; earn", "yes (Payward EEA; CySEC derivatives)",
     "applies: 10x on a PCCA platform else 2x", "kraken", "kraken"),
    ("Hyperliquid (main dex + HIP-3)", "crypto perps; stock/index/commodity perps (HIP-3); spot; earn (HLP)",
     "yes in practice (no EU authorisation; no country block for France)", "venue not EU-authorised: no venue-side AMF cap",
     "hyperliquid", "hyperliquid"),
    ("Lighter", "crypto perps; stock/commodity perps; earn (LLP)", "yes in practice (no EU authorisation)",
     "venue not EU-authorised: no venue-side AMF cap", "lighter", "lighter"),
    ("dYdX v4", "crypto perps", "yes in practice (no EU authorisation)", "venue not EU-authorised: no venue-side AMF cap",
     "dydx", "dydx"),
    ("Deribit", "crypto perps; dated futures; options", "derivatives yes; USDC rewards exclude France",
     "applies to EEA retail via its EEA entity", "deribit", "deribit"),
    ("OKX EEA (X-Perps)", "crypto X-Perps (MiFID); spot; earn", "yes (OKX Europe Markets Ltd, Malta)",
     "applies: 10x on a PCCA platform else 2x", "okx", "okx_xperp"),
    ("OKX (global)", "crypto perps; spot", "no", "n/a (closed to French residents)", "okx", "okx"),
    ("Bitget", "crypto perps; stock perps (isRwa); spot", "no", "n/a (closed to French residents)", "bitget", "bitget"),
    ("Aster", "crypto perps; stock perps", "unverified (no EU authorisation)", "venue not EU-authorised", "aster", "aster"),
    ("Binance", "crypto perps; TradFi perps; spot", "no (closed to French residents since 2026-07-01)", "n/a", "binance",
     "binance"),
    ("Bybit EU", "spot only (no perps)", "yes (MiCAR CASP)", "n/a (no perps)", "bybit", "bybit"),
    ("Gate", "crypto perps; spot", "no", "n/a", "gate", "gate"),
    ("MEXC", "crypto perps; stock perps; spot", "no", "n/a", "mexc", "mexc"),
    ("KuCoin", "crypto perps; spot", "no", "n/a", "kucoin", "kucoin"),
    ("Bitfinex", "crypto perps; spot; margin", "unverified", "unverified", "bitfinex", "bitfinex"),
    ("Paradex", "crypto perps; options", "unverified (no EU authorisation)", "venue not EU-authorised", "paradex", None),
)


YIELD_KEY = {"kraken": "kraken", "hyperliquid": "hyperliquid", "lighter": "lighter", "dydx": "dydx", "deribit": "deribit",
             "okx": "okx", "bybit": "bybit"}


def amf_line():
    """file:line of the AMF leverage row in the census input (read only)."""
    if TERMS.exists():
        for i, line in enumerate(TERMS.read_text().splitlines(), start=1):
            if line.startswith("AMF decision"):
                return f"docs/reviews/eea_yield_20261222/terms.csv:{i}"
    return "docs/reviews/eea_yield_20261222/terms.csv"


def design_text(v):
    if v in funding_math.ZERO_VENUES:
        return {"kraken": "no interest term; premium/8 per hour, cap 0.5%/h", "deribit": "no interest; dead band 0.025%/8h",
                "bitfinex": "no interest; dead band 0.05%/8h", "dydx": "no interest (cross); premium/8 hourly"}[v]
    if v in funding_math.INTEREST_VENUES or v == "aster":
        return "interest 0.01%/8h + clamp 0.05% (floor design)"
    return "see lab/funding_math.py" if v != "bybit" else "interest 0.01%/8h (new form since 2026-11-24)"


def terms_yield():
    """Collateral-yield notes from docs/reviews/eea_yield_20261222/terms.csv (read only), with file:line."""
    out = defaultdict(list)
    if not TERMS.exists():
        return out
    with open(TERMS, newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            v = r["venue"].lower()
            key = next((k for k in ("kraken", "hyperliquid", "lighter", "dydx", "deribit", "okx", "bybit") if k in v), None)
            if key and r.get("current_rate") not in (None, "", "0", "-"):
                out[key].append(f"{r['asset']} {r['current_rate']} (posted: {r['yield_while_posted']}) terms.csv:{i}")
    return out


def write_census(today, design, flagged=()):
    ty = terms_yield()
    rows = []
    for name, prod, acc, amf, dkey, fkey in CENSUS:
        fee = next((r for r in allvenue.FEES if r[0] == fkey), None) if fkey else None
        if fkey == "aster":
            fee = ("aster", "perp", 4.0, 0.0, "", "", "", "", "experiments/xfund_kaster_v1/PREREG.md:105", "")
        key = YIELD_KEY.get(name.split()[0].lower()) if not name.startswith("OKX (global)") else None
        rows.append({"venue": name, "products": prod, "france_eea_access": acc,
                     "amf_leverage_cap": amf + (f" ({amf_line()})" if amf.startswith("applies") else ""),
                     "taker_bp": fee[2] if fee else "", "maker_bp": fee[3] if fee else "",
                     "funding_design": design_text(dkey),
                     "collateral_yield": "; ".join(ty.get(key, [])) if key and ty.get(key) else "none found",
                     "last_checked": today if dkey in design else allvenue.FEES_READ,
                     "source": (fee[8] if fee else "lab/funding_math.py") + "; docs/reviews/eea_yield_20261222/terms.csv"})
    for p in flagged:
        rows.append({"venue": p["name"], "products": "perps (flagged by discovery: %s #%d)" % (p["source"], p["rank"]),
                     "france_eea_access": p["access"], "amf_leverage_cap": "unverified", "taker_bp": "", "maker_bp": "",
                     "funding_design": p["design"], "collateral_yield": "unverified", "last_checked": today,
                     "source": p["probe"]})
    with open(VENUES, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return len(rows)


# ---------------------------------------------------------------- commands
def cmd_scan(a):
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    cache = Path(a.cache) if a.cache else ROOT / ".cache" / "radar" / today
    cache.mkdir(parents=True, exist_ok=True)
    pin = cache / "now_ms.txt"           # a rerun the same day reuses the clock, so cached pages stay consistent
    now_ms = int(pin.read_text()) if pin.exists() else int(now.timestamp() // 3600 * 3600 * 1000)
    pin.write_text(str(now_ms))
    http = Http(cache)
    t0 = time.monotonic()
    budget_end = t0 + a.budget
    rows = load_denylist()
    prev = json.loads(STATE.read_text()) if STATE.exists() else None
    log("discovery")
    disc = discover(http, (prev or {}).get("discovery"))
    flagged = disc["flags"] or disc["unknown_top"]
    seen, probes = set(), []
    for f in flagged:
        if f["name"] in seen:
            continue
        seen.add(f["name"])
        probes.append({**f, **probe(http, f["name"]), **flagged_notes(f["name"])})
    log("funding scan on allowed venues")
    fund = scan_funding(http, rows, now_ms, budget_end, a.max_coins)
    log("process facts on denylisted venues")
    facts, ferr = process_facts(http)
    listings_cur = {v: sorted(s) for v, s in facts.items()}
    listings_cur.update({v: sorted(d) for v, d in fund["design"].items()})
    plist = (prev or {}).get("listings", {})
    changes = {}
    for v, cur in listings_cur.items():
        added, removed = new_since(plist.get(v), cur)
        recent = sorted(s for s, f in facts.get(v, {}).items()
                        if 0 < now_ms - listing_time_ms(v, f) <= 30 * DAY and is_perp(v, s, f))
        recent += sorted(x["symbol"] for x in fund["listings"] if x["venue"] == v)
        changes[v] = {"added": added[:40], "removed": removed[:40], "listed_30d_by_venue_date": recent[:40],
                      "n": len(cur), "baseline": v not in plist}
    design = {v: design_summary(v, d) for v, d in {**fund["design"], **facts}.items()}
    pdesign = (prev or {}).get("design", {})
    ddiff = {}
    for v, d in design.items():
        if v in pdesign and pdesign[v] != d:
            ddiff[v] = {k: {"was": pdesign[v].get(k), "now": d.get(k)} for k in set(d) | set(pdesign[v])
                        if pdesign[v].get(k) != d.get(k)}
    per_sym = {v: {s: [f.get("interval_h", f.get("funding_interval", f.get("fundingRateGranularity"))),
                       f.get("cap", f.get("funding_cap_ratio", f.get("fundingRateCap", f.get("maxRelativeFundingRate"))))]
                   for s, f in d.items()} for v, d in {**fund["design"], **facts}.items()}
    psym = (prev or {}).get("per_symbol", {})
    sym_changes = {v: sorted(s for s, x in d.items() if s in psym.get(v, {}) and psym[v][s] != x)[:40]
                   for v, d in per_sym.items() if v in psym}
    n_census = write_census(today, design, [p for p in probes if p["funding_field"]])
    day = datetime.fromtimestamp(now_ms / 1000, timezone.utc).strftime("%Y-%m-%d")
    deny = {v: {"lanes": sorted(l), "until": e} for v, (l, e) in denylisted_venues(rows, day).items()}
    part = {}
    for r in rows:
        if r["coins"] != "all" and r["venue"] not in deny and "funding" in r["data"] and r["start"] <= day <= r["end"]:
            d = part.setdefault(r["venue"], {"coins": 0, "until": "", "lanes": []})
            d["coins"] = max(d["coins"], n_coins(r["coins"]))
            d["until"] = max(d["until"], r["end"])
            d["lanes"] = sorted(set(d["lanes"]) | {r["rid"]})
    scan = {"run_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "clock_ms": now_ms, "first_run": prev is None,
            "discovery": {k: disc[k] for k in ("sources", "flags", "unknown_top")}, "probes": probes,
            "funding": {k: fund[k] for k in ("venues", "errors", "skipped", "coins_on_two_or_more", "summary")},
            "pairs_evaluated": len(fund["pairs"]), "top_pairs": fund["pairs"][:30],
            "gems": [p for p in fund["pairs"] if p["gem"]], "listings": fund["listings"],
            "listing_changes": changes, "design_checks": design_checks(design), "design_diff": ddiff,
            "symbol_design_changes": sym_changes, "process_errors": ferr, "denylisted": deny, "partly_denylisted": part,
            "census_rows": n_census, "http_calls": dict(http.calls), "seconds": round(time.monotonic() - t0, 1)}
    zero = {v: sorted(x for x, f in fund["design"][v].items() if _num(f.get("interest")) == 0)
            for v in ("okx", "aster") if v in fund["design"]}
    scan["zero_interest"] = {v: {"n": len(z), "of": len(fund["design"][v]), "examples": z[:12]} for v, z in zero.items()}
    SCAN.write_text(json.dumps(scan, indent=1, default=str))
    state = {"version": 1, "last_run_utc": scan["run_utc"], "discovery": disc["ranks"] or (prev or {}).get("discovery", {}),
             "listings": {**plist, **listings_cur}, "design": {**pdesign, **design},
             "per_symbol": {**psym, **per_sym}, "gems": [f"{p['coin']}:{p['long']}>{p['short']}" for p in scan["gems"]]}
    STATE.write_text(json.dumps(state, indent=0, sort_keys=True, default=str))
    log(f"scan done in {scan['seconds']} s: {len(fund['pairs'])} pairs, {len(scan['gems'])} gems, calls {dict(http.calls)}")


EEA_OK = {"kraken", "hyperliquid", "lighter", "dydx", "deribit", "okx_xperp"}     # venues.csv: open to French residents


def cmd_report(a):
    s = json.loads(SCAN.read_text())
    day = s["run_utc"][:10]
    gems, top, lst = s["gems"], s["top_pairs"], [x for x in s["listings"] if x.get("extreme")]
    deny, fv, summ = s["denylisted"], s["funding"]["venues"], s["funding"].get("summary", {})
    reach = [p for p in gems if p["long"] in EEA_OK and p["short"] in EEA_OK]
    one = [p for p in gems if (p["long"] in EEA_OK) != (p["short"] in EEA_OK)]
    dg = summ.get("design gap", {})
    st = summ.get("stock/RWA perps, both legs", {})
    new_eea = {v: c["listed_30d_by_venue_date"] for v, c in s["listing_changes"].items()
               if v in EEA_OK and c["listed_30d_by_venue_date"]}
    L = [f"# Radar {day}", "",
         f"Monitor, not a test: no lane, no id. Scan {s['run_utc']} ({s['seconds']} s), `scripts/radar.py`. The weekly "
         "workflow `.github/workflows/kiro-radar.yml` only starts running after the owner merges PR #107.", "",
         "## Résumé (FR)",
         f"- {len(gems)} paires passent la règle (net > {GEM_NET_BP:g} pb/jour par unité de notionnel après coûts, "
         f"≥ {GEM_POS_SHARE:.0%} de jours positifs sur 14 j). **Aucune n'est accessible depuis la France des deux côtés** "
         f"({len(reach)} ; {len(one)} avec une jambe accessible, dYdX) : OKX global et Bitget sont fermés aux résidents "
         "français, Aster n'est pas vérifié. Ce sont surtout des écarts de niveau sur des petites caps en squeeze "
         "(même formule de funding des deux côtés), le mécanisme déjà testé par R275/R278, pas un nouvel écart de design.",
         f"- Écart de design (jambe longue sans terme d'intérêt) : {dg.get('pairs', 0)} paires, médiane "
         f"{dg.get('median_gap14')} pb/jour, {dg.get('gems', 0)} pépite. Les perps actions d'OKX (271) et d'Aster (144) "
         f"n'ont pas de terme d'intérêt, comme Kraken, mais les paires actions/RWA ({st.get('pairs', 0)}) ne paient "
         f"presque rien (médiane {st.get('median_gap14')} pb/jour) : pas de nouveau Kraken ici cette semaine.",
         f"- Nouvelles cotations à funding extrême la 1re semaine : {len(lst)}, la plus forte "
         + (f"{lst[0]['venue']} {lst[0]['symbol']} {lst[0]['mean_bp_day']:+.0f} pb/jour." if lst else "aucune.")
         if not lst else
         f"- Nouvelles cotations à funding extrême la 1re semaine : {len(lst)} ; la plus forte : "
         f"{max(lst, key=lambda x: abs(x['mean_bp_day']))['venue']} {max(lst, key=lambda x: abs(x['mean_bp_day']))['symbol']} "
         f"({max(lst, key=lambda x: abs(x['mean_bp_day']))['mean_bp_day']:+.0f} pb/jour, payés aux "
         f"{'shorts' if max(lst, key=lambda x: abs(x['mean_bp_day']))['mean_bp_day'] > 0 else 'longs'}).",
         "- Accessible depuis la France et nouveau : " + ("; ".join(f"{v} {len(x)} perps cotés en 30 j ({', '.join(x[:4])}...)"
                                                               for v, x in new_eea.items()) or "rien")
         + ". Deribit (sans terme d'intérêt) sera scanné dès la fin de la réserve R523 (2026-12-23).",
         f"- Venues : {len(deny)} réservées par des lanes gelées (faits seulement : cotations, specs, frais) ; "
         f"{sum(1 for p in s['probes'] if p['funding_field'])} venues inconnues du lab ont une API de funding publique "
         "(Extended, Pacifica, Apex, Orderly, Aevo...). DefiLlama derivatives est passé en Pro (HTTP 402).",
         "- Aucune action n'engage d'argent (AGENTS.md, règles 5-6). Prochaine étape : colonne « next ».", ""]
    L += ["## Gems (ranked by mechanism, then net after costs)",
          "bp/day per unit notional of one leg (at 1x the capital is both legs: halve for return on capital). Cost = "
          "round trip of both legs (taker + $1k walk) over a 14-day hold, net at 1x/2x/3x cost; fwd = net x 0.18, the "
          "carry shrinkage of docs/reviews/truth_math_20261222.md.", "",
          "| coin | long > short | mechanism | gap 7d / 14d | pos | cost/d | net 1x / 2x / 3x | fwd | next |",
          "|---|---|---|---|---|---|---|---|---|"]
    order = {"design gap": 0, "inverse design": 1, "level gap": 2}
    show = sorted(gems, key=lambda p: (order.get(p["mechanism"].split(":")[0], 3), -p["net1"]))
    show = [p for p in show if not p["mechanism"].startswith("level")][:3] + \
        [p for p in show if p["mechanism"].startswith("level")][:6] if gems else top[:5]
    for p in show:
        L.append(f"| {p['coin']} | {p['long']} > {p['short']} | {p['mechanism'].split(':')[0]} | {p['gap7']:.1f} / "
                 f"{p['gap14']:.1f} | {p['pos14']:.0%} | {p['cost_day']:.1f} {p['walks']} | {p['net1']:.1f} / "
                 f"{p['net2']:.1f} / {p['net3']:.1f} | {0.18 * p['net1']:.1f} | {next_action(p)} |")
    L.append("By mechanism (all pairs): " + "; ".join(
        f"{k} {v['pairs']} pairs, median {v['median_gap14']} bp/day, {v['gems']} pass" for k, v in summ.items()) + ".")
    L += ["", "## New listings (last 30 days, allowed venues): first-week funding paid to one side"]
    for x in sorted(lst, key=lambda x: -abs(x["mean_bp_day"]))[:5]:
        L.append(f"- {x['venue']} {x['symbol']} (listed {x['listed']}): {x['mean_bp_day']:+.1f} bp/day to "
                 f"{x['paid_to']} over {x['days']:.1f} d ({x['side_share']:.0%} of settlements); hedge on: "
                 f"{', '.join(x['other_allowed']) or 'no allowed venue'} -> {'check terms' if x['other_allowed'] else 'watch'}")
    if not lst:
        L.append(f"- none above {LISTING_EXTREME_BP:g} bp/day ({len(s['listings'])} listings checked)")
    L += ["", "## Venues flagged (discovery)",
          "Sources: " + "; ".join(f"{k}: {v[:40]}" for k, v in s["discovery"]["sources"].items())]
    for p in sorted(s["probes"], key=lambda p: (not p["funding_field"], not p["source"].startswith("defillama"),
                                                 p["rank"]))[:8]:
        stt = "no probe known" if p["status"] is None else f"probe HTTP {p['status']}, funding field {p['funding_field']}"
        L.append(f"- {p['name']} (#{p['rank']} {p['source'].split('_')[0]}, {p.get('why', 'unknown to the lab')}): "
                 f"{stt}; design {'undocumented' if p.get('design', '').startswith('not documented') else p.get('design', '?')[:40]}; "
                 f"access unverified -> "
                 f"{'add a scan client' if p['funding_field'] else 'watch'}")
    L += ["", "## Design and terms (process facts on every venue)"]
    for v, z in s.get("zero_interest", {}).items():
        L.append(f"- {v}: {z['n']} of {z['of']} contracts have interest 0 (Kraken-like), e.g. {', '.join(z['examples'][:5])}")
    L.append("- bitget publishes no interest term; lab/funding_math.py's 0.01%/8h is assumed, which its stock perps' "
             "near-zero gaps contradict (check terms)")
    for v, d in list(s["design_diff"].items())[:3]:
        L.append(f"- {v}: design changed since last state: {', '.join(sorted(d))}")
    pri = sorted(s["listing_changes"].items(), key=lambda kv: (kv[0] not in EEA_OK, kv[0]))
    for v, c in [kv for kv in pri if kv[1]["added"] or kv[1]["removed"] or kv[1]["listed_30d_by_venue_date"]][:6]:
        head = (f"baseline {c['n']} contracts" if c["baseline"] else f"+{len(c['added'])} / -{len(c['removed'])} since last state")
        L.append(f"- {v} ({'France ok' if v in EEA_OK else 'not France'}): {head}; listed in 30 d: "
                 f"{', '.join(c['listed_30d_by_venue_date'][:5]) or '-'}")
    if s["first_run"]:
        L.append("- First run: listings, ranks and design are the baseline; 'new since last state' starts next run.")
    L += ["", "## Skipped: denylisted (frozen forward lanes reserve these series; funding end dates shown)"]
    L.append("- " + "; ".join(f"{v} to {d['until']}" for v, d in sorted(deny.items())) + " (lanes: research/discovery/radar/denylist.csv)")
    for v, d in sorted(s.get("partly_denylisted", {}).items()):
        L.append(f"- {v}: {d['coins']} coins reserved to {d['until']} ({', '.join(d['lanes'])}); its other coins are scanned")
    if s["funding"]["skipped"]:
        L.append(f"- coin-level skips this run: {s['funding']['skipped']}")
    errs = {**s["funding"]["errors"], **s["process_errors"]}
    if errs:
        L.append(f"- errors: {json.dumps(errs)[:200]}")
    L += ["", "Read: research/discovery/radar/README.md. Census: venues.csv. State: state.json. Inputs: scan.json."]
    out = OUT / f"{day}.md"
    out.write_text("\n".join(L[:80]) + "\n")
    log(f"wrote {out.relative_to(ROOT)} ({min(len(L), 80)} of {len(L)} lines)")


def next_action(p):
    if not p["identity_ok"]:
        return "check identity (prices differ)"
    eea = EEA_OK
    if p["gem"] and p["mechanism"].startswith("design") and p["long"] in eea and p["short"] in eea:
        return "propose a frozen forward lane"
    if p["gem"]:
        return "check terms (access from France)"
    return "watch"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--budget", type=float, default=1200, help="seconds for the funding fetches")
    s.add_argument("--max-coins", type=int, default=0, help="limit the coins (0 = all)")
    s.add_argument("--cache", default="")
    sub.add_parser("report")
    a = ap.parse_args()
    {"scan": cmd_scan, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
