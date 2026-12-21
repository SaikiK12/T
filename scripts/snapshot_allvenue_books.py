"""Executable cost from real order books for every contract of the all-venue panel (edge campaign 1, Track A).

For each perp and spot contract in data/allvenue_funding/<venue>/contracts.csv that is listed today and has a public
order-book endpoint: best bid and ask, half-spread, and the cost per side of a market order of $1k, $10k, $50k and
$250k walked through the shown book (bp from the mid to the average fill; NaN when the shown book is thinner than the
order), the USD shown per side, the levels read, and the 24 h volume in USD. Quantities are converted to base units
(OKX ctVal, Gate quanto_multiplier, KuCoin multiplier and MEXC contractSize per contract).

These are current books (December 2026). The carry lanes use them as the cost model for the whole 2021-2026 history:
a contract's cost today stands in for its cost on every past day, which is optimistic for the early years of a
contract that was thinner then, and the lanes say so.

| venue | book | depth read | 24 h volume |
|---|---|---|---|
| okx, okx_spot | www.okx.com /market/books sz=400 | 400 levels | tickers volCcy24h x last |
| okx_xperp | eea.okx.com /market/books (X-Perps, EEA) | 400 levels | tickers |
| bitget | /api/v2/mix/market/merge-depth limit=max | 150 levels | tickers usdtVolume |
| gate | /api/v4/futures/usdt/order_book limit=100 | 100 levels | tickers volume_24h_quote |
| mexc, kucoin, dydx | scripts/record_book_costs.py clients | 100 levels | as there |
| kraken | futures.kraken.com /derivatives/api/v3/orderbook | full book | tickers volumeQuote |
| kraken_spot | api.kraken.com /0/public/Depth count=500 | 500 levels | Ticker v[1] x p[1] |
| hyperliquid | api.hyperliquid.xyz l2Book, main dex and HIP-3 dexes | 20 levels (the API's limit) | metaAndAssetCtxs dayNtlVlm |
| lighter | mainnet.zklighter.elliot.ai orderBookOrders (machine-wide lock) | 100 orders | daily_quote_token_volume |
| deribit | get_order_book depth=100 (USDC linear perps) | 100 levels | get_book_summary_by_currency volume_usd |
| bitfinex | api-pub.bitfinex.com book P0 len=100 (F0 perps) | 100 levels | tickers volume x last |
| binance_spot | data-api.binance.vision /api/v3/depth limit=500 | 500 levels | ticker/24hr quoteVolume |
| binance (USD-M perps) | fapi.binance.com refuses this host (HTTP 451), no public mirror serves perp books | not obtainable | - |

Only contracts in the panel's contracts.csv are read, so the reserved long tails of Gate, KuCoin, dYdX and MEXC
(docs/GATES.md) are never touched. Output data/allvenue_books/<YYYY-MM-DD>/<HHMM>.parquet (UTC start of the
snapshot) plus <HHMM>.json (per venue: rows, failures, seconds, the unobtainable venues). Paper only: public
endpoints, no key, places nothing. Each venue stops starting new books after --budget seconds.

usage: python scripts/snapshot_allvenue_books.py [--venue okx gate ...] [--limit N] [--budget 900] [--workers 4]
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lab import data  # noqa: E402
from scripts import record_book_costs as rbc  # noqa: E402

PANEL = data.ROOT / "allvenue_funding"
OUT = data.ROOT / "allvenue_books"
SIZES = (1_000, 10_000, 50_000, 250_000)
COLS = (["ts", "venue", "kind", "symbol", "asset", "base", "bid", "ask", "mid", "half_spread_bp"]
        + [f"{s}_{n // 1000}k_bp" for n in SIZES for s in ("buy", "sell")]
        + ["bid_usd_shown", "ask_usd_shown", "levels_bid", "levels_ask", "vol24_usd"])
UNOBTAINABLE = {"binance": "USD-M perp books: fapi.binance.com answers HTTP 451 from this host and no public mirror "
                           "serves them",
                "bybit": "api.bybit.com and its alternate domains answer HTTP 403 from this host"}
OKX, OKX_EEA = "https://www.okx.com/api/v5/", "https://eea.okx.com/api/v5/"
BITGET = "https://api.bitget.com/api/v2/mix/market/"
GATE = "https://api.gateio.ws/api/v4/futures/usdt/"
KRAKEN_F = "https://futures.kraken.com/derivatives/api/v3/"
KRAKEN_S = "https://api.kraken.com/0/public/"
HL = "https://api.hyperliquid.xyz/info"
DERIBIT = "https://www.deribit.com/api/v2/public/"
BFX = "https://api-pub.bitfinex.com/v2/"
BINANCE_S = "https://data-api.binance.vision/api/v3/"
PACE = {"okx": 0.12, "okx_spot": 0.12, "okx_xperp": 0.12, "bitget": 0.1, "gate": 0.1, "mexc": 0.3, "kucoin": 0.2,
        "dydx": 0.25, "kraken": 0.2, "kraken_spot": 1.05, "hyperliquid": 0.1, "lighter": 1.1, "deribit": 0.15,
        "bitfinex": 0.8, "binance_spot": 0.15}
log = lambda *a: print(time.strftime("%H:%M:%S", time.gmtime()), *a, flush=True)


def http(url, body=None, tries=3, timeout=30):
    url = urllib.parse.quote(url, safe=":/?&=%,+@~")          # symbols such as 币安人生USDT
    req = urllib.request.Request(url, json.dumps(body).encode() if body is not None else None,
                                 {"User-Agent": "lab/1", "Accept": "application/json",
                                  **({"Content-Type": "application/json"} if body is not None else {})})
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == tries - 1:
                raise
            time.sleep(5.0 * (k + 1))
        except (OSError, ValueError):
            if k == tries - 1:
                raise
            time.sleep(2.0)


def num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return np.nan
    return v if np.isfinite(v) else np.nan


def row(ts, venue, kind, symbol, asset, base, bids, asks, vol24_usd):
    """One cost row from bids and asks [(price, base quantity), ...] (sorted here), or None for an empty or crossed
    book."""
    bids = sorted(((p, q) for p, q in bids if p > 0 and q > 0), key=lambda x: -x[0])
    asks = sorted(((p, q) for p, q in asks if p > 0 and q > 0), key=lambda x: x[0])
    if not bids or not asks or asks[0][0] <= bids[0][0]:
        return None
    bid, ask = bids[0][0], asks[0][0]
    mid = (bid + ask) / 2
    out = {"ts": ts, "venue": venue, "kind": kind, "symbol": symbol, "asset": asset, "base": base, "bid": bid,
           "ask": ask, "mid": mid, "half_spread_bp": (ask - bid) / mid / 2 * 1e4,
           "bid_usd_shown": sum(p * q for p, q in bids), "ask_usd_shown": sum(p * q for p, q in asks),
           "levels_bid": len(bids), "levels_ask": len(asks), "vol24_usd": num(vol24_usd)}
    for n in SIZES:
        out[f"buy_{n // 1000}k_bp"] = rbc.impact(asks, n, mid)
        out[f"sell_{n // 1000}k_bp"] = rbc.impact(bids, n, mid)
    return out


def panel_contracts(venue):
    """{symbol: row} of the venue's panel contracts in scope (asset not empty)."""
    p = PANEL / venue / "contracts.csv"
    if not p.exists():
        return {}
    c = pd.read_csv(p, dtype=str, keep_default_na=False)
    return {r["symbol"]: r for r in c.to_dict("records") if r.get("asset")}


def levels(xs, mult=1.0):
    return [(num(x[0]), num(x[1]) * mult) for x in xs or []]


# ---------------------------------------------------------------- per venue: markets() -> [(symbol, extra)], book()

def okx_markets(host, inst_type, scope, get):
    inst = {i["instId"]: i for i in get(f"{host}public/instruments?instType={inst_type}")["data"]}
    tick = {t["instId"]: t for t in get(f"{host}market/tickers?instType={inst_type}")["data"]}
    out = []
    for s in sorted(scope):
        if s not in inst or inst[s].get("state") != "live":
            continue
        t = tick.get(s, {})
        spot = inst_type == "SPOT"
        ct = 1.0 if spot else num(inst[s].get("ctVal"))
        vol = num(t.get("volCcy24h")) * (1.0 if spot else num(t.get("last")))   # spot volCcy24h is quote
        out.append((s, {"mult": ct, "vol": vol}))
    return out


def okx_book(host, s, e, get):
    b = get(f"{host}market/books?instId={s}&sz=400")["data"][0]
    return levels(b["bids"], e["mult"]), levels(b["asks"], e["mult"])


def bitget_markets(scope, get):
    tick = {t["symbol"]: t for t in get(f"{BITGET}tickers?productType=usdt-futures")["data"]}
    return [(s, {"vol": tick[s].get("usdtVolume")}) for s in sorted(scope) if s in tick]


def bitget_book(s, e, get):
    b = get(f"{BITGET}merge-depth?symbol={s}&productType=usdt-futures&limit=max")["data"]
    return levels(b["bids"]), levels(b["asks"])


def gate_markets(scope, get):
    con = {c["name"]: c for c in get(f"{GATE}contracts") if not c.get("in_delisting")}
    tick = {t["contract"]: t for t in get(f"{GATE}tickers")}
    return [(s, {"mult": num(con[s].get("quanto_multiplier")), "vol": tick.get(s, {}).get("volume_24h_quote")})
            for s in sorted(scope) if s in con]


def gate_book(s, e, get):
    b = get(f"{GATE}order_book?contract={s}&limit=100")
    lv = lambda xs: [(num(x["p"]), num(x["s"]) * e["mult"]) for x in xs or []]
    return lv(b.get("bids")), lv(b.get("asks"))


def rbc_markets(fn, scope, get):
    return [(s, {**x, "vol": x.get("vol24_usd")}) for s, _, x in fn(get) if s in scope]


def kraken_markets(scope, get):
    tick = {t["symbol"]: t for t in get(f"{KRAKEN_F}tickers")["tickers"]}
    return [(s, {"vol": tick[s].get("volumeQuote")}) for s in sorted(scope) if s in tick and not tick[s].get("suspended")]


def kraken_book(s, e, get):
    ob = get(f"{KRAKEN_F}orderbook?symbol={s}").get("orderBook") or {}
    return levels(ob.get("bids")), levels(ob.get("asks"))


def kraken_spot_markets(scope, get):
    tick = get(f"{KRAKEN_S}Ticker")["result"]
    return [(s, {"vol": num(tick[s]["v"][1]) * num(tick[s]["p"][1])}) for s in sorted(scope) if s in tick]


def kraken_spot_book(s, e, get):
    d = get(f"{KRAKEN_S}Depth?pair={s}&count=500")
    if d.get("error"):
        raise RuntimeError(d["error"])
    b = next(iter(d["result"].values()))
    return levels(b["bids"]), levels(b["asks"])


def hl_markets(scope, get):
    dexes = [""] + [d["name"] for d in get(HL, {"type": "perpDexs"}) if d]
    out = []
    for dex in dexes:
        meta, ctx = get(HL, {"type": "metaAndAssetCtxs", **({"dex": dex} if dex else {})})
        for u, c in zip(meta["universe"], ctx):
            if u["name"] in scope and not u.get("isDelisted"):
                out.append((u["name"], {"vol": c.get("dayNtlVlm")}))
        time.sleep(PACE["hyperliquid"])
    return out


def hl_book(s, e, get):
    lv = (get(HL, {"type": "l2Book", "coin": s}) or {}).get("levels") or [[], []]
    f = lambda xs: [(num(x["px"]), num(x["sz"])) for x in xs]
    return f(lv[0]), f(lv[1])


def lighter_markets(scope, get):
    from scripts import record_lighter_book as rlb
    det = rlb.http("/orderBookDetails?filter=perp")["order_book_details"]
    return [(d["symbol"], {"market_id": int(d["market_id"]), "vol": d.get("daily_quote_token_volume")})
            for d in det if d.get("status") == "active" and d["symbol"] in scope]


def lighter_book(s, e, get):
    from scripts import record_lighter_book as rlb
    b = rlb.http(f"/orderBookOrders?market_id={e['market_id']}&limit={rlb.DEPTH}")
    return rlb.levels(b.get("bids")), rlb.levels(b.get("asks"))


def deribit_markets(scope, get):
    summ = {x["instrument_name"]: x for x in
            get(f"{DERIBIT}get_book_summary_by_currency?currency=USDC&kind=future")["result"]}
    return [(s, {"vol": summ[s].get("volume_usd")}) for s in sorted(scope) if s in summ]


def deribit_book(s, e, get):
    d = get(f"{DERIBIT}get_order_book?instrument_name={s}&depth=100")["result"]
    return levels(d.get("bids")), levels(d.get("asks"))


def bitfinex_markets(scope, get):
    from lab import bitfinex
    tick = {r[0]: r for r in get(f"{BFX}tickers?symbols=ALL") or []}
    out = []
    for s in sorted(scope):
        t = tick.get(bitfinex.key(s))
        if t:
            out.append((s, {"key": bitfinex.key(s), "vol": num(t[8]) * num(t[7])}))
    return out


def bitfinex_book(s, e, get):
    rows = get(f"{BFX}book/{e['key']}/P0?len=100") or []
    return [(p, a) for p, _, a in rows if a > 0], [(p, -a) for p, _, a in rows if a < 0]


def binance_spot_markets(scope, get):
    tick = {t["symbol"]: t for t in get(f"{BINANCE_S}ticker/24hr")}
    return [(s, {"vol": tick[s].get("quoteVolume")}) for s in sorted(scope)
            if s in tick and num(tick[s].get("quoteVolume")) > 0]


def binance_spot_book(s, e, get):
    b = get(f"{BINANCE_S}depth?symbol={s}&limit=500")
    return levels(b.get("bids")), levels(b.get("asks"))


VENUES = {   # venue: (kind, markets(scope, get), book(symbol, extra, get))
    "kraken_spot": ("spot", kraken_spot_markets, kraken_spot_book),
    "bitget": ("perp", bitget_markets, bitget_book),
    "okx": ("perp", lambda sc, g: okx_markets(OKX, "SWAP", sc, g), lambda s, e, g: okx_book(OKX, s, e, g)),
    "okx_spot": ("spot", lambda sc, g: okx_markets(OKX, "SPOT", sc, g), lambda s, e, g: okx_book(OKX, s, e, g)),
    "okx_xperp": ("perp", lambda sc, g: okx_markets(OKX_EEA, "FUTURES", sc, g),
                  lambda s, e, g: okx_book(OKX_EEA, s, e, g)),
    "binance_spot": ("spot", binance_spot_markets, binance_spot_book),
    "gate": ("perp", gate_markets, gate_book),
    "hyperliquid": ("perp", hl_markets, hl_book),
    "lighter": ("perp", lighter_markets, lighter_book),
    "mexc": ("perp", lambda sc, g: rbc_markets(rbc.mexc_markets, sc, g),
             lambda s, e, g: rbc.mexc_book(g, s, e["mult"])),
    "kucoin": ("perp", lambda sc, g: rbc_markets(rbc.kucoin_markets, sc, g),
               lambda s, e, g: rbc.kucoin_book(g, s, e["mult"])),
    "dydx": ("perp", lambda sc, g: rbc_markets(rbc.dydx_markets, sc, g), lambda s, e, g: rbc.dydx_book(g, s)),
    "kraken": ("perp", kraken_markets, kraken_book),
    "deribit": ("perp", deribit_markets, deribit_book),
    "bitfinex": ("perp", bitfinex_markets, bitfinex_book),
}


def venue_rows(venue, ts, get=http, limit=None, budget=900.0):
    """(rows, failures, info) of one venue, paced from the start of the previous request."""
    kind, markets_fn, book_fn = VENUES[venue]
    scope = panel_contracts(venue)
    t0 = time.monotonic()
    info = {"in_panel": len(scope)}
    try:
        markets = markets_fn(scope, get)
    except Exception as e:  # noqa: BLE001 - a venue down is recorded, not fatal
        return [], [f"{venue} market list: {type(e).__name__}: {e}"[:300]], {**info, "listed": 0}
    info["listed"] = len(markets)
    rows, failed, last = [], [], time.monotonic()
    lock = None
    if venue == "lighter":
        from scripts import record_lighter_book as rlb
        lock = rlb.api_lock()
        lock.__enter__()
    try:
        for i, (s, extra) in enumerate(markets[:limit]):
            if time.monotonic() - t0 > budget:
                info["stopped_by_budget_after"] = i
                break
            time.sleep(max(0.0, PACE[venue] - (time.monotonic() - last)))
            last = time.monotonic()
            try:
                bids, asks = book_fn(s, extra, get)
            except Exception as e:  # noqa: BLE001
                failed.append(f"{venue} {s}: {type(e).__name__}: {e}"[:300])
                continue
            c = scope.get(s, {})
            r = row(ts, venue, kind, s, c.get("asset"), c.get("base"), bids, asks, extra.get("vol"))
            if r:
                rows.append(r)
    finally:
        if lock is not None:
            lock.__exit__(None, None, None)
    info.update(rows=len(rows), failed=len(failed), seconds=round(time.monotonic() - t0, 1))
    return rows, failed, info


def snapshot(venues=tuple(VENUES), get=http, limit=None, budget=900.0, workers=4):
    ts = int(time.time() * 1000)
    with ThreadPoolExecutor(workers) as ex:                    # longest venues first (VENUES order)
        got = dict(zip(venues, ex.map(lambda v: venue_rows(v, ts, get, limit, budget), venues)))
    rows = [r for rs, _, _ in got.values() for r in rs]
    meta = {"ts": ts, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts / 1000)),
            "venues": {v: {**info, "failures": fs[:20]} for v, (_, fs, info) in got.items()},
            "unobtainable": UNOBTAINABLE, "sizes_usd": list(SIZES),
            "note": "current books (Dec 2026), used as the cost model for the 2021-2026 history"}
    return pd.DataFrame(rows, columns=COLS), meta


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--venue", nargs="+", default=list(VENUES), choices=list(VENUES))
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--budget", type=float, default=900.0, help="seconds per venue")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    now = time.gmtime()
    path = OUT / time.strftime("%Y-%m-%d", now) / time.strftime("%H%M.parquet", now)
    df, meta = snapshot(tuple(a.venue), limit=a.limit, budget=a.budget, workers=a.workers)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    df.to_parquet(tmp, index=False)
    tmp.replace(path)
    path.with_suffix(".json").write_text(json.dumps(meta, indent=1))
    log(f"books: {len(df)} rows -> {path.relative_to(ROOT)}")
    for v, info in meta["venues"].items():
        log(f"  {v}: {json.dumps({k: x for k, x in info.items() if k != 'failures'})}"
            + (f" first failure: {info['failures'][0]}" if info["failures"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
