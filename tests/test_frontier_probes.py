"""Fixture tests for the FRONTIER probes: airdrop announcement parsing and prediction-market basket arithmetic.

scripts/frontier_fetch_binance_airdrops.py and scripts/frontier_probe_prediction_sums.py. Every money number below is
worked by hand in the comment beside it.
"""
import json
import unittest

import pandas as pd

from scripts import frontier_fetch_binance_airdrops as A
from scripts import frontier_probe_prediction_sums as P
from scripts import frontier_scan as S


class AirdropParsing(unittest.TestCase):
    def test_hodler_announcement(self):
        title = "Introducing Spark (SPK) on Binance HODLer Airdrops! Earn SPK With Retroactive BNB Simple Earn Subscriptions"
        txt = ("Binance is excited to announce SPK. Users who subscribed their BNB to Simple Earn from 2025-06-10 00:00 "
               "(UTC) to 2025-06-14 23:59 (UTC) will get the airdrops distribution. HODLer Airdrops Token Rewards: "
               "200,000,000 SPK (2% of max token supply). Binance will then list SPK at 2025-06-17 13:00 (UTC) and open "
               "trading against USDT. Only users in eligible jurisdictions may take part.")
        r = A.parse_article(title, txt)
        self.assertEqual(r["symbol"], "SPK")
        self.assertEqual(r["program"], "hodler")
        self.assertEqual(r["rewards_tokens"], 200_000_000.0)
        self.assertEqual(r["rewards_pct_supply"], 2.0)
        self.assertEqual(r["first_utc_date"], "2025-06-10")
        self.assertEqual(r["listing_date"], "2025-06-17")
        self.assertEqual(r["eligible_jurisdiction_clause"], 1)
        self.assertEqual(r["mentions_france"], 0)

    def test_launchpool_and_megadrop(self):
        r = A.parse_article("Introducing CertiK (CTK) on Binance Launchpool! Farm CTK By Staking BNB, BUSD & BETH",
                            "Launchpool Token Rewards: 1,500,000 CTK (1.5% of total token supply). Farming Period: "
                            "2020-10-22 00:00 (UTC) to 2020-11-05 23:59 (UTC).")
        self.assertEqual((r["program"], r["symbol"], r["rewards_tokens"], r["rewards_pct_supply"]),
                         ("launchpool", "CTK", 1_500_000.0, 1.5))
        self.assertIsNone(r["listing_date"])
        m = A.parse_article("Introducing Lista (LISTA) on Binance Megadrop! Lock BNB",
                            "Megadrop Token Rewards: 100,000,000 LISTA (10% of max token supply)")
        self.assertEqual((m["program"], m["rewards_tokens"], m["rewards_pct_supply"]), ("megadrop", 100_000_000.0, 10.0))
        none = A.parse_article("Introducing fan tokens on Binance Launchpool!", "no reward line here")
        self.assertIsNone(none["symbol"])
        self.assertIsNone(none["rewards_tokens"])

    def test_text_of_cms_body(self):
        body = json.dumps({"node": "root", "child": [{"node": "text", "text": "Hello"},
                                                     {"node": "element", "child": [{"node": "text", "text": "World&nbsp;"}]}]})
        self.assertEqual(A.text_of(body), "Hello World ")
        self.assertEqual(A.text_of("<p>plain</p>"), " plain ")

    def test_klines_ms_and_microseconds(self):
        # 1719792000000 ms = 2024-07-01T00:00Z; 1735689600000000 us = 2025-01-01T00:00Z (us since 2025 on vision)
        text = ("open_time,open,high,low,close\n"
                "1719792000000,1,2,0.5,1.5,10\n"
                "1735689600000000,3,4,2,3.25,10\n")
        self.assertEqual(A.parse_klines(text), {"2024-07-01": 1.5, "2025-01-01": 3.25})


class PredictionFees(unittest.TestCase):
    def test_kalshi_taker_fee_schedule(self):
        # 0.07 * 100 * 0.5 * 0.5 = $1.75 per 100 contracts -> 1.75 cents each
        self.assertAlmostEqual(P.kalshi_taker_fee(0.50), 0.0175)
        # 0.07 * 100 * 0.4 * 0.6 = $1.68 (the schedule's own example: 100 at 40 cents pay $1.68)
        self.assertAlmostEqual(P.kalshi_taker_fee(0.40), 0.0168)
        # one contract at 10 cents: 0.07 * 0.09 = 0.63 cent, rounded up to a whole cent
        self.assertAlmostEqual(P.kalshi_taker_fee(0.10, contracts=1), 0.01)
        # 0.07 * 100 * 0.35 * 0.65 = $1.5925 -> $1.60 -> 1.6 cents each
        self.assertAlmostEqual(P.kalshi_taker_fee(0.35), 0.016)

    def test_polymarket_taker_fee(self):
        # docs table: 100 shares at 50 cents pay $1.25 at rate 0.05; 100 at 30 cents pay $0.21 at rate 0.01
        self.assertAlmostEqual(100 * P.poly_taker_fee(0.50, 0.05), 1.25)
        self.assertAlmostEqual(100 * P.poly_taker_fee(0.30, 0.01), 0.21)
        self.assertEqual(P.poly_fee_rate({"feesEnabled": False, "feeSchedule": {"rate": 0.05}}), 0.0)
        self.assertEqual(P.poly_fee_rate({"feesEnabled": True, "feeSchedule": {"rate": 0.01}}), 0.01)
        self.assertEqual(P.poly_fee_rate({"feesEnabled": True}), 0.05)

    def test_basket_edges(self):
        # buy every YES at 0.30, 0.30, 0.35: 1 - 0.95 = +0.05 before fees
        self.assertAlmostEqual(P.edge_buy_all_yes([0.30, 0.30, 0.35], [0, 0, 0]), 0.05)
        # Kalshi fees 1.47 + 1.47 + 1.60 cents: 0.05 - 0.0454 = +0.0046
        fees = [P.kalshi_taker_fee(a) for a in (0.30, 0.30, 0.35)]
        self.assertAlmostEqual(P.edge_buy_all_yes([0.30, 0.30, 0.35], fees), 0.0046)
        # YES bids 0.40, 0.35, 0.30 -> NO asks 0.60, 0.65, 0.70 cost 1.95; two of three NOs pay: 2 - 1.95 = +0.05
        self.assertAlmostEqual(P.edge_buy_all_no([0.60, 0.65, 0.70], [0, 0, 0]), 0.05)
        self.assertAlmostEqual(P.edge_buy_all_no([0.70, 0.75, 0.60], [0, 0, 0]), -0.05)

    def test_days_to(self):
        self.assertEqual(P.days_to("2026-12-23T13:13:25Z", "2026-12-22T01:13:25Z"), 1.5)
        self.assertIsNone(P.days_to(None, "2026-12-22T01:13:25Z"))
        self.assertIsNone(P.days_to("not a date", "2026-12-22T01:13:25Z"))


def _km(ask, bid, status="active", close="2026-12-29T01:13:25Z", size="250.00"):
    return {"status": status, "yes_ask_dollars": ask, "yes_bid_dollars": bid, "close_time": close, "yes_ask_size_fp": size}


class PredictionRows(unittest.TestCase):
    TS = "2026-12-22T01:13:25Z"

    def test_kalshi_rows(self):
        page = {"events": [
            {"event_ticker": "EX-1", "title": "Who wins?", "category": "Politics", "mutually_exclusive": True,
             "collateral_return_type": "MECNET",
             "markets": [_km("0.3000", "0.4000"), _km("0.3000", "0.3500"), _km("0.3500", "0.3000", size="40.00"),
                         _km("0.0500", "0.0400", status="closed")]},
            {"event_ticker": "EX-2", "mutually_exclusive": False, "markets": [_km("0.5", "0.4"), _km("0.5", "0.4")]},
            {"event_ticker": "EX-3", "mutually_exclusive": True, "markets": [_km("0.5", "0.4")]},
        ]}
        rows = P.kalshi_rows(page, self.TS)
        self.assertEqual([r["event"] for r in rows], ["EX-1"])       # non-exclusive and single-market events dropped
        r = rows[0]
        self.assertEqual(r["n"], 3)                                     # the closed market is dropped
        self.assertEqual(r["sum_yes_ask"], 0.95)
        self.assertEqual(r["edge_yes_fee"], 0.0046)                     # as in test_basket_edges
        self.assertEqual(r["sum_yes_bid"], 1.05)
        # NO asks 0.60, 0.65, 0.70; fees 0.07*0.24=1.68, 0.07*0.2275=1.5925->1.60, 0.07*0.21=1.47 cents
        self.assertEqual(r["edge_no_fee"], round(0.05 - (0.0168 + 0.016 + 0.0147), 4))
        self.assertEqual(r["cost_no_fee"], round(1.95 + 0.0168 + 0.016 + 0.0147, 4))
        self.assertEqual(r["min_ask_size"], 40.0)
        self.assertEqual(r["days_to_close"], 7.0)

    def test_poly_row_and_books(self):
        ev = {"slug": "who-wins", "title": "Who wins?", "negRisk": True, "negRiskAugmented": False,
              "endDate": "2027-01-21T01:13:25Z", "markets": [
                  {"active": True, "closed": False, "bestAsk": 0.30, "bestBid": 0.29, "feesEnabled": True,
                   "feeSchedule": {"rate": 0.05}, "clobTokenIds": json.dumps(["y1", "n1"])},
                  {"active": True, "closed": False, "bestAsk": 0.30, "bestBid": 0.29, "feesEnabled": True,
                   "feeSchedule": {"rate": 0.05}, "clobTokenIds": json.dumps(["y2", "n2"])},
                  {"active": True, "closed": False, "bestAsk": 0.35, "bestBid": 0.34, "feesEnabled": True,
                   "feeSchedule": {"rate": 0.05}, "clobTokenIds": json.dumps(["y3", "n3"])},
                  {"active": True, "closed": True, "bestAsk": 0.01, "bestBid": 0.0}]}
        r = P.poly_row(ev, self.TS)
        self.assertEqual((r["n"], r["days_to_end"], r["fee_rate_max"]), (3, 30.0, 0.05))
        # fees 0.05*0.21 = 0.0105 twice, 0.05*0.35*0.65 = 0.011375: 1 - 0.95 - 0.032375 = 0.017625
        self.assertEqual(r["edge_yes"], 0.0176)
        # NO asks 0.71, 0.71, 0.66 cost 2.08; fees 0.010295 twice + 0.01122: 2 - 2.08 - 0.03181 = -0.11181
        self.assertEqual(r["edge_no_bidproxy"], -0.1118)
        books = [{"asset_id": "y1", "asks": [{"price": "0.31", "size": "10"}, {"price": "0.30", "size": "100"}]},
                 {"asset_id": "y2", "asks": [{"price": "0.30", "size": "50"}]},
                 {"asset_id": "y3", "asks": [{"price": "0.34", "size": "20"}]},
                 {"asset_id": "n1", "asks": []}]
        P.book_edges(r, books)
        # best asks 0.30, 0.30, 0.34: fees 0.0105, 0.0105, 0.05*0.34*0.66 = 0.01122 -> 1 - 0.94 - 0.03222 = 0.02778
        self.assertEqual(r["book_edge_yes"], 0.0278)
        self.assertEqual(r["book_yes_min_usd"], 6.8)                    # 0.34 * 20 shares on the thinnest leg
        self.assertNotIn("book_edge_no", r)                             # a NO leg without asks: no basket
        self.assertIsNone(P.poly_row({"markets": [ev["markets"][0]]}, self.TS))


class ScanArithmetic(unittest.TestCase):
    def test_ev_per_week(self):
        # 20,000 x 3% x 0.15 x 1 / 1 week = 90 EUR/yr per week; 20,000 x 2% x 0.2 / 3 = 26.67
        self.assertAlmostEqual(S.ev_per_week(3.0, 0.15, 1.0, 1), 90.0)
        self.assertAlmostEqual(S.ev_per_week(2.0, 0.2, 1.0, 3), 26.6667, places=3)
        self.assertEqual(S.ev_per_week(8.0, 0.6, 0.0, 1), 0.0)
        self.assertEqual(S.ranking().iloc[0]["eur_yr_per_week"], 100.0)

    def test_airdrop_value_and_yield(self):
        # 800,000 BANANA x $64.17 / $593.10 = 86,555 BNB; over 15.135 m BNB = 57.2 bp of one BNB
        v = S.bnb_value(800_000, 64.17, 593.10)
        self.assertAlmostEqual(v, 86_555.4, places=0)
        self.assertAlmostEqual(S.per_bnb_yield_bp(v, 15.135e6), 57.19, places=1)
        # 1000CAT: 1.143e12 CAT quoted per 1,000 at $0.04568 -> $52.2 m, not $52 bn
        self.assertEqual(S.pair_units("1000CAT"), 1e3)
        self.assertEqual(S.pair_units("1MBABYDOGE"), 1e6)
        self.assertEqual(S.pair_units("SPK"), 1.0)
        self.assertAlmostEqual(1.143e12 / S.pair_units("1000CAT") * 0.04568, 52_212_240.0, places=0)

    def test_short_net_and_cluster_t(self):
        # the token falls 10% and the short pays 2% funding: +1000 - 200 - 2 x 14.5 = +771 bp at 1x; 3x costs: +713
        self.assertAlmostEqual(S.short_net_bp(-0.10, -0.02, 14.5), 771.0)
        self.assertAlmostEqual(S.short_net_bp(-0.10, -0.02, 14.5, mult=3), 713.0)
        # two events on one day count once: day means 1, 3, 5 -> mean 3, sd 2, t = 3 / (2 / sqrt 3)
        x = pd.Series([1.0, 1.0, 3.0, 5.0])
        d = pd.Series(["a", "a", "b", "c"])
        self.assertAlmostEqual(S.day_cluster_t(x, d), 3 / (2 / 3 ** 0.5))

    def test_depeg_episodes(self):
        c = pd.Series([1.0, 0.985, 0.99, 0.999, 1.0, 0.98] + [0.985] * 31,
                      index=[f"d{i:02d}" for i in range(37)])
        e = S.depeg_episodes(c)
        # first: buy 0.985 on d01, sell 0.999 on d03 (+142.1 bp); second: buy 0.98 on d05, still below at day 30
        self.assertEqual((e[0]["entry_day"], e[0]["exit_day"], e[0]["days"], e[0]["repegged"]), ("d01", "d03", 2, 1))
        self.assertAlmostEqual(e[0]["ret_bp"], (0.999 / 0.985 - 1) * 1e4)
        self.assertEqual((e[1]["entry_day"], e[1]["days"], e[1]["repegged"]), ("d05", 30, 0))
        self.assertAlmostEqual(e[1]["ret_bp"], (0.985 / 0.98 - 1) * 1e4)


if __name__ == "__main__":
    unittest.main()
