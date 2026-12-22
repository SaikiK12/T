"""Binance dated-futures names to (base, quote, expiry): the quote parse of scripts/fetch_dated_futures.py, fixed.

`scripts/fetch_dated_futures.py` (`fetch_binance`, line 160) takes the first of USDT, BUSD, USDC, USD that ends the
pair. The coin-margined `BNBUSD_YYMMDD` ends in `BUSD`, so it reads base `BN`, quote `BUSD`, and the 24 `BNBUSD_` rows of
`data/allvenue_funding/dated/binance_cm/contracts.csv` carry the asset `X:BN`
(docs/reviews/track_a_carry_campaign_20261221.md section 4). That fetcher and its `contracts.csv` are hashed inputs of
R601's PREREG and stay as they are. A later fetch into a new folder builds its rows with `binance_dated_row`.

The rule:
- Binance COIN-M delivery contracts are named `<BASE>USD_<YYMMDD>`: a `cm` name's quote is USD and nothing else.
- USD-M delivery contracts are named `<BASE><QUOTE>_<YYMMDD>` with QUOTE in USDT, USDC, BUSD or FDUSD.
- Among the market's quotes that end the pair, the split whose base is a known base of that market wins, longest
  quote first. When no split has a known base, the longest quote wins and the row says `known_base=False`. With
  market `any` (all five quotes) the known bases alone separate BNB + USD from BN + BUSD.

Known bases come from the venue's own perpetual names (`known_bases`): `<BASE>USD_PERP` in the COIN-M archive, the
USD-M perp list for `um`.
"""
from lab import allvenue

MARKET_QUOTES = {"cm": ("USD",), "um": ("FDUSD", "USDT", "USDC", "BUSD"),
                 "any": ("FDUSD", "USDT", "USDC", "BUSD", "USD")}          # a name whose market is not known
DELIVERY_SOURCE = "name date 08:00 UTC (Binance delivery time)"


def split_pair(pair, market, known=()):
    """(base, quote, known_base) for a Binance dated pair name without its expiry (BNBUSD, BTCUSDT)."""
    quotes = sorted(MARKET_QUOTES[market], key=len, reverse=True)
    cands = [(pair[: -len(q)], q) for q in quotes if pair.endswith(q) and len(pair) > len(q)]
    if not cands:
        raise ValueError(f"{pair}: no {market} quote ends the name")
    known = set(known)
    for base, quote in cands:
        if base in known:
            return base, quote, True
    return cands[0][0], cands[0][1], False


def split_dated(name, market, known=()):
    """(base, quote, yymmdd, known_base) for a dated contract name such as BNBUSD_250328."""
    pair, _, tail = name.rpartition("_")
    if not pair or len(tail) != 6 or not tail.isdigit():
        raise ValueError(f"{name}: not a dated contract name")
    base, quote, ok = split_pair(pair, market, known)
    return base, quote, tail, ok


def known_bases(names, market):
    """Bases named by the venue's perpetual contracts: COIN-M `<BASE>USD_PERP`, USD-M perp symbols `<BASE><QUOTE>`."""
    out = set()
    for n in names:
        if market == "cm":
            if n.endswith("USD_PERP") and len(n) > len("USD_PERP"):
                out.add(n[: -len("USD_PERP")])
        else:
            for q in sorted(MARKET_QUOTES["um"], key=len, reverse=True):
                if n.endswith(q) and len(n) > len(q):
                    out.add(n[: -len(q)])
                    break
    return out


def binance_dated_row(name, market, perps, known, expiry_ms):
    """A contracts.csv row (the frozen fetcher's columns plus known_base) for one Binance dated contract."""
    base, quote, _, ok = split_dated(name, market, known)
    ident = allvenue.identity("binance", base + "USDT", perps)
    return {"symbol": name, "base": base, "quote": quote, "margin": "inverse" if market == "cm" else "linear",
            "asset": ident["asset"], "multiplier": ident["multiplier"], "expiry_ms": expiry_ms,
            "expiry_source": DELIVERY_SOURCE, "known_base": ok}
