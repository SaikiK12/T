"""Venue funding formulas as pure functions, read from each venue's own documentation (FUNDMATH, 2026-12-22).

Every function returns the rate a venue settles, as a fraction of notional, with the venue's sign convention: a
positive rate means longs pay shorts on every venue here. Premiums are fractions of the index or oracle price
(0.0001 = 1 bp). "8h basis" means the number is quoted per 8 hours, as most venues define their clamp.

Sources (fetched 2026-12-22 with web_fetch unless marked "snippet": the page refused the fetch or rendered only with
JavaScript, and the text was read from the search engine's copy of the official page):
- Hyperliquid main dex and HIP-3: https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding and
  .../for-developers/api/hip-3-deployer-actions (SetFundingMultipliers, SetFundingInterestRates, SetFundingClamps,
  SetFundingPremiumFormulas).
- Kraken Derivatives (multi-collateral PF_ perps):
  https://support.kraken.com/articles/4844359082772-linear-multi-collateral-derivatives-contract-specifications
  (the old support.kraken.com/hc/... methodology URL is gone; this spec page now carries the method). The cap history
  (+-0.25%/h until 2026-06-02, +-0.5%/h after) is measured in docs/reviews/kraken_funding_check_20261208.md.
- Binance USD-M (snippet: binance.com renders by JavaScript): announcement 2025-09-18
  https://www.binance.com/en/support/announcement/detail/c00588a7e8504b3eb28d02a2da00530b, FAQ 360033525031 (updated
  2026-03-06), TradFi form https://www.binance.com/en/support/announcement/detail/eb3a382337604e8da580a5fe537d5703.
- OKX: https://www.okx.com/help/iv-introduction-to-perpetual-swap-funding-fee (updated 2026-10-28).
- Bybit: https://announcements.bybit.com/en/article/update-to-funding-rate-calculation-formula-for-perpetual-
  contracts--art9f3b40f8766e/ (rollout 2026-11-24 .. 12-01); help article What-is-funding-rate-and-predicted-rate
  (snippet).
- Bitget: https://www.bitget.com/support/articles/12560603817108.
- Gate (snippet, HTTP 403): https://www.gate.com/help/futures/futures-logic/27569.
- KuCoin: https://www.kucoin.com/announcement/en-revision-of-the-funding-rate-formula-for-kucoin-perpetual-futures-
  2026-07-24; the older mid-price form from https://www.kucoin.com/support/24174403087769 (snippet).
- MEXC: https://www.mexc.com/support/article/mexc-futures-funding-rate-305432020820705280 gives the payment rule only
  (position value at fair price x rate, 8 h default). No formula is published there; `mexc_rate` is NOT a venue
  formula, only the Binance form the panel's pins are consistent with (see the review).
- Lighter: https://docs.lighter.xyz/trading/funding.md.
- dYdX v4: https://docs.dydx.xyz/concepts/trading/funding.
- Deribit: https://insights.deribit.com/education/perpetual-swap-funding/ (support.deribit.com returned 403; its
  Funding Specifications page, snippet, adds per-instrument Maximum_Cap / Minimum_Cap).
- Aster: https://docs.asterdexcorp.com/trading/perpetuals/fees-and-specs/funding-rate.
- Paradex: https://docs.paradex.trade/risk/funding-mechanism.
- Bitfinex: https://blog.bitfinex.com/products/the-bitfinex-playbook-know-what-a-position-costs-before-you-hold-it/
  (official blog; the support article was not found).

Nothing here does I/O. Known-answer tests: tests/test_funding_math.py.
"""
from __future__ import annotations

from typing import Iterable, Sequence

BP = 1e-4
I8 = 0.0001          # the common interest term, 0.01% per 8 h (3 bp a day)
DAMPER = 0.0005      # the common inner clamp, +-0.05% per 8 h


def clamp(x: float, lo: float, hi: float) -> float:
    """max(lo, min(hi, x)); the bounds may be given in either order (venues write clamp(x, 0.05%, -0.05%))."""
    if lo > hi:
        lo, hi = hi, lo
    return max(lo, min(hi, x))


# ---------------------------------------------------------------- premium building blocks
def impact_spread_premium(impact_bid: float, impact_ask: float, index: float) -> float:
    """[max(0, impact bid - index) - max(0, index - impact ask)] / index. Zero while the index sits inside the impact
    spread. Binance, OKX, Bybit, Bitget, Gate, KuCoin (new), Aster, Hyperliquid main dex, Lighter, dYdX, Paradex."""
    return (max(0.0, impact_bid - index) - max(0.0, index - impact_ask)) / index


def impact_mid_premium(impact_bid: float, impact_ask: float, index: float) -> float:
    """(impact bid + impact ask) / 2 / index - 1. Kraken (impact mid), HIP-3 formula "m" (the HIP-3 default)."""
    return 0.5 * (impact_bid + impact_ask) / index - 1.0


def weighted_average_premium(premiums: Sequence[float]) -> float:
    """(1*P1 + 2*P2 + ... + n*Pn) / (1 + 2 + ... + n): Binance, OKX, Bybit, Bitget, Gate, Aster (interval > 1 h)."""
    n = len(premiums)
    if n == 0:
        raise ValueError("no premium samples")
    return sum((i + 1) * p for i, p in enumerate(premiums)) / (n * (n + 1) / 2)


def mean_premium(premiums: Sequence[float]) -> float:
    """Simple average: Hyperliquid (5 s samples over the hour), Lighter and dYdX (60 one-minute samples), Aster 1 h."""
    if not premiums:
        raise ValueError("no premium samples")
    return sum(premiums) / len(premiums)


def kraken_average_premium(premiums: Sequence[float]) -> float:
    """Kraken: the average of the middle 30 of the 60 minutely premiums (a 25% trimmed mean)."""
    p = sorted(premiums)
    n = len(p)
    if n == 0:
        raise ValueError("no premium samples")
    k = n // 4
    mid = p[k:n - k] if n - 2 * k > 0 else p
    return sum(mid) / len(mid)


def floor_band(p8: float, interest_8h: float = I8, damper: float = DAMPER) -> float:
    """The common 8 h core: P + clamp(I - P, -damper, +damper). Equal to I while I - damper <= P <= I + damper."""
    return p8 + clamp(interest_8h - p8, -damper, damper)


def dead_band(p8: float, band: float) -> float:
    """max(band, P) + min(-band, P): zero inside +-band, P -/+ band outside (Deribit 0.025%, Bitfinex 0.05%)."""
    return max(band, p8) + min(-band, p8)


# ---------------------------------------------------------------- venues
HL_DAMPER_SWITCH_MS = 1702335600000   # 2023-12-11 23:00 UTC: first BTC hour that fits +-0.05% (measured, see tests)


def hyperliquid_damper(t_ms: int) -> float:
    """The main dex's inner clamp at a settlement time. Not in the docs: the venue's own fundingHistory (premium and
    rate side by side) fits +-0.03% on every hour before 2023-12-11 23:00 UTC and +-0.05% from then on."""
    return 0.0003 if t_ms < HL_DAMPER_SWITCH_MS else DAMPER


def hyperliquid_rate(avg_premium: float, interest_8h: float = I8, cap_h: float = 0.005,
                     damper: float = DAMPER) -> float:
    """Hourly rate on the main dex: clamp([P + clamp(I - P, +-0.05%)] / 8, +-0.5%/h). P is the hour's average of 5 s
    impact-spread premiums against the oracle. Paid hourly on oracle notional (size x oracle x rate), not mark.
    Pass damper=hyperliquid_damper(t) for hours before 2023-12-11 23:00 UTC."""
    return clamp(floor_band(avg_premium, interest_8h, damper) / 8.0, -cap_h, cap_h)


def hip3_rate(avg_premium: float, interest_8h: float, multiplier: float = 1.0, clamp_8h: float = 0.0003,
              cap_h: float = 0.005) -> float:
    """HIP-3 dex, hourly: deployer-set multiplier in [0, 10], 8 h interest in [-1%, 1%], 8 h clamp in [0, 1%]
    (default 0.0003), premium formula "m" (impact mid, default) or "s" (impact spread) chosen per asset. The docs say
    the multiplier "scales the funding rate"; applying it to the whole 8 h core before /8 and the cap is my reading.
    The interest default is not documented, so it is a required argument."""
    if not 0.0 <= multiplier <= 10.0:
        raise ValueError("HIP-3 multipliers lie in [0, 10]")
    return clamp(multiplier * floor_band(avg_premium, interest_8h, clamp_8h) / 8.0, -cap_h, cap_h)


def kraken_rate(avg_premium: float, cap_h: float = 0.005) -> float:
    """Kraken relative rate per hour: average premium (impact mid vs the real-time index, mid 30 of 60 minutely values)
    / 8, capped at +-0.5%/h (+-0.25%/h before 2026-06-02; some contracts wider). No interest term, no dead band. The
    rate set over hour H applies to hour H+1."""
    return clamp(avg_premium / 8.0, -cap_h, cap_h)


def kraken_absolute_rate(relative_rate: float, index_at_calc: float) -> float:
    """USD per contract per hour: relative rate x spot index at the time the rate is calculated."""
    return relative_rate * index_at_calc


def kraken_payout(contracts: float, absolute_rate: float, hours_held: float) -> float:
    """Funding a long pays (positive) or receives (negative): contracts x absolute rate x time held (continuous)."""
    return contracts * absolute_rate * hours_held


def binance_rate(avg_premium: float, interval_h: float = 8.0, daily_interest: float = 0.0003,
                 cap: float | None = None, floor: float | None = None, tradfi_scaled: bool = False) -> float:
    """Binance USD-M rate per settlement. Since 2025-09-18: P + clamp(I_N - P, +-0.05%), I_N = 0.03%/day x N/24
    (0 for BNBUSDT and ETHBTC), then the contract's cap/floor. The TradFi form (INTC/HOOD, 2026-02-03) divides the
    whole 8 h core by 8/N instead. For N = 8 both forms are the classic P + clamp(0.01% - P, +-0.05%)."""
    if tradfi_scaled:
        f = floor_band(avg_premium, daily_interest / 3.0, DAMPER) / (8.0 / interval_h)
    else:
        f = floor_band(avg_premium, daily_interest * interval_h / 24.0, DAMPER)
    if cap is not None:
        f = min(f, cap)
    if floor is not None:
        f = max(f, floor)
    return f


def scaled_floor_rate(avg_premium: float, interval_h: float = 8.0, interest_8h: float = I8,
                      cap: float | None = None, floor: float | None = None) -> float:
    """clamp([P + clamp(I - P, +-0.05%)] / (8/N), floor, cap): OKX (updated 2026-10-28), Bitget, KuCoin (all contracts
    from 2026-07-24), Bybit (rollout 2026-11-24 .. 12-01), Aster. I = 0.01% per 8 h on each."""
    f = floor_band(avg_premium, interest_8h, DAMPER) / (8.0 / interval_h)
    if cap is not None:
        f = min(f, cap)
    if floor is not None:
        f = max(f, floor)
    return f


okx_rate = scaled_floor_rate
bitget_rate = scaled_floor_rate
kucoin_rate = scaled_floor_rate
aster_rate = scaled_floor_rate
bybit_rate = scaled_floor_rate


def bybit_rate_legacy(avg_premium: float, interest_n: float = I8, cap: float | None = None,
                      floor: float | None = None) -> float:
    """Bybit before the 2026-11-24 rollout: P + clamp(I - P, +-0.05%) on N-hour TWAPs, not rescaled to the interval."""
    f = floor_band(avg_premium, interest_n, DAMPER)
    if cap is not None:
        f = min(f, cap)
    if floor is not None:
        f = max(f, floor)
    return f


def kucoin_rate_legacy(ma_mid_premium: float, interest: float = I8, cap: float | None = None,
                       floor: float | None = None) -> float:
    """KuCoin's older form: clamp(MA[((best bid + best ask)/2 - index)/index + interest], floor, cap). A mid-price
    premium plus the interest, with no dead band, so it moves with the premium around 0.01%."""
    f = ma_mid_premium + interest
    if cap is not None:
        f = min(f, cap)
    if floor is not None:
        f = max(f, floor)
    return f


def gate_rate(avg_premium: float, interval_h: float = 8.0, cap: float | None = None) -> float:
    """Gate (snippet): P + clamp(0.01% - P, +-0.05%) with the 1..n weighted minute average. The interval scaling of
    the interest (0.03%/day x N/24) is taken from Gate's perp-DEX page, not confirmed on the CEX page."""
    f = floor_band(avg_premium, 0.0003 * interval_h / 24.0, DAMPER)
    return f if cap is None else clamp(f, -cap, cap)


def mexc_rate(avg_premium: float, interval_h: float = 8.0) -> float:
    """NOT documented by MEXC. The Binance form, kept only so the panel's MEXC pins can be compared with it."""
    return floor_band(avg_premium, 0.0003 * interval_h / 24.0, DAMPER)


def lighter_rate(avg_premium: float, interest_8h: float = I8, multiplier: float = 1.0, small_clamp: float = DAMPER,
                 big_clamp: float = 0.04) -> float:
    """Lighter, hourly: premium x FPM (1 crypto, 1/2 RWA, 1/100 pre-IPO); scp = premium + clamp(I - premium,
    +-small clamp x FPM); rate = clamp(scp, +-4%) / 8. Paid as -position x index x rate (index notional)."""
    p = avg_premium * multiplier
    s = small_clamp * multiplier
    return clamp(p + clamp(interest_8h - p, -s, s), -big_clamp, big_clamp) / 8.0


def lighter_paid_rate(rate_h: float, tick: float = 1e-6) -> float:
    """Lighter publishes and pays the hourly rate on a 1e-6 grid (0.0001%): the floor 1.25e-5 is paid as 1.2e-5
    (API `value` / BTC index = 1.2013e-5 on 2026-06-01 03:00 UTC, FUNDMATH). Truncation toward zero is assumed; the
    one floor observation cannot tell it from round-half-even."""
    n = int(abs(rate_h) / tick + 1e-9)
    return (n * tick) if rate_h >= 0 else -(n * tick)


def dydx_rate(avg_premium: float, interest_h: float = 0.0, imf: float = 0.05, mmf: float = 0.03) -> float:
    """dYdX v4, hourly: premium/8 + interest, no dead band. Interest 0 on cross markets, 0.125 bp/h on isolated
    markets (governance vote 220). The 8 h cap is 600% x (IMF - MMF), so the hourly cap is 75% x (IMF - MMF)."""
    cap_h = 6.0 * (imf - mmf) / 8.0
    return clamp(avg_premium / 8.0 + interest_h, -cap_h, cap_h)


def deribit_rate_8h(premium_rate: float, cap_8h: float = 0.005) -> float:
    """Deribit, 8 h basis, computed continuously: max(0.025%, PR) + min(-0.025%, PR), PR = (mark - index) / index,
    capped (BTC +-0.5%, ETH +-1%, per instrument otherwise). No interest term. Payment = rate x size x dt / 8 h."""
    return clamp(dead_band(premium_rate, 0.00025), -cap_8h, cap_8h)


def bitfinex_rate_8h(avg_gap: float) -> float:
    """Bitfinex, every 8 h: zero while the average perp-spot gap is within +-0.05%, otherwise the gap minus 0.05%
    toward zero. No interest term. Official example: a 0.06% gap gives 0.01%."""
    return dead_band(avg_gap, 0.0005)


def paradex_raw_rate_8h(premium_rate: float, multiplier: float = 1.0, max_rate: float = 0.02) -> float:
    """Paradex raw rate, 8 h basis: clip(mult x (PR + clip(0.01% - PR, +-0.05%)), +-max). PR is a weighted median of
    six venues' impact premiums over spot. The published rate is an EWMA of this (half-life 30 min); funding accrues
    every second through a funding index."""
    return clamp(multiplier * floor_band(premium_rate, I8, DAMPER), -max_rate, max_rate)


def paradex_ewma(prev_rate: float, raw_rate: float, dt_s: float = 1.0, half_life_s: float = 1800.0) -> float:
    """One EWMA step of Paradex's published rate: alpha = 1 - 2^(-dt/H)."""
    a = 1.0 - 2.0 ** (-dt_s / half_life_s)
    return (1.0 - a) * prev_rate + a * raw_rate


# ---------------------------------------------------------------- design gaps
# Funding a venue settles per day at a premium p8 (8 h basis), as a fraction of notional, with its default terms.
def daily_rate(venue: str, p8: float) -> float:
    """The venue's funding per day at a constant premium p8 (8 h basis), default contract terms."""
    v = venue.lower()
    if v in ("binance", "gate", "mexc"):
        return 3.0 * floor_band(p8)
    if v in ("okx", "bybit", "bitget", "kucoin", "aster"):
        return 3.0 * floor_band(p8)
    if v in ("hyperliquid", "lighter"):
        return 24.0 * hyperliquid_rate(p8) if v == "hyperliquid" else 24.0 * lighter_rate(p8)
    if v == "paradex":
        return 3.0 * paradex_raw_rate_8h(p8)
    if v == "kraken":
        return 24.0 * kraken_rate(p8)
    if v == "dydx":
        return 24.0 * dydx_rate(p8)
    if v == "dydx_isolated":
        return 24.0 * dydx_rate(p8, interest_h=0.0000125)
    if v == "deribit":
        return 3.0 * deribit_rate_8h(p8)
    if v == "bitfinex":
        return 3.0 * bitfinex_rate_8h(p8)
    raise KeyError(venue)


INTEREST_VENUES = ("binance", "okx", "bybit", "bitget", "gate", "kucoin", "mexc", "aster", "hyperliquid", "lighter",
                   "paradex", "dydx_isolated")
ZERO_VENUES = ("kraken", "deribit", "bitfinex", "dydx")


def structural_gap(long_venue: str, short_venue: str) -> float:
    """Per day, per unit of notional on each leg: what a long on one venue and a short on the other collect when both
    premiums are zero. Positive when the short venue pays shorts an interest term the long venue does not charge."""
    return daily_rate(short_venue, 0.0) - daily_rate(long_venue, 0.0)


def gap_curve(long_venue: str, short_venue: str, premiums_8h: Iterable[float]) -> list[tuple[float, float]]:
    """The pair's daily differential when both legs see the same premium p8: [(p8, short - long), ...]."""
    return [(p, daily_rate(short_venue, p) - daily_rate(long_venue, p)) for p in premiums_8h]


def collateral_carry_bp(apy: float, collateral_share: float) -> float:
    """bp per day of the whole stake added by a yield on posted collateral: APY / 365 x the share of the stake posted
    in that asset. The yield accrues on the balance, so it does not grow with leverage; the funding does."""
    if not 0.0 <= collateral_share <= 1.0:
        raise ValueError("collateral share in [0, 1]")
    return apy / 365.0 * collateral_share / BP


def book_bp_per_day(fund_bp_1x: float, leverage: float, collateral_apys: Sequence[float]) -> float:
    """A two-leg carry book with half the stake on each venue: funding x leverage + the collateral yield on each half."""
    if leverage <= 0 or len(collateral_apys) != 2:
        raise ValueError("leverage > 0 and two collateral APYs (one per venue)")
    return fund_bp_1x * leverage + sum(collateral_carry_bp(y, 0.5) for y in collateral_apys)


def liq_move_with_haircut(leverage: float, haircut: float, mm: float) -> float:
    """Adverse move that liquidates a leg (linear, first order): (1 - haircut) / leverage - maintenance rate, where
    leverage is notional over the collateral's face value. The haircut shortens the distance; it does not cut the
    yield."""
    if leverage <= 0 or not 0.0 <= haircut < 1.0:
        raise ValueError("leverage > 0 and haircut in [0, 1)")
    return (1.0 - haircut) / leverage - mm


def annual_from_hourly(rate_h: float, compound: bool = False) -> float:
    """Hourly rate to a yearly rate: simple (x 8,760) or compounded."""
    return (1.0 + rate_h) ** 8760 - 1.0 if compound else rate_h * 8760.0
