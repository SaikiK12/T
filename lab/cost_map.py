"""The cost wall (wave 2, unit COSTWALL, 2026-12-22): what a round trip really costs on every reachable venue.

Three parts, all paper (public pages and public market data, no key, no order):
- `FEES`: the fee table read on 2026-12-22, one row per venue, product and account type, with the URL and how it was
  read on every row. It supersedes nothing: `lab/allvenue.py` FEES (read 2026-12-21) is a frozen input of R600/R601
  and stays as it is; this table adds the venues and account types that file lacks (Lighter's three account types,
  Hyperliquid HIP-3, Aster, Paradex, Coinbase, MEXC's zero-fee pairs, discounts and promotions with end dates).
- the cost arithmetic (`side_bp`, `round_trip_bp`, `per_day_bp`, `net_at`), in bp of notional per side or per round
  trip, with the conventions stated on each function and known-answer tests in tests/test_cost_map.py;
- the measured books and quote drift from scripts/snapshot_costs.py (data/cost_map_20261222/), turned into a cost
  map per venue and liquidity tier, the cheapest routes, the break-even table and the re-screen of the lab's gross
  results (`build`).

Conventions (one for the whole file):
- bp of notional; a positive cost is paid, a negative fee is a rebate received.
- `walk_bp` is Track A's measure (scripts/snapshot_allvenue_books.py): bp from the mid to the average fill of a market
  order of the given USD size walked through the shown book, so it already holds the half-spread.
- a **taker side** costs taker fee + walk(size). A **maker side** costs the maker fee only: the order rests at the
  touch, and the half-spread it would earn against the mid is taken as lost to adverse selection and missed fills
  (not measured here; R701 found the gated maker loses to adverse selection). A maker route is therefore a lower
  bound on cost only if fills come; it is not a measured fill rate.
- a **late taker** (Lighter Standard: 300 ms taker delay; docs.lighter.xyz) also pays the mean |move of the mid|
  over its delay, measured on Binance USD-M bookTicker events for the same coin (the median move is 0: most 300 ms
  and 1 s windows see no change of the mid at all). For an uninformed order the mean
  move is zero; for a signal that reacts to a public move the move is lost, so it is charged in the `late` columns.
- holding period H: a strategy that opens and closes once per H needs gross per day >= round trip / H (in days).
"""
import json
import math
from pathlib import Path

import numpy as np

READ = "2026-12-22"
SIZES = (1_000, 10_000, 50_000, 250_000)
HOLDS_D = {"1h": 1 / 24, "1d": 1.0, "7d": 7.0, "30d": 30.0}
CASH_BP_DAY = 1.13            # 3-month T-bill (UNIT_RULES section 4)
BAR_BP_DAY = 1.52             # the stake's bar (docs/reviews/yields_20261203.md)
STABLE = frozenset(("USDT", "USDC", "FDUSD", "TUSD", "DAI", "USDE", "USD1", "PYUSD", "EUR", "EURC", "EURI", "USDG",
                    "RLUSD", "BUSD", "USDP", "GBP", "USDS", "XUSD", "USDQ", "USDR", "AEUR", "BFUSD", "U"))

# ---------------------------------------------------------------- fee table, read 2026-12-22
#
# how: page = the official page read with web_fetch on 2026-12-22 (quote in `note`); api = the venue's public market
# API states the rate today (scripts/snapshot_costs.py fees -> data/cost_map_20261222/fees_api/); snippet = the
# official page is a script shell or answers 403 to web_fetch, so the number is the search-index snippet of the
# venue's own domain (URL given), not a page read; track_a = lab/allvenue.py (read 2026-12-21), not re-read today.
# eea: can a French (EEA) resident open it (yes / no / unverified), as lab/allvenue.py and docs/STATUS.md say.
# latency_ms: a taker delay the venue imposes on this account type. promo_end: '' = none stated.
FEE_COLS = ("venue", "product", "account", "taker_bp", "maker_bp", "latency_ms", "discounts", "promo", "promo_end",
            "funding", "min_size", "eea", "how", "url", "note")
FEES = (
    ("binance", "perp", "VIP0 USDT-M", 5.0, 2.0, 0, "BNB pays fees: 10% off (4.5 / 1.8)",
     "USDC- and USD1-margined perps: 0 maker, taker up to 50% off during the promotion period", "not stated",
     "8 h (some 4 h, 1 h)", "5 USDT notional (not re-read)", "no", "snippet", "https://www.binance.com/en/fee/futureFee",
     "web_fetch gets a script shell (110 bytes); rates from the search snippets of binance.com (fee page and "
     "Binance Square, 'checked November 20, 2026')"),
    ("binance_spot", "spot", "regular", 10.0, 10.0, 0, "BNB: 25% off (7.5)", "", "", "-", "-", "unverified", "snippet",
     "https://www.binance.com/en/fee/schedule", "Binance Square snippets (Oct 2026); page not machine-read"),
    ("okx", "perp", "Lv1 (regular)", 5.0, 2.0, 0, "", "", "", "8 h (some 4 h, 2 h, 1 h)", "1 contract (ctVal)", "no",
     "snippet", "https://www.okx.com/en-us/help/how-to-calculate-the-contract-transaction-fee",
     "'If the fee level is lv1, then the taker fee rate is 0.05%, and the maker fee rate is 0.02%'"),
    ("okx_spot", "spot", "regular (global)", 10.0, 8.0, 0, "", "", "", "-", "-", "no", "track_a",
     "https://www.okx.com/fees", "lab/allvenue.py; not re-read"),
    ("okx_xperp", "perp", "OKX EEA X-Perps regular", 5.0, 2.0, 0, "", "", "", "8 h", "1 contract", "yes", "track_a",
     "https://www.okx.com/eea/fees", "lab/allvenue.py; OKX EEA notices change fee groups on 2025-11-25 and 2026-04-22 "
     "(okx.com/en-us/help/notice-updates-to-okx-eea-trading-fees); not re-read"),
    ("okx_eea_spot", "spot", "OKX EEA regular, 'All pairs'", 35.0, 20.0, 0, "", "zero-fee pairs: 0 / 0", "",
     "-", "-", "yes", "snippet", "https://www.okx.com/en-us/help/updates-to-eea-fee-framework",
     "table effective 2025-11-25 ('Regular user ... 0.200% | 0.350% | 0.000% | 0.000%'); the 2026-04-22 framework "
     "may have changed it: verify before use"),
    ("bitget", "perp", "regular", 6.0, 2.0, 0, "BGB discount (not read)", "", "", "8 h (BTC fundInterval 8)",
     "BTC 0.0001 BTC, 5 USDT", "no", "api",
     "https://api.bitget.com/api/v2/mix/market/contracts?productType=usdt-futures",
     "takerFeeRate/makerFeeRate modal over contracts; www.bitget.com/fee is a script shell to web_fetch"),
    ("gate", "perp", "regular", 7.5, -1.0, 0, "GT discount (not read)", "", "", "8 h (BTC funding_interval 28800 s)",
     "1 contract = 0.0001 BTC", "no", "api", "https://api.gateio.ws/api/v4/futures/usdt/contracts",
     "maker -1 bp is a rebate; www.gate.com/fee answers 403 to web_fetch"),
    ("kucoin", "perp", "regular", 6.0, 2.0, 0, "KCS discount (not read)", "", "", "8 h (BTC 28,800,000 ms)",
     "1 lot = 0.001 BTC", "no", "api", "https://api-futures.kucoin.com/api/v1/contracts/active",
     "takerFeeRate/makerFeeRate modal"),
    ("mexc", "perp", "web/app base", 4.0, 0.0, 0, "MX pays fees: 20% off (snippet)",
     "0-Fee Fest: 0 / 0 on 100+ futures pairs, per-pair validity and volume quota; API users, market makers and "
     "institutions are not eligible", "per pair (page lists expiry per pair)", "8 h (some 4 h, 1 h)",
     "1 contract (BTC 0.0001 BTC)", "no", "page", "https://www.mexc.com/zero-fee",
     "'For Futures, MEXC's standard base rate is 0% maker / 0.04% taker'; the API states a modal 2.0 / 0.0 and BTC "
     "1.0 / 0.0 today (fees_api), so maker is 0% on the web"),
    ("mexc_api", "perp", "API orders", 6.0, 4.0, 0, "", "", "", "8 h", "1 contract", "no", "snippet",
     "https://www.mexc.com/announcements/article/updates-to-api-futures-trading-fees-jun-1-2026-17827791535742",
     "BTCUSDT example: web maker 0% taker 0.01%, API maker 0.04% taker 0.06% from 2026-06-01; docs/GATES.md uses "
     "6 / 8 bp (maker / taker) for alts"),
    ("kraken", "perp", "Kraken Derivatives EU, tier < $5M", 5.0, 2.0, 0, "",
     "new listings since 2026-02-24: maker-rebate schedule for their first 6 months (tiers >= $250M only)", "",
     "continuous, settled hourly", "1 contract = 1 unit", "yes", "api",
     "https://futures.kraken.com/derivatives/api/v3/feeschedules",
     "tier0 makerFee 0.02 / takerFee 0.05 (%) on the 'MTF Linear Rebate Fees' schedule; support.kraken.com fee page "
     "is a script shell; snippet 'Niveau 1 | < 5 M $ | 0.02000% | 0.05000%'"),
    ("kraken_spot", "spot", "Kraken Pro starter", 40.0, 25.0, 0, "", "", "", "-", "-", "yes", "track_a",
     "https://www.kraken.com/features/fee-schedule", "page is a script shell to web_fetch; lab/allvenue.py value"),
    ("hyperliquid", "perp", "tier 0", 4.5, 1.5, 0,
     "HYPE staking 5-40% off (Diamond > 500k HYPE: 2.7 / 0.9); referral discount on the first $25M; aligned quote "
     "assets: taker 20% lower", "", "", "1 h", "$10 (not re-read)", "yes", "page",
     "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees",
     "maker rebate -0.1/-0.2/-0.3 bp only at > 0.5/1.5/3% of 14 d maker volume"),
    ("hyperliquid_hip3", "perp", "HIP-3 dex, deployer fee scale 1", 9.0, 3.0, 0, "staking as above", "", "", "1 h", "",
     "yes", "page", "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees",
     "fee formula: scaleIfHip3 = 2 x deployerFeeScale when the scale >= 1 (1 + scale below 1), so scale 1 doubles "
     "tier 0; the scale per dex is not in the public perpDexs fields read today"),
    ("hyperliquid_hip3_growth", "perp", "HIP-3 dex in growth mode", 0.45, 0.15, 0, "staking as above",
     "growth mode (deployer-set, 30-day cooldown per asset; non-crypto markets only)", "", "1 h", "", "yes", "page",
     "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees",
     "'the baseline all-in taker rate under growth mode will be between 0.0045%-0.009%'; 0.45 is the low end"),
    ("hyperliquid_spot", "spot", "tier 0", 7.0, 4.0, 0, "staking as above", "", "", "-", "", "yes", "page",
     "https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees", "spot fee tiers table, tier 0"),
    ("lighter", "perp", "Standard (default)", 0.0, 0.0, 300, "", "zero fees on regular perp and spot orders "
     "(1 bp on TWAP/advanced orders and RFQ)", "none stated", "1 h", "BTC 0.00007 BTC or $10 quote", "yes", "page",
     "https://docs.lighter.xyz/trading/trading-fees",
     "'Taker latency: 300ms; Maker latency: 0ms; Cancel/Modify latency: 300ms'; API maker_fee/taker_fee 0.0000"),
    ("lighter_plus", "perp", "Plus", 1.0, 0.4, 300, "", "", "", "1 h", "", "yes", "page",
     "https://docs.lighter.xyz/trading/trading-fees", "Plus: 0.4 bp maker, 1 bp taker, 300 ms taker latency"),
    ("lighter_advanced", "perp", "Advanced (formerly Premium), 0 LIT", 2.8, 0.4, 140,
     "LIT staking 2.5-30% off (500k LIT: 1.96 / 0.28)", "", "", "1 h", "", "yes", "page",
     "https://docs.lighter.xyz/trading/trading-fees", "taker latency 140 ms at every staking tier"),
    ("aster", "perp", "VIP0, crypto general", 4.0, 0.0, 0, "pay fees in ASTER: 5% off (snippet)",
     "Group B pairs: taker 10 bp; RWA perps: taker 1.25 bp, maker 0 (from 2026-09-07)", "", "per contract (not read)",
     "BTC 0.001 BTC (exchangeInfo LOT_SIZE)", "unverified", "page",
     "https://docs.asterdexcorp.com/product/aster-perpetual-pro/fees-and-specs/fees",
     "docs.asterdex.com redirects to docs.asterdexcorp.com; 'All maker fees are 0 bps'"),
    ("paradex", "perp", "Retail orders", 0.0, 0.0, 0, "", "'Retail trading stays at 0 fees across Perps, Spot, and "
     "Options'", "none stated", "8 h period (api funding_period_hours 8)", "$10 notional (api min_notional)",
     "unverified", "page", "https://docs.paradex.trade/trading/trading-fees",
     "Retail orders get speed bumps and lower rate limits (docs.paradex.trade/trading/trader-profiles; the delay is "
     "not stated there); the BTC book was 35 bp half-spread wide at 00:30 UTC"),
    ("paradex_pro", "perp", "Pro 0", 4.5, 0.5, 0, "stake DIME up to 30%, pay in DIME 40%, FastFills 30% (floor 1.75)",
     "", "", "8 h period", "$10", "unverified", "page", "https://docs.paradex.trade/trading/trading-fees", ""),
    ("dydx", "perp", "tier 1", 5.0, 1.0, 0, "", "BTC and SOL fee-free holidays voted by governance (dydx.xyz blog); "
     "end date not read", "not read", "1 h", "per market", "yes", "track_a", "https://docs.dydx.xyz/",
     "www.dydx.xyz/vip is a script shell to web_fetch; 20 markets ACTIVE on 2026-12-22 (books)"),
    ("deribit", "perp", "non-VIP, USDC linear perps", 3.5, 1.5, 0, "",
     "0 bp maker on USDC linear daily options 2026-11-05 .. 2027-01-31", "2027-01-31", "continuous (8 h index)",
     "BTC 0.0001 BTC", "yes", "api", "https://www.deribit.com/api/v2/public/get_instruments?currency=USDC&kind=future",
     "taker_commission/maker_commission; support.deribit.com fee page answers 403; promotion from "
     "insights.deribit.com/exchange-updates/0-bps-maker-fees-on-linear-daily-options/ (snippet)"),
    ("bitfinex", "perp", "all users (F0 perps and spot)", 0.0, 0.0, 0, "", "zero maker and taker fees", "none stated",
     "8 h", "per pair", "unverified", "page", "https://www.bitfinex.com/fees/",
     "'Derivatives Trades Maker fees Zero Taker Fees Zero'"),
    ("coinbase_spot", "spot", "Advanced, lowest tier", 60.0, 40.0, 0, "", "", "", "-", "", "yes", "snippet",
     "https://help.coinbase.com/en/coinbase/trading-and-funding/advanced-trade/advanced-trade-fees",
     "help.coinbase.com answers 403; 0.40% / 0.60% from mexc.com's comparison table (April 2026) and Coinbase "
     "Exchange's 'taker ... between 0.04% and 0.60%'; verify"),
    ("coinbase_cde", "future", "Coinbase Derivatives (US, via CFM)", math.nan, math.nan, 0, "",
     "", "", "1 h on perp-style contracts (api funding_interval 3600s)", "1 contract (nano BTC 0.01 BTC)", "no",
     "snippet", "https://help.coinbase.com/en/coinbase/derivatives/derivatives-fees",
     "per-contract fees, 'There are no volume tiers'; page answers 403; US customers only"),
    ("coinbase_intl", "perp", "Coinbase International (INTX)", 3.0, 0.0, 0, "",
     "'For a limited time, enjoy 0.0% maker and 0.0% taker fees ... in eligible markets'", "not stated", "1 h", "",
     "unverified", "snippet", "https://www.coinbase.com/en-sg/advanced-trade/perpetuals",
     "api.international.coinbase.com redirects to deribit.com on 2026-12-22; Deribit says INTX perps are being "
     "consolidated into Deribit (insights.deribit.com new-fee-schedule); 0 / 3 bp is the 2023 launch rate; "
     "unreachable for books here"),
    ("bybit", "perp", "VIP0", 5.5, 2.0, 0, "", "", "", "8 h", "", "no", "snippet",
     "https://www.bybit.com/en/help-center/article/Futures-Contracts-Fees-Explained",
     "'0.055% | 0.02%'; api.bybit.com answers 403 to this host"),
)
# venue of a fee row -> venue name in the book snapshots
BOOK_VENUE = {"binance": "binance", "binance_spot": "binance_spot", "okx": "okx", "okx_spot": "okx_spot",
              "okx_xperp": "okx_xperp", "bitget": "bitget", "gate": "gate", "kucoin": "kucoin", "mexc": "mexc",
              "mexc_api": "mexc", "kraken": "kraken", "kraken_spot": "kraken_spot", "hyperliquid": "hyperliquid",
              "hyperliquid_hip3": "hyperliquid", "hyperliquid_hip3_growth": "hyperliquid", "lighter": "lighter",
              "lighter_plus": "lighter", "lighter_advanced": "lighter", "aster": "aster", "paradex": "paradex",
              "paradex_pro": "paradex", "dydx": "dydx", "deribit": "deribit", "bitfinex": "bitfinex",
              "coinbase_spot": "coinbase_spot"}


def fees():
    import pandas as pd
    return pd.DataFrame(FEES, columns=FEE_COLS).assign(read=READ)


# ---------------------------------------------------------------- cost arithmetic (bp of notional)

def side_bp(role, taker_bp, maker_bp, walk_bp=0.0, late_bp=0.0):
    """Cost of one side. taker: fee + walk (mid to average fill, holds the half-spread) + late (move of the mid over a
    taker delay). maker: the maker fee alone (negative = rebate); spread earned and adverse selection are both left
    out (see the module note)."""
    if role == "taker":
        return taker_bp + walk_bp + late_bp
    if role == "maker":
        return maker_bp
    raise ValueError(role)


def round_trip_bp(route, taker_bp, maker_bp, walk_buy_bp, walk_sell_bp, late_bp=0.0):
    """Cost of one round trip (open + close) for a route: 'TT' taker both sides; 'MT' maker in, taker out (the taker
    side walks the sell book); 'MM' maker both sides."""
    if route == "TT":
        return side_bp("taker", taker_bp, maker_bp, walk_buy_bp, late_bp) + side_bp("taker", taker_bp, maker_bp,
                                                                                   walk_sell_bp, late_bp)
    if route == "MT":
        return side_bp("maker", taker_bp, maker_bp) + side_bp("taker", taker_bp, maker_bp, walk_sell_bp, late_bp)
    if route == "MM":
        return 2 * side_bp("maker", taker_bp, maker_bp)
    raise ValueError(route)


def per_day_bp(round_trip, hold_days):
    """Gross edge per day needed to pay one round trip per holding period of `hold_days` days."""
    if hold_days <= 0:
        raise ValueError(hold_days)
    return round_trip / hold_days


def net_at(gross, cost, mult=1.0):
    """Net at a cost multiple: gross - mult x cost (both in the same unit, e.g. bp a trade or bp a day)."""
    return gross - mult * cost


def implied_gross_cost(net_1x, net_2x):
    """(gross, cost) from net at 1x and 2x cost: net_k = gross - k x cost, so cost = net_1x - net_2x and
    gross = 2 x net_1x - net_2x."""
    return 2 * net_1x - net_2x, net_1x - net_2x


def rescreen_cell(gross, cost, lane_rt_bp, route_rt_bp):
    """A gross result re-costed on another route. The lane charged `cost` (bp a day, or a trade) for round trips it
    priced at `lane_rt_bp` each; the same turnover on a route costing `route_rt_bp` a round trip costs
    cost x route_rt_bp / lane_rt_bp. Returns {cost_new, net_1x, net_2x, net_3x, clears} (clears: gross > cost_new)."""
    if not (lane_rt_bp > 0):
        raise ValueError(lane_rt_bp)
    c = cost * route_rt_bp / lane_rt_bp
    return {"cost_new": c, "net_1x": net_at(gross, c, 1), "net_2x": net_at(gross, c, 2), "net_3x": net_at(gross, c, 3),
            "clears": bool(gross > c)}


# ---------------------------------------------------------------- measured books and drift

def load_books(root):
    import pandas as pd
    root = Path(root)
    fs = sorted((root / "books").glob("*.parquet")) + sorted((root / "binance_ws").glob("*_books.parquet"))
    df = pd.concat([pd.read_parquet(f).assign(snapshot=f.stem) for f in fs], ignore_index=True)
    df["base"] = df["base"].astype(str).str.upper()
    df = df[~df["base"].isin(STABLE)]
    for n in SIZES:
        k = f"{n // 1000}k"
        df[f"walk_{k}_bp"] = (df[f"buy_{k}_bp"] + df[f"sell_{k}_bp"]) / 2
    return df


def book_tiers(books):
    """Per venue and liquidity tier (BTC, ETH, top10, top50 by the venue's own volume rank, stablecoins out): the
    median over snapshots per contract, then the median over the tier's contracts, of the half-spread and the walk per
    side at each size, and the share of contracts whose shown book covers the size."""
    import pandas as pd
    walk = [f"walk_{n // 1000}k_bp" for n in SIZES]
    per = books.groupby(["venue", "symbol", "base"], as_index=False).agg(
        rank=("rank", "median"), half_spread_bp=("half_spread_bp", "median"), snapshots=("snapshot", "nunique"),
        vol24_usd=("vol24_usd", "median"), **{w: (w, "median") for w in walk})
    per["vrank"] = per.groupby("venue")["vol24_usd"].rank(ascending=False, method="first")
    rows = []
    for v, g in per.groupby("venue"):
        tiers = {"BTC": g[g.base.isin(["BTC", "XBT"])].nsmallest(1, "vrank"),
                 "ETH": g[g.base == "ETH"].nsmallest(1, "vrank"),
                 "top10": g.nsmallest(10, "vrank"), "top50": g.nsmallest(50, "vrank")}
        for t, x in tiers.items():
            if x.empty:
                continue
            r = {"venue": v, "tier": t, "contracts": len(x), "snapshots": int(x.snapshots.max()),
                 "half_spread_bp": float(x.half_spread_bp.median())}
            for w in walk:
                r[w] = float(x[w].median()) if x[w].notna().any() else math.nan
                r[w.replace("walk", "covered")] = float(x[w].notna().mean())
            rows.append(r)
    return pd.DataFrame(rows), per


def drift_table(root, top=None):
    """Median |move of the mid| over 1 s and 5 s (bp) per venue, from the 1 Hz bulk-ticker polls, over each venue's
    top-50 contracts (`top`: {venue: set of symbols}); share of 1 s steps with any change. Polls land about 1 s apart,
    so the 1 s figure is the move between consecutive polls."""
    import pandas as pd
    out = []
    for f in sorted((Path(root) / "drift").glob("*.parquet")):
        d = pd.read_parquet(f)
        d = d[(d.bid > 0) & (d.ask > 0) & (d.ask >= d.bid)]
        d["mid"] = (d.bid + d.ask) / 2
        for (v, s), g in d.groupby(["venue", "symbol"]):
            if top is not None and s not in top.get(v, ()):
                continue
            g = g.sort_values("t_ms")
            lm = np.log(g["mid"].to_numpy())
            if len(lm) < 10:
                continue
            d1 = np.abs(np.diff(lm)) * 1e4
            d5 = np.abs(lm[5:] - lm[:-5]) * 1e4
            out.append({"run": f.stem, "venue": v, "symbol": s, "n": len(lm), "move_1s_bp": float(np.median(d1)),
                        "move_5s_bp": float(np.median(d5)), "mean_1s_bp": float(d1.mean()),
                        "mean_5s_bp": float(d5.mean()), "changed_1s": float((d1 > 0).mean())})
    per = pd.DataFrame(out)
    if per.empty:
        return per, per
    ven = per.groupby("venue", as_index=False).agg(contracts=("symbol", "nunique"), move_1s_bp=("move_1s_bp", "median"),
                                                   move_5s_bp=("move_5s_bp", "median"),
                                                   mean_1s_bp=("mean_1s_bp", "median"),
                                                   mean_5s_bp=("mean_5s_bp", "median"),
                                                   changed_1s=("changed_1s", "median"))
    return ven, per


def binance_drift(root, horizons_ms=(300, 1000, 5000)):
    """Median |move of the mid| over each horizon from Binance USD-M bookTicker events (exchange time E, last quote
    at or before t and at or before t + h, on a 100 ms grid), per symbol, then the median over symbols."""
    import pandas as pd
    rows = []
    for f in sorted((Path(root) / "binance_ws").glob("*_bbo.parquet")):
        d = pd.read_parquet(f).dropna(subset=["E"])
        d = d[(d.bid > 0) & (d.ask >= d.bid)]
        for s, g in d.groupby("symbol"):
            g = g.sort_values("E")
            t = g["E"].to_numpy(np.int64)
            lm = np.log(((g.bid + g.ask) / 2).to_numpy())
            grid = np.arange(t[0], t[-1] - max(horizons_ms), 100)
            if len(grid) < 50:
                continue
            i0 = np.searchsorted(t, grid, side="right") - 1
            r = {"run": f.stem, "symbol": s, "events": len(t)}
            for h in horizons_ms:
                i1 = np.searchsorted(t, grid + h, side="right") - 1
                r[f"move_{h}ms_bp"] = float(np.median(np.abs(lm[i1] - lm[i0])) * 1e4)
                r[f"mean_{h}ms_bp"] = float(np.mean(np.abs(lm[i1] - lm[i0])) * 1e4)
            rows.append(r)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- routes and break-even

def routes(tiers, late=None, size="10k"):
    """One row per fee row (venue, account), tier and route at `size`: round-trip cost in bp (fees + walk), the late
    variant for accounts with a taker delay, and the gross a day needed for each holding period."""
    import pandas as pd
    f = fees()
    late = late or {}
    rows = []
    for _, fr in f.iterrows():
        bv = BOOK_VENUE.get(fr.venue)
        if bv is None or not np.isfinite(fr.taker_bp):
            continue
        for _, t in tiers[tiers.venue == bv].iterrows():
            if fr.venue == "hyperliquid_hip3_growth":
                continue                      # growth mode is for non-crypto markets; tiers here are crypto
            w = t[f"walk_{size}_bp"]
            lb = late.get((fr.latency_ms, t.tier), 0.0) if fr.latency_ms else 0.0
            for r in ("TT", "MT", "MM"):
                rt = round_trip_bp(r, fr.taker_bp, fr.maker_bp, w, w)
                rt_late = round_trip_bp(r, fr.taker_bp, fr.maker_bp, w, w, lb)
                row = {"venue": fr.venue, "book": bv, "product": fr["product"], "account": fr.account, "eea": fr.eea,
                       "how": fr.how, "tier": t.tier, "route": r, "size": size, "half_spread_bp": t.half_spread_bp,
                       "walk_bp": w, "taker_bp": fr.taker_bp, "maker_bp": fr.maker_bp, "latency_ms": fr.latency_ms,
                       "late_bp_side": lb, "rt_bp": rt, "rt_late_bp": rt_late,
                       "zero_fee": bool(fr.taker_bp == 0 and fr.maker_bp == 0)}
                for h, dd in HOLDS_D.items():
                    row[f"need_{h}_bp_day"] = per_day_bp(rt_late, dd)
                rows.append(row)
    return pd.DataFrame(rows)


def cheapest(rt, eea_only=False, route=None):
    """Cheapest round trip per product and tier (late variant, NaN walks dropped)."""
    x = rt.dropna(subset=["rt_late_bp"])
    if eea_only:
        x = x[x.eea == "yes"]
    if route:
        x = x[x.route == route]
    return x.loc[x.groupby(["product", "tier"])["rt_late_bp"].idxmin()].sort_values(["product", "tier"])


def build(root, out=None):
    """Every table of the cost map from the snapshots under `root` (data/cost_map_20261222); writes CSVs to
    <root>/summary unless out is False. Returns {name: DataFrame}."""
    import pandas as pd
    root = Path(root)
    books = load_books(root)
    tiers, per = book_tiers(books)
    top = {v: set(g.nsmallest(50, "vrank").symbol) for v, g in per.groupby("venue")}
    drift_v, drift_s = drift_table(root, top)
    bn = binance_drift(root)
    bases = per[["venue", "symbol", "base", "vrank"]]
    late = {}
    if not bn.empty:
        bnb = bn.merge(bases[bases.venue == "binance"], on="symbol", how="left")
        for t, sel in (("BTC", bnb.base == "BTC"), ("ETH", bnb.base == "ETH"), ("top10", bnb.vrank <= 10),
                       ("top50", bnb.vrank <= 50)):
            for ms in (140, 300):
                v = bnb.loc[sel, "mean_300ms_bp"]           # 140 ms is charged the 300 ms move (an upper bound)
                late[(ms, t)] = float(v.median()) if len(v) else 0.0
    rt = routes(tiers, late)
    res = {"tiers": tiers, "per_contract": per, "drift": drift_v, "drift_contract": drift_s, "binance_drift": bn,
           "routes": rt, "cheapest_any": cheapest(rt), "cheapest_eea": cheapest(rt, eea_only=True),
           "cheapest_any_TT": cheapest(rt, route="TT"), "cheapest_eea_TT": cheapest(rt, eea_only=True, route="TT"),
           "fees": fees()}
    if out is not False:
        d = Path(out or root / "summary")
        d.mkdir(parents=True, exist_ok=True)
        for k, v in res.items():
            v.to_csv(d / f"{k}.csv", index=False)
        (d / "late_bp.json").write_text(json.dumps({f"{k[0]}ms_{k[1]}": v for k, v in late.items()}, indent=1))
    return res
