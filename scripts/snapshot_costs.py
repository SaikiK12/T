"""Cost-map snapshots (wave 2, unit COSTWALL, 2026-12-22): what a market order really costs on every reachable venue.

Extends Track A's scripts/snapshot_allvenue_books.py (whose venue clients it reuses unchanged) in four ways:
- **top N by volume**: each venue's N most traded contracts in the all-venue panel scope (default 50, ranked by the
  venue's own 24 h USD volume), instead of every panel contract; the reserved long tails of Gate, KuCoin, dYdX and
  MEXC stay out, as there (only contracts in data/allvenue_funding/<venue>/contracts.csv are read);
- **new venues**: Aster (Binance-style API), Paradex, Coinbase Derivatives (CDE futures) and Coinbase spot, ranked
  over everything they list; and Binance USD-M perps from the fstream websocket (`depth20@100ms`, 20 levels;
  REST fapi answers HTTP 451 here);
- **quote drift**: each venue's bulk best-bid/ask endpoint polled once a second (`drift`), and Binance USD-M
  `bookTicker` events on the websocket (`binance`); lab/cost_map.py turns them into the move of the mid over 1 s and
  5 s (the cost of arriving late);
- **pacing**: at most 2 requests a second per host (UNIT_RULES section 2): books at 0.5 s per request, 1.0 s on hosts
  that two venues share (www.okx.com, api.coinbase.com).

Output under data/cost_map_20261222/ (the folder is fixed to the campaign day; `--out` overrides):
- books/<YYYYMMDDTHHMM>.parquet + .json: one row per contract (Track A's columns + rank, n_top, depth_note);
- drift/<YYYYMMDDTHHMM>.parquet + .json: t_ms (local receive), venue, symbol, bid, ask, venue_ms;
- binance_ws/<YYYYMMDDTHHMM>_books.parquet, _bbo.parquet + .json: depth20 book rows sampled every
  --book-every seconds, and every bookTicker event (t_ms, E, symbol, bid, ask).

Paper only: public endpoints, no key, places nothing.

usage: python scripts/snapshot_costs.py fees                                 (API fee/funding/size fields)
       python scripts/snapshot_costs.py books [--venue ...] [--top 50]
       python scripts/snapshot_costs.py drift --seconds 120 [--venue ...]
       python scripts/snapshot_costs.py binance --seconds 120 [--top 50]
       python scripts/snapshot_costs.py round --seconds 120 [--top 50]     (books, then drift with binance alongside)
"""
import argparse
import asyncio
import json
import ssl
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab.allvenue import base_of as perp_base  # noqa: E402
from scripts import snapshot_allvenue_books as sab  # noqa: E402

OUT = ROOT / "data" / "cost_map_20261222"
MIN_PACE = 0.5                                    # <= 2 requests a second per host
SHARED_HOST = {"okx", "okx_spot", "coinbase_cde", "coinbase_spot"}
ASTER = "https://fapi.asterdex.com/fapi/v1/"
PARADEX = "https://api.prod.paradex.trade/v1/"
CB = "https://api.coinbase.com/api/v3/brokerage/market/"
KUCOIN_F = "https://api-futures.kucoin.com/api/v1/"
MEXC_C = "https://contract.mexc.com/api/v1/contract/"
BN_MARKET = "wss://fstream.binance.com/market/stream?streams="
BN_PUBLIC = "wss://fstream.binance.com/public/stream?streams="
num = sab.num
log = sab.log
http = sab.http
UNREACHABLE = {
    "binance (REST)": "fapi.binance.com answers HTTP 451 from this host; books come from the fstream websocket",
    "bybit": "api.bybit.com answers HTTP 403 from this host (Track A)",
    "coinbase_intl": "api.international.coinbase.com/api/v1/instruments/BTC-PERP/quote redirects (HTTP 301) to "
                     "deribit.com's web page on 2026-12-22; no public book read",
}


# ---------------------------------------------------------------- new venues: markets(scope, get), book(s, e, get)

def aster_markets(scope, get):
    return [(t["symbol"], {"vol": t.get("quoteVolume")}) for t in get(f"{ASTER}ticker/24hr")
            if str(t.get("symbol", "")).endswith("USDT")]


def aster_book(s, e, get):
    b = get(f"{ASTER}depth?symbol={s}&limit=100")
    return sab.levels(b.get("bids")), sab.levels(b.get("asks"))


def paradex_markets(scope, get):
    out = []
    for r in get(f"{PARADEX}markets/summary?market=ALL")["results"]:
        if str(r.get("symbol", "")).endswith("-PERP"):
            out.append((r["symbol"], {"vol": r.get("volume_24h")}))
    return out


def paradex_book(s, e, get):
    b = get(f"{PARADEX}orderbook/{s}?depth=100")
    return sab.levels(b.get("bids")), sab.levels(b.get("asks"))


def coinbase_markets(product_type):
    def markets(scope, get):
        out, cursor = [], ""
        for _ in range(20):
            d = get(f"{CB}products?product_type={product_type}&limit=250" + (f"&offset={cursor}" if cursor else ""))
            ps = d.get("products") or []
            for p in ps:
                if p.get("trading_disabled") or p.get("is_disabled") or p.get("status") not in ("online", "", None):
                    continue
                det = p.get("future_product_details") or {}
                mult = num(det.get("contract_size")) if product_type == "FUTURE" else 1.0
                vol = num(p.get("volume_24h")) * num(p.get("price")) * (mult if product_type == "FUTURE" else 1.0)
                if product_type == "SPOT" and p.get("quote_currency_id") not in ("USD", "USDC", "EUR"):
                    continue
                out.append((p["product_id"], {"mult": mult, "vol": vol, "base": det.get("contract_root_unit"),
                                               "perp_like": det.get("funding_interval") is not None}))
            if len(ps) < 250:
                break
            cursor = str(len(out))
        return out
    return markets


def coinbase_book(s, e, get):
    b = get(f"{CB}product_book?product_id={s}&limit=100").get("pricebook") or {}
    f = lambda xs: [(num(x["price"]), num(x["size"]) * e.get("mult", 1.0)) for x in xs or []]
    return f(b.get("bids")), f(b.get("asks"))


VENUES = dict(sab.VENUES)
VENUES.update({
    "aster": ("perp", aster_markets, aster_book),
    "paradex": ("perp", paradex_markets, paradex_book),
    "coinbase_cde": ("future", coinbase_markets("FUTURE"), coinbase_book),
    "coinbase_spot": ("spot", coinbase_markets("SPOT"), coinbase_book),
})
OPEN_SCOPE = {"aster", "paradex", "coinbase_cde", "coinbase_spot"}   # not in the panel: rank all they list
DEPTH_NOTE = {"hyperliquid": "20 levels (API limit)", "binance": "20 levels (depth20 websocket)",
              "lighter": "100 orders", "kraken": "full book"}


def pace(venue):
    return max(MIN_PACE, sab.PACE.get(venue, MIN_PACE), 1.0 if venue in SHARED_HOST else 0.0)


def base_of(venue, symbol, panel_row, extra=None):
    if panel_row.get("base"):
        return panel_row["base"]
    if (extra or {}).get("base"):
        return extra["base"]
    s = symbol
    for sep in ("-", "_"):
        if sep in s:
            return s.split(sep)[0]
    for q in ("USDT", "USDC", "USD"):
        if s.endswith(q):
            return s[: -len(q)]
    return s


def top_markets(venue, n, get=http):
    """[(rank, symbol, extra, panel row)] for the venue's n most traded contracts (24 h USD volume, the venue's own
    figure) in scope."""
    kind, markets_fn, _ = VENUES[venue]
    scope = {} if venue in OPEN_SCOPE else sab.panel_contracts(venue)
    ms = markets_fn(scope, get)
    ms = [(s, e) for s, e in ms if np.isfinite(num(e.get("vol")))]
    ms.sort(key=lambda x: -num(x[1].get("vol")))
    return [(i + 1, s, e, scope.get(s, {})) for i, (s, e) in enumerate(ms[:n])], len(ms)


def venue_books(venue, ts, n=50, get=http, budget=600.0):
    kind, _, book_fn = VENUES[venue]
    t0 = time.monotonic()
    try:
        top, listed = top_markets(venue, n, get)
    except Exception as e:  # noqa: BLE001 - a venue down is recorded, not fatal
        return [], [f"{venue} market list: {type(e).__name__}: {e}"[:300]], {"listed": 0}
    rows, failed, last = [], [], 0.0
    lock = None
    if venue == "lighter":
        from scripts import record_lighter_book as rlb
        lock = rlb.api_lock()
        lock.__enter__()
    try:
        for rank, s, extra, c in top:
            if time.monotonic() - t0 > budget:
                break
            time.sleep(max(0.0, pace(venue) - (time.monotonic() - last)))
            last = time.monotonic()
            try:
                bids, asks = book_fn(s, extra, get)
            except Exception as e:  # noqa: BLE001
                failed.append(f"{venue} {s}: {type(e).__name__}: {e}"[:300])
                continue
            r = sab.row(ts, venue, kind, s, c.get("asset"), base_of(venue, s, c, extra), bids, asks, extra.get("vol"))
            if r:
                r.update(rank=rank, fetch_ms=int(time.time() * 1000), depth_note=DEPTH_NOTE.get(venue, ""))
                rows.append(r)
    finally:
        if lock is not None:
            lock.__exit__(None, None, None)
    return rows, failed, {"listed": listed, "top": len(top), "rows": len(rows), "failed": len(failed),
                          "seconds": round(time.monotonic() - t0, 1), "pace_s": pace(venue)}


def books(venues, n=50, out=OUT, get=http, workers=None):
    ts = int(time.time() * 1000)
    with ThreadPoolExecutor(workers or len(venues)) as ex:          # one thread per venue (host)
        got = dict(zip(venues, ex.map(lambda v: venue_books(v, ts, n, get), venues)))
    df = pd.DataFrame([r for rs, _, _ in got.values() for r in rs])
    stamp = time.strftime("%Y%m%dT%H%M", time.gmtime(ts / 1000))
    meta = {"ts": ts, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts / 1000)), "top_n": n,
            "venues": {v: {**info, "failures": fs[:10]} for v, (_, fs, info) in got.items()},
            "unreachable": UNREACHABLE, "sizes_usd": list(sab.SIZES), "source": "scripts/snapshot_costs.py books"}
    write(df, meta, Path(out) / "books" / f"{stamp}.parquet")
    return df, meta


# ---------------------------------------------------------------- quote drift: bulk best bid/ask once a second

def _f(rows, sym, bid, ask, vts=None):
    return [(str(r[sym]), num(r.get(bid)), num(r.get(ask)), num(r.get(vts)) if vts else np.nan) for r in rows
            if r.get(sym) is not None]


BBO = {   # venue: get -> [(symbol, bid, ask, venue_ms)]
    "okx": lambda g: _f(g(f"{sab.OKX}market/tickers?instType=SWAP")["data"], "instId", "bidPx", "askPx", "ts"),
    "okx_xperp": lambda g: _f(g(f"{sab.OKX_EEA}market/tickers?instType=FUTURES")["data"], "instId", "bidPx",
                              "askPx", "ts"),
    "bitget": lambda g: _f(g(f"{sab.BITGET}tickers?productType=usdt-futures")["data"], "symbol", "bidPr", "askPr",
                           "ts"),
    "gate": lambda g: _f(g(f"{sab.GATE}tickers"), "contract", "highest_bid", "lowest_ask"),
    "kucoin": lambda g: [(s, b, a, t / 1e6) for s, b, a, t in
                         _f(g(f"{KUCOIN_F}allTickers")["data"], "symbol", "bestBidPrice", "bestAskPrice", "ts")],
    "mexc": lambda g: _f(g(f"{MEXC_C}ticker")["data"], "symbol", "bid1", "ask1", "timestamp"),
    "kraken": lambda g: _f([t for t in g(f"{sab.KRAKEN_F}tickers")["tickers"] if "bid" in t and "ask" in t],
                           "symbol", "bid", "ask"),
    "kraken_spot": lambda g: [(k, num(v["b"][0]), num(v["a"][0]), np.nan)
                              for k, v in g(f"{sab.KRAKEN_S}Ticker")["result"].items()],
    "hyperliquid": lambda g: [(k, num(v), num(v), np.nan) for k, v in g(sab.HL, {"type": "allMids"}).items()],
    "deribit": lambda g: _f(g(f"{sab.DERIBIT}get_book_summary_by_currency?currency=USDC&kind=future")["result"],
                            "instrument_name", "bid_price", "ask_price", "creation_timestamp"),
    "bitfinex": lambda g: [(r[0], num(r[1]), num(r[3]), np.nan) for r in g(f"{sab.BFX}tickers?symbols=ALL") or []
                           if isinstance(r, list) and len(r) > 3 and str(r[0]).startswith("t")],
    "binance_spot": lambda g: _f(g(f"{sab.BINANCE_S}ticker/bookTicker"), "symbol", "bidPrice", "askPrice"),
    "aster": lambda g: _f(g(f"{ASTER}ticker/bookTicker"), "symbol", "bidPrice", "askPrice", "time"),
    "paradex": lambda g: _f([r for r in g(f"{PARADEX}markets/summary?market=ALL")["results"]
                             if str(r.get("symbol", "")).endswith("-PERP")], "symbol", "bid", "ask", "created_at"),
}


def drift_venue(venue, seconds, get=http, every=1.0):
    rows, failed, t0 = [], [], time.monotonic()
    k = 0
    while time.monotonic() - t0 < seconds:
        target = t0 + k * every
        time.sleep(max(0.0, target - time.monotonic()))
        k += 1
        t = int(time.time() * 1000)
        try:
            got = BBO[venue](get)
        except Exception as e:  # noqa: BLE001
            failed.append(f"{venue}: {type(e).__name__}: {e}"[:200])
            if len(failed) > 20:
                break
            continue
        rows += [(t, venue, s, b, a, v) for s, b, a, v in got]
    return rows, failed, {"polls": k, "failed": len(failed), "seconds": round(time.monotonic() - t0, 1)}


def drift(venues, seconds=120, out=OUT, get=http):
    ts = int(time.time() * 1000)
    venues = [v for v in venues if v in BBO]
    with ThreadPoolExecutor(len(venues) or 1) as ex:
        got = dict(zip(venues, ex.map(lambda v: drift_venue(v, seconds, get), venues)))
    df = pd.DataFrame([r for rs, _, _ in got.values() for r in rs],
                      columns=["t_ms", "venue", "symbol", "bid", "ask", "venue_ms"])
    stamp = time.strftime("%Y%m%dT%H%M", time.gmtime(ts / 1000))
    meta = {"ts": ts, "seconds": seconds, "every_s": 1.0, "source": "scripts/snapshot_costs.py drift",
            "venues": {v: {**info, "failures": fs[:5]} for v, (_, fs, info) in got.items()},
            "note": "bulk ticker endpoints; hyperliquid gives mids only (allMids, main dex); a venue's ticker may "
                    "update slower than its book (read the share of 1 s steps with a change)"}
    write(df, meta, Path(out) / "drift" / f"{stamp}.parquet")
    return df, meta


# ---------------------------------------------------------------- Binance USD-M on the fstream websocket

async def _bn_session(seconds, n, book_every):
    import websockets
    ctx = ssl.create_default_context()
    async with websockets.connect(BN_MARKET + "!ticker@arr", ssl=ctx, open_timeout=20, max_size=2**24) as ws:
        tick = json.loads(await asyncio.wait_for(ws.recv(), 20))["data"]
    tick = [t for t in tick if t["s"].endswith("USDT")]
    tick.sort(key=lambda t: -num(t["q"]))
    top = [(i + 1, t["s"], num(t["q"])) for i, t in enumerate(tick[:n])]
    streams = [f"{s.lower()}@depth20@100ms" for _, s, _ in top] + [f"{s.lower()}@bookTicker" for _, s, _ in top]
    last_depth, bbo, book_rows = {}, [], []
    rank = {s: (r, v) for r, s, v in top}
    t_end, next_book = time.monotonic() + seconds, time.monotonic() + 5.0
    async with websockets.connect(BN_PUBLIC + "/".join(streams), ssl=ctx, open_timeout=20, max_size=2**24) as ws:
        while time.monotonic() < t_end:
            try:
                raw = await asyncio.wait_for(ws.recv(), 10)
            except asyncio.TimeoutError:
                continue
            t = int(time.time() * 1000)
            m = json.loads(raw)
            d = m.get("data", {})
            if d.get("e") == "bookTicker":
                bbo.append((t, d.get("E"), d["s"], num(d["b"]), num(d["a"])))
            elif d.get("e") == "depthUpdate":
                last_depth[d["s"]] = (t, d)
            if time.monotonic() >= next_book:
                next_book += book_every
                ts = int(time.time() * 1000)
                for s, (tr, dd) in list(last_depth.items()):
                    r = sab.row(ts, "binance", "perp", s, s, perp_base(s),
                                sab.levels(dd["b"]), sab.levels(dd["a"]), rank[s][1])
                    if r:
                        r.update(rank=rank[s][0], fetch_ms=tr, depth_note=DEPTH_NOTE["binance"])
                        book_rows.append(r)
    return top, bbo, book_rows


def binance(seconds=120, n=50, out=OUT, book_every=15.0):
    ts = int(time.time() * 1000)
    top, bbo, book_rows = asyncio.run(_bn_session(seconds, n, book_every))
    stamp = time.strftime("%Y%m%dT%H%M", time.gmtime(ts / 1000))
    base = Path(out) / "binance_ws"
    meta = {"ts": ts, "seconds": seconds, "top": [[r, s, v] for r, s, v in top], "bbo_events": len(bbo),
            "book_rows": len(book_rows), "book_every_s": book_every, "source": "scripts/snapshot_costs.py binance",
            "streams": f"{BN_MARKET}!ticker@arr (ranking, 24 h quote volume q); {BN_PUBLIC}<s>@depth20@100ms and "
                       "<s>@bookTicker"}
    write(pd.DataFrame(book_rows), meta, base / f"{stamp}_books.parquet")
    write(pd.DataFrame(bbo, columns=["t_ms", "E", "symbol", "bid", "ask"]), meta, base / f"{stamp}_bbo.parquet")
    return book_rows, bbo, meta


# ---------------------------------------------------------------- fee, funding and size fields the venues publish

def _modal(xs):
    xs = [round(num(x) * 1e4, 4) for x in xs if np.isfinite(num(x))]
    return max(set(xs), key=xs.count) if xs else None


def api_fees(get=http):
    """{venue: {...}} of the fee, funding-interval and minimum-size fields each public API states today (fees in bp of
    notional, the modal value over contracts; BTC's own row where a venue lists it). No key, no account."""
    out = {}
    def grab(name, fn):
        try:
            out[name] = fn()
        except Exception as e:  # noqa: BLE001 - recorded, not fatal
            out[name] = {"error": f"{type(e).__name__}: {e}"[:200]}
        time.sleep(MIN_PACE)
    def bitget():
        c = get(f"{sab.BITGET}contracts?productType=usdt-futures")["data"]
        b = next(x for x in c if x["symbol"] == "BTCUSDT")
        return {"url": f"{sab.BITGET}contracts?productType=usdt-futures", "taker_bp": _modal(x["takerFeeRate"] for x in c),
                "maker_bp": _modal(x["makerFeeRate"] for x in c), "btc_min_qty": b.get("minTradeNum"),
                "btc_min_usdt": b.get("minTradeUSDT"), "btc_funding_h": b.get("fundInterval")}
    def gate():
        c = get(f"{sab.GATE}contracts")
        b = next(x for x in c if x["name"] == "BTC_USDT")
        return {"url": f"{sab.GATE}contracts", "taker_bp": _modal(x["taker_fee_rate"] for x in c),
                "maker_bp": _modal(x["maker_fee_rate"] for x in c), "btc_taker_bp": num(b["taker_fee_rate"]) * 1e4,
                "btc_maker_bp": num(b["maker_fee_rate"]) * 1e4, "btc_funding_s": b.get("funding_interval"),
                "btc_min_contracts": b.get("order_size_min"), "btc_quanto_multiplier": b.get("quanto_multiplier")}
    def kucoin():
        c = get(f"{KUCOIN_F}contracts/active")["data"]
        b = next(x for x in c if x["symbol"] == "XBTUSDTM")
        return {"url": f"{KUCOIN_F}contracts/active", "taker_bp": _modal(x["takerFeeRate"] for x in c),
                "maker_bp": _modal(x["makerFeeRate"] for x in c), "btc_lot": b.get("lotSize"),
                "btc_multiplier": b.get("multiplier"), "btc_funding_ms": b.get("fundingRateGranularity")}
    def mexc():
        c = get(f"{MEXC_C}detail")["data"]
        b = next(x for x in c if x["symbol"] == "BTC_USDT")
        return {"url": f"{MEXC_C}detail", "taker_bp": _modal(x.get("takerFeeRate") for x in c),
                "maker_bp": _modal(x.get("makerFeeRate") for x in c), "btc_taker_bp": num(b.get("takerFeeRate")) * 1e4,
                "btc_maker_bp": num(b.get("makerFeeRate")) * 1e4, "btc_min_vol": b.get("minVol"),
                "btc_contract_size": b.get("contractSize"), "note": "web/app rate; API orders 8/6 bp since 2026-06-01"}
    def kraken():
        f = get(f"{sab.KRAKEN_F}feeschedules")["feeSchedules"]
        return {"url": f"{sab.KRAKEN_F}feeschedules",
                "schedules": [{"name": s.get("name"), "tier0": (s.get("tiers") or [{}])[0]} for s in f]}
    def deribit():
        c = get(f"{sab.DERIBIT}get_instruments?currency=USDC&kind=future")["result"]
        b = next(x for x in c if x["instrument_name"] == "BTC_USDC-PERPETUAL")
        return {"url": f"{sab.DERIBIT}get_instruments?currency=USDC&kind=future",
                "taker_bp": _modal(x["taker_commission"] for x in c), "maker_bp": _modal(x["maker_commission"] for x in c),
                "btc_taker_bp": num(b["taker_commission"]) * 1e4, "btc_maker_bp": num(b["maker_commission"]) * 1e4,
                "btc_min_trade_amount": b.get("min_trade_amount"), "btc_contract_size": b.get("contract_size")}
    def lighter():
        from scripts import record_lighter_book as rlb
        d = rlb.http("/orderBookDetails?filter=perp")["order_book_details"]
        b = next(x for x in d if x["symbol"] == "BTC")
        return {"url": "https://mainnet.zklighter.elliot.ai/api/v1/orderBookDetails?filter=perp",
                "taker_fee_raw": sorted({str(x.get("taker_fee")) for x in d})[:5],
                "maker_fee_raw": sorted({str(x.get("maker_fee")) for x in d})[:5],
                "btc_min_base": b.get("min_base_amount"),
                "btc_min_quote": b.get("min_quote_amount"), "fee_field_units": "fraction as the API states it"}
    def hl():
        dexes = [d for d in get(sab.HL, {"type": "perpDexs"}) if d]
        return {"url": f"{sab.HL} perpDexs", "dexes": [{k: v for k, v in d.items() if not isinstance(v, (list, dict))}
                                                       for d in dexes]}
    def aster():
        info = get(f"{ASTER}exchangeInfo")
        b = next(x for x in info["symbols"] if x["symbol"] == "BTCUSDT")
        return {"url": f"{ASTER}exchangeInfo", "btc_filters": b.get("filters")}
    def paradex():
        m = get(f"{PARADEX}markets?market=BTC-USD-PERP")["results"][0]
        return {"url": f"{PARADEX}markets?market=BTC-USD-PERP",
                "fields": {k: v for k, v in m.items() if any(w in k for w in ("fee", "min", "funding", "size"))}}
    for name, fn in (("bitget", bitget), ("gate", gate), ("kucoin", kucoin), ("mexc", mexc), ("kraken", kraken),
                     ("deribit", deribit), ("lighter", lighter), ("hyperliquid", hl), ("aster", aster),
                     ("paradex", paradex)):
        grab(name, fn)
    return out


def write(df, meta, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    df.to_parquet(tmp, index=False)
    tmp.replace(path)
    path.with_suffix(".json").write_text(json.dumps(meta, indent=1, default=str))
    log(f"{len(df)} rows -> {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["books", "drift", "binance", "round", "fees"])
    ap.add_argument("--venue", nargs="+", default=list(VENUES), choices=list(VENUES))
    ap.add_argument("--top", type=int, default=50)
    ap.add_argument("--seconds", type=float, default=120.0)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    if a.mode == "fees":
        path = Path(a.out) / "fees_api" / time.strftime("%Y%m%dT%H%M.json", time.gmtime())
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                    "source": "scripts/snapshot_costs.py fees", "venues": api_fees()}, indent=1,
                                   default=str))
        log(f"api fee fields -> {path}")
    elif a.mode == "books":
        books(a.venue, a.top, a.out)
    elif a.mode == "drift":
        drift(a.venue, a.seconds, a.out)
    elif a.mode == "binance":
        binance(a.seconds, a.top, a.out)
    else:
        books(a.venue, a.top, a.out)
        th = threading.Thread(target=binance, args=(a.seconds + 30, a.top, a.out), daemon=True)
        th.start()
        drift(a.venue, a.seconds, a.out)
        th.join(timeout=a.seconds + 120)
    return 0


if __name__ == "__main__":
    sys.exit(main())
