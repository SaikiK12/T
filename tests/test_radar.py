"""Known-answer tests of scripts/radar.py: the denylist guard, the gap arithmetic, 'new since last state' and the cost
amortisation. Offline."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import radar  # noqa: E402

DAY = 86_400_000
T0 = 1_797_897_600_000      # 2026-12-22 00:00 UTC


class Guard(unittest.TestCase):
    def setUp(self):
        self.rows = radar.load_denylist()

    def test_reserved_series_raises(self):
        # R569 and R509 reserve Kraken funding from 2026-10-01
        with self.assertRaises(radar.Reserved):
            radar.guard("kraken", "BTC", "2026-12-08", "2026-12-21", "funding", self.rows)
        # every HIP-3 dex counts as Hyperliquid (R451, R479)
        with self.assertRaises(radar.Reserved):
            radar.guard("hyperliquid", "xyz:TSLA", "2026-12-08", "2026-12-21", "gap", self.rows)
        # Aster is reserved only on R512's 132 coins (experiments/xfund_kaster_v1/symbols.csv)
        with self.assertRaises(radar.Reserved):
            radar.guard("aster", "1000PEPEUSDT", "2026-12-08", "2026-12-21", "funding", self.rows)

    def test_unreserved_series_allowed(self):
        radar.guard("okx", "BTC", "2026-12-08", "2026-12-21", "funding", self.rows)
        radar.guard("aster", "ZZZNEWCOIN", "2026-12-08", "2026-12-21", "funding", self.rows)
        # after every Kraken reservation ends (R569: 2027-06-30)
        radar.guard("kraken", "BTC", "2027-07-02", "2027-07-15", "funding", self.rows)
        # a price-only reservation (R754, Binance BTC/ETH/SOL) does not block a funding read on another coin
        rows = [r for r in self.rows if r["rid"] == "R754"]
        radar.guard("binance", "DOGE", "2026-12-23", "2026-12-24", "price", rows)
        with self.assertRaises(radar.Reserved):
            radar.guard("binance", "BTCUSDT", "2026-12-23", "2026-12-24", "price", rows)

    def test_unknown_kind_refused(self):
        with self.assertRaises(ValueError):
            radar.guard("okx", "BTC", "2026-12-08", "2026-12-21", "anything", self.rows)

    def test_missing_coin_file_reserves_everything(self):
        rows = [{"venue": "okx", "coins": "file:does/not/exist.csv", "data": "funding+price", "start": "2026-01-01",
                 "end": "2026-12-31", "rid": "R0"}]
        with self.assertRaises(radar.Reserved):
            radar.guard("okx", "ANY", "2026-06-01", "2026-06-02", "funding", rows)


class Gap(unittest.TestCase):
    def test_hand_computed(self):
        # 14 days ending 2026-12-21. Long venue pays 1 bp/day every day; the short venue pays longs 5 bp/day on the
        # last 7 days and 0 bp/day on the first 7, except one day at -2 bp.
        days = [f"2026-12-{d:02d}" for d in range(8, 22)]
        f_long = {d: 1e-4 for d in days}
        f_short = {d: (5e-4 if d >= "2026-12-15" else 0.0) for d in days}
        f_short["2026-12-08"] = -2e-4
        st = radar.pair_stats(f_long, f_short, "2026-12-21", rt_bp=28.0)
        # gaps: last 7 days 4 bp each; first 7 days -1 bp x 6 and -3 bp once -> 14-day mean (28 - 6 - 3) / 14
        self.assertAlmostEqual(st["gap7"], 4.0)
        self.assertAlmostEqual(st["gap14"], 19.0 / 14.0)
        self.assertAlmostEqual(st["pos14"], 0.5)
        self.assertAlmostEqual(st["cost_day"], 2.0)
        self.assertAlmostEqual(st["net1"], 19.0 / 14.0 - 2.0)
        self.assertAlmostEqual(st["net3"], 19.0 / 14.0 - 6.0)
        self.assertEqual(st["days"], 14)

    def test_too_few_days(self):
        f = {"2026-12-21": 1e-4}
        self.assertIsNone(radar.pair_stats(f, f, "2026-12-21", 0.0))

    def test_daily_funding_assigns_midnight_to_day_before(self):
        # three 8 h settlements of 1 bp covering 2026-12-21: 08:00, 16:00 and 00:00 the next day
        t = T0 - DAY
        d = radar.daily_funding([(t + 8 * 3_600_000, 1e-4), (t + 16 * 3_600_000, 1e-4), (T0, 1e-4)])
        self.assertEqual(list(d), ["2026-12-21"])
        self.assertAlmostEqual(d["2026-12-21"] * 1e4, 3.0)

    def test_first_week(self):
        listed = T0 - 10 * DAY
        rows = [(listed + h * 3_600_000, 2e-4) for h in range(1, 7 * 24 + 1)]      # hourly, 2 bp, longs pay
        fw = radar.first_week(rows, listed, T0)
        self.assertAlmostEqual(fw["mean_bp_day"], 48.0)
        self.assertEqual(fw["paid_to"], "shorts")
        self.assertAlmostEqual(fw["side_share"], 1.0)


class NewSinceState(unittest.TestCase):
    def test_added_and_removed(self):
        self.assertEqual(radar.new_since(["A", "B"], ["B", "C", "D"]), (["C", "D"], ["A"]))

    def test_no_previous_state_means_nothing_new(self):
        self.assertEqual(radar.new_since(None, ["A"]), ([], []))

    def test_rank_flags(self):
        prev = {"Old": 5, "Riser": 60, "Slow": 30}
        cur = {"Old": 4, "Riser": 12, "Slow": 25, "Fresh": 70, "Deep": 140}
        f = {x["name"]: x["why"] for x in radar.rank_flags(prev, cur)}
        self.assertEqual(f, {"Riser": "up 48 places", "Fresh": "new to top 100"})
        self.assertEqual(radar.rank_flags(None, cur), [])


class Costs(unittest.TestCase):
    def test_round_trip_amortised(self):
        # long on a 5 bp taker venue (walks 1 buy, 2 sell), short on a 6 bp taker venue (walks 3 sell, 4 buy)
        rt = radar.round_trip_bp(5.0, 6.0, (1.0, 2.0), (3.0, 4.0))
        self.assertAlmostEqual(rt, 2 * 5 + 2 * 6 + 1 + 2 + 3 + 4)          # 32 bp of one leg's notional
        self.assertAlmostEqual(radar.amortised_bp_day(rt), 32.0 / 14.0)
        self.assertAlmostEqual(radar.amortised_bp_day(rt, hold_days=7), 32.0 / 7.0)

    def test_walk_book(self):
        # $1,000 buy: $500 at 100 and $500 at 101 -> 5 + 4.950495 coins, avg 100.497512; mid 99.95
        asks = [(100.0, 5.0), (101.0, 10.0)]
        c = radar.walk_book(asks, 99.95, "buy")
        avg = 1000.0 / (5.0 + 500.0 / 101.0)
        self.assertAlmostEqual(c, (avg / 99.95 - 1) * 1e4)
        self.assertTrue(radar.walk_book([(100.0, 1.0)], 99.95, "buy") != radar.walk_book([(100.0, 1.0)], 99.95, "buy"))

    def test_mechanism(self):
        self.assertTrue(radar.mechanism(0.0, 1e-4).startswith("design gap"))
        self.assertTrue(radar.mechanism(1e-4, 1e-4).startswith("level gap"))
        self.assertEqual(radar.interest_of("okx", {"interest": "0.0000000000000000"}), 0.0)
        self.assertEqual(radar.interest_of("bitget", {}), 1e-4)

    def test_same_asset(self):
        self.assertEqual(radar.same_asset(0.010, 10.0), (True, 0.001))
        self.assertFalse(radar.same_asset(1.0, 1.3)[0])

    def test_mechanism_low_interest_long(self):
        # Extended RWA order book: 0.5 x 0.0035%/8h = 1.75e-5 per 8 h, against a 0.01%/8h short
        self.assertTrue(radar.mechanism(1.75e-5, 1e-4).startswith("design gap"))
        self.assertTrue(radar.mechanism(5e-5, 1e-4).startswith("design gap"))         # Paradex TradFi (x0.5)
        self.assertTrue(radar.mechanism(1e-4, 5e-5).startswith("inverse design"))
        self.assertTrue(radar.mechanism(1e-4, 1.2e-4).startswith("level gap"))
        # Orderly pulls the rate to its 0.01% interest only within +-0.01% (cap_ir): a narrower clamp than +-0.05%
        self.assertTrue(radar.mechanism(1e-4, 1e-4, 1e-4, 5e-4).startswith("clamp gap"))
        self.assertTrue(radar.mechanism(1e-4, 1e-4, 5e-4, 1e-4).startswith("inverse clamp"))
        self.assertTrue(radar.mechanism(1e-4, 1e-4, 4e-4, 5e-4).startswith("level gap"))     # BTC +-0.04%
        self.assertEqual(radar.band_of("orderly", {"interest": 1e-4, "band": 1e-4}), 1e-4)
        self.assertEqual(radar.band_of("pacifica", {"interest": 1e-4}), 5e-4)
        self.assertIsNone(radar.band_of("dydx", {}))


# Fixtures: rows trimmed from each venue's public API on 2026-12-22 (NEWVENUES unit), plus hand-built days.
H = 3_600_000


def bp_day(rows, day="2026-12-21"):
    return radar.daily_funding(rows)[day] * 1e4


class NewVenueParsers(unittest.TestCase):
    def test_extended_markets_route_the_rate_source(self):
        d = {"data": [
            {"name": "BTC-USD", "type": "PERPETUAL", "category": "Crypto", "isRfq": False, "status": "ACTIVE",
             "tradingHours": "CONTINUOUS", "marketStats": {"markPrice": "45119.79"},
             "tradingConfig": {"maxLeverage": "50.00", "hourlyFundingRateCap": "0.25"}},
            {"name": "XAU-USD", "type": "PERPETUAL", "category": "RWA", "isRfq": False, "status": "ACTIVE",
             "tradingHours": "CONTINUOUS", "marketStats": {"markPrice": "3595.2"}, "tradingConfig": {}},
            {"name": "SHOP-USD", "type": "PERPETUAL", "category": "RWA", "isRfq": True, "status": "ACTIVE",
             "tradingHours": "NO_OVERNIGHT", "marketStats": {"markPrice": "174.037"}, "tradingConfig": {}},
            {"name": "PURR-USD", "type": "PERPETUAL", "category": "RWA", "isRfq": True, "status": "ACTIVE",
             "tradingHours": "CONTINUOUS", "marketStats": {"markPrice": "7.78"}, "tradingConfig": {}},
            {"name": "NOW-USD", "type": "PERPETUAL", "category": "RWA", "isRfq": True, "status": "ACTIVE",
             "tradingHours": "CONTINUOUS", "marketStats": {"markPrice": "77.63"}, "tradingConfig": {}},
            {"name": "IREN_24_5-USD", "type": "PERPETUAL", "category": "RWA", "isRfq": True, "status": "ACTIVE",
             "tradingHours": "WEEKDAYS", "marketStats": {"markPrice": "40"}, "tradingConfig": {}},
            {"name": "OLD-USD", "type": "PERPETUAL", "category": "Crypto", "isRfq": False, "status": "DELISTED",
             "tradingHours": "CONTINUOUS", "marketStats": {}, "tradingConfig": {}},
            {"name": "XTEN/USDC", "type": "SPOT", "status": "ACTIVE"}]}
        c, des, px = radar.extended_parse_markets(d)
        self.assertEqual(sorted(c), ["BTC-USD", "IREN_24_5-USD", "NOW-USD", "PURR-USD", "SHOP-USD", "XAU-USD"])
        self.assertEqual(des["BTC-USD"]["interest"], 1e-4)
        self.assertAlmostEqual(des["XAU-USD"]["interest"], 0.5 * 0.000035)
        self.assertAlmostEqual(des["SHOP-USD"]["interest"], 4e-5)
        self.assertEqual(c["PURR-USD"]["follows"], "hyperliquid")
        self.assertEqual(c["NOW-USD"]["follows"], "binance")
        self.assertEqual(c["IREN_24_5-USD"]["key"], "IREN")
        self.assertNotIn("follows", c["SHOP-USD"])
        self.assertAlmostEqual(px["BTC-USD"], 45119.79)

    def test_extended_rfq_market_is_guarded_as_the_venue_it_copies(self):
        rows = radar.load_denylist()
        c, _, _ = radar.extended_parse_markets({"data": [
            {"name": "NOW-USD", "type": "PERPETUAL", "category": "RWA", "isRfq": True, "status": "ACTIVE",
             "tradingHours": "CONTINUOUS", "marketStats": {}, "tradingConfig": {}},
            {"name": "BTC-USD", "type": "PERPETUAL", "category": "Crypto", "isRfq": False, "status": "ACTIVE",
             "tradingHours": "CONTINUOUS", "marketStats": {}, "tradingConfig": {}}]})
        radar.guard_contract("extended", c["BTC-USD"], "BTC", "2026-12-08", "2026-12-21", "funding", rows)
        with self.assertRaises(radar.Reserved):             # Binance is reserved on every coin until 2027-11-07
            radar.guard_contract("extended", c["NOW-USD"], "NOW", "2026-12-08", "2026-12-21", "funding", rows)

    def test_extended_funding_and_book(self):
        rows = radar.extended_parse_funding({"data": [{"m": "BTC-USD", "f": "0.000012", "T": 1797958800673},
                                                      {"m": "BTC-USD", "f": "0.000013", "T": 1797955200673}]})
        self.assertEqual(rows, [(1797955200000, 1.3e-5), (1797958800000, 1.2e-5)])     # stamps to the minute
        # a day of the published neutral rate 0.0013%/h: 24 x 1.3e-5 = 3.12 bp/day (the 00:00 stamp ends the day)
        day = [(T0 - DAY + h * H + 673, "0.000013") for h in range(1, 25)]
        r = radar.extended_parse_funding({"data": [{"m": "BTC-USD", "f": f, "T": t} for t, f in day]})
        self.assertAlmostEqual(bp_day(r), 3.12)
        asks, bids = radar.extended_parse_book({"data": {"bid": [{"qty": "0.00335", "price": "45132"}],
                                                         "ask": [{"qty": "2.14337", "price": "45133"}]}})
        self.assertEqual((asks, bids), ([(45133.0, 2.14337)], [(45132.0, 0.00335)]))

    def test_pacifica(self):
        c, des, px = radar.pacifica_parse_markets(
            {"data": [{"symbol": "BTC", "max_leverage": 50, "created_at": 1748881333944, "instrument_type": "perpetual"},
                      {"symbol": "kBONK", "max_leverage": 10, "created_at": 1748881333944, "instrument_type": "perpetual"}]},
            {"data": [{"symbol": "BTC", "mark": "45150.5"}]})
        self.assertEqual((c["BTC"]["key"], c["kBONK"]["key"], des["BTC"]["interest"]), ("BTC", "BONK", 1e-4))
        self.assertEqual(px, {"BTC": 45150.5})
        r = radar.pacifica_parse_funding({"data": [
            {"oracle_price": "45372.36", "funding_rate": "0.00000785", "next_funding_rate": "0.00000459",
             "created_at": 1797958801916}]})
        self.assertEqual(r, [(1797958800000, 7.85e-6)])                 # the settled rate, not the next estimate
        day = [{"funding_rate": "0.0000125", "created_at": T0 - DAY + h * H + 1916} for h in range(1, 25)]
        self.assertAlmostEqual(bp_day(radar.pacifica_parse_funding({"data": day})), 3.0)
        asks, bids = radar.pacifica_parse_book({"data": {"s": "BTC", "l": [
            [{"p": "45178", "a": "0.04426", "n": 1}, {"p": "45175", "a": "0.77101", "n": 1}],
            [{"p": "45179", "a": "3.49145", "n": 17}]]}})
        self.assertEqual(asks, [(45179.0, 3.49145)])
        self.assertEqual(bids[0], (45178.0, 0.04426))

    def test_apex(self):
        c, des, _ = radar.apex_parse_symbols({"data": {"contractConfig": {
            "perpetualContract": [
                {"symbol": "BTC-USDT", "crossSymbolName": "BTCUSDT", "baseTokenId": "BTC", "enableTrade": True,
                 "isPrelaunch": False, "fundingInterestRate": "0.0003", "fundingMaxRate": "0.000469",
                 "displayMaxLeverage": "100"},
                {"symbol": "OFF-USDT", "baseTokenId": "OFF", "enableTrade": False, "fundingInterestRate": "0.0003"}],
            "stockContract": [{"symbol": "TSLA-USDT", "baseTokenId": "TSLA", "enableTrade": True,
                               "fundingInterestRate": "0.0003"}]}}})
        self.assertEqual(sorted(c), ["BTC-USDT", "TSLA-USDT"])
        self.assertAlmostEqual(des["BTC-USDT"]["interest"], 1e-4)    # 0.0003 a day = 0.0001 per 8 h
        self.assertEqual(c["BTC-USDT"]["book"], "BTCUSDT")
        rows = [{"symbol": "BTC-USDT", "rate": "0.00001250", "price": "45000", "fundingTime": T0 - DAY + h * H}
                for h in range(1, 25)]
        self.assertAlmostEqual(bp_day(radar.apex_parse_funding({"data": {"historyFunds": rows}})), 3.0)
        asks, bids = radar.apex_parse_book({"data": {"a": [["45182.3", "7.769"]], "b": [["45181.4", "8.890"]]}})
        self.assertEqual((asks, bids), ([(45182.3, 7.769)], [(45181.4, 8.89)]))

    def test_orderly(self):
        info = {"data": {"rows": [
            {"symbol": "PERP_BTC_USDC", "status": "ACTIVE", "funding_period": 8, "interest_rate": 0.0001,
             "cap_ir": 0.0004, "cap_funding": 0.003, "floor_funding": -0.003, "base_imr": 0.01,
             "created_time": 1698307630011},
            {"symbol": "PERP_BNB_USDC", "status": "ACTIVE", "funding_period": 8, "interest_rate": 0, "cap_ir": 0.0005,
             "created_time": 1712899821830},
            {"symbol": "PERP_XLM_USDC_mythos", "status": "ACTIVE", "funding_period": 4, "interest_rate": 0.0001}]}}
        fut = {"data": {"rows": [{"symbol": "PERP_BTC_USDC", "mark_price": 45145.0}]}}
        c, des, px = radar.orderly_parse_markets(info, fut)
        self.assertEqual(sorted(c), ["PERP_BNB_USDC", "PERP_BTC_USDC"])       # builder market skipped
        self.assertEqual((des["PERP_BNB_USDC"]["interest"], des["PERP_BTC_USDC"]["interval_h"]), (0.0, 8.0))
        self.assertTrue(radar.mechanism(des["PERP_BNB_USDC"]["interest"], 1e-4).startswith("design gap"))
        rows = radar.orderly_parse_funding({"data": {"rows": [
            {"funding_rate": 0.0001, "funding_rate_timestamp": T0 - 16 * H},
            {"funding_rate": 0.0001, "funding_rate_timestamp": T0 - 8 * H},
            {"funding_rate": 0.0001, "funding_rate_timestamp": T0}]}})
        self.assertAlmostEqual(bp_day(rows), 3.0)                              # three 8 h settlements of 1 bp
        asks, bids = radar.orderly_parse_book({"data": {"asks": [{"price": "45144.6", "quantity": "0.01639"}],
                                                        "bids": [{"price": "45144.5", "quantity": "0.2"}]}})
        self.assertEqual((asks, bids), ([(45144.6, 0.01639)], [(45144.5, 0.2)]))

    def test_aevo(self):
        c, des, px = radar.aevo_parse_markets([
            {"instrument_name": "BTC-PERP", "instrument_type": "PERPETUAL", "underlying_asset": "BTC",
             "mark_price": "45130.3", "is_active": True, "max_leverage": "20", "market_type": "crypto"},
            {"instrument_name": "PLTR-PERP", "instrument_type": "PERPETUAL", "underlying_asset": "PLTR",
             "mark_price": "203.9", "is_active": True, "market_type": "equity"},
            {"instrument_name": "OLD-PERP", "instrument_type": "PERPETUAL", "underlying_asset": "OLD", "is_active": False}])
        self.assertEqual(sorted(c), ["BTC-PERP", "PLTR-PERP"])
        self.assertEqual(c["PLTR-PERP"]["type"], "EQUITY")
        r = radar.aevo_parse_funding({"funding_history": [["BTC-PERP", "1797958800000000000", "0.000007", "45330.04"]]})
        self.assertEqual(r, [(1797958800000, 7e-6)])                           # ns to ms
        day = [["BTC-PERP", str((T0 - DAY + h * H) * 1_000_000), "0.000012", "45000"] for h in range(1, 25)]
        self.assertAlmostEqual(bp_day(radar.aevo_parse_funding({"funding_history": day})), 2.88)
        asks, bids = radar.aevo_parse_book({"bids": [["45125.7", "0.032"]], "asks": [["45135.5", "0.021"]]})
        self.assertEqual((asks, bids), ([(45135.5, 0.021)], [(45125.7, 0.032)]))

    def test_paradex_index_to_daily_funding(self):
        c, des, _ = radar.paradex_parse_markets({"results": [
            {"symbol": "BTC-USD-PERP", "base_currency": "BTC", "asset_kind": "PERP", "open_at": 1696431006398,
             "funding_multiplier": 1, "interest_rate": "0.0001", "max_funding_rate": "0.02", "tags": ["LAYER-1"]},
            {"symbol": "AAPL-USD-PERP", "base_currency": "AAPL", "asset_kind": "PERP", "open_at": 1796711583579,
             "funding_multiplier": 0.5, "interest_rate": "0.0001", "tags": ["RWA"]},
            {"symbol": "AAPL-USD-15JAN27-288-C", "base_currency": "AAPL", "asset_kind": "OPTION"}]})
        self.assertEqual(sorted(c), ["AAPL-USD-PERP", "BTC-USD-PERP"])
        self.assertAlmostEqual(des["AAPL-USD-PERP"]["interest"], 5e-5)       # TradFi multiplier 0.5
        p = radar.paradex_index_point({"results": [
            {"funding_index": "25440.2883952287153", "funding_premium": "2.858846154806227174",
             "funding_rate": "0.00006331156953", "created_at": 1797959383017}]})
        self.assertAlmostEqual(p[2], 2.858846154806227174 / 0.00006331156953)   # spot = premium / rate
        # hand-built: the index rises by spot x 3e-4 over the day at spot 45,000 -> 3 bp/day, booked on 2026-12-21
        pts = [(T0 - DAY, 25000.0, 45000.0), (T0, 25000.0 + 45000.0 * 3e-4, 45000.0)]
        r = radar.paradex_daily(pts)
        self.assertEqual(len(r), 1)
        self.assertAlmostEqual(bp_day(r), 3.0)

    def test_amf_hits_and_france_labels(self):
        self.assertTrue(any("www.bitunix.com" in h for h in radar.amf_hits("Bitunix Futures")))
        self.assertTrue(any("www.apex.exchange" in h for h in radar.amf_hits("Apex Omni")))
        self.assertEqual(radar.amf_hits("Extended Perps"), [])
        self.assertEqual(radar.amf_hits("Hyperliquid"), [])
        self.assertEqual(radar.france_pair({"long": "extended", "short": "paradex"}), "both")
        self.assertEqual(radar.france_pair({"long": "okx", "short": "paradex"}), "short only")
        self.assertEqual(radar.france("apex"), "no")
        self.assertEqual(radar.france("aevo"), "?")


if __name__ == "__main__":
    unittest.main()
