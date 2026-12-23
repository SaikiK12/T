"""Announcement radar: venues' funding, fee and margin announcements and docs pages (ANNOUNCE unit, 2026-12-22).

Why: DESIGNCAUSAL (docs/reviews/design_causal_20261222.md) found that a funding-design change does what the venue's
formula says (in-band share +0.19 for +0.18 predicted; coin-level gap slopes 1.04 and 0.74), at the first settlement,
and that the gap then persists until the next rule change; venues announced their changes 5 to 11 days ahead. So the
signal is the announcement. It is an opportunity (a new design gap, known days before it exists) and a kill signal (a
formula change that ends an edge we hold: CARRY_KHL, Kraken long / Hyperliquid short; ORDERLY_CLAMP, R620).

What a run does (`python scripts/radar.py announce`, or this file directly):
- fetches each venue's official announcement feed or API and hashes its key docs pages (funding, fees, margin and
  collateral), at most 1 request a second per host, 20 s timeouts, failing soft per venue (BLOCK in the report);
- classifies each item (funding formula, fees, margin and collateral, listings and delistings), extracts the effective
  date, the contracts and the notice period;
- links each funding-design item to the lab/funding_math.py function and parameter it changes and, where the text
  states the new value, computes the PREDICTED change of the design gaps of research/allocator/population.csv
  (CARRY_KHL, ORDERLY_CLAMP) and of the radar's mechanism classes from the formula (no data);
- reads R620's frozen kill rule (experiments/a_orderly_clamp_fwd/PREREG.md:167) against Orderly's live cap_ir
  (/v1/public/info, a contract spec) and writes research/discovery/radar/alarms.json for the allocator;
- keeps research/discovery/radar/announce_state.json (seen ids, page hashes), so a run reports only what is new; the
  first run is the baseline (the last 60 days of funding, fee and margin announcements);
- writes its section (at most 80 lines, French summary first) at the end of research/discovery/radar/<day>.md, after
  the weekly `report` section when that file exists.

Data rule (research/discovery/radar/denylist.csv): announcements, docs and contract specs are public process facts,
allowed on every venue. Nothing here reads a funding, price or book series; predictions come from formulas only.
A monitor, not a test: no round id, no lane, no decision, no order.
"""
from __future__ import annotations

import argparse
import csv
import email.utils
import hashlib
import html
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lab import funding_math as fm  # noqa: E402

OUT = ROOT / "research" / "discovery" / "radar"
STATE = OUT / "announce_state.json"
ALARMS = OUT / "alarms.json"
RUN = OUT / "announce.json"
POPULATION = ROOT / "research" / "allocator" / "population.csv"
BASKET = ROOT / "experiments" / "a_orderly_clamp_fwd" / "basket.csv"
KHL_SYMBOLS = ROOT / "experiments" / "xfund_eea_v1" / "symbols.csv"
BASELINE_DAYS = 60
MAX_LINES = 80
MIN_GAP_S = 1.0           # seconds between two requests to one host
KEEP_IDS = 600            # seen ids kept per source
DETAIL_CAP = 10           # article bodies fetched per venue and run (classified items, funding first)
MAX_PAGES = {"bitget": 10}  # Bitget pages 10 items; the others 50
P_REF = -0.0002           # -0.02% per 8 h: the clamp-gap reference premium (experiments/a_orderly_clamp_fwd/PREREG.md:44)
SLOPES = (0.74, 1.04)     # realised / predicted coin-level gap change (docs/reviews/design_causal_20261222.md:131)
KILL_CAP_IR = 0.00025     # R620 kill rule: cap_ir >= 0.025% on most listed basket coins (PREREG.md:167)
SCHEMA = "radar-alarms/1"
OPP_REF = "hyperliquid"   # the floor venue a new design gap is priced against (open to French residents)
log = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)  # noqa: E731

HL = "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/"
KR = "https://support.kraken.com/articles/"
BN_CMS = "https://www.binance.com/bapi/composite/v1/public/cms/article"
BN_CATALOGS = (48, 49, 161, 157, 51)   # new listings, latest news (futures notices), delisting, maintenance, API
# venue: feeds [(kind, url)] and pages [(category, url)]. Kinds have parsers below; pages are text-hashed.
SOURCES = {
    "kraken": {"feeds": [("rss", "https://blog.kraken.com/rss.xml"),
                         ("statuspage", "https://status.kraken.com/api/v2/scheduled-maintenances.json"),
                         ("statuspage", "https://status.kraken.com/api/v2/incidents.json")],
               "pages": [("funding", KR + "4844359082772-linear-multi-collateral-derivatives-contract-specifications"),
                         ("funding", KR + "perpetual-contract-specifications-for-clients-in-the-eea"),
                         ("fees", KR + "fees-for-derivatives-trading-eea"),
                         ("fees", KR + "4844392809620-fees-charges-for-multi-collateral-derivatives"),
                         ("margin", KR + "360022632452-derivatives-margin-schedule-maximum-leverage"),
                         ("margin", KR + "4843323030164-derivatives-collateral-currencies"),
                         ("margin", KR + "4844463246100-margining-liquidations-multi-collateral-derivatives")]},
    "hyperliquid": {"feeds": [],
                    "pages": [("funding", HL + "funding.md"), ("fees", HL + "fees.md"),
                              ("margin", HL + "margin-tiers.md"), ("margin", HL + "portfolio-margin.md"),
                              ("margin", HL + "margining.md")]},
    "binance": {"feeds": [("binance", f"{BN_CMS}/list/query?type=1&catalogId={c}&pageSize=50") for c in BN_CATALOGS],
                "pages": []},
    "okx": {"feeds": [("okx", "https://www.okx.com/api/v5/support/announcements")],
            "pages": [("funding", "https://www.okx.com/help/iv-introduction-to-perpetual-swap-funding-fee")]},
    "bybit": {"feeds": [("bybit", "https://api.bybit.com/v5/announcements/index?locale=en-US&limit=50")], "pages": []},
    "bitget": {"feeds": [("bitget", "https://api.bitget.com/api/v2/public/annoucements?language=en_US"),
                         ("bitget", "https://api.bitget.com/api/v2/public/annoucements?language=en_US"
                                    "&annType=product_updates")],
               "pages": [("funding", "https://www.bitget.com/support/articles/12560603817108")]},
    "kucoin": {"feeds": [("kucoin", "https://api.kucoin.com/api/v3/announcements?annType=futures-announcements"
                                    "&lang=en_US&pageSize=50")], "pages": []},
    "gate": {"feeds": [], "pages": [("listing", "https://www.gate.com/announcements"),
                                    ("funding", "https://www.gate.com/help/futures/futures-logic/27569")]},
    "mexc": {"feeds": [], "pages": [("listing", "https://www.mexc.com/support/sections/360000547811"),
                                    ("funding", "https://www.mexc.com/support/article/"
                                                "mexc-futures-funding-rate-305432020820705280")]},
    "lighter": {"feeds": [("lighter", "https://mainnet.zklighter.elliot.ai/api/v1/announcement")],
                "pages": [("funding", "https://docs.lighter.xyz/trading/funding.md"),
                          ("fees", "https://docs.lighter.xyz/trading/trading-fees.md"),
                          ("margin", "https://docs.lighter.xyz/trading/multi-asset-margin.md"),
                          ("margin", "https://docs.lighter.xyz/trading/contract-specifications.md"),
                          ("changelog", "https://docs.lighter.xyz/evm/changelog.md")]},
    "extended": {"feeds": [], "pages": [
        ("funding", "https://docs.extended.exchange/trading/funding-payments.md"),
        ("fees", "https://docs.extended.exchange/trading/trading-fees-and-rebates.md"),
        ("margin", "https://docs.extended.exchange/markets/crypto-markets/margin-schedule.md"),
        ("margin", "https://docs.extended.exchange/trading/unified-margin-and-balances.md")]},
    "pacifica": {"feeds": [], "pages": [
        ("funding", "https://docs.pacifica.fi/trading-on-pacifica/funding-rates.md"),
        ("fees", "https://docs.pacifica.fi/trading-on-pacifica/trading-fees.md"),
        ("margin", "https://docs.pacifica.fi/trading-on-pacifica/margin-and-leverage.md"),
        ("margin", "https://docs.pacifica.fi/trading-on-pacifica/contract-specifications.md"),
        ("changelog", "https://docs.pacifica.fi/api-documentation/changelog.md")]},
    "orderly": {"feeds": [], "pages": [
        ("funding", "https://orderly.network/docs/introduction/trade-on-orderly/perpetual-futures/funding-rate.md"),
        ("margin", "https://orderly.network/docs/introduction/trade-on-orderly/perpetual-futures/isolated-margin.md")]},
    "paradex": {"feeds": [], "pages": [("funding", "https://docs.paradex.trade/risk/funding-mechanism.md"),
                                       ("changelog", "https://docs.paradex.trade/releases/changelog.md")]},
    "aevo": {"feeds": [], "pages": [
        ("funding", "https://www.aevo.xyz/docs/aevo-products/aevo-exchange/technical-architecture/"
                    "perpetual-futures-funding-rate.md"),
        ("fees", "https://www.aevo.xyz/docs/aevo-products/aevo-exchange/fees/perpetuals-fees.md"),
        ("margin", "https://www.aevo.xyz/docs/aevo-products/aevo-exchange/technical-architecture/margin-framework/"
                   "standard-margin.md"),
        ("margin", "https://www.aevo.xyz/docs/aevo-products/aevo-exchange/technical-architecture/"
                   "collateral-framework.md")]},
    "dydx": {"feeds": [("dydx_gov", "https://dydx-rest.publicnode.com/cosmos/gov/v1/proposals"
                                    "?pagination.reverse=true&pagination.limit=40")],
             "pages": [("funding", "https://docs.dydx.xyz/concepts/trading/funding"),
                       ("margin", "https://docs.dydx.xyz/concepts/trading/margin")]},
}
# Design facts each docs page must still state; a changed page that drops one raises an alarm on that venue's legs.
ASSERTS = {
    HL + "funding.md": [("interest 0.01% per 8 h", r"interest rate component is predetermined at 0\.01% every 8 hours"),
                        ("clamp +-0.05%", r"clamp \(interest rate - Premium Index \(P\), -0\.0005, 0\.0005\)"),
                        ("cap 0.5%/h", r"capped at 0\.5%/hour")],
    "https://docs.extended.exchange/trading/funding-payments.md": [
        ("interest 0.01% per 8 h", r"Interest Rate\W+is 0\.01% per 8 hours"), ("clamp +-0.05%", r"-0\.05%,\\? \+0\.05%")],
    "https://orderly.network/docs/introduction/trade-on-orderly/perpetual-futures/funding-rate.md": [
        ("clamp(I - P, cap_ir, floor_ir)", r"clamp\(Interest Rate - Average Premium, cap_ir, floor_ir\)")],
}
# lab/funding_math.py function and the parameters an announcement on each venue can change.
FM_LINK = {
    "kraken": ("kraken_rate", "cap_h; no interest term (an added one shifts the premium: kraken_rate(P + I))"),
    "hyperliquid": ("hyperliquid_rate", "interest_8h, damper, cap_h"),
    "binance": ("binance_rate", "interval_h, daily_interest, cap, floor"),
    "okx": ("scaled_floor_rate (okx_rate)", "interval_h, interest_8h, cap, floor"),
    "bybit": ("scaled_floor_rate (bybit_rate)", "interval_h, interest_8h, cap, floor"),
    "bitget": ("scaled_floor_rate (bitget_rate)", "interval_h, interest_8h, cap, floor"),
    "kucoin": ("scaled_floor_rate (kucoin_rate)", "interval_h, interest_8h, cap, floor"),
    "gate": ("gate_rate", "interval_h, cap"),
    "mexc": ("mexc_rate (not a venue formula)", "interval_h"),
    "lighter": ("lighter_rate", "interest_8h, multiplier, small_clamp, big_clamp"),
    "extended": ("extended_rate", "interest_8h, scaling, cap_h"),
    "pacifica": ("pacifica_rate", "interest_8h, cap_h"),
    "orderly": ("orderly_rate", "cap_ir, floor_ir, interest, interval_h, cap, floor"),
    "paradex": ("paradex_raw_rate_8h", "multiplier, max_rate"),
    "aevo": ("aevo_rate", "interest_8h, cap_8h, interval_h"),
    "dydx": ("dydx_rate", "interest_h (default_funding_ppm), imf, mmf"),
}
# Pairs whose design gap a change can move: the population strategies, then one pair per radar mechanism class.
PAIRS = (("CARRY_KHL", "kraken", "hyperliquid", "design gap", "research/allocator/population.csv:2"),
         ("ORDERLY_CLAMP", "orderly", "extended", "clamp gap", "research/allocator/population.csv:7"),
         ("class design gap: dydx > hyperliquid", "dydx", "hyperliquid", "design gap", "scripts/radar.py mechanism()"),
         ("class design gap: deribit > okx", "deribit", "okx", "design gap", "scripts/radar.py mechanism()"),
         ("class clamp gap: orderly > pacifica", "orderly", "pacifica", "clamp gap", "scripts/radar.py mechanism()"))
STRATEGIES = {"CARRY_KHL": {"legs": (("kraken", "long"), ("hyperliquid", "short")), "source": "R509/R510",
                            "universe": KHL_SYMBOLS},
              "ORDERLY_CLAMP": {"legs": (("orderly", "long"), ("extended", "short")), "source": "R620",
                                "universe": BASKET}}


# ---------------------------------------------------------------- classifier
_NEG = {
    "funding": r"\bfund(?:ing)?\s+(?:your|an?|the)\s+\w*\s*(?:account|wallet)s?\b|\bfunding\s+(?:round|provider|options?|"
               r"methods?|sources?)\b|\b(?:margin|borrow\w*|loans?|lending|earn|savings)\b[^.]{0,40}\binterest\b|"
               r"\binterest\b[^.]{0,40}\b(?:borrow\w*|loans?|lending|savings|earn|apr|apy)\b",
    "fees": r"\b(?:withdrawal|deposit|network|gas|activation|priority)[\s-]+fees?\b",
    "margin": r"\b(?:cross|isolated)\s+margin\s+(?:trading\s+)?pairs?\b|\bmargin\s+(?:borrow\w*|loans?|lending|pairs?)\b|"
              r"\bbinance\s+margin\b",
    "listing": r"\bspot\s+(?:trading\s+)?pairs?\b",
}
_POS = {
    "funding": [r"\bfunding[\s-]+(?:rates?|fees?|formula|calculation|mechanism|intervals?|payments?|caps?|floors?|"
                r"limits?|settlements?|frequency|multipliers?|premium)\b",
                r"\binterest[\s-]+rates?\b", r"\bpremium[\s-]+index\b", r"\bclamp(?:s|ed|ing)?\b", r"\b(?:cap|floor)_ir\b",
                r"\bimpact[\s-]+(?:notional|bid|ask|margin|price|mid)\b", r"\bsettlement[\s-]+(?:interval|frequency)\b",
                r"\bdefault_funding_ppm\b|MsgUpdatePerpetualParams"],
    "fees": [r"\b(?:trading|maker|taker|transaction|futures|perpetuals?|contract|derivatives)[\s-]+fees?\b",
             r"\bfee[\s-]+(?:schedule|tiers?|structure|rates?|rebates?|discounts?|adjustments?|changes?|updates?|"
             r"levels?|credits?)\b", r"\brebates?\b", r"\bvip[\s-]+(?:tiers?|program|levels?)\b",
             r"\bzero[\s-]+fees?\b|\bfee[\s-]+free\b", r"MsgUpdatePerpetualFeeParams|\bfee_tiers\b"],
    "margin": [r"\bmargin[\s-]+(?:tiers?|requirements?|ratios?|schedule|modes?|rates?|framework|system|brackets?)\b",
               r"\b(?:maintenance|initial)[\s-]+margin\b", r"\bportfolio[\s-]+margin\b",
               r"\bmulti[\s-]+(?:asset|collateral)\b", r"\bunified[\s-]+(?:margin|account|trading account)\b",
               r"\bcollateral\b", r"\bhaircuts?\b", r"\b(?:max(?:imum)?\s+leverage|leverage\s+(?:tiers?|limits?|brackets?))\b",
               r"\b(?:risk|position)[\s-]+(?:limits?|tiers?)\b", r"\bliquidation[\s-]+(?:fees?|mechanism|process|engine|logic)\b",
               r"\bopen[\s-]+interest[\s-]+(?:limits?|caps?)\b", r"MsgUpdateLiquidityTier|\bliquidity[\s_]tiers?\b"],
    "listing": [r"\b(?:list|launch|introduce|add|open)(?:s|es|ed|ing)?\b[^.]{0,80}?\b(?:perpetuals?|perps?|futures|"
                r"contracts?|usd[sⓢ]?-m)\b",
                r"\bdelist(?:s|ed|ing|ings)?\b", r"\bwind[\s-]+down\b[^.]{0,60}?(?:-USD\b|\bmarkets?\b)",
                r"\bfinal[\s-]+settlement\b", r"\b(?:perps?|perpetuals?|markets?|contracts?)\s+(?:listings?|delistings?)\b",
                r"\b(?:remove|close|suspend|cease|terminate|halt)(?:s|d|ed|ing)?\b[^.]{0,60}?\b(?:perpetuals?|futures|"
                r"contracts?|markets?)\b", r"\bnew\s+(?:\w+\s+)?(?:perps?|perpetuals?|futures|contracts?)\b",
                r"MsgCreateMarketPermissionless|MsgCreatePerpetual|MsgCreateClobPair"],
}
_POS = {k: [re.compile(p, re.I) for p in v] for k, v in _POS.items()}
_NEG = {k: re.compile(p, re.I) for k, v in _NEG.items() for p in [v]}
CATEGORIES = ("funding", "fees", "margin", "listing")


_SPOT = re.compile(r"\b(?:spot|p2p|convert|earn|savings|staking|launchpool|airdrop|margin\s+pairs?)\b", re.I)
_DERIV = re.compile(r"\b(?:perp\w*|futures?|contracts?|derivatives?|swaps?|usd[sⓢ]?-m|coin-m|funding)\b|-USD\b|\bPF_",
                    re.I)


def classify(text: str) -> list[str]:
    """Categories in CATEGORIES order; negative phrases (account funding, loan interest, withdrawal fees, spot margin
    pairs) are removed before the positive patterns are tried. A spot-only text (spot, P2P, Earn... and no derivatives
    word) is not about perps: no category."""
    t0 = text or ""
    if _SPOT.search(t0) and not _DERIV.search(t0):
        return []
    out = []
    for c in CATEGORIES:
        t = _NEG[c].sub(" ", t0)
        if any(p.search(t) for p in _POS[c]):
            out.append(c)
    return out


def classify_item(title: str, body: str = "") -> list[str]:
    """The title decides when it names a category (a listing notice's contract-spec table mentions funding and margin
    in its body); the body only when the title names none. A spot-only title stays without category."""
    if _SPOT.search(title or "") and not _DERIV.search(title or ""):
        return []
    return classify(title) or classify(f"{title} {body}")


# ---------------------------------------------------------------- dates, notice, contracts, parameters
_MON = {m: i + 1 for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                        "dec"))}
_TIME = r"(?:[ T,]+(?:at\s+)?(?P<H>\d{1,2}):(?P<M>\d\d)(?::\d\d)?\s*(?:\(?\s*UTC\s*(?P<tz>[+-]\s*\d{1,2})?\s*\)?)?)?"
_MONS = r"(?P<mon>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|" \
        r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_DATES = [re.compile(r"(?<!\d)(?P<y>20\d\d)[-/.](?P<m>\d{1,2})[-/.](?P<d>\d{1,2})(?!\d)" + _TIME, re.I),
          re.compile(_MONS + r"\.?\s+(?P<d>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<y>20\d\d)" + _TIME, re.I),
          re.compile(r"(?<!\d)(?P<d>\d{1,2})(?:st|nd|rd|th)?\s+" + _MONS + r"\.?,?\s+(?P<y>20\d\d)" + _TIME, re.I)]
_CUE = re.compile(r"(?:effective|take[sn]?\s+effect|taking\s+effect|go(?:es)?\s+live|start(?:s|ing)?|from|as\s+of|"
                  r"beginning|commenc\w*|implement\w*|roll(?:s|ing)?\s*out|will\s+be\s+\w+|scheduled|at|on)\W*(?:\w+\W+){0,3}$",
                  re.I)


def find_dates(text: str):
    """[(pos, datetime UTC, cue)] for every date in the text; cue = an effective-date word in the 40 characters before."""
    out = []
    for rx in _DATES:
        for m in rx.finditer(text or ""):
            g = m.groupdict()
            try:
                mon = int(g["m"]) if g.get("m") else _MON[g["mon"][:3].lower()]
                dt = datetime(int(g["y"]), mon, int(g["d"]), int(g["H"] or 0), int(g["M"] or 0), tzinfo=timezone.utc)
            except (ValueError, KeyError, TypeError):
                continue
            if g.get("tz"):
                dt -= timedelta(hours=int(g["tz"].replace(" ", "")))
            before = text[max(0, m.start() - 40):m.start()]
            out.append((m.start(), dt, bool(_CUE.search(before))))
    return sorted(out, key=lambda x: x[0])


def effective_date(title: str, body: str = "", published: datetime | None = None):
    """The date a change takes effect: a cued date in the body, else a date in the title, else the first body date
    after publication. Dates more than a day before publication are past events, not effective dates."""
    ok = (lambda d: published is None or d >= published - timedelta(days=1))
    b = [x for x in find_dates(body) if ok(x[1])]
    t = [x for x in find_dates(title) if ok(x[1])]
    for x in b:
        if x[2]:
            return x[1]
    if t:
        return t[0][1]
    return b[0][1] if b else None


def notice_days(published: datetime | None, effective: datetime | None):
    """Days between publication and effect (None when either is unknown; a date-only effective day before the
    publication hour counts as 0)."""
    if published is None or effective is None:
        return None
    return max(0.0, round((effective - published).total_seconds() / 86400.0, 1))   # same day (date-only) -> 0


_CONTRACT = [re.compile(r"\bPF_(?P<c>[A-Z0-9]{2,12})USD\b"), re.compile(r"\bPERP_(?P<c>[A-Z0-9]{2,12})_USDC\b"),
             re.compile(r"\b(?P<c>[A-Z0-9]{1,12})(?:USDT|USDC)M?\b"),
             re.compile(r"\b(?P<c>[A-Z0-9]{2,12})-(?:USD|USDT|USDC)(?:-SWAP)?\b"),
             re.compile(r"\b(?P<c>[A-Z0-9]{2,12})-PERP\b")]
_ALIAS = {"XBT": "BTC"}


def contracts(text: str):
    """(contract names, base coins) named in the text: PF_XBTUSD, PERP_SOL_USDC, MIRAUSDT, XBTUSDTM, LDO-USD, ETH-PERP."""
    names, coins = [], []
    for rx in _CONTRACT:
        for m in rx.finditer(text or ""):
            c = m.group("c")
            if c.isdigit():
                continue
            names.append(m.group(0))
            coins.append(_ALIAS.get(c, c))
    return sorted(set(names)), sorted(set(coins))


_PCT = r"([+-]?\d+(?:\.\d+)?)\s*%"
_PARAMS = {
    "interval_h": re.compile(r"(?:funding|settlement)[^.]{0,80}?from\s+(?:every\s+)?(\d+)[\s-]*(?:h\b|hours?)[^.]{0,20}?"
                             r"to\s+(?:every\s+)?(\d+)[\s-]*(?:h\b|hours?)", re.I),
    "interest_8h": re.compile(r"interest\s+rate[^.%]{0,60}?(?:to|at|of|=|is)\s*" + _PCT, re.I),
    "band": re.compile(r"(?:cap_ir|clamp|dead[\s-]*band|damper)[^.%]{0,60}?(?:to|at|of|=|is|±|\+/-)\s*±?\s*" + _PCT, re.I),
    "cap": re.compile(r"(?:funding\s+rate\s+)?(?:cap|upper\s+limit|ceiling)\b[^.%]{0,40}?(?:to|at|of|=|is|±)\s*±?\s*"
                      + _PCT, re.I),
}


def parameters(text: str) -> dict:
    """New parameter values a funding announcement states, as fractions (0.01% -> 0.0001): interval_h (new value, with
    interval_from_h), interest_8h, band (the clamp around the interest term: cap_ir on Orderly) and cap."""
    out = {}
    m = _PARAMS["interval_h"].search(text or "")
    if m:
        out["interval_from_h"], out["interval_h"] = float(m.group(1)), float(m.group(2))
    for k in ("interest_8h", "band", "cap"):
        m = _PARAMS[k].search(text or "")
        if m:
            out[k] = abs(float(m.group(1))) / 100.0 if k != "interest_8h" else float(m.group(1)) / 100.0
    return out


_NAMED = ((r"\binterest\s+rates?\b|\binterest\s+term", "interest term"), (r"\bcap_ir\b", "clamp (cap_ir)"),
          (r"\bclamp", "clamp"), (r"\bfunding\s+(?:rate\s+)?interval|\bsettlement\s+(?:interval|frequency)|"
                                 r"\bevery\s+\d+\s+hours?", "interval_h"),
          (r"\bpremium\s+index\b", "premium input"), (r"\bimpact\s+(?:bid|ask|notional|price|mid)", "impact notional"),
          (r"\bfunding\s+(?:rate\s+)?(?:caps?|floors?|limits?)\b|\bmaximum/minimum\s+limits?\b|\bmaximum\s+funding",
           "cap/floor"), (r"\bmultiplier\b", "multiplier"), (r"default_funding_ppm", "interest_h"))


def fm_link(venue: str, text: str = ""):
    """(lab/funding_math.py function, the parameter the text names) for a funding-design item on a venue."""
    fn, params = FM_LINK.get(venue, ("-", "no formula in lab/funding_math.py"))
    named = [p for k, p in _NAMED if re.search(k, text or "", re.I)]
    return fn, (", ".join(dict.fromkeys(named)) or f"unnamed (function parameters: {params})")


# ---------------------------------------------------------------- formula predictions
def venue_daily(venue: str, p8: float, prm: dict | None = None) -> float:
    """Funding per day (fraction of notional, + = longs pay) at a constant premium p8 (8 h basis), through the venue's
    lab/funding_math.py function with parameters overridden by prm. With prm empty it equals fm.daily_rate."""
    prm = prm or {}
    n = float(prm.get("interval_h", 8.0))
    i8 = prm.get("interest_8h")
    band = prm.get("band")
    if venue == "kraken":
        cap = prm.get("cap_h", 0.005)
        if band is not None:                      # a floor design: P + clamp(I - P, +-band)
            return 24.0 * fm.clamp(fm.floor_band(p8, i8 or 0.0, band) / 8.0, -cap, cap)
        return 24.0 * fm.kraken_rate(p8 + (i8 or 0.0), cap)
    if venue == "hyperliquid":
        return 24.0 * fm.hyperliquid_rate(p8, fm.I8 if i8 is None else i8, prm.get("cap_h", 0.005),
                                          fm.DAMPER if band is None else band)
    if venue == "orderly":
        b = 0.0001 if band is None else band
        cap = prm.get("cap", 0.003)
        return 3.0 * fm.orderly_rate(p8, 8.0, fm.I8 if i8 is None else i8, b, -b, cap, -cap)
    if venue in ("extended", "pacifica"):
        cap = prm.get("cap_h", 0.0025 if venue == "extended" else 0.04)
        if band is None:
            f = fm.extended_rate if venue == "extended" else fm.pacifica_rate
            return 24.0 * (f(p8, fm.I8 if i8 is None else i8, prm.get("scaling", 1.0), cap) if venue == "extended"
                           else f(p8, fm.I8 if i8 is None else i8, cap))
        return 24.0 * fm.clamp(prm.get("scaling", 1.0) * fm.floor_band(p8, fm.I8 if i8 is None else i8, band) / 8.0,
                               -cap, cap)
    if venue == "binance" and band is None:
        di = 0.0003 if i8 is None else 3.0 * i8
        return 24.0 / n * fm.binance_rate(p8, n, di)
    if venue in ("okx", "bybit", "bitget", "kucoin", "aster") and band is None:
        return 24.0 / n * fm.scaled_floor_rate(p8, n, fm.I8 if i8 is None else i8)
    if venue == "dydx" and not prm:
        return fm.daily_rate("dydx", p8)
    if venue == "dydx":
        return 24.0 * fm.dydx_rate(p8, prm.get("interest_h", 0.0 if i8 is None else i8 / 8.0))
    if prm and venue in fm.INTEREST_VENUES:     # other floor venues with a changed parameter: the common 8 h core
        return 3.0 * fm.floor_band(p8, fm.I8 if i8 is None else i8, fm.DAMPER if band is None else band)
    return fm.daily_rate(venue, p8)


def pair_gap(long_v: str, short_v: str, p8: float, prm_long=None, prm_short=None) -> float:
    """bp/day per unit notional of one leg that a long on long_v and a short on short_v collect at a common premium."""
    return (venue_daily(short_v, p8, prm_short) - venue_daily(long_v, p8, prm_long)) / fm.BP


def predict(venue: str, prm: dict, pairs=PAIRS) -> list[dict]:
    """Predicted design-gap change on every pair with a leg on `venue` when its parameters become prm: structural
    (premium 0) and at the clamp-gap reference premium P_REF, before, after and the change, with the realised range
    DESIGNCAUSAL's coin-level slopes imply. A venue no listed pair uses is set against Hyperliquid (France-open floor
    venue) both ways, so a change that opens a gap shows as an opportunity (`opens`: +1 bp/day or more)."""
    out = []
    if not any(venue in (p[1], p[2]) for p in pairs) and venue != OPP_REF and venue in FM_LINK:
        pairs = tuple(pairs) + ((f"opportunity: long {venue} / short {OPP_REF}", venue, OPP_REF, "design gap", "formula"),
                                (f"opportunity: long {OPP_REF} / short {venue}", OPP_REF, venue, "design gap", "formula"))
    for pid, lo, sh, mech, src in pairs:
        if venue not in (lo, sh):
            continue
        pl, ps = (prm if venue == lo else None), (prm if venue == sh else None)
        row = {"pair": pid, "long": lo, "short": sh, "mechanism": mech, "source": src, "params": prm}
        for key, p in (("structural", 0.0), ("ref", P_REF)):
            b, a = pair_gap(lo, sh, p), pair_gap(lo, sh, p, pl, ps)
            row[key] = {"premium_8h": p, "before": round(b, 3), "after": round(a, 3), "delta": round(a - b, 3),
                        "realised_range": [round(SLOPES[0] * (a - b), 3), round(SLOPES[1] * (a - b), 3)]}
        main = row["structural" if mech == "design gap" else "ref"]
        row["measure"] = "structural" if mech == "design gap" else "ref"
        row["closes"] = bool(main["before"] > 0 and main["after"] <= 0.5 * main["before"])
        row["opens"] = bool(main["after"] - main["before"] >= 1.0)
        out.append(row)
    return out


# ---------------------------------------------------------------- R620 kill rule
ORDERLY_FUNDING_MD = "https://orderly.network/docs/introduction/trade-on-orderly/perpetual-futures/funding-rate.md"
_ORDERLY_ROW = re.compile(r"\|\s*([A-Z0-9]+)\s*\|\s*(\d+)\s*hours?\s*\|\s*(-?[\d.]+)%\s*\|\s*(-?[\d.]+)%\s*\|\s*"
                          r"(-?[\d.]+)%\s*\|\s*(-?[\d.]+)%\s*\|\s*(-?[\d.]+)%\s*\|")


def orderly_docs_cap_ir(text: str) -> dict:
    """{market: cap_ir as a fraction} from the docs table 'Perp Market | Interval | Cap Funding | Floor Funding |
    Interest Rate | Cap IR | Floor IR' (a second source for the kill rule's input)."""
    return {m.group(1): float(m.group(6)) / 100.0 for m in _ORDERLY_ROW.finditer(text or "")}


def docs_check(rows, basket_syms, docs):
    """API cap_ir against the docs table on the basket coins: compared, agree, and the disagreements."""
    by = {r.get("symbol"): r for r in rows}
    out = {"compared": 0, "agree": 0, "disagree": []}
    for s in basket_syms:
        coin = s.split("_")[1] if s.count("_") >= 2 else s
        api = by.get(s, {}).get("cap_ir")
        if api is None or coin not in docs:
            continue
        out["compared"] += 1
        if abs(float(api) - docs[coin]) < 1e-9:
            out["agree"] += 1
        else:
            out["disagree"].append([coin, float(api), docs[coin]])
    return out


def kill_rule(rows, basket_syms, threshold=KILL_CAP_IR):
    """R620 (PREREG.md:167): met when cap_ir >= 0.025% on most (> half) of the basket coins still listed on Orderly.
    A row without cap_ir counts as unknown, never as widened (PREREG.md:109). rows: /v1/public/info rows."""
    by = {r.get("symbol"): r for r in rows}
    listed = [s for s in basket_syms if by.get(s, {}).get("status") == "ACTIVE"]
    vals = {s: by[s].get("cap_ir") for s in listed}
    widened = sorted(s for s, v in vals.items() if v is not None and float(v) >= threshold - 1e-12)
    unknown = sorted(s for s, v in vals.items() if v is None)
    return {"rule": "cap_ir >= 0.025% on most basket coins still listed on Orderly (experiments/a_orderly_clamp_fwd/"
                    "PREREG.md:167)", "threshold": threshold, "basket": len(basket_syms), "listed": len(listed),
            "basket_symbols": list(basket_syms),
            "widened": widened, "unknown": unknown, "met": len(widened) > len(listed) / 2.0 if listed else False,
            "cap_ir_counts": dict(Counter(str(v) for v in vals.values()))}


# ---------------------------------------------------------------- page text and hashes
_DROP = re.compile(r"<(script|style|noscript|svg|head)\b.*?</\1>", re.I | re.S)


def page_text(body: str) -> str:
    """Normalised text of a docs page: markdown as is; HTML -> the ld+json articleBody where the page carries one
    (Kraken support), else the visible text. Whitespace collapsed, so a re-render does not change the hash."""
    b = body or ""
    if "<html" in b[:2000].lower() or "<!doctype html" in b[:200].lower():
        arts = []
        for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', b, re.S):
            try:
                d = json.loads(m.group(1))
            except ValueError:
                continue
            for g in (d.get("@graph", [d]) if isinstance(d, dict) else []):
                if isinstance(g, dict) and g.get("articleBody"):
                    arts.append(" ".join(str(g.get(k, "")) for k in ("headline", "datePublished", "articleBody")))
        b = " ".join(arts) if arts else html.unescape(re.sub(r"<[^>]+>", " ", _DROP.sub(" ", b)))
    return re.sub(r"\s+", " ", b).strip()


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def page_diff(prev: dict | None, new_hash: str) -> str:
    """'baseline' (never seen), 'same' or 'changed' against the previous state entry of a page."""
    if not prev or not prev.get("sha256"):
        return "baseline"
    return "same" if prev["sha256"] == new_hash else "changed"


def new_items(items, seen_ids) -> list[dict]:
    """Items whose id is not in the previous state's seen ids, in input order."""
    s = set(seen_ids or ())
    return [x for x in items if x["id"] not in s]


# ---------------------------------------------------------------- feed parsers -> items
def _ms(x):
    try:
        return datetime.fromtimestamp(int(x) / 1000.0, tz=timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def _iso(x):
    try:
        return datetime.fromisoformat(str(x).replace("Z", "+00:00")[:32]).astimezone(timezone.utc)
    except ValueError:
        try:
            return datetime.fromisoformat(re.sub(r"\.(\d{6})\d+", r".\1", str(x)).replace("Z", "+00:00")).astimezone(
                timezone.utc)
        except ValueError:
            return None


def _item(venue, src, iid, title, url, published, body="", tags=""):
    return {"venue": venue, "source": src, "id": str(iid), "title": (title or "").strip(), "url": url or "",
            "published": published.isoformat()[:19] + "Z" if published else None, "body": (body or "")[:4000],
            "tags": tags}


def parse_rss(venue, text):
    root = ET.fromstring(text)
    out = []
    for it in root.iter("item"):
        g = lambda k: (it.findtext(k) or "").strip()  # noqa: E731
        try:
            pub = email.utils.parsedate_to_datetime(g("pubDate")).astimezone(timezone.utc)
        except (TypeError, ValueError):
            pub = None
        out.append(_item(venue, "rss", g("guid") or g("link"), g("title"), g("link"), pub,
                         html.unescape(re.sub(r"<[^>]+>", " ", g("description")))))
    return out


def parse_statuspage(venue, d):
    out = []
    for x in d.get("scheduled_maintenances", []) + d.get("incidents", []):
        body = " ".join(u.get("body", "") for u in x.get("incident_updates", [])[:2])
        when = x.get("scheduled_for")
        out.append(_item(venue, "status", x["id"], x.get("name"), x.get("shortlink"), _iso(x.get("created_at")),
                         (f"Scheduled for {when}. " if when else "") + body))
    return out


def parse_binance(venue, d):
    out = []
    for c in d["data"]["catalogs"]:
        for a in c["articles"]:
            out.append(_item(venue, f"cms{c['catalogId']}", a["code"], a["title"],
                             f"https://www.binance.com/en/support/announcement/detail/{a['code']}",
                             _ms(a.get("releaseDate")), tags=c.get("catalogName", "")))
    return out


def parse_okx(venue, d):
    return [_item(venue, "okx", x["url"], x["title"], x["url"], _ms(x.get("pTime")), tags=x.get("annType", ""))
            for p in d["data"] for x in p.get("details", [])]


def parse_bybit(venue, d):
    return [_item(venue, "bybit", x.get("url"), x.get("title"), x.get("url"),
                  _ms(x.get("publishTime") or x.get("dateTimestamp")), x.get("description", ""),
                  (x.get("type") or {}).get("key", "")) for x in d["result"]["list"]]


def parse_bitget(venue, d):
    return [_item(venue, "bitget", x["annId"], x.get("annTitle"), x.get("annUrl"), _ms(x.get("cTime")),
                  tags=f"{x.get('annType', '')}/{x.get('annSubType', '')}") for x in d["data"]]


def parse_kucoin(venue, d):
    return [_item(venue, "kucoin", x["annId"], x.get("annTitle"), x.get("annUrl"), _ms(x.get("cTime")),
                  x.get("annDesc") if x.get("annDesc") != x.get("annTitle") else "", ",".join(x.get("annType", [])))
            for x in d["data"]["items"]]


def parse_lighter(venue, d):
    out = []
    for x in d.get("announcements", []):
        iid = sha(f"{x.get('title')}|{x.get('created_at')}")[:16]
        out.append(_item(venue, "lighter", iid, x.get("title"), "https://app.lighter.xyz",
                         _ms(int(x.get("created_at") or 0) * 1000), x.get("content", "")))
    return out


def parse_dydx_gov(venue, d):
    out = []
    for p in d.get("proposals", []):
        types = " ".join(m.get("@type", "").split(".")[-1] for m in p.get("messages", []))
        x = _item(venue, "gov", p["id"], f"dYdX proposal {p['id']}: {p.get('title') or ''}",
                  f"https://www.mintscan.io/dydx/proposals/{p['id']}", _iso(p.get("submit_time")),
                  f"{p.get('summary') or ''} Messages: {types}. Status {p.get('status')}.", p.get("status", ""))
        x["effective"] = (_iso(p.get("voting_end_time")).isoformat()[:19] + "Z") if p.get("voting_end_time") else None
        out.append(x)
    return out


PARSERS = {"rss": (parse_rss, True), "statuspage": (parse_statuspage, False), "binance": (parse_binance, False),
           "okx": (parse_okx, False), "bybit": (parse_bybit, False), "bitget": (parse_bitget, False),
           "kucoin": (parse_kucoin, False), "lighter": (parse_lighter, False), "dydx_gov": (parse_dydx_gov, False)}


def _pages_of(kind, url, page):
    """Paged URL for the feeds that page (None when the feed has one page)."""
    if kind == "binance":
        return f"{url}&pageNo={page}"
    if kind in ("okx", "bybit"):
        return f"{url}{'&' if '?' in url else '?'}page={page}"
    if kind == "kucoin":
        return f"{url}&currentPage={page}"
    return url if page == 1 else None


def fetch_feed(http, venue, kind, url, since, max_pages=4):
    """All items of one feed back to `since` (or max_pages pages)."""
    parse, text = PARSERS[kind]
    items, cursor = [], None
    for page in range(1, max_pages + 1):
        u = _pages_of(kind, url, page)
        if kind == "bitget" and cursor:
            u = f"{url}&cursor={cursor}"
        elif u is None:
            break
        got = parse(venue, http.get(u, cache=False, text=text))
        items += got
        dates = [x["published"] for x in got if x["published"]]
        if not got or (dates and min(dates) < since):
            break
        if kind == "bitget":
            cursor = got[-1]["id"]
        if kind not in ("binance", "okx", "bybit", "kucoin", "bitget"):
            break
    return items


def fetch_body(http, it):
    """Text of one classified item for its effective date: Binance's CMS detail API, else the article page."""
    if it["venue"] == "binance":
        d = http.get(f"{BN_CMS}/detail/query?articleCode={it['id']}", cache=False)
        return page_text(html.unescape(re.sub(r"<[^>]+>", " ", _bn_text(d["data"].get("body") or ""))))
    if not it["url"].startswith("https://") or it["venue"] in ("lighter", "dydx"):
        return ""
    return page_text(http.get(it["url"], cache=False, text=True))[:6000]


def _bn_text(body):
    """Binance article bodies are a JSON tree of nodes with 'child' lists and 'text' leaves."""
    try:
        node = json.loads(body)
    except ValueError:
        return body
    out = []

    def walk(n):
        if isinstance(n, dict):
            if n.get("node") == "text" and n.get("text"):
                out.append(str(n["text"]))
            for c in n.get("child", []) or []:
                walk(c)
        elif isinstance(n, list):
            for c in n:
                walk(c)
    walk(node)
    return " ".join(out)


# ---------------------------------------------------------------- specs (process facts): Orderly cap_ir, Kraken fields
SPEC_FIELDS = ("symbol", "status", "cap_ir", "floor_ir", "interest_rate", "funding_period", "cap_funding",
               "floor_funding", "updated_time")


def orderly_specs(http):
    d = http.get("https://api-evm.orderly.org/v1/public/info", cache=False)
    return [{k: r.get(k) for k in SPEC_FIELDS} for r in d["data"]["rows"]]


def kraken_specs(http):
    """Funding-related fields of Kraken's PF_ perps: the field names (a new interest field would show) and the caps."""
    d = http.get("https://futures.kraken.com/derivatives/api/v3/instruments", cache=False)
    pf = [x for x in d["instruments"] if str(x.get("symbol", "")).startswith("PF_")]
    keys = sorted({k for x in pf for k in x})
    fund = [k for k in keys if "fund" in k.lower() or "interest" in k.lower()]
    return {"n": len(pf), "funding_fields": fund,
            "interest_fields": [k for k in keys if "interest" in k.lower() and "open" not in k.lower()],
            "max_relative_funding": dict(Counter(str(x.get("maxRelativeFundingRate")) for x in pf).most_common(6))}


# ---------------------------------------------------------------- one run
def _clean(msg):
    """One line of an error message: tags and whitespace collapsed."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(msg))).strip()


def _rank_cat(cats):
    return 3 if "funding" in cats else (2 if set(cats) & {"fees", "margin"} else (1 if cats else 0))


def _utc(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def enrich(it, http=None):
    """Classify one item (title first); with http, fetch the body of a classified item first (callers choose which,
    within each venue's detail budget) for its effective date, contracts and stated parameters."""
    if http is not None:
        try:
            it["body"] = (it["body"] + " " + fetch_body(http, it))[:4000]
        except Exception as e:  # noqa: BLE001
            it["body_error"] = _clean(f"{type(e).__name__}: {e}")[:100]
    text = f"{it['title']} {it['body']}"
    cats = classify_item(it["title"], it["body"])
    pub = _utc(it["published"])
    eff = _utc(it.get("effective")) or effective_date(it["title"], it["body"], pub)
    names, coins = contracts(it["title"])
    if not names:                                  # venues' page chrome names contracts too: the title wins
        names, coins = contracts(text)
    it.update({"categories": cats, "effective": eff.isoformat()[:16] + "Z" if eff else None,
               "notice_days": notice_days(pub, eff), "contracts": names[:20], "coins": coins[:20]})
    if "funding" in cats:
        fn, par = fm_link(it["venue"], text)
        prm = parameters(text)
        it["funding_math"] = {"function": fn, "parameter": par, "stated": prm}
        if any(k in prm for k in ("interest_8h", "band", "interval_h")):
            it["predicted"] = predict(it["venue"], {k: v for k, v in prm.items() if k != "interval_from_h"})
    return it


def universe():
    """{strategy: {venue: set of coins}} from the population strategies' symbol files."""
    out = {}
    with open(KHL_SYMBOLS) as f:
        rows = list(csv.DictReader(f))
    out["CARRY_KHL"] = {"kraken": {r["key"] for r in rows}, "hyperliquid": {r["key"] for r in rows}}
    with open(BASKET) as f:
        rows = list(csv.DictReader(f))
    out["ORDERLY_CLAMP"] = {"orderly": {r["key"] for r in rows}, "extended": {r["key"] for r in rows}}
    return out


def touches(it, sid, uni):
    """Does an item touch a strategy's legs: a funding/fee/margin item or a changed docs page on a leg venue, or a
    listing/delisting naming a coin of the strategy's universe on a leg venue."""
    legs = {v for v, _ in STRATEGIES[sid]["legs"]}
    if it["venue"] not in legs:
        return False
    cats = set(it.get("categories", []))
    if cats & {"funding", "fees", "margin"}:
        return True
    return "listing" in cats and bool(set(it.get("coins", [])) & uni[sid].get(it["venue"], set()))


def alarms(items, pages, kill, kraken, now):
    """alarms.json: one entry per population strategy with its legs, level and the formula's prediction."""
    uni = universe()
    out = {"schema": SCHEMA, "generated_utc": now, "source": "scripts/radar_announce.py",
           "levels": {"KILL": "a frozen kill rule is met: stop the book", "ALARM": "the formula predicts the strategy's "
                      "gap falls by half or more, or a leg's docs no longer state the design", "REVIEW": "a new funding,"
                      " fee or margin item or a changed docs page touches a leg: the owner reads it", "OK": "nothing new"},
           "strategies": [],
           "opportunities": [{"venue": it["venue"], "title": it["title"], "url": it["url"], "effective": it["effective"],
                              "notice_days": it["notice_days"], "pair": r["pair"],
                              "gap_bp_day": {k: r[r["measure"]][k] for k in ("before", "after", "delta")}}
                             for it in items for r in it.get("predicted", []) if r["opens"]]}
    for sid, s in STRATEGIES.items():
        lo, sh = (v for v, _ in s["legs"])
        mech = next(p[3] for p in PAIRS if p[0] == sid)
        p = 0.0 if mech == "design gap" else P_REF
        e = {"id": sid, "lanes": s["source"], "legs": [{"venue": v, "side": side} for v, side in s["legs"]],
             "mechanism": mech, "gap_now_bp_day": round(pair_gap(lo, sh, p), 3), "premium_8h": p,
             "level": "OK", "reasons": [], "touching": [], "kill_rule": None}
        for it in items:
            if touches(it, sid, uni):
                pr = [r for r in it.get("predicted", []) if r["pair"] == sid]
                e["touching"].append({k: it.get(k) for k in ("venue", "published", "effective", "notice_days",
                                                             "categories", "title", "url", "funding_math")}
                                     | {"predicted": pr[0] if pr else None})
                if pr and pr[0]["closes"]:
                    e["level"] = "ALARM"
                    e["reasons"].append(f"{it['venue']} {it['title'][:80]}: formula gap {pr[0][pr[0]['measure']]['before']}"
                                        f" -> {pr[0][pr[0]['measure']]['after']} bp/day")
        for pg in pages:
            if pg["venue"] in (lo, sh) and pg["status"] == "changed":
                e["touching"].append({"venue": pg["venue"], "page": pg["url"], "category": pg["category"],
                                      "status": "changed", "asserts_failed": pg.get("asserts_failed", [])})
                if pg.get("asserts_failed"):
                    e["level"] = "ALARM"
                    e["reasons"].append(f"{pg['venue']} docs no longer state: {', '.join(pg['asserts_failed'])}")
            elif pg["venue"] in (lo, sh) and pg.get("asserts_failed"):
                e["level"] = "ALARM"
                e["reasons"].append(f"{pg['venue']} docs do not state: {', '.join(pg['asserts_failed'])}")
        if sid == "ORDERLY_CLAMP":
            e["kill_rule"] = kill
            if kill and kill.get("met"):
                e["level"] = "KILL"
                e["reasons"].append(f"R620 kill rule met: cap_ir >= 0.025% on {len(kill['widened'])} of "
                                    f"{kill['listed']} listed basket coins")
        if sid == "CARRY_KHL" and kraken and kraken.get("interest_fields"):
            e["level"] = "ALARM"
            e["reasons"].append(f"Kraken instruments now carry interest fields {kraken['interest_fields']}")
        if e["level"] == "OK" and e["touching"]:
            e["level"] = "REVIEW"
            e["reasons"].append(f"{len(e['touching'])} new item(s) or changed page(s) on its legs")
        out["strategies"].append(e)
    return out


def run(http, prev, now_dt, venues=None, days=BASELINE_DAYS):
    """Fetch, classify and diff every venue. Returns (state, run record)."""
    baseline = not prev
    since = (now_dt - timedelta(days=days)).isoformat()[:19] + "Z"
    state = {"version": 1, "updated_utc": now_dt.isoformat()[:19] + "Z",
             "seen": dict(prev.get("seen", {})) if prev else {}, "pages": dict(prev.get("pages", {})) if prev else {},
             "specs": dict(prev.get("specs", {})) if prev else {}}
    status, items, pages = {}, [], []
    budget = {v: DETAIL_CAP for v in SOURCES}
    docs_cap = [None]

    def one(v):
        st = {"feeds_ok": 0, "feeds": 0, "pages_ok": 0, "pages": 0, "errors": []}
        got, pg = [], []
        for kind, url in SOURCES[v]["feeds"]:
            st["feeds"] += 1
            try:
                got += fetch_feed(http, v, kind, url, since, MAX_PAGES.get(kind, 4))
                st["feeds_ok"] += 1
            except Exception as e:  # noqa: BLE001
                st["errors"].append(_clean(f"{kind} {url.split('/')[2]}: {type(e).__name__}: {e}")[:120])
        for cat, url in SOURCES[v]["pages"]:
            st["pages"] += 1
            try:
                txt = page_text(http.get(url, cache=False, text=True))
                if len(txt) < 80:
                    raise ValueError(f"page text {len(txt)} chars (blocked or empty)")
                h = sha(txt)
                failed = [lab for lab, rx in ASSERTS.get(url, []) if not re.search(rx, txt, re.I)]
                pg.append({"venue": v, "category": cat, "url": url, "sha256": h, "chars": len(txt),
                           "status": page_diff(prev.get("pages", {}).get(url) if prev else None, h),
                           "asserts_failed": failed})
                if url == ORDERLY_FUNDING_MD:
                    docs_cap[0] = orderly_docs_cap_ir(txt)
                st["pages_ok"] += 1
            except Exception as e:  # noqa: BLE001
                st["errors"].append(_clean(f"page {url.split('/')[2]}: {type(e).__name__}: {e}")[:120])
        n_ok, n = st["feeds_ok"] + st["pages_ok"], st["feeds"] + st["pages"]
        st["status"] = "OK" if n_ok == n else ("BLOCK" if n_ok == 0 else "PARTIAL")
        return v, st, got, pg

    with ThreadPoolExecutor(6) as ex:
        for v, st, got, pg in ex.map(one, [v for v in SOURCES if not venues or v in venues]):
            status[v], pages = st, pages + pg
            seen = set().union(*[set(x) for k, x in state["seen"].items() if k.startswith(v + "|")]) \
                if state["seen"] else set()
            fresh = [x for x in new_items(got, seen) if (x["published"] or "9") >= since]
            items += [dict(x, venue=v) for x in {x["id"]: x for x in fresh}.values()]
            for src in sorted({x["source"] for x in got}):
                ids = [x["id"] for x in got if x["source"] == src]
                old = state["seen"].get(f"{v}|{src}", [])
                state["seen"][f"{v}|{src}"] = (ids + [i for i in old if i not in set(ids)])[:KEEP_IDS]
    items = sorted(items, key=lambda x: x["published"] or "")
    pick = set()                     # bodies: funding items first, then fees and margin, newest first, per venue cap
    for it in sorted(items, key=lambda x: (_rank_cat(classify_item(x["title"], x["body"])), x["published"] or ""),
                     reverse=True):
        cats = classify_item(it["title"], it["body"])
        if cats and len(it["body"]) < 200 and budget.get(it["venue"], 0) > 0 and cats != ["listing"]:
            budget[it["venue"]] -= 1
            pick.add(id(it))
    with ThreadPoolExecutor(6) as ex:
        items = list(ex.map(lambda it: enrich(it, http if id(it) in pick else None), items))
    for pg in pages:
        old = state["pages"].get(pg["url"], {})
        state["pages"][pg["url"]] = {"venue": pg["venue"], "category": pg["category"], "sha256": pg["sha256"],
                                     "chars": pg["chars"], "first_seen": old.get("first_seen", state["updated_utc"]),
                                     "last_changed": state["updated_utc"] if pg["status"] == "changed"
                                     else old.get("last_changed")}
    kill, kraken, spec_err = None, None, {}
    try:
        rows = orderly_specs(http)
        with open(BASKET) as f:
            syms = [r["orderly"] for r in csv.DictReader(f)]
        kill = kill_rule(rows, syms)
        if docs_cap[0]:
            kill["docs_check"] = docs_check(rows, syms, docs_cap[0])
        kill["read_utc"] = datetime.now(timezone.utc).isoformat()[:19] + "Z"
        bs = set(kill["basket_symbols"]) if "basket_symbols" in kill else None
        upd = [r.get("updated_time") for r in rows if r.get("updated_time") and (bs is None or r["symbol"] in bs)]
        kill["basket_last_spec_update"] = _ms(max(upd)).isoformat()[:10] if upd else None
        fp = sha(json.dumps(sorted((r["symbol"], r["cap_ir"], r["floor_ir"], r["interest_rate"], r["funding_period"])
                                   for r in rows if r.get("status") == "ACTIVE"), default=str))
        kill["spec_status"] = page_diff(state["specs"].get("orderly"), fp)
        state["specs"]["orderly"] = {"sha256": fp, "cap_ir_counts": dict(Counter(str(r["cap_ir"]) for r in rows
                                                                                   if r.get("status") == "ACTIVE"))}
    except Exception as e:  # noqa: BLE001
        spec_err["orderly"] = f"{type(e).__name__}: {str(e)[:120]}"
    try:
        kraken = kraken_specs(http)
        fp = sha(json.dumps(kraken, sort_keys=True))
        kraken["spec_status"] = page_diff(state["specs"].get("kraken"), fp)
        state["specs"]["kraken"] = {"sha256": fp, **{k: kraken[k] for k in ("funding_fields", "max_relative_funding")}}
    except Exception as e:  # noqa: BLE001
        spec_err["kraken"] = f"{type(e).__name__}: {str(e)[:120]}"
    rec = {"run_utc": state["updated_utc"], "baseline": baseline, "since": since, "status": status, "items": items,
           "pages": pages, "kill_rule": kill, "kraken_specs": kraken, "spec_errors": spec_err,
           "calls": dict(http.calls)}
    return state, rec


# ---------------------------------------------------------------- report section
def _fr_n(x):
    return f"{x:.2f}".replace(".", ",")


def section(rec, al) -> list[str]:
    """The run's markdown section, French summary first, at most MAX_LINES lines."""
    st = rec["status"]
    ok = sorted(v for v, s in st.items() if s["status"] == "OK")
    part = sorted(v for v, s in st.items() if s["status"] == "PARTIAL")
    blk = sorted(v for v, s in st.items() if s["status"] == "BLOCK")
    rel = [x for x in rec["items"] if set(x["categories"]) & {"funding", "fees", "margin"}]
    fund = [x for x in rel if "funding" in x["categories"]]
    chg = [p for p in rec["pages"] if p["status"] == "changed"]
    kill = rec.get("kill_rule") or {}
    lvl = {e["id"]: e["level"] for e in al["strategies"]}
    touch = [(e["id"], t) for e in al["strategies"] for t in e["touching"] if t.get("title")]
    head = "Premier passage (référence) : " if rec["baseline"] else "Nouveau depuis le dernier passage : "
    L = [f"## Annonces des venues (radar announce, {rec['run_utc']})", "",
         "### Résumé (FR)",
         f"- Venues couvertes : {len(ok) + len(part)} sur {len(st)} ({', '.join(ok + part)}) ; partielles : "
         f"{', '.join(part) or 'aucune'} ; bloquées depuis cet hôte : {', '.join(blk) or 'aucune'}.",
         f"- {head}{len(rel)} annonces funding/frais/marge en {BASELINE_DAYS} jours, dont {len(fund)} sur la formule "
         f"du funding ; pages de docs : {len(rec['pages'])} hachées, {len(chg)} modifiées.",
         "- Changement de formule touchant nos stratégies : "
         + ("; ".join(f"{sid} ({t['venue']}, {t['title'][:60]})" for sid, t in touch
                      if "funding" in (t.get("categories") or [])) or "aucun") + ".",
         "- Préavis médian (publication → effet, annonces datées) : " + "; ".join(
             f"{c} {_fr_n(m)} j (n={n})" for c in ("funding", "fees", "margin", "listing")
             for xs in [[x["notice_days"] for x in rec["items"] if c in x["categories"] and x["notice_days"] is not None]]
             for m, n in [(_median(xs), len(xs))] if n) + ".",
         "- Opportunités (la formule ouvre un écart d'au moins 1 pb/jour) : "
         + ("; ".join(f"{o['venue']} {o['pair']} {o['gap_bp_day']['before']} → {o['gap_bp_day']['after']} pb/jour "
                      f"(effet {o['effective'] or '?'})" for o in al.get("opportunities", [])[:3]) or "aucune") + ".",
         f"- Alarmes : CARRY_KHL {lvl.get('CARRY_KHL')}, ORDERLY_CLAMP {lvl.get('ORDERLY_CLAMP')}. Règle d'arrêt R620 "
         f"(cap_ir ≥ 0,025 % sur la plupart des coins listés) : "
         + (f"{len(kill.get('widened', []))} sur {kill.get('listed')} coins listés → "
            f"{'ATTEINTE' if kill.get('met') else 'non atteinte'}" if kill else "non lue (Orderly injoignable)") + ".",
         f"- Prévisions : formules de lab/funding_math.py, pas de données réservées ; l'écart réalisé suit la "
         f"prévision avec une pente {_fr_n(SLOPES[0])} à {_fr_n(SLOPES[1])} (DESIGNCAUSAL). Aucun ordre, aucune "
         "décision.", "",
         "### Alarms (research/discovery/radar/alarms.json)",
         "| strategy | legs | mechanism | formula gap now (bp/day) | level | why |", "|---|---|---|---|---|---|"]
    for e in al["strategies"]:
        legs = " / ".join(f"{x['side']} {x['venue']}" for x in e["legs"])
        L.append(f"| {e['id']} ({e['lanes']}) | {legs} | {e['mechanism']} | {e['gap_now_bp_day']:.1f} at premium "
                 f"{e['premium_8h']:+.2%}/8h | {e['level']} | {'; '.join(e['reasons'])[:150] or '-'} |")
    if kill:
        L.append(f"R620 kill rule: {kill['listed']} of {kill['basket']} basket coins listed on Orderly, cap_ir counts "
                 f"{kill['cap_ir_counts']}, widened {kill['widened'] or 'none'} (read {kill.get('read_utc')}; latest "
                 f"spec update of a basket market {kill.get('basket_last_spec_update')}). Second source, Orderly's docs "
                 "table: " + (f"agrees on {kill['docs_check']['agree']} of {kill['docs_check']['compared']} basket coins"
                              f"{', differs on ' + str(kill['docs_check']['disagree']) if kill['docs_check']['disagree'] else ''}"
                              if kill.get("docs_check") else "not read") + ".")
    kr = rec.get("kraken_specs")
    if kr:
        L.append(f"Kraken PF_ specs: {kr['n']} perps, funding fields {kr['funding_fields']}, interest fields "
                 f"{kr['interest_fields'] or 'none'} (no interest term: CARRY_KHL's design holds).")
    L += ["", "### Funding-design items: lab/funding_math.py link and predicted gap change"]
    pred = [x for x in fund if x.get("predicted")]
    legs = {v for s in STRATEGIES.values() for v, _ in s["legs"]}
    design = re.compile(r"formula|calculation|interest|clamp|premium|mechanism|methodology", re.I)
    fund = sorted(fund, key=lambda x: (x["venue"] in legs, bool(x.get("predicted")), bool(design.search(x["title"])),
                                       x["published"] or ""), reverse=True)
    groups = {}
    for x in fund:
        groups.setdefault((x["venue"], template(x["title"])), []).append(x)
    for grp in list(groups.values())[:8]:
        x = grp[0]
        f = x["funding_math"]
        L.append(f"- {x['venue']} {x['published'][:10] if x['published'] else '?'} \"{x['title'][:90]}\"{_group_note(grp)} -> "
                 f"`{f['function']}` ({f['parameter']}); effective {x['effective'] or '?'}, notice "
                 f"{x['notice_days'] if x['notice_days'] is not None else '?'} d" + (
                     "; " + "; ".join(f"{r['pair']}: {r[r['measure']]['before']} -> {r[r['measure']]['after']} bp/day"
                                      for r in x["predicted"]) if x.get("predicted") else
                     (f"; stated {f['stated']}, no population or class pair on {x['venue']}" if f["stated"]
                      else "; no new value stated")))
    if not fund:
        L.append("- none")
    moved = [x for x in pred if any(abs(r[r["measure"]]["delta"]) >= 0.5 for r in x["predicted"])]
    L.append(f"({sum(1 for x in fund if x['funding_math']['stated'])} of {len(fund)} state a new value; {len(moved)} "
             "move a formula gap by 0.5 bp/day or more.)")
    L += ["", f"### Funding, fee and margin items by venue ({'baseline, last ' + str(BASELINE_DAYS) + ' days' if rec['baseline'] else 'new since the last state'})"]
    room = MAX_LINES - len(L) - 8
    by = {}
    for x in sorted(rel, key=lambda x: x["published"] or "", reverse=True):
        g = by.setdefault(x["venue"], {})
        g.setdefault(template(x["title"]), []).append(x)
    by = {v: list(g.values()) for v, g in by.items()}
    per = max(2, room // max(1, len(by))) if by else 0
    shown = 0
    for v in sorted(by, key=lambda v: (v not in ("kraken", "hyperliquid", "orderly", "extended"), v)):
        for grp in by[v][:per]:
            if shown >= room:
                break
            x = grp[0]
            eff = f", effective {x['effective'][:10]}" if x["effective"] else ""
            nd = f", notice {x['notice_days']} d" if x["notice_days"] is not None else ""
            more = _group_note(grp)
            L.append(f"- {v} {x['published'][:10] if x['published'] else '?'} [{'/'.join(x['categories'])}] "
                     f"{x['title'][:100]}{eff}{nd}{more}")
            shown += len(grp)
    if len(rel) > shown:
        L.append(f"- ... {len(rel) - shown} more in research/discovery/radar/announce.json")
    L += ["", "### Docs pages and venue status"]
    L.append(f"- pages: {len(rec['pages'])} hashed; changed: "
             + (", ".join(f"{p['venue']} {p['url'].split('/')[-1][:40]}" for p in chg) or "none")
             + (" (first run: all baseline)" if rec["baseline"] else ""))
    for v in blk + part:
        L.append(f"- {st[v]['status']} {v}: {'; '.join(st[v]['errors'])[:170]}")
    L.append("Read: research/discovery/radar/README.md (alarms). State: announce_state.json. Run: announce.json.")
    return L[:MAX_LINES]


def _group_note(grp):
    if len(grp) < 2:
        return ""
    names = ", ".join(dict.fromkeys(c for g in grp for c in g["contracts"][:1]))
    return f" (x{len(grp)} since {grp[-1]['published'][:10]}" + (f": {names[:60]}" if names else "") + ")"


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if n == 0 else (xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2]))


def template(title: str) -> str:
    """A title with its tickers, numbers and dates blanked: repeated notices (one per contract) share it."""
    t = re.sub(r"\b[A-Z0-9]{2,15}(?:USDT|USDC|USD)?\b|\d{4}-\d{2}-\d{2}|\d+", "#", title or "")
    return re.sub(r"[#,\s]+", " ", t).strip().lower()


def write_section(lines, day):
    """Append (or replace) the announce section at the end of research/discovery/radar/<day>.md."""
    out = OUT / f"{day}.md"
    marker = lines[0]
    if out.exists():
        old = out.read_text()
        i = old.find("## Annonces des venues (radar announce")
        old = (old[:i] if i >= 0 else old).rstrip("\n")
        out.write_text(old + "\n\n" + "\n".join(lines) + "\n")
    else:
        out.write_text(f"# Radar {day}: announcements\n\nMonitor, not a test: no lane, no id. "
                       "`scripts/radar.py announce`.\n\n" + "\n".join(lines) + "\n")
    log(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out} ({marker[:40]}..., {len(lines)} lines)")
    return out


def slim(rec, body_chars=500):
    """The committed run record: classified items only (bodies cut to body_chars), unclassified ones counted."""
    keep = [dict(x, body=x["body"][:body_chars]) for x in rec["items"] if x["categories"]]
    other = Counter(x["venue"] for x in rec["items"] if not x["categories"])
    return {**rec, "items": keep, "unclassified_by_venue": dict(other)}


def cmd_announce(a):
    import radar                            # scripts/radar.py: the throttled HTTP client
    prev = json.loads(STATE.read_text()) if STATE.exists() else None
    now = datetime.now(timezone.utc)
    http = radar.Http(None, min_gap=MIN_GAP_S, timeout=20)
    http.deadline = time.monotonic() + a.budget
    venues = set(a.venues.split(",")) if a.venues else None
    state, rec = run(http, prev, now, venues, a.days)
    al = alarms(rec["items"], rec["pages"], rec["kill_rule"], rec["kraken_specs"], rec["run_utc"])
    OUT.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
    ALARMS.write_text(json.dumps(al, indent=1) + "\n")
    RUN.write_text(json.dumps(slim(rec), indent=1, default=str) + "\n")
    write_section(section(rec, al), a.name or rec["run_utc"][:10])
    log("venues: " + ", ".join(f"{v} {s['status']}" for v, s in rec["status"].items()))
    log("alarms: " + ", ".join(f"{e['id']} {e['level']}" for e in al["strategies"]))


def add_parser(sub):
    p = sub.add_parser("announce", help="venues' funding/fee/margin announcements and docs pages -> alarms.json")
    p.add_argument("--venues", default="", help="comma list (default: all)")
    p.add_argument("--days", type=int, default=BASELINE_DAYS, help="window of the listing, days")
    p.add_argument("--budget", type=float, default=600, help="seconds for all requests")
    p.add_argument("--name", default="", help="report file stem (default: the run's UTC day)")
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    add_parser(sub)
    cmd_announce(ap.parse_args())


if __name__ == "__main__":
    main()
