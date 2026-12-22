"""All-venue funding panel (edge campaign 1): symbol identity across venues.

Every venue names a contract its own way (`1000PEPEUSDT`, `PEPE-USDT-SWAP`, `kPEPE`, `PF_XBTUSD`, `xyz:TSLA`). The
asset key is the Binance USDT-M perp the contract maps to by R274's `binance_perp` name rule (scripts/squeeze_events.py),
which also gives the price multiplier (Binance price / venue price, e.g. 1000 for PEPE against 1000PEPE). A base with
no Binance perp keeps the key `X:<BASE>` on venues whose long tail is not reserved, and no key at all on Gate, KuCoin,
dYdX and MEXC, whose long tails are the reserved samples of docs/GATES.md (such contracts are never fetched).

A name match is only a candidate. `price_guard` checks it on prices: the same asset must trade at the same price
(after the multiplier) on every venue. A renamed ticker or a ticker reused for another token fails it.
"""
import math
import re

import numpy as np

MULTS = ((1, ""), (1000, "1000"), (1_000_000, "1000000"))       # as scripts/squeeze_events.MULTS
RESERVED_TAIL = frozenset(("gate", "kucoin", "dydx", "mexc"))
ALIASES = {"XBT": "BTC", "XDG": "DOGE"}                         # Kraken's names
QUOTES = ("USDT", "USDC", "USD")


def binance_perp(base, perps, extended=False):
    """(Binance perp, multiplier = Binance price / venue price) for a venue base, or None. R274's rule: the base
    itself under any Binance prefix, else the base without its own prefix, unprefixed on Binance. `extended` also
    matches a prefixed base to a differently prefixed Binance perp (1000MOG to 1000000MOGUSDT, multiplier 1000); it
    is never used on the reserved-tail venues, whose scope R274's rule fixes."""
    for m, p in MULTS:
        if p + base + "USDT" in perps:
            return p + base + "USDT", m
    for m, p in MULTS[1:]:
        if base.startswith(p) and base[len(p):] + "USDT" in perps:
            return base[len(p):] + "USDT", 1 / m
    if extended:
        for mv, pv in MULTS[:0:-1]:                             # longest prefix first
            unit = base[len(pv):]
            if base.startswith(pv) and unit:
                for mb, pb in MULTS[1:]:
                    if pb + unit + "USDT" in perps:
                        return pb + unit + "USDT", mb / mv
    return None


def split(venue, symbol):
    """(raw base, quote) from a venue's contract name."""
    s = symbol
    if venue == "hyperliquid":
        s = s.split(":", 1)[1] if ":" in s else s
        if re.fullmatch(r"k[A-Z0-9]+", s):                     # kPEPE is 1000 PEPE
            s = "1000" + s[1:]
        return s, "USDC"
    if venue in ("okx", "okx_spot"):
        parts = s.split("-")
        return parts[0], parts[1]
    if venue == "okx_xperp":
        return s.split("-")[0], "USD"
    if venue in ("gate", "mexc"):
        b, _, q = s.partition("_")
        return b, q
    if venue == "kraken":
        b = s[3:] if s.startswith("PF_") else s
        return b[:-3] if b.endswith("USD") else b, "USD"
    if venue == "deribit":
        return s.split("_")[0], "USDC"
    if venue == "dydx":
        return s.rsplit("-", 1)[0], "USD"
    if venue == "kucoin":
        s = s[:-1] if s.endswith("USDTM") else s
    if venue in ("lighter", "bitfinex"):
        return s, "USD" if venue == "bitfinex" else "USDC"
    for q in QUOTES:
        if s.endswith(q) and len(s) > len(q):
            return s[: -len(q)], q
    return s, ""


def identity(venue, symbol, perps, base=None):
    """{base, quote, asset, multiplier}: asset is the Binance perp (or X:<BASE>), None when the contract is out of
    scope (a reserved long-tail contract)."""
    raw, quote = split(venue, symbol)
    b = (base or raw).upper()
    b = ALIASES.get(b, b)
    hit = binance_perp(b, perps, extended=venue not in RESERVED_TAIL)
    if hit:
        return {"base": b, "quote": quote, "asset": hit[0], "multiplier": float(hit[1])}
    if venue in RESERVED_TAIL:
        return {"base": b, "quote": quote, "asset": None, "multiplier": math.nan}
    return {"base": b, "quote": quote, "asset": f"X:{b}", "multiplier": 1.0}


def base_of(perp):
    """The unit base of a Binance perp name: 1000PEPEUSDT -> PEPE."""
    b = perp[:-4] if perp.endswith("USDT") else perp
    for _, p in MULTS[:0:-1]:
        if b.startswith(p) and len(b) > len(p):
            return b[len(p):]
    return b


def safe(symbol):
    """A file name for a contract name (HIP-3 names hold a colon)."""
    return re.sub(r"[^A-Za-z0-9_.\-]", "_", symbol)


# ---------------------------------------------------------------- fee and access table (read 2026-12-21)
#
# Retail lowest tier, per side, in bp of notional. `source_kind`: api = the venue's public market-data endpoint states
# the rate (contract fields or fee schedule, read 2026-12-21; the modal value over contracts); page = the published
# fee page read that day; published = the venue's published regular-tier schedule, whose page is rendered by script
# and could not be machine-read here (verify before an owner-executable claim). eea_access (yes, no, unverified): can
# a French (EEA) resident open the product (docs/STATUS.md owner notes). funding: the settlement schedule; the
# intervals observed in the panel are in data/allvenue_funding/report.json (intervals_h).
FEES_READ = "2026-12-21"
FEE_COLS = ("venue", "product", "taker_bp", "maker_bp", "funding", "funding_cap", "eea_access", "source_kind",
            "source", "note")
FEES = (
    ("binance", "perp", 5.0, 2.0, "8 h (some 4 h, 1 h)", "per contract", "no", "published",
     "https://www.binance.com/en/fee/futureFee", "USD-M regular tier; not accessible from the EEA for this owner"),
    ("binance_spot", "spot", 10.0, 10.0, "-", "-", "unverified", "published",
     "https://www.binance.com/en/fee/schedule", "regular tier; Binance France serves spot to French residents, not checked for this owner"),
    ("bybit", "perp", 5.5, 2.0, "8 h (some 4 h, 1 h)", "per contract", "no", "published",
     "https://www.bybit.com/en/help-center/article/Trading-Fee-Structure", "API refuses this host (HTTP 403)"),
    ("okx", "perp", 5.0, 2.0, "8 h (some 4 h, 2 h, 1 h)", "per contract", "no", "published",
     "https://www.okx.com/fees", "regular tier, global entity"),
    ("okx_spot", "spot", 10.0, 8.0, "-", "-", "no", "published", "https://www.okx.com/fees", "regular tier"),
    ("okx_xperp", "perp", 5.0, 2.0, "8 h", "per contract", "yes", "published", "https://www.okx.com/eea/fees",
     "OKX EEA X-Perps (MiFID, five-year contracts that fund like perps); OKX EEA spot also accessible"),
    ("bitget", "perp", 6.0, 2.0, "8 h (some 4 h, 1 h)", "per contract", "no", "api",
     "https://api.bitget.com/api/v2/mix/market/contracts?productType=usdt-futures", "takerFeeRate/makerFeeRate"),
    ("bitget_spot", "spot", 20.0, 20.0, "-", "-", "no", "api", "https://api.bitget.com/api/v2/spot/public/symbols",
     "symbol field; the published regular tier is 10/10"),
    ("gate", "perp", 7.5, -1.0, "8 h (some 4 h, 1 h)", "per contract", "no", "api",
     "https://api.gateio.ws/api/v4/futures/usdt/contracts", "taker_fee_rate/maker_fee_rate (maker -0.75 to -1 bp)"),
    ("gate_spot", "spot", 20.0, 20.0, "-", "-", "no", "api", "https://api.gateio.ws/api/v4/spot/currency_pairs",
     "pair fee field"),
    ("mexc", "perp", 2.0, 0.0, "8 h (some 4 h, 1 h)", "per contract", "no", "api",
     "https://contract.mexc.com/api/v1/contract/detail",
     "modal contract field (web); API orders pay 8/6 since 2026-06-01 (docs/VENUE_STRUCTURE.md)"),
    ("kucoin", "perp", 6.0, 2.0, "8 h (some 4 h, 1 h)", "per contract", "no", "api",
     "https://api-futures.kucoin.com/api/v1/contracts/active", "takerFeeRate/makerFeeRate"),
    ("kraken", "perp", 5.0, 2.0, "continuous, settled hourly", "per contract", "yes", "api",
     "https://futures.kraken.com/derivatives/api/v3/feeschedules", "Kraken Futures EU (MiFID), tier 0"),
    ("kraken_spot", "spot", 40.0, 25.0, "-", "-", "yes", "published", "https://www.kraken.com/features/fee-schedule",
     "Kraken Pro starter tier"),
    ("hyperliquid", "perp", 4.5, 1.5, "1 h", "4% an hour", "yes", "page",
     "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees",
     "tier 0; HIP-3 perps in growth mode pay 90% less; spot 7/4"),
    ("lighter", "perp", 0.0, 0.0, "1 h", "per market", "yes", "api",
     "https://mainnet.zklighter.elliot.ai/api/v1/orderBookDetails?filter=perp",
     "Standard account; 300 ms taker delay (docs/VENUE_STRUCTURE.md)"),
    ("dydx", "perp", 5.0, 1.0, "1 h", "per market", "yes", "published", "https://docs.dydx.xyz/",
     "tier 1; on 2026-12-21 only 20 markets were ACTIVE, 276 in FINAL_SETTLEMENT"),
    ("deribit", "perp", 3.5, 1.5, "continuous (interest_1h)", "per instrument", "yes", "api",
     "https://www.deribit.com/api/v2/public/get_instrument?instrument_name=BTC_USDC-PERPETUAL",
     "USDC linear perps taker_commission/maker_commission; inverse BTC/ETH futures differ"),
    ("bitfinex", "perp", 0.0, 0.0, "8 h", "per contract", "unverified", "page", "https://www.bitfinex.com/fees/",
     "zero maker and taker fees on spot, margin and derivatives as published"),
)


def fees():
    """The fee and access table as a DataFrame (one row per venue and product)."""
    import pandas as pd
    return pd.DataFrame(FEES, columns=FEE_COLS).assign(read=FEES_READ)


def price_guard(close, ref, *, max_ratio_dev=0.05, min_days=10):
    """Do two daily close series (already in the same units) price the same asset? True when they overlap on at least
    min_days days and the median |log ratio| is below log(1 + max_ratio_dev). NaN means no price that day."""
    a, b = np.asarray(close, float), np.asarray(ref, float)
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    if ok.sum() < min_days:
        return False
    return float(np.median(np.abs(np.log(a[ok] / b[ok])))) < math.log1p(max_ratio_dev)
