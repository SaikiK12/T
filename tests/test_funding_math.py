"""Known-answer tests for lab/funding_math.py (FUNDMATH, 2026-12-22).

Three layers:
- hand-computed cases and the venues' own worked examples (units and signs);
- settled values the venues published, embedded here, reproduced from the venue's own inputs;
- every row of data/a_funding_kat_20261222 when that folder is present (it is gitignored; provenance in
  docs/provenance/a_funding_kat_20261222.json, fetch with scripts/fetch_funding_kat.py).
"""
import csv
import unittest
from collections import defaultdict
from pathlib import Path

from lab import funding_math as fm

KAT = Path(__file__).resolve().parent.parent / "data" / "a_funding_kat_20261222"
HAS_KAT = (KAT / "hl_funding.csv").exists()


class HandComputed(unittest.TestCase):
    def test_hyperliquid_doc_example(self):
        # Docs: impact bid 10,100, oracle 10,000 -> premium 1%, clamp(0.01% - 1%) = -0.05%, F = 0.95% per 8 h.
        p = fm.impact_spread_premium(10_100, 10_200, 10_000)
        self.assertAlmostEqual(p, 0.01, places=12)
        self.assertAlmostEqual(fm.floor_band(p), 0.0095, places=12)
        self.assertAlmostEqual(fm.hyperliquid_rate(p), 0.0095 / 8, places=12)
        # Long 10 BTC pays on oracle notional: 10 x 10,000 x 0.0095 / 8 an hour.
        self.assertAlmostEqual(10 * 10_000 * fm.hyperliquid_rate(p), 118.75, places=9)

    def test_hyperliquid_zero_premium_is_the_interest(self):
        r = fm.hyperliquid_rate(0.0)
        self.assertAlmostEqual(r, 0.0000125, places=15)
        self.assertAlmostEqual(r * 24 / fm.BP, 3.0, places=9)                      # 3 bp a day
        self.assertAlmostEqual(fm.annual_from_hourly(r), 0.1095, places=9)        # simple
        self.assertAlmostEqual(fm.annual_from_hourly(r, compound=True), 0.1157, places=4)  # the docs' "11.6% APR"
        self.assertAlmostEqual(fm.hyperliquid_rate(0.5), 0.005, places=12)        # 0.5%/h cap

    def test_impact_spread_dead_zone(self):
        self.assertEqual(fm.impact_spread_premium(99.9, 100.1, 100.0), 0.0)
        self.assertAlmostEqual(fm.impact_mid_premium(99.9, 100.3, 100.0), 0.001, places=12)
        self.assertAlmostEqual(fm.impact_spread_premium(99.0, 99.5, 100.0), -0.005, places=12)

    def test_hip3(self):
        # Interest 0 and the default 0.03% clamp: a 0.02% premium is pulled to zero, a 0.10% one to 0.07%.
        self.assertAlmostEqual(fm.hip3_rate(0.0002, interest_8h=0.0), 0.0, places=15)
        self.assertAlmostEqual(fm.hip3_rate(0.0010, interest_8h=0.0), 0.0007 / 8, places=15)
        self.assertAlmostEqual(fm.hip3_rate(0.0010, interest_8h=0.0, multiplier=2.0), 0.0014 / 8, places=15)
        with self.assertRaises(ValueError):
            fm.hip3_rate(0.0, interest_8h=0.0, multiplier=11)

    def test_kraken_doc_examples(self):
        # Spec page example 1: perp 37,100 vs index 37,000 for the hour.
        p = fm.kraken_average_premium([100 / 37_000] * 60)
        self.assertAlmostEqual(p * 100, 0.27027, places=5)
        r = fm.kraken_rate(p)
        self.assertAlmostEqual(r * 100, 0.03378375, places=7)
        self.assertAlmostEqual(2 * 37_000 * r, 25.0, places=1)                     # short 2 BTC is paid 25.0 USD
        # Example 2: 39,700 -> 7.297297% -> 0.912% an hour, capped at 0.5%.
        self.assertEqual(fm.kraken_rate(2_700 / 37_000), 0.005)
        # Example 3: relative 0.05%/h at index 37,000 -> 18.5 USD per unit an hour; 4 BTC short for half an hour.
        a = fm.kraken_absolute_rate(0.0005, 37_000)
        self.assertAlmostEqual(a, 18.5, places=9)
        self.assertAlmostEqual(fm.kraken_payout(4, a, 1.0), 74.0, places=9)
        self.assertAlmostEqual(fm.kraken_payout(4, a, 0.5), 37.0, places=9)        # the page books 36.99 (rounding)
        # Example 4: long 2 BTC at -0.04%/h earns 29.6 USD in the hour (a negative payout is a receipt).
        self.assertAlmostEqual(fm.kraken_payout(2, fm.kraken_absolute_rate(-0.0004, 37_000), 1.0), -29.6, places=9)
        self.assertEqual(fm.kraken_rate(0.0), 0.0)                                 # no interest term

    def test_kraken_trimmed_mean(self):
        xs = list(range(60))                 # middle 30 are 15..44
        self.assertAlmostEqual(fm.kraken_average_premium(xs), sum(range(15, 45)) / 30)
        xs[0] = -1e9                         # one outlier does not move it
        self.assertAlmostEqual(fm.kraken_average_premium(xs), sum(range(15, 45)) / 30)

    def test_binance_band_and_interval(self):
        self.assertAlmostEqual(fm.binance_rate(0.0), 0.0001, places=15)
        self.assertAlmostEqual(fm.binance_rate(0.0006), 0.0001, places=15)
        self.assertAlmostEqual(fm.binance_rate(-0.0004), 0.0001, places=15)
        self.assertAlmostEqual(fm.binance_rate(0.0010), 0.0005, places=15)
        self.assertAlmostEqual(fm.binance_rate(-0.0008), -0.0003, places=15)
        self.assertAlmostEqual(fm.binance_rate(0.0, interval_h=4), 0.00005, places=15)
        self.assertAlmostEqual(fm.binance_rate(0.0010, interval_h=4), 0.0005, places=15)          # not rescaled
        self.assertAlmostEqual(fm.binance_rate(0.0010, interval_h=4, tradfi_scaled=True), 0.00025, places=15)
        self.assertEqual(fm.binance_rate(0.05, cap=0.02), 0.02)
        self.assertAlmostEqual(fm.binance_rate(0.0, daily_interest=0.0), 0.0, places=15)         # BNBUSDT

    def test_weighted_average(self):
        self.assertAlmostEqual(fm.weighted_average_premium([1.0, 2.0, 3.0]), (1 + 4 + 9) / 6)
        self.assertAlmostEqual(fm.weighted_average_premium([0.001] * 480), 0.001)

    def test_okx_lighter_examples(self):
        # OKX page: 1 h cycle, average premium 0.10% -> (0.10% - 0.05%) / 8.  Lighter page: 0.1% -> 0.00625%.
        self.assertAlmostEqual(fm.okx_rate(0.001, interval_h=1), 0.0000625, places=15)
        self.assertAlmostEqual(fm.lighter_rate(0.001), 0.0000625, places=15)
        self.assertAlmostEqual(fm.lighter_rate(0.0), 0.0000125, places=15)
        self.assertAlmostEqual(fm.lighter_rate(0.0, interest_8h=0.0), 0.0, places=15)              # FX markets
        self.assertAlmostEqual(fm.okx_rate(0.0, interval_h=4), 0.00005, places=15)
        # Lighter pays on a 1e-6 grid: its API's payment per BTC (0.885474 USDC) over the BTC index (73,709) on
        # 2026-06-01 03:00 UTC is 1.2013e-5 at a published 0.0012%, not the documented 1.25e-5.
        self.assertAlmostEqual(fm.lighter_paid_rate(fm.lighter_rate(0.0)), 0.000012, places=15)
        self.assertAlmostEqual(0.885474 / 73_709.0, fm.lighter_paid_rate(fm.lighter_rate(0.0)), delta=2e-8)
        self.assertAlmostEqual(fm.lighter_paid_rate(-0.0000037), -0.000003, places=15)

    def test_paradex_example(self):
        raw = fm.paradex_raw_rate_8h(0.0008)
        self.assertAlmostEqual(raw, 0.0003, places=15)
        premium = raw * 60_000 / 1.0                                  # 18 USDC per BTC per 8 h
        self.assertAlmostEqual(premium, 18.0, places=9)
        d_index = premium * 60 / 28_800
        self.assertAlmostEqual(d_index, 0.0375, places=12)
        self.assertAlmostEqual(-0.5 * d_index * 1.0, -0.01875, places=12)
        self.assertAlmostEqual(fm.paradex_ewma(0.0, 1.0, dt_s=1800), 0.5, places=12)   # one half-life

    def test_bitfinex_deribit_dead_bands(self):
        self.assertAlmostEqual(fm.bitfinex_rate_8h(0.0006), 0.0001, places=15)        # blog example
        self.assertAlmostEqual(100_000 * fm.bitfinex_rate_8h(0.0006), 10.0, places=9)  # a $100,000 long pays $10
        self.assertEqual(fm.bitfinex_rate_8h(0.0004), 0.0)
        self.assertAlmostEqual(fm.bitfinex_rate_8h(-0.0009), -0.0004, places=15)
        self.assertEqual(fm.deribit_rate_8h(0.0002), 0.0)
        self.assertAlmostEqual(fm.deribit_rate_8h(0.0005), 0.00025, places=15)
        self.assertAlmostEqual(fm.deribit_rate_8h(-0.001), -0.00075, places=15)
        self.assertEqual(fm.deribit_rate_8h(0.02), 0.005)

    def test_dydx(self):
        self.assertAlmostEqual(fm.dydx_rate(0.0008), 0.0001, places=15)
        self.assertAlmostEqual(fm.dydx_rate(1.0), 6 * 0.02 / 8, places=15)            # BTC: 12% per 8 h cap
        self.assertAlmostEqual(fm.dydx_rate(0.0, interest_h=0.0000125), 0.0000125, places=15)

    def test_structural_gaps(self):
        self.assertAlmostEqual(fm.structural_gap("kraken", "hyperliquid") / fm.BP, 3.0, places=9)
        self.assertAlmostEqual(fm.structural_gap("deribit", "hyperliquid") / fm.BP, 3.0, places=9)
        self.assertAlmostEqual(fm.structural_gap("bitfinex", "binance") / fm.BP, 3.0, places=9)
        self.assertAlmostEqual(fm.structural_gap("dydx", "lighter") / fm.BP, 3.0, places=9)
        self.assertAlmostEqual(fm.structural_gap("binance", "hyperliquid"), 0.0, places=15)
        self.assertAlmostEqual(fm.structural_gap("kraken", "deribit"), 0.0, places=15)
        self.assertAlmostEqual(fm.structural_gap("hyperliquid", "kraken") / fm.BP, -3.0, places=9)

    def test_gap_curve_kraken_hl(self):
        got = dict(fm.gap_curve("kraken", "hyperliquid", [0.0, 0.0001, -0.0004, 0.0006, 0.002, -0.002]))
        self.assertAlmostEqual(got[0.0] / fm.BP, 3.0, places=9)
        self.assertAlmostEqual(got[0.0001], 0.0, places=15)
        self.assertAlmostEqual(got[-0.0004] / fm.BP, 15.0, places=9)
        self.assertAlmostEqual(got[0.0006] / fm.BP, -15.0, places=9)
        self.assertAlmostEqual(got[0.002] / fm.BP, -15.0, places=9)
        self.assertAlmostEqual(got[-0.002] / fm.BP, 15.0, places=9)

    def test_collateral_yield(self):
        self.assertAlmostEqual(fm.collateral_carry_bp(0.0365, 1.0), 1.0, places=12)
        self.assertAlmostEqual(fm.collateral_carry_bp(0.04, 0.5), 0.04 / 365 * 0.5 / fm.BP, places=12)
        self.assertAlmostEqual(fm.book_bp_per_day(3.66, 1.5, [0.0365, 0.0]), 3.66 * 1.5 + 0.5, places=12)
        self.assertAlmostEqual(fm.liq_move_with_haircut(1.0, 0.05, 0.05), 0.90, places=12)
        with self.assertRaises(ValueError):
            fm.collateral_carry_bp(0.04, 1.5)


# Hyperliquid fundingHistory rows (coin, time ms, fundingRate, premium), fetched 2026-12-22 from api.hyperliquid.xyz.
HL_ROWS = [
    ("BTC", 1710118800009, "0.0000125", "0.0005682795"),
    ("BTC", 1710028800093, "0.0001278995", "0.0015231962"),
    ("BTC", 1710921600022, "-0.000016868", "-0.0006349444"),
    ("BTC", 1710046800194, "0.0001287883", "0.0015303062"),
    ("kPEPE", 1710374400051, "0.0007814854", "0.006751883"),
    ("DOGE", 1760137200035, "-0.0012137345", "-0.0102098758"),
    ("BTC", 1698796800386, "0.0000504879", "0.0007039029"),      # 2023-11: the +-0.03% regime
    ("BTC", 1700136000128, "-0.0000091584", "-0.0003732672"),
    ("BTC", 1698897600069, "0.0000125", "0.0003687636"),
]

# Binance USD-M BTCUSDT settlements (time, published rate) and the 1..480-weighted mean of the 1 m premium-index
# kline OHLC average over the 8 h before (data.binance.vision). Binance does not publish its 5 s samples.
BN_ROWS = [
    ("2021-04-13T08", 0.00089928, 0.00139505), ("2021-04-13T16", 0.00122670, 0.00172297),
    ("2021-05-19T16", -0.00089697, -0.00135492), ("2021-05-20T00", 0.00010000, 0.00053133),
    ("2022-11-10T00", -0.00119172, -0.00168766), ("2024-03-11T16", 0.00066396, 0.00115986),
    ("2025-10-11T00", 0.00010000, -0.00030225), ("2026-06-01T16", 0.00010000, -0.00033076),
    ("2026-06-02T00", 0.00010000, -0.00038650),
]


class PublishedValues(unittest.TestCase):
    def test_hyperliquid_rows_exact(self):
        for coin, t, rate, prem in HL_ROWS:
            got = fm.hyperliquid_rate(float(prem), damper=fm.hyperliquid_damper(t))
            self.assertAlmostEqual(got, float(rate), delta=6e-11, msg=f"{coin} {t}")

    def test_hyperliquid_old_rows_fail_today_damper(self):
        # The documented +-0.05% does not reproduce 2023-11 out-of-band hours: the damper was +-0.03% then.
        coin, t, rate, prem = HL_ROWS[6]
        self.assertGreater(abs(fm.hyperliquid_rate(float(prem)) - float(rate)), 1e-5)

    def test_binance_in_band_exact_out_of_band_close(self):
        for when, rate, p in BN_ROWS:
            got = fm.binance_rate(p)
            in_band = -0.0004 + 5e-5 < p < 0.0006 - 5e-5
            if in_band:
                self.assertEqual(round(got, 8), rate, msg=when)
            else:
                self.assertLess(abs(got - rate), 5e-5, msg=when)                # within 0.5 bp per 8 h
                self.assertEqual(got > 0.0001, rate > 0.0001, msg=when)          # same side of the floor


@unittest.skipUnless(HAS_KAT, "data/a_funding_kat_20261222 not present (gitignored)")
class NewVenues(unittest.TestCase):
    """NEWVENUES (2026-12-22): each venue's worked examples, plus one settled rate from its own public history
    (fetched 2026-12-22 from the API named in the comment) reproduced by the formula."""

    def test_extended_doc_examples_and_published_rates(self):
        bp = 1e-4
        self.assertAlmostEqual(fm.extended_rate(0.0003), 0.0000125, places=15)     # +0.03% -> +0.00125%
        self.assertAlmostEqual(fm.extended_rate(0.0010), 0.0000625, places=15)     # +0.10% -> +0.00625%
        self.assertAlmostEqual(fm.extended_rate(-0.0008), -0.0000375, places=15)   # -0.08% -> -0.00375%
        rwa = dict(interest_8h=fm.EXTENDED_RWA_I8, scaling=fm.EXTENDED_RWA_SCALING, cap_h=0.01)
        self.assertAlmostEqual(fm.extended_rate(0.0010, **rwa), 0.00003125, places=15)  # docs: +0.003125%
        self.assertAlmostEqual(fm.extended_rate(0.0, **rwa), 0.0000021875, places=16)   # docs: "~0.00022%"
        self.assertAlmostEqual(fm.extended_rate(0.5), 0.0025)                            # BTC/ETH hourly cap 0.25%
        # published: BTC-USD prints and pays the neutral 0.00125% as 0.000013 (api/v1/info/BTC-USD/funding),
        # XAU-USD (RWA order book) as 0.000002 on 375 of 384 hours 2026-12-06..22 (api/v1/info/XAU-USD/funding)
        self.assertAlmostEqual(fm.published_round(fm.extended_rate(0.0)), 0.000013, places=15)
        self.assertAlmostEqual(fm.published_round(fm.extended_rate(0.0, **rwa)), 0.000002, places=15)
        self.assertAlmostEqual(-0.5 * 60_000 * 0.000013, -0.39)                 # docs: long 0.5 BTC pays $0.39
        self.assertAlmostEqual(24 * fm.extended_rate(0.0, **rwa) / bp, 0.525)   # 0.525 bp/day neutral RWA

    def test_extended_prime(self):
        # docs example: OI limit $2M; +$300k -> 0.3 x 0.003% = 0.0009%; +$50k -> floor 0.0005%; -$1.5M -> -0.003%
        self.assertAlmostEqual(fm.extended_prime_rate(300_000, 2_000_000), 0.000009, places=15)
        self.assertAlmostEqual(fm.extended_prime_rate(50_000, 2_000_000), 0.000005, places=15)
        self.assertAlmostEqual(fm.extended_prime_rate(-1_500_000, 2_000_000), -0.00003, places=15)
        self.assertAlmostEqual(fm.extended_prime_rate(0.0, 2_000_000), 0.000005, places=15)
        # published: SHOP-USD (Prime) paid +0.000005 on 359 of 384 hours (api/v1/info/SHOP-USD/funding)
        self.assertAlmostEqual(fm.published_round(fm.extended_prime_rate(40_000, 2_000_000)), 0.000005, places=15)

    def test_pacifica(self):
        # published: BTC settled 0.0000125 on 411 of 1000 hours 2026-11-11..12-22 (api/v1/funding_rate/history)
        self.assertAlmostEqual(fm.pacifica_rate(0.0), 0.0000125, places=15)
        self.assertAlmostEqual(fm.pacifica_rate(0.0004), 0.0000125, places=15)    # inside the +-0.05% band
        self.assertAlmostEqual(fm.pacifica_rate(-0.002), (-0.002 + 0.0005) / 8, places=15)
        self.assertAlmostEqual(fm.pacifica_rate(1.0), 0.04)                        # +-4%/h cap

    def test_apex(self):
        self.assertAlmostEqual(fm.APEX_I_H, 0.0000125, places=15)                  # docs: (0.06% - 0.03%)/24
        self.assertAlmostEqual(5 * 65_000 * 0.0001, 32.5)                          # docs: 5 BTC long pays 32.5 USDT
        # published: BTC-USDT 0.00001250 every hour (api/v3/history-funding), the interest alone
        self.assertAlmostEqual(fm.apex_rate(0.0, -0.0000625, 0.0000625), 0.0000125, places=15)
        self.assertAlmostEqual(fm.apex_rate(0.01, -0.0000625, 0.0000625, cap_h=0.000469), 0.000469)

    def test_orderly(self):
        f = fm.orderly_premium_function
        self.assertAlmostEqual(f(0.004), 0.004)
        self.assertAlmostEqual(f(0.01), 0.005 + 0.005 * 2)          # medium: slope 2
        self.assertAlmostEqual(f(0.02), 0.025 + 0.005 * 4)          # large: slope 4
        self.assertAlmostEqual(f(-0.01), -0.015)
        # published: PERP_BTC_USDC settled 0.00010000 at 2026-12-22 00:00 (v1/public/funding_rate_history): any average
        # premium within cap_ir (+-0.04%) of the 0.01% interest gives the interest
        self.assertAlmostEqual(fm.orderly_rate(0.0002, cap_ir=0.0004, floor_ir=-0.0004), 0.0001, places=15)
        # most markets pull only +-0.01%: a -0.05% premium pays -0.04%, not HL's floor_band -0.0
        self.assertAlmostEqual(fm.orderly_rate(-0.0005), -0.0004, places=15)
        self.assertAlmostEqual(fm.floor_band(-0.0005), 0.0, places=15)
        # published: PERP_BNB_USDC (interest 0 in v1/public/info) settled 0.0 on 47 of 48 periods 2026-12-06..22
        self.assertEqual(fm.orderly_rate(0.0001, interest=0.0, cap_ir=0.0005, floor_ir=-0.0005), 0.0)
        self.assertAlmostEqual(fm.orderly_rate(0.0, interval_h=4.0), 0.00005, places=15)   # 4 h: interest / 2

    def test_aevo(self):
        # docs: index 15,000, impact bid 15,500, ask 15,600 -> premium 3.33%, 8 h 3.283%, capped 3%, 0.375%/h; +8 BTC
        # pays 0.00375 x 15,000 x 8 = 450 USDC
        p = fm.impact_spread_premium(15_500, 15_600, 15_000)
        self.assertAlmostEqual(fm.floor_band(p), 0.0333333333 - 0.0005, places=9)
        self.assertAlmostEqual(fm.aevo_rate(p), 0.00375, places=12)
        self.assertAlmostEqual(fm.aevo_rate(p) * 15_000 * 8, 450.0, places=6)
        # published: BTC-PERP prints the neutral 0.00125%/h as 0.000012 (funding-history, 2026-12-22)
        self.assertAlmostEqual(fm.aevo_paid_rate(fm.aevo_rate(0.0)), 0.000012, places=15)

    def test_paradex_index(self):
        # two published funding/data rows of BTC-USD-PERP 5 s apart (2026-12-22 17:09:38 and :43 UTC): the index grows
        # by the funding premium x dt / 8 h; the mean of the two premia reproduces it to 2e-4 relative
        i0, p0, i1, p1 = 25440.28789804893156, 2.86784570452739384, 25440.2883952287153, 2.858846154806227174
        step = fm.paradex_index_step(i0, 0.5 * (p0 + p1), 5.0) - i0
        self.assertAlmostEqual(step / (i1 - i0), 1.0, delta=2e-4)
        self.assertEqual(fm.paradex_index_step(i0, p0, 31.0), i0)                   # a gap over 30 s accrues nothing
        spot = p1 / 0.00006331156953
        self.assertAlmostEqual(fm.paradex_funding_per_notional(i0, i1, spot) * 28_800 / 5.0, 0.0000633, delta=2e-7)
        self.assertAlmostEqual(fm.daily_rate("paradex_tradfi", 0.0) / fm.BP, 1.5)

    def test_new_structural_gaps(self):
        self.assertAlmostEqual(fm.daily_rate("extended", 0.0) / fm.BP, 3.0)
        self.assertAlmostEqual(fm.daily_rate("pacifica", 0.0) / fm.BP, 3.0)
        self.assertAlmostEqual(fm.daily_rate("aevo", 0.0) / fm.BP, 3.0)
        self.assertAlmostEqual(fm.daily_rate("orderly", 0.0) / fm.BP, 3.0)
        self.assertAlmostEqual(fm.structural_gap("orderly_zero", "okx") / fm.BP, 3.0)
        self.assertAlmostEqual(fm.structural_gap("extended_rwa", "extended") / fm.BP, 2.475)

    def test_orderly_clamp_gap_curve(self):
        # long Orderly (clamp +-0.01%) / short Pacifica (+-0.05%) at the same 8 h premium, bp/day:
        # -0.03%: Orderly 3 x (-0.03% + 0.01%) = -6, Pacifica 24 x 0.01%/8 = +3 -> the short collects 9 more
        # +0.10%: Orderly 3 x (0.10% - 0.01%) = 27, Pacifica 24 x (0.10% - 0.05%)/8 = 15 -> -12
        c = dict(fm.gap_curve("orderly", "pacifica", [-0.0003, 0.0, 0.001]))
        self.assertAlmostEqual(c[-0.0003] / fm.BP, 9.0)
        self.assertAlmostEqual(c[0.0] / fm.BP, 0.0)
        self.assertAlmostEqual(c[0.001] / fm.BP, -12.0)


@unittest.skipUnless(HAS_KAT, "data/a_funding_kat_20261222 not present (gitignored)")
class FetchedSamples(unittest.TestCase):
    def _csv(self, name):
        with open(KAT / name, newline="") as f:
            return list(csv.DictReader(f))

    def test_hyperliquid_every_row(self):
        rows = self._csv("hl_funding.csv")
        self.assertGreater(len(rows), 10_000)
        bad = [r for r in rows
               if abs(fm.hyperliquid_rate(float(r["premium"]), damper=fm.hyperliquid_damper(int(r["time"])))
                      - float(r["fundingRate"])) > 6e-11]
        self.assertEqual(bad, [])

    def test_binance_in_band_settlements_print_the_floor(self):
        import pandas as pd
        k = pd.read_csv(KAT / "binance_premium_1m.csv")
        k["m4"] = (k.open + k.high + k.low + k.close) / 4
        root = KAT.parent / "allvenue_funding" / "binance" / "funding"
        n_in = 0
        for sym in ("BTCUSDT", "ETHUSDT", "DOGEUSDT"):
            f = pd.read_parquet(root / f"{sym}.parquet")
            x = k[k.symbol == sym].sort_values("open_time")
            for st, rate in zip(f.t, f.rate):
                s0 = (int(st) // 60_000) * 60_000
                w = x[(x.open_time >= s0 - 8 * 3_600_000) & (x.open_time < s0)]
                if len(w) < 470:
                    continue
                p = fm.weighted_average_premium(list(w.m4))
                if -0.0004 + 5e-5 < p < 0.0006 - 5e-5:
                    n_in += 1
                    self.assertEqual(round(fm.binance_rate(p), 8), round(float(rate), 8))
        self.assertGreaterEqual(n_in, 5)

    def test_kraken_rate_is_set_over_the_previous_hour_without_interest(self):
        import numpy as np
        rates = defaultdict(dict)
        for r in self._csv("kraken_rates.csv"):
            rates[r["symbol"]][int(r["timestamp"])] = float(r["relativeFundingRate"])
        px = defaultdict(dict)
        for r in self._csv("kraken_1m.csv"):
            px[(r["symbol"], r["tick"])][int(r["time"])] = float(r["close"])
        for sym in ("PF_XBTUSD", "PF_ETHUSD", "PF_DOGEUSD"):
            mark, spot = px[(sym, "mark")], px[(sym, "spot")]
            by_hour = defaultdict(list)
            for t, m in mark.items():
                if t in spot:
                    by_hour[t // 3_600_000 * 3_600_000].append(m / spot[t] - 1)
            err = {}
            for lag in (0, 1, 2):
                pairs = [(fm.kraken_rate(fm.kraken_average_premium(v)), rates[sym][h + lag * 3_600_000])
                         for h, v in by_hour.items() if len(v) >= 58 and h + lag * 3_600_000 in rates[sym]]
                x, y = np.array(pairs).T
                err[lag] = float(np.median(np.abs(x - y)))
                if lag == 1:
                    slope, icpt = np.polyfit(x, y, 1)
                    self.assertGreater(np.corrcoef(x, y)[0, 1], 0.8, sym)
                    self.assertLess(abs(icpt), 2e-6, sym)          # no 1.25e-5 interest offset
            self.assertLess(err[1], min(err[0], err[2]), sym)


if __name__ == "__main__":
    unittest.main()
