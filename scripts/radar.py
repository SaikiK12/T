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

A third command, `announce` (scripts/radar_announce.py), reads the venues' funding, fee and margin announcements and
hashes their docs pages, links each funding-design change to lab/funding_math.py, predicts the design-gap change from
the formula, and writes research/discovery/radar/{announce_state.json, announce.json, alarms.json} and its section at
the end of the day's report.

A fourth command, `machinery` (scripts/radar_machinery.py), diffs CHANGELOG's sources and the DeFi, CoinGecko,
Kraken and governance lists against last week, flags new instances in MENDELEEV's edge table, checks the
redeemable-asset discount alarm (M1218) and lists dYdX wind-downs in their voting period.

usage: python scripts/radar.py scan [--budget 1200] [--max-coins 0] [--cache DIR]
       python scripts/radar.py report
       python scripts/radar.py announce [--venues kraken,orderly] [--days 60] [--budget 600]
       python scripts/radar.py machinery [--steps machinery,redeemable,winddown] [--budget 600] [--out DIR]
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


def guard_contract(venue, contract, coin, start, end, kind, rows=None):
    """guard() on the venue, and on the venue a contract copies its funding rate from (an Extended RFQ market pays
    Binance's or Hyperliquid's current rate as it is, so its series is that reserved series)."""
    guard(venue, coin, start, end, kind, rows)
    if contract.get("follows"):
        guard(contract["follows"], coin, start, end, kind, rows)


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


HOST_GAP = {"api.pacifica.fi": 3.0}     # Pacifica answered HTTP 429 at 2 and at 0.67 requests a second (2026-12-22)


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
                wait = self.last.get(host, 0.0) + HOST_GAP.get(host, self.min_gap) - time.monotonic()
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
         "deribit", "bitfinex", "aster", "paradex", "gmx", "jupiter", "hlp", "llp", "xyz", "boros", "pendle",
         "extended", "pacifica", "apex", "orderly", "aevo")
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


def amf_hits(name, path=None):
    """AMF blacklist rows (the lab's 2026-12-14 export, read only) whose domain has a label equal to a word of the
    venue name of at least 4 letters: 'Bitunix Futures' -> www.bitunix.com."""
    p = Path(path) if path else ROOT / "docs" / "reviews" / "proofs_20261214" / "raw" / "amf_listes_noires_20261214.csv"
    generic = {"futures", "derivatives", "perps", "perp", "exchange", "markets", "trade", "trading", "finance",
               "protocol", "omni", "global", "swap", "capital"}
    words = {w for w in re.findall(r"[a-z0-9]+", name.lower()) if len(w) >= 4} - generic
    if not words or not p.exists():
        return []
    with open(p, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    return [f"{r['nom']} ({r['categorie']}, {r['date_inscription']})" for r in rows
            if "@" not in r["nom"] and words & set(re.split(r"[./]", r["nom"].lower()))]


def flagged_notes(name):
    """Funding design if lab/funding_math.py documents it, and the access note: the lab has none for new venues, so
    the AMF blacklist copy is the only check."""
    n = name.lower()
    d = next((v for k, v in DOCUMENTED.items() if k in n), "not documented in lab/funding_math.py: read the venue docs")
    hits = amf_hits(name)
    acc = ("no: AMF blacklist " + "; ".join(hits[:2])) if hits else \
        "unverified for French residents (no lab access note; no AMF blacklist row in the 2026-12-14 copy)"
    return {"design": d, "access": acc}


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


# ---------------------------------------------------------------- new perp DEXs (NEWVENUES unit, 2026-12-22)
# Each venue has pure parsers (fixtures in tests/test_radar.py) and thin fetchers. Rates are the venue's settled rate
# per settlement (fraction of notional, + = longs pay); "interest" in the design is the 8 h-basis interest term the
# contract actually carries (lab/funding_math.py), so interest_of() and mechanism() compare like with like.
# Docs and terms (fetched 2026-12-22): research/discovery/radar/2026-12-22b.md and venues.csv.
EXTENDED = "https://api.starknet.extended.exchange/api/v1/"
PACIFICA = "https://api.pacifica.fi/api/v1/"
APEX = "https://omni.apex.exchange/api/v3/"
ORDERLY = "https://api-evm.orderly.org/v1/"
AEVO = "https://api.aevo.xyz/"
PARADEX = "https://api.prod.paradex.trade/v1/"
# Extended RFQ markets that copy Hyperliquid's rate (docs table); every other 24/7 RFQ market copies Binance's.
EXTENDED_HL_FOLLOWERS = {"BB", "BOT", "CASHCAT", "EWZ", "JIO", "JP225", "KIOXIA", "KR200", "MRNA", "NFLX", "PEARL",
                         "PURR"}
SERIES_PX: dict = {}            # (venue, symbol) -> last price seen in a funding history (venues with no price list)


def _hour(t_ms):
    """Settlement stamps to the minute (Extended and Pacifica stamp a settlement 0.6-2 s after the hour)."""
    return int(round(int(t_ms) / 60_000.0) * 60_000)


def extended_parse_markets(d):
    """Active perps: (contracts, design, prices). The rate source decides the design: order book (crypto: interest
    0.01%/8h; RWA: 0.5 x 0.0035%/8h), RFQ 24/7 (copies Binance or Hyperliquid: 'follows', guarded as that venue), or
    Prime RWA (24/5 and no-overnight RFQ: open-interest rate with a 0.0005%/h floor)."""
    out, des, px = {}, {}, {}
    for m in d["data"]:
        if m.get("type") != "PERPETUAL" or m.get("status") != "ACTIVE":
            continue
        name = m["name"]
        base = name.rsplit("-", 1)[0].replace("_24_5", "")
        key = unit_base(base)
        rwa = m.get("category") == "RWA"
        if not m.get("isRfq"):
            src = "orderbook_rwa" if rwa else "orderbook"
            i8 = funding_math.EXTENDED_RWA_SCALING * funding_math.EXTENDED_RWA_I8 if rwa else funding_math.I8
        elif m.get("tradingHours") == "CONTINUOUS":
            src = "hyperliquid" if key in EXTENDED_HL_FOLLOWERS else "binance"
            i8 = None
        else:
            src, i8 = "prime", 0.000005 * 8          # the OI-rate floor, paid by the net side, on an 8 h basis
        out[name] = {"key": key, "listed_ms": 0, "type": "RWA" if rwa else "CRYPTO",
                     **({"follows": src} if src in ("binance", "hyperliquid") else {})}
        tc = m.get("tradingConfig") or {}
        des[name] = {"interval_h": 1.0, "interest": i8, "source": src, "cap_h": tc.get("hourlyFundingRateCap"),
                     "maxLeverage": tc.get("maxLeverage")}
        px[name] = float((m.get("marketStats") or {}).get("markPrice") or 0)
    return out, des, px


def extended_parse_funding(d):
    return sorted({(_hour(x["T"]), float(x["f"])) for x in d.get("data") or []})


def extended_parse_book(d):
    b = d["data"]
    return [(float(x["price"]), float(x["qty"])) for x in b["ask"]], [(float(x["price"]), float(x["qty"])) for x in b["bid"]]


def extended_contracts(http):
    return extended_parse_markets(http.get(EXTENDED + "info/markets"))


def extended_funding(http, sym, start_ms, end_ms):
    rows = extended_parse_funding(http.get(EXTENDED + f"info/{sym}/funding?startTime={start_ms}&endTime={end_ms}"))
    return [(t, r) for t, r in rows if start_ms <= t <= end_ms]


def extended_book(http, sym):
    return extended_parse_book(http.get(EXTENDED + f"info/markets/{sym}/orderbook", cache=False))


def pacifica_parse_markets(info, prices):
    out, des = {}, {}
    for x in info["data"]:
        if x.get("instrument_type") != "perpetual":
            continue
        s = x["symbol"]
        out[s] = {"key": unit_base(s), "listed_ms": int(x.get("created_at") or 0)}
        des[s] = {"interval_h": 1.0, "interest": funding_math.I8, "cap_h": 0.04, "maxLeverage": x.get("max_leverage")}
    px = {x["symbol"]: float(x.get("mark") or 0) for x in prices.get("data") or [] if x["symbol"] in out}
    return out, des, px


def pacifica_parse_funding(d):
    """The row stamped at the hour carries the rate settled then ('funding_rate'; 'next_funding_rate' is the estimate)."""
    return sorted({(_hour(x["created_at"]), float(x["funding_rate"])) for x in d.get("data") or []})


def pacifica_parse_book(d):
    bids, asks = d["data"]["l"]
    return [(float(x["p"]), float(x["a"])) for x in asks], [(float(x["p"]), float(x["a"])) for x in bids]


def pacifica_contracts(http):
    return pacifica_parse_markets(http.get(PACIFICA + "info"), http.get(PACIFICA + "info/prices"))


def pacifica_funding(http, sym, start_ms, end_ms):
    """Newest first, 1,000 rows a page, 'next_cursor' pages back until start_ms (as far back as the API serves)."""
    n = int((end_ms - start_ms) / 3.6e6) + 24
    rows, cursor = [], ""
    for _ in range(40):
        d = http.get(PACIFICA + f"funding_rate/history?symbol={sym}&limit={min(1000, n)}"
                     + (f"&cursor={cursor}" if cursor else ""))
        got = pacifica_parse_funding(d)
        rows += got
        cursor = d.get("next_cursor") or ""
        if not got or not d.get("has_more") or not cursor or min(t for t, _ in got) <= start_ms:
            break
    return sorted({(t, r) for t, r in rows if start_ms <= t <= end_ms})


def pacifica_book(http, sym):
    return pacifica_parse_book(http.get(PACIFICA + f"book?symbol={sym}", cache=False))


def apex_parse_symbols(d):
    """Tradeable perps and stock perps. fundingInterestRate is per day (0.0003 = 0.00125%/h), so /3 is the 8 h basis."""
    cc = d["data"]["contractConfig"]
    out, des = {}, {}
    for x in (cc.get("perpetualContract") or []) + (cc.get("stockContract") or []):
        if not x.get("enableTrade") or x.get("isPrelaunch"):
            continue
        s = x["symbol"]
        i_day = _num(x.get("fundingInterestRate"))
        out[s] = {"key": unit_base(x.get("baseTokenId") or s.split("-")[0]), "listed_ms": 0,
                  "book": x.get("crossSymbolName") or s.replace("-", "")}
        des[s] = {"interval_h": 1.0, "interest": i_day / 3.0 if i_day is not None and i_day >= 0 else None,
                  "cap_h": x.get("fundingMaxRate"), "maxLeverage": x.get("displayMaxLeverage")}
    return out, des, {}


def apex_parse_funding(d):
    return sorted({(int(x["fundingTime"]), float(x["rate"])) for x in (d.get("data") or {}).get("historyFunds") or []})


def apex_parse_book(d):
    b = d["data"]
    return [(float(p), float(q)) for p, q in b["a"]], [(float(p), float(q)) for p, q in b["b"]]


def apex_contracts(http):
    return apex_parse_symbols(http.get(APEX + "symbols"))


def apex_funding(http, sym, start_ms, end_ms):
    rows = []
    for page in range(0, 12):
        d = http.get(APEX + f"history-funding?symbol={sym}&limit=100&page={page}&beginTimeInclusive={start_ms}"
                     f"&endTimeExclusive={end_ms}")
        got = apex_parse_funding(d)
        rows += got
        hist = (d.get("data") or {}).get("historyFunds") or []
        if hist:
            SERIES_PX[("apex", sym)] = float(hist[0].get("price") or 0)
        if len(got) < 100:
            break
    return sorted({(t, r) for t, r in rows if start_ms <= t <= end_ms})


def orderly_parse_markets(info, futures):
    """Main perps (builder 'Perp Anything' markets with a suffix after _USDC are skipped: same coin, other book)."""
    out, des = {}, {}
    for x in info["data"]["rows"]:
        s = x["symbol"]
        if x.get("status") != "ACTIVE" or not s.endswith("_USDC"):
            continue
        n = float(x.get("funding_period") or 8)
        out[s] = {"key": unit_base(s.split("_")[1]), "listed_ms": int(x.get("created_time") or 0)}
        des[s] = {"interval_h": n, "interest": float(x.get("interest_rate") or 0.0), "cap_ir": x.get("cap_ir"),
                  "band": float(x.get("cap_ir") or funding_math.DAMPER),
                  "cap": x.get("cap_funding"), "floor": x.get("floor_funding"), "base_imr": x.get("base_imr")}
    px = {x["symbol"]: float(x.get("mark_price") or 0) for x in futures["data"]["rows"] if x["symbol"] in out}
    return out, des, px


def orderly_parse_funding(d):
    return sorted({(int(x["funding_rate_timestamp"]), float(x["funding_rate"])) for x in d["data"]["rows"]})


def orderly_parse_book(d):
    b = d["data"]
    return [(float(x["price"]), float(x["quantity"])) for x in b["asks"]], \
        [(float(x["price"]), float(x["quantity"])) for x in b["bids"]]


def orderly_contracts(http):
    return orderly_parse_markets(http.get(ORDERLY + "public/info"), http.get(ORDERLY + "public/futures"))


def orderly_funding(http, sym, start_ms, end_ms):
    rows = []
    for page in range(1, 21):
        d = http.get(ORDERLY + f"public/funding_rate_history?symbol={sym}&start_t={start_ms}&end_t={end_ms}"
                     f"&page={page}&size=500")
        got = orderly_parse_funding(d)
        rows += got
        if len(got) < 500:
            break
    return sorted({(t, r) for t, r in rows if start_ms <= t <= end_ms})


def orderly_book(http, sym):
    return orderly_parse_book(http.get(ORDERLY + "public/query", {"type": "orderbook", "symbol": sym}, cache=False))


def aevo_parse_markets(d):
    out, des, px = {}, {}, {}
    for x in d:
        if x.get("instrument_type") != "PERPETUAL" or not x.get("is_active"):
            continue
        s = x["instrument_name"]
        out[s] = {"key": unit_base(x.get("underlying_asset") or s.split("-")[0]), "listed_ms": 0,
                  "type": str(x.get("market_type", "")).upper()}
        des[s] = {"interval_h": 1.0, "interest": funding_math.I8, "maxLeverage": x.get("max_leverage"),
                  "market_type": x.get("market_type")}
        px[s] = float(x.get("mark_price") or 0)
    return out, des, px


def aevo_parse_funding(d):
    """[instrument, time in ns, rate, price] rows."""
    return sorted({(int(x[1]) // 1_000_000, float(x[2])) for x in d.get("funding_history") or []})


def aevo_parse_book(d):
    return [(float(a[0]), float(a[1])) for a in d["asks"]], [(float(b[0]), float(b[1])) for b in d["bids"]]


def aevo_contracts(http):
    return aevo_parse_markets(http.get(AEVO + "markets?instrument_type=PERPETUAL"))


def aevo_funding(http, sym, start_ms, end_ms):
    d = http.get(AEVO + f"funding-history?instrument_name={sym}&start_time={start_ms}000000&end_time={end_ms}000000"
                 "&limit=500")                                      # 500 is the API maximum (1000: LIMIT_EXCEED)
    return [(t, r) for t, r in aevo_parse_funding(d) if start_ms <= t <= end_ms]


def aevo_book(http, sym):
    return aevo_parse_book(http.get(AEVO + f"orderbook?instrument_name={sym}", cache=False))


def paradex_parse_markets(d):
    """Perps only (the list is mostly options). TradFi perps carry funding_multiplier 0.5: half the interest."""
    out, des = {}, {}
    for x in d["results"]:
        if x.get("asset_kind") != "PERP":
            continue
        s = x["symbol"]
        mult = float(x.get("funding_multiplier") or 1)
        out[s] = {"key": unit_base(x.get("base_currency") or s.split("-")[0]), "listed_ms": int(x.get("open_at") or 0),
                  "type": "RWA" if "RWA" in (x.get("tags") or []) else "CRYPTO"}
        des[s] = {"interval_h": "continuous", "interest": mult * float(x.get("interest_rate") or 0),
                  "multiplier": mult, "cap": x.get("max_funding_rate"), "clamp": x.get("clamp_rate")}
    return out, des, {}


def paradex_index_point(d):
    """(created_at ms, funding index, spot) from one funding/data row; spot = funding premium / funding rate."""
    r = (d.get("results") or [None])[0]
    if not r:
        return None
    rate, prem = float(r["funding_rate"]), float(r["funding_premium"])
    return int(r["created_at"]), float(r["funding_index"]), (prem / rate if abs(rate) > 1e-12 else math.nan)


def paradex_daily(points):
    """Daily settlements from index readings at successive day boundaries: (t_end, index change / spot)."""
    out = []
    for (t0, i0, s0), (t1, i1, s1) in zip(points, points[1:]):
        spot = s1 if math.isfinite(s1) else s0
        if math.isfinite(spot) and spot > 0:
            out.append((t1, funding_math.paradex_funding_per_notional(i0, i1, spot)))
    return out


def paradex_contracts(http):
    return paradex_parse_markets(http.get(PARADEX + "markets"))


def paradex_funding(http, sym, start_ms, end_ms):
    """Funding accrues every second through an index, so the index is read at each UTC midnight (the last row in the
    minute before it) and differenced. One request per day boundary."""
    first = (start_ms // DAY + 1) * DAY
    pts = []
    for b in range(first, end_ms + 1, DAY):
        p = paradex_index_point(http.get(PARADEX + f"funding/data?market={sym}&start_at={b - 60_000}&end_at={b}"
                                         "&page_size=1"))
        if p:
            pts.append(p)
            if math.isfinite(p[2]):
                SERIES_PX[("paradex", sym)] = p[2]
    return [(_hour(t), r) for t, r in paradex_daily(pts) if start_ms <= t <= end_ms + DAY]


def paradex_book(http, sym):
    d = http.get(PARADEX + f"orderbook/{sym}?depth=100", cache=False)
    return [(float(a[0]), float(a[1])) for a in d["asks"]], [(float(b[0]), float(b[1])) for b in d["bids"]]


ALLOWED = {"okx": (okx_contracts, okx_funding), "bitget": (bitget_contracts, bitget_funding),
           "aster": (aster_contracts, aster_funding), "dydx": (dydx_contracts, dydx_funding),
           "deribit": (deribit_contracts, deribit_funding),
           "extended": (extended_contracts, extended_funding), "pacifica": (pacifica_contracts, pacifica_funding),
           "apex": (apex_contracts, apex_funding), "orderly": (orderly_contracts, orderly_funding),
           "aevo": (aevo_contracts, aevo_funding), "paradex": (paradex_contracts, paradex_funding)}
# Fees (taker, maker) in bp, entry tier, from each venue's fee page (fetched 2026-12-22): Extended crypto perps
# 3.5/0 (RWA taker 1.5); Pacifica tier 1 4.0/1.5; ApeX level 1 5.0/2.0; Orderly builder-set, base taker 3 bp, 5 bp is
# the docs' builder example; Aevo standard 6.5/3.5; Paradex API orders 2.0/0 (interface orders 0/0).
FEE.update({"extended": (3.5, 0.0), "pacifica": (4.0, 1.5), "apex": (5.0, 2.0), "orderly": (5.0, 0.0),
            "aevo": (6.5, 3.5), "paradex": (2.0, 0.0)})
MAX_JOBS = {"paradex": 100}     # one request per day boundary: cap the coins per run (most listed venues first)


def book_levels(http, venue, sym, meta):
    if venue == "okx":
        return okx_book(http, sym, meta.get("ct", 1.0))
    if venue == "apex":
        return apex_parse_book(http.get(APEX + f"depth?symbol={meta.get('book', sym)}&limit=100", cache=False))
    fn = {"bitget": bitget_book, "aster": aster_book, "deribit": deribit_book, "dydx": dydx_book,
          "extended": extended_book, "pacifica": pacifica_book, "orderly": orderly_book, "aevo": aevo_book,
          "paradex": paradex_book}[venue]
    return fn(http, sym)


def fresh_walk(http, venue, sym, meta, usd=WALK_USD):
    """(buy, sell) walk costs in bp against the mid, at $1,000 and, when usd is a tuple, at each size."""
    try:
        asks, bids = book_levels(http, venue, sym, meta)
    except (HttpFail, KeyError, IndexError, TypeError, ValueError):
        return None
    asks, bids = sorted(asks), sorted(bids, reverse=True)
    if not asks or not bids:
        return None
    mid = 0.5 * (asks[0][0] + bids[0][0])
    if isinstance(usd, tuple):
        return [(walk_book(asks, mid, "buy", u), walk_book(bids, mid, "sell", u)) for u in usd]
    return walk_book(asks, mid, "buy", usd), walk_book(bids, mid, "sell", usd)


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

    with ThreadPoolExecutor(6) as ex:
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
    for k in sorted(pair_keys, key=lambda k: -len(by_key[k])):
        for v, s in by_key[k].items():
            jobs[v].append((s, start_ms))
    for v, s, m in new_list:
        jobs[v].append((s, min(start_ms, m["listed_ms"])))
    for v, cap in MAX_JOBS.items():
        if len(_dedupe(jobs.get(v, []))) > cap:
            res["skipped"][f"{v}_cap"] = len(_dedupe(jobs[v])) - cap
            jobs[v] = _dedupe(jobs[v])[:cap]
    series = {}

    def fetch(v):
        got, n = {}, 0
        for s, st in _dedupe(jobs[v]):
            k = meta[v][0][s]["key"]
            try:
                guard_contract(v, meta[v][0][s], k, day_of(st + 1), today, "funding", rows)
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

    order = sorted(jobs, key=lambda v: -len(jobs[v]) * (15 if v == "paradex" else 1))   # slowest venues first
    with ThreadPoolExecutor(6) as ex:
        for v, got, n in ex.map(fetch, order):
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
                    guard_contract(a, meta[a][0][sa], k, day_of(start_ms + 1), end_day, "gap", rows)
                    guard_contract(b, meta[b][0][sb], k, day_of(start_ms + 1), end_day, "gap", rows)
                except Reserved:
                    res["skipped"]["pairs"] += 1
                    continue
                for lv, ls, sv, ss in ((a, sa, b, sb), (b, sb, a, sa)):
                    wl = walks.get((lv, ls), (NO_BOOK_COST_BP - FEE[lv][0],) * 2)
                    ws = walks.get((sv, ss), (NO_BOOK_COST_BP - FEE[sv][0],) * 2)
                    st = pair_stats(daily[(lv, ls)], daily[(sv, ss)], end_day,
                                    round_trip_bp(FEE[lv][0], FEE[sv][0], wl, ws))
                    if st and st["gap14"] > 0:
                        ok, mult = same_asset(meta[lv][2].get(ls) or SERIES_PX.get((lv, ls)),
                                              meta[sv][2].get(ss) or SERIES_PX.get((sv, ss)))
                        res["pairs"].append({"coin": k, "long": lv, "long_sym": ls, "short": sv, "short_sym": ss,
                                             **{x: round(y, 3) for x, y in st.items()}, "identity_ok": ok,
                                             "multiplier": mult, "walks": "file" if (lv, ls) in walks else "none",
                                             "interest": [interest_of(lv, meta[lv][1].get(ls, {})),
                                                          interest_of(sv, meta[sv][1].get(ss, {}))],
                                             "band": [band_of(lv, meta[lv][1].get(ls, {})),
                                                      band_of(sv, meta[sv][1].get(ss, {}))],
                                             "mechanism": mechanism(interest_of(lv, meta[lv][1].get(ls, {})),
                                                                    interest_of(sv, meta[sv][1].get(ss, {})),
                                                                    band_of(lv, meta[lv][1].get(ls, {})),
                                                                    band_of(sv, meta[sv][1].get(ss, {})))})
    res["pairs"].sort(key=lambda p: -p["net1"])
    # fresh books for the candidates: gross above the bar and persistent
    cand = [p for p in res["pairs"] if p["gap14"] > GEM_NET_BP and p["pos14"] >= GEM_POS_SHARE]
    new_v = set(MAX_JOBS) | {"extended", "pacifica", "apex", "orderly", "aevo"}
    picks = ([p for p in cand if p["long"] in EEA_OK and p["short"] in EEA_OK][:15] + cand[:25]
             + [p for p in cand if not p["mechanism"].startswith("level")][:10]
             + [p for p in cand if p["long"] in new_v or p["short"] in new_v][:15])
    cand = list({id(p): p for p in picks}.values())      # France-open pairs first, then the best, design and new venues
    for p in cand:
        try:
            guard_contract(p["long"], meta[p["long"]][0][p["long_sym"]], p["coin"], today, today, "book", rows)
            guard_contract(p["short"], meta[p["short"]][0][p["short_sym"]], p["coin"], today, today, "book", rows)
        except Reserved:
            continue
        wl = fresh_walk(http, p["long"], p["long_sym"], meta[p["long"]][0][p["long_sym"]], (WALK_USD, 10 * WALK_USD))
        ws = fresh_walk(http, p["short"], p["short_sym"], meta[p["short"]][0][p["short_sym"]], (WALK_USD, 10 * WALK_USD))
        if wl and ws:
            p["walk10k_rt_bp"] = round(sum((*wl[1], *ws[1])), 2) if all(math.isfinite(x) for x in (*wl[1], *ws[1])) \
                else None                                   # None: a shown book thinner than $10,000 on some side
            wl, ws = wl[0], ws[0]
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
             if str(m.get("rwa", "")).upper() == "YES" or (v in ("okx", "aster") and _num(meta[v][1].get(x, {}).get("interest")) == 0)
             or any(t in str(m.get("type", "")).upper() for t in ("RWA", "EQUITY", "ETF", "COMMODITY", "FX"))}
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


def band_of(v, d):
    """Half-width of the clamp that pins a floor contract's rate to its interest term, 8 h basis: the API value where
    the venue publishes one (Orderly cap_ir, mostly 0.01%), else +-0.05% on floor venues; None without an interest
    term or where the venue's limits are unpublished (ApeX)."""
    x = _num(d.get("band"))
    if x is not None:
        return x
    if v == "apex" or interest_of(v, d) == 0:
        return None
    return funding_math.DAMPER


def mechanism(i_long, i_short, b_long=None, b_short=None):
    """Kraken's mechanism is a long on a contract without interest term against a short that collects one. A long whose
    interest term is at least half the common 0.01%/8h below the short's (1.5 bp/day or more: Extended RWA 0.525,
    Paradex TradFi 1.5 bp/day) is the same mechanism, smaller."""
    if i_long == 0 and i_short > 0:
        return "design gap: long contract has no interest term, short contract has one"
    if i_long > 0 and i_short == 0:
        return "inverse design: short contract has no interest term"
    if i_short - i_long >= 0.5 * funding_math.I8 - 1e-12:
        return "design gap: long contract's interest term is >= 1.5 bp/day below the short's"
    if i_long - i_short >= 0.5 * funding_math.I8 - 1e-12:
        return "inverse design: short contract's interest term is >= 1.5 bp/day below the long's"
    if b_long and b_short and b_long <= 0.5 * b_short:
        return (f"clamp gap: long contract's clamp is narrower (+-{b_long:.2%} vs +-{b_short:.2%}/8h), so a negative "
                "premium passes through it while the short stays pinned at its floor")
    if b_long and b_short and b_short <= 0.5 * b_long:
        return "inverse clamp: short contract's clamp is narrower"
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
    ("Aster", "crypto perps; stock perps", "no: AMF blacklist 'www.asterdex.com' (Produits dérivés sur crypto-actifs, "
     "2026-02-27; still listed 2026-12-22, protectepargne.amf-france.org)", "n/a (AMF blacklist)", "aster", "aster"),
    ("Binance", "crypto perps; TradFi perps; spot", "no (closed to French residents since 2026-07-01)", "n/a", "binance",
     "binance"),
    ("Bybit EU", "spot only (no perps)", "yes (MiCAR CASP)", "n/a (no perps)", "bybit", "bybit"),
    ("Gate", "crypto perps; spot", "no", "n/a", "gate", "gate"),
    ("MEXC", "crypto perps; stock perps; spot", "no", "n/a", "mexc", "mexc"),
    ("KuCoin", "crypto perps; spot", "no", "n/a", "kucoin", "kucoin"),
    ("Bitfinex", "crypto perps; spot; margin", "unverified", "unverified", "bitfinex", "bitfinex"),
)
AMF_LIVE = "https://protectepargne.amf-france.org/acteurs-listes-noires/produits-derives-sur-crypto-actifs (2026-12-22)"
AMF_COPY = "docs/reviews/proofs_20261214/raw/amf_listes_noires_20261214.csv"
NOT_EU = "venue not EU-authorised: no venue-side AMF cap"
# Venue due diligence of the NEWVENUES unit (2026-12-22): every fact read from the venue's own docs or API that day.
NEW_CENSUS = (
    {"venue": "Extended (X10 Ltd)", "products": "crypto perps (order book, max 50x BTC); RWA perps (order book, RFQ, "
     "Prime 24/5); spot; vault", "france_eea_access": "yes in practice (no EU authorisation): France is not in the "
     "Restricted Regions schedule of the Interface Terms of Use (updated 2026-10-30); no row on the AMF blacklist "
     f"({AMF_COPY}; {AMF_LIVE})", "amf_leverage_cap": NOT_EU, "taker_bp": 3.5, "maker_bp": 0.0,
     "funding_design": "hourly. Crypto order book: (P + clamp(0.01% - P, +-0.05%))/8, cap 0.25-2%/h by group; RWA "
     "order book: 0.5 x (P + clamp(0.0035% - P, +-0.05%))/8 (0.525 bp/day neutral); RFQ 24/7 markets copy Binance "
     "(rate/interval) or Hyperliquid (guarded as those venues); Prime RWA: open-interest rate, floor 0.0005%/h, max "
     "0.003%/h; paid on mark notional. RWA taker 1.5 bp; maker rebates 0.2-0.6 bp at >= 0.5% maker share; points "
     "program ended 2026-11-06 (XTEN token)", "collateral_yield": "USDC; Vault and Money Market not read (not checked)",
     "last_checked": "2026-12-22", "source": "https://docs.extended.exchange/extended-resources/trading/funding-payments; "
     "https://docs.extended.exchange/trading/trading-fees-and-rebates.md; "
     "https://docs.extended.exchange/legal/terms-of-use/interface-terms-of-use.md"},
    {"venue": "Pacifica", "products": "crypto perps (max 50x BTC); spot; money market",
     "france_eea_access": "yes in practice (no EU authorisation): the Restricted Jurisdictions are the USA, Cuba, "
     "Crimea, Iran, Afghanistan, Syria and North Korea (docs, Trading overview); no row on the AMF blacklist",
     "amf_leverage_cap": NOT_EU, "taker_bp": 4.0, "maker_bp": 1.5,
     "funding_design": "hourly: (P + clamp(0.01% - P, +-0.05%))/8, 5 s samples, hourly average paid, cap +-4%/h; "
     "impact notional $20k BTC / $6k others. Points: 10M a week since 2025-09-04, formula undisclosed",
     "collateral_yield": "USDC; spot collateral and money market lend rate not read (not checked)",
     "last_checked": "2026-12-22", "source": "https://docs.pacifica.fi/trading-on-pacifica/funding-rates; "
     "https://docs.pacifica.fi/trading-on-pacifica/trading-fees.md; https://docs.pacifica.fi/programs/points-program.md"},
    {"venue": "ApeX Omni", "products": "crypto perps (max 100x BTC); stock perps; prediction markets",
     "france_eea_access": "no: AMF blacklist 'www.apex.exchange' (Produits dérivés sur crypto-actifs, 2025-09-22; "
     f"{AMF_COPY} and {AMF_LIVE}). Its terms bar only US and sanctioned persons",
     "amf_leverage_cap": "n/a (AMF blacklist)", "taker_bp": 5.0, "maker_bp": 2.0,
     "funding_design": "hourly: F = P + clamp(I - P, Min, Max), I = 0.00125%/h (API fundingInterestRate 0.0003 a "
     "day), per-pair limits in a Google sheet (not read), cap = API fundingMaxRate (BTC 0.0469%/h); index notional",
     "collateral_yield": "USDT (USDC as cross collateral); APEX staking fee tiers; vaults not read",
     "last_checked": "2026-12-22", "source": "https://apex-pro.gitbook.io/apex-pro/apex-omni/trading-and-funding-fees.md; "
     "https://apex-pro.gitbook.io/apex-pro/about/terms-of-use.md"},
    {"venue": "Orderly (builder front ends)", "products": "crypto perps (IMR 1% BTC); RWA perps; Predict",
     "france_eea_access": "yes in practice (no EU authorisation): Orderly's Terms of Service bar US persons and "
     "comprehensively sanctioned jurisdictions (Cuba, North Korea, Iran); France not named; each builder front end "
     "has its own terms (not read); no row on the AMF blacklist", "amf_leverage_cap": NOT_EU,
     "taker_bp": 5.0, "maker_bp": 0.0,
     "funding_design": "1, 4 or 8 h: clamp[f(P) + clamp(I - P, +-cap_ir)/(8/N), cap], f piecewise slopes 1/2/4 past "
     "0.5% and 1.5%; I = 0.01% (0 on BNB, EURUSD, USDJPY), cap_ir +-0.01% on most (+-0.04% BTC/ETH): a narrow floor; "
     "mark notional. Taker set by the builder: base 3 bp, 5 bp in the docs' example",
     "collateral_yield": "USDC; none found", "last_checked": "2026-12-22",
     "source": "https://orderly.network/docs/introduction/trade-on-orderly/perpetual-futures/funding-rate; "
     "https://orderly.network/docs/introduction/trade-on-orderly/trading-basics/trading-fees; "
     "https://orderly.network/docs/introduction/terms-of-service"},
    {"venue": "Aevo", "products": "crypto perps (max 20x BTC); equity/ETF/commodity/FX perps; options",
     "france_eea_access": "unverified: app.aevo.xyz/terms renders by JavaScript and the docs carry no "
     "restricted-jurisdiction clause; no row on the AMF blacklist", "amf_leverage_cap": "unverified",
     "taker_bp": 6.5, "maker_bp": 3.5,
     "funding_design": "hourly: [P + clamp(0.01% - P, +-0.05%)] capped (BTC +-3%) / 8 (4 on a few); 1..n weighted 5 s "
     "premiums; index notional. Equity perps settle 0.001%/h most hours (NVDA 188 of 384), not 0.00125%",
     "collateral_yield": "USDC; USDT (99%); aeUSD (USDC + sDAI, Dai Savings Rate, 100% collateral factor; rate not "
     "read)", "last_checked": "2026-12-22",
     "source": "https://www.aevo.xyz/docs/aevo-products/aevo-exchange/technical-architecture/perpetual-futures-funding-rate.md; "
     "https://www.aevo.xyz/docs/llms-full.txt (Perpetuals Fees, Collateral Framework)"},
    {"venue": "Paradex", "products": "crypto perps (max 50x BTC); RWA perps; options; vaults",
     "france_eea_access": "yes in practice (no EU authorisation): Restricted Persons are sanctioned territories, Canada "
     "and the US with its territories (paradex.trade/restricted-persons); France not named; no row on the AMF "
     "blacklist", "amf_leverage_cap": NOT_EU, "taker_bp": 2.0, "maker_bp": 0.0,
     "funding_design": "continuous funding index: raw clip(mult x (PR + clip(0.01% - PR, +-0.05%)), +-max) per 8 h, "
     "EWMA half-life 30 min; PR = weighted median of 6 venues' impact premiums; TradFi mult 0.5 (1.5 bp/day "
     "neutral). Taker 0 on interface orders, 2 bp on API orders",
     "collateral_yield": "USDC; vaults not read", "last_checked": "2026-12-22",
     "source": "https://docs.paradex.trade/risk/funding-mechanism; https://www.paradex.trade/restricted-persons; "
     "api.prod.paradex.trade/v1/markets fee_config"},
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
    rows += [dict(r) for r in NEW_CENSUS]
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
            for v in ("okx", "aster", "orderly") if v in fund["design"]}
    scan["zero_interest"] = {v: {"n": len(z), "of": len(fund["design"][v]), "examples": z[:12]} for v, z in zero.items()}
    SCAN.write_text(json.dumps(scan, indent=1, default=str))
    state = {"version": 1, "last_run_utc": scan["run_utc"], "discovery": disc["ranks"] or (prev or {}).get("discovery", {}),
             "listings": {**plist, **listings_cur}, "design": {**pdesign, **design},
             "per_symbol": {**psym, **per_sym}, "gems": [f"{p['coin']}:{p['long']}>{p['short']}" for p in scan["gems"]]}
    STATE.write_text(json.dumps(state, indent=0, sort_keys=True, default=str))
    log(f"scan done in {scan['seconds']} s: {len(fund['pairs'])} pairs, {len(scan['gems'])} gems, calls {dict(http.calls)}")


EEA_OK = {"kraken", "hyperliquid", "lighter", "dydx", "deribit", "okx_xperp",     # venues.csv: open to French residents
          "extended", "pacifica", "orderly", "paradex"}                          # in practice (NEWVENUES, 2026-12-22)


def basket_gaps(daily_long: dict, daily_short: dict, min_coins=3):
    """Equal-weight basket of a venue pair: per day, the mean over coins with both legs of (short - long) funding,
    bp/day per unit notional of one leg. daily_*: {coin: {day: fraction}}. Days with fewer than min_coins are left out."""
    by_day = defaultdict(list)
    for c in set(daily_long) & set(daily_short):
        for d, x in daily_long[c].items():
            if d in daily_short[c]:
                by_day[d].append((daily_short[c][d] - x) * 1e4)
    return {d: sum(v) / len(v) for d, v in sorted(by_day.items()) if len(v) >= min_coins}


def lag1(xs):
    m = sum(xs) / len(xs)
    den = sum((x - m) ** 2 for x in xs)
    return sum((a - m) * (b - m) for a, b in zip(xs, xs[1:])) / den if den else 0.0


def cmd_history(a):
    """In-sample evidence for a venue pair (long a.long, short a.short) on every coin both list whose pair has the
    mechanism a.mechanism: the served funding history since a.since, the equal-weight basket's daily gap, its mean,
    sd, share of positive days, AR(1), monthly means, and the power of a forward read of a.read_days days
    (lab/power.py) at the in-sample effect and at 0.18 of it, net of one round trip over the read."""
    from lab import power as pw
    now = datetime.now(timezone.utc)
    http = Http(ROOT / ".cache" / "radar" / now.strftime("%Y-%m-%d"))
    rows = load_denylist()
    end_ms = int(now.timestamp() // 86_400 * 86_400 * 1000)          # today 00:00 UTC: complete days only
    start_ms = int(datetime.strptime(a.since, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)
    (cl, dl, _), (cs, ds, _) = ALLOWED[a.long][0](http), ALLOWED[a.short][0](http)
    kl, ks = {m["key"]: s for s, m in cl.items()}, {m["key"]: s for s, m in cs.items()}
    coins = sorted(k for k in set(kl) & set(ks) if mechanism(
        interest_of(a.long, dl[kl[k]]), interest_of(a.short, ds[ks[k]]), band_of(a.long, dl[kl[k]]),
        band_of(a.short, ds[ks[k]])).startswith(a.mechanism))
    fl, fs, skipped, failed = {}, {}, [], []
    for k in coins:
        try:
            guard_contract(a.long, cl[kl[k]], k, a.since, day_of(end_ms), "gap", rows)
            guard_contract(a.short, cs[ks[k]], k, a.since, day_of(end_ms), "gap", rows)
        except Reserved:
            skipped.append(k)
            continue
        try:
            x, y = (daily_funding(ALLOWED[a.long][1](http, kl[k], start_ms, end_ms)),
                    daily_funding(ALLOWED[a.short][1](http, ks[k], start_ms, end_ms)))
        except HttpFail as e:
            failed.append(f"{k}: {e}"[:80])
            continue
        fl[k], fs[k] = x, y
    b = {d: x for d, x in basket_gaps(fl, fs).items() if d >= a.since}      # the 00:00 settlement of --since is the day before
    xs = list(b.values())
    n, mean = len(xs), sum(xs) / len(xs)
    sd = (sum((x - mean) ** 2 for x in xs) / (n - 1)) ** 0.5
    phi = lag1(xs)
    rt = round_trip_bp(FEE[a.long][0], FEE[a.short][0], (NO_BOOK_COST_BP - FEE[a.long][0],) * 2,
                       (NO_BOOK_COST_BP - FEE[a.short][0],) * 2) if a.walk_bp is None else \
        round_trip_bp(FEE[a.long][0], FEE[a.short][0], (a.walk_bp / 4,) * 2, (a.walk_bp / 4,) * 2)
    cost = rt / a.read_days
    deff = pw.ar1_design_effect(max(phi, 0.0), a.read_days)
    months = defaultdict(list)
    for d, x in b.items():
        months[d[:7]].append(x)
    per_coin = {k: round(sum((fs[k][d] - fl[k][d]) * 1e4 for d in fl[k] if d in fs[k])
                         / max(1, sum(1 for d in fl[k] if d in fs[k])), 3) for k in fl}
    res = {"long": a.long, "short": a.short, "mechanism": a.mechanism, "since": a.since, "first_day": min(b),
           "last_day": max(b), "days": n, "coins": len(fl), "coins_skipped_reserved": skipped,
           "coins_failed": failed,
           "basket_mean_bp_day": round(mean, 3), "basket_sd_bp_day": round(sd, 3), "lag1": round(phi, 3),
           "share_pos_days": round(sum(x > 0 for x in xs) / n, 3),
           "monthly_mean_bp_day": {m: round(sum(v) / len(v), 3) for m, v in sorted(months.items())},
           "per_coin_mean_bp_day": dict(sorted(per_coin.items(), key=lambda kv: -kv[1])),
           "round_trip_bp": round(rt, 2), "read_days": a.read_days, "cost_bp_day": round(cost, 3),
           "design_effect": round(deff, 3),
           "mde_bp_day": round(pw.mde(sd, a.read_days, deff), 3)}
    for label, eff in (("in_sample", mean), ("shrunk_0.18", 0.18 * mean)):
        for k, c in (("1x", cost), ("2x", 2 * cost), ("3x", 3 * cost)):
            res[f"power_{label}_{k}"] = round(pw.power(eff - c, sd, a.read_days, deff), 3)
            res[f"net_{label}_{k}"] = round(eff - c, 3)
    out = OUT / f"history_{a.long}_{a.short}.json"
    out.write_text(json.dumps(res, indent=1))
    log(f"wrote {out.relative_to(ROOT)}: {json.dumps({k: res[k] for k in ('days', 'coins', 'basket_mean_bp_day', 'basket_sd_bp_day', 'share_pos_days', 'mde_bp_day')})}")


FR_NO = {"okx", "bitget", "aster", "apex", "binance", "gate", "mexc", "kucoin"}   # closed or AMF-blacklisted (venues.csv)


def france(v):
    return "ok" if v in EEA_OK else ("no" if v in FR_NO else "?")


def france_pair(p):
    """France access of both legs: 'both', 'long only', 'short only' or 'none' (venues.csv; not legal advice)."""
    a, b = p["long"] in EEA_OK, p["short"] in EEA_OK
    return "both" if a and b else ("long only" if a else ("short only" if b else "none"))


def cmd_report(a):
    s = json.loads(SCAN.read_text())
    day = s["run_utc"][:10]
    gems, top, lst = s["gems"], s["top_pairs"], [x for x in s["listings"] if x.get("extreme")]
    deny, fv, summ = s["denylisted"], s["funding"]["venues"], s["funding"].get("summary", {})
    reach = [p for p in gems if p["long"] in EEA_OK and p["short"] in EEA_OK]
    one = [p for p in gems if (p["long"] in EEA_OK) != (p["short"] in EEA_OK)]
    dg = summ.get("design gap", {})
    st = summ.get("stock/RWA perps, both legs", {})
    zi = s.get("zero_interest", {})
    scanned = sorted(v for v, x in fv.items() if x.get("fetched"))
    new_eea = {v: c["listed_30d_by_venue_date"] for v, c in s["listing_changes"].items()
               if v in EEA_OK and c["listed_30d_by_venue_date"]}
    big = max(lst, key=lambda x: abs(x["mean_bp_day"])) if lst else None
    L = [f"# Radar {a.name or day}", "",
         f"Monitor, not a test: no lane, no id. Scan {s['run_utc']} ({s['seconds']} s), `scripts/radar.py`. The weekly "
         "workflow `.github/workflows/kiro-radar.yml` only starts running after the owner merges PR #107.", "",
         "## Résumé (FR)",
         f"- {len(gems)} paires passent la règle (net > {GEM_NET_BP:g} pb/jour par unité de notionnel après coûts, "
         f"≥ {GEM_POS_SHARE:.0%} de jours positifs sur 14 j) sur {len(scanned)} venues scannées ({', '.join(scanned)}). "
         f"Accessibles depuis la France des deux côtés : **{len(reach)}** ; une seule jambe : {len(one)}.",
         f"- Écart de design (jambe longue à terme d'intérêt nul ou plus bas) : {dg.get('pairs', 0)} paires, médiane "
         f"{dg.get('median_gap14')} pb/jour, {dg.get('gems', 0)} pépite(s). Contrats à intérêt 0 : "
         + "; ".join(f"{v} {z['n']}/{z['of']}" for v, z in zi.items())
         + f". Paires actions/RWA des deux côtés : {st.get('pairs', 0)}, médiane {st.get('median_gap14')} pb/jour.",
         (f"- Nouvelles cotations à funding extrême la 1re semaine : {len(lst)} ; la plus forte : {big['venue']} "
          f"{big['symbol']} ({big['mean_bp_day']:+.0f} pb/jour, payés aux "
          f"{'shorts' if big['mean_bp_day'] > 0 else 'longs'}).") if big else
         "- Nouvelles cotations à funding extrême la 1re semaine : aucune.",
         "- Accessible depuis la France et nouveau : " + ("; ".join(f"{v} {len(x)} perps cotés en 30 j ({', '.join(x[:3])}...)"
                                                               for v, x in new_eea.items()) or "rien") + ".",
         f"- Venues : {len(deny)} réservées par des lanes gelées (faits seulement : cotations, specs, frais). Aucune action "
         "n'engage d'argent (AGENTS.md, règles 5-6).", ""]
    L += ["## Gems (ranked by mechanism, then net after costs)",
          "bp/day per unit notional of one leg (at 1x the capital is both legs: halve for return on capital). Cost = "
          "round trip of both legs (taker + $1k walk) over a 14-day hold, net at 1x/2x/3x cost; walk = round-trip book "
          "walk of both legs at $1k / $10k (bp, 'thin' = book shallower than the size); fwd = net x 0.18 (carry "
          "shrinkage, docs/reviews/truth_math_20261222.md); France = legs open to French residents (venues.csv).", "",
          "| coin | long > short | mechanism | gap 7d / 14d | pos | net 1x / 2x / 3x | walk $1k / $10k | fwd | France | next |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    order = {"design gap": 0, "clamp gap": 1, "inverse design": 2, "inverse clamp": 3, "level gap": 4}
    show = sorted(gems, key=lambda p: (order.get(p["mechanism"].split(":")[0], 3), -p["net1"]))
    both = [p for p in show if france_pair(p) == "both"][:7]
    show = both + [p for p in show if not p["mechanism"].startswith("level") and p not in both][:4] + \
        [p for p in show if p["mechanism"].startswith("level") and p not in both][:3] if gems else top[:5]
    for p in show:
        w1 = f"{sum(p['walk_bp']):.1f}" if p.get("walk_bp") else p["walks"]
        w10 = p.get("walk10k_rt_bp")
        w10 = "thin" if "walk10k_rt_bp" in p and w10 is None else (f"{w10:.1f}" if w10 is not None else "-")
        L.append(f"| {p['coin']} | {p['long']} > {p['short']} | {p['mechanism'].split(':')[0]} | {p['gap7']:.1f} / "
                 f"{p['gap14']:.1f} | {p['pos14']:.0%} | {p['net1']:.1f} / {p['net2']:.1f} / {p['net3']:.1f} | "
                 f"{w1} / {w10} | {0.18 * p['net1']:.1f} | {france_pair(p)} | {next_action(p)} |")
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
                                                 p["rank"]))[:5]:
        stt = "no probe known" if p["status"] is None else f"probe HTTP {p['status']}, funding field {p['funding_field']}"
        L.append(f"- {p['name']} (#{p['rank']} {p['source'].split('_')[0]}, {p.get('why', 'unknown to the lab')}): "
                 f"{stt}; access: {p.get('access', 'unverified')[:70]} -> "
                 f"{'add a scan client' if p['funding_field'] else 'watch'}")
    L += ["", "## Design and terms (process facts on every venue)"]
    for v, z in zi.items():
        L.append(f"- {v}: {z['n']} of {z['of']} contracts have interest 0 (Kraken-like), e.g. {', '.join(z['examples'][:5])}")
    for v, d in list(s["design_diff"].items())[:3]:
        L.append(f"- {v}: design changed since last state: {', '.join(sorted(d))}")
    pri = sorted(s["listing_changes"].items(), key=lambda kv: (kv[0] not in EEA_OK, kv[0]))
    for v, c in [kv for kv in pri if kv[1]["added"] or kv[1]["removed"] or kv[1]["listed_30d_by_venue_date"]][:5]:
        head = (f"baseline {c['n']} contracts" if c["baseline"] else f"+{len(c['added'])} / -{len(c['removed'])} since last state")
        L.append(f"- {v} (France {france(v)}): {head}; listed in 30 d: {', '.join(c['listed_30d_by_venue_date'][:4]) or '-'}")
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
    out = OUT / f"{a.name or day}.md"
    out.write_text("\n".join(L[:80]) + "\n")
    log(f"wrote {out.relative_to(ROOT)} ({min(len(L), 80)} of {len(L)} lines)")


def next_action(p):
    if not p["identity_ok"]:
        return "check identity (prices differ)"
    eea = EEA_OK
    if p["gem"] and p["mechanism"].startswith(("design", "clamp")) and p["long"] in eea and p["short"] in eea:
        return "propose a frozen forward lane"
    if p["gem"] and p["long"] in eea and p["short"] in eea:
        return "watch (level gap, both legs France ok)"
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
    r = sub.add_parser("report")
    r.add_argument("--name", default="", help="report file stem (default: the scan's UTC day)")
    h = sub.add_parser("history", help="in-sample basket evidence and forward power for one venue pair")
    h.add_argument("--long", required=True)
    h.add_argument("--short", required=True)
    h.add_argument("--mechanism", default="clamp gap")
    h.add_argument("--since", default="2026-06-01")
    h.add_argument("--read-days", type=int, default=90)
    h.add_argument("--walk-bp", type=float, default=None, help="round-trip walk of both legs, bp (default 21/leg-side)")
    import radar_announce  # noqa: E402  (scripts/radar_announce.py: announcements, docs hashes, alarms.json)
    radar_announce.add_parser(sub)
    import radar_machinery  # noqa: E402  (scripts/radar_machinery.py: machinery diff, M1218 alarm, dYdX wind-downs)
    radar_machinery.add_parser(sub)
    a = ap.parse_args()
    {"scan": cmd_scan, "report": cmd_report, "history": cmd_history, "announce": radar_announce.cmd_announce,
     "machinery": radar_machinery.cmd_machinery}[a.cmd](a)


if __name__ == "__main__":
    main()
