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


if __name__ == "__main__":
    unittest.main()
