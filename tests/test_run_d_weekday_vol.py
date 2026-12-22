"""Known-answer tests for R755 d_weekday_vol_v1 (scripts/run_d_weekday_vol.py)."""
import math
import unittest
from datetime import date

import numpy as np
import pandas as pd

from scripts import run_d_event_vol as E
from scripts import run_d_weekday_vol as W

SAT = date(2025, 11, 29)          # a Saturday (2025-11-27 was Thanksgiving Thursday)
SUN = date(2025, 11, 30)


def row(D, premium, move, cost1, coin="BTC", fee=6.0, delivery=0.0, half_spread=2.0, cost1_wd=None,
        move_native=None):
    return {"coin": coin, "D": D, "premium": premium, "move": move, "cost1": cost1, "fee": fee,
            "delivery": delivery, "half_spread": half_spread, "cost1_wd": cost1_wd, "move_native": move_native}


class MoneyFormula(unittest.TestCase):
    def test_premium_known_answer(self):
        # 0.7979 * 0.40 * sqrt(22 / 8760) * 1e4 = 159.944 bp, by hand
        self.assertAlmostEqual(E.straddle_bp(40.0), 159.944, places=2)

    def test_short_and_long_net_signs_and_cost_multiple(self):
        prem = E.straddle_bp(40.0)
        days = {"BTC": {SAT: row(SAT, prem, 100.0, 8.0)}, "ETH": {}}
        (D, v), = W.trial_days(days, "T1")
        self.assertEqual(D, SAT)
        self.assertAlmostEqual(v[0], 59.944, places=2)          # short: premium - move
        self.assertAlmostEqual(v[2], 59.944 - 16.0, places=2)   # 2x of 8 bp
        self.assertAlmostEqual(v[3], 59.944 - 24.0, places=2)
        days = {"BTC": {SUN: row(SUN, prem, 100.0, 8.0)}, "ETH": {}}
        (D, v), = W.trial_days(days, "T2")
        self.assertAlmostEqual(v[0], -59.944, places=2)         # long: move - premium
        self.assertAlmostEqual(v[1], -59.944 - 8.0, places=2)

    def test_day_value_is_mean_over_coins_and_weekday_filter(self):
        days = {"BTC": {SAT: row(SAT, 200.0, 100.0, 8.0), SUN: row(SUN, 200.0, 100.0, 8.0)},
                "ETH": {SAT: row(SAT, 300.0, 100.0, 10.0, coin="ETH")}}
        vals = W.trial_days(days, "T1")
        self.assertEqual([D for D, _ in vals], [SAT])           # Sunday is not a T1 day
        self.assertAlmostEqual(vals[0][1][1], ((100 - 8) + (200 - 10)) / 2)
        self.assertEqual([D for D, _ in W.trial_days(days, "T2")], [SUN])

    def test_robustness_legs_use_their_own_fields(self):
        days = {"BTC": {SAT: row(SAT, 200.0, 100.0, 8.0, cost1_wd=12.0, move_native=150.0)}, "ETH": {}}
        (_, v), = W.trial_days(days, "T1", cost_key="cost1_wd")
        self.assertAlmostEqual(v[2], 100 - 24.0)
        (_, v), = W.trial_days(days, "T1", move_key="move_native")
        self.assertAlmostEqual(v[2], 50 - 16.0)
        days["BTC"][SAT]["cost1_wd"] = None                     # a missing leg drops the coin-day
        self.assertEqual(W.trial_days(days, "T1", cost_key="cost1_wd"), [])

    def test_cost_weekday(self):
        r = row(SAT, 200.0, 100.0, 8.0, fee=6.0, delivery=0.0)
        sp = {("Sat", 2025): {"half_iv": 1.0, "days": 3}}
        self.assertAlmostEqual(W.cost_weekday(r, sp), E.straddle_bp(1.0) + 6.0)
        self.assertIsNone(W.cost_weekday(r, {}))
        self.assertAlmostEqual(W.cost_weekday(r, {("Sat", 2025): {"half_iv": -0.5, "days": 1}}), 6.0)  # floored


class Spread(unittest.TestCase):
    def test_weekday_year_half_spread(self):
        sel = pd.DataFrame({"D": [SAT, SAT, SUN, SUN, SUN],
                            "direction": ["buy", "sell", "buy", "sell", "sell"],
                            "iv": [41.0, 39.0, 50.0, 46.0, 44.0], "amount": [1.0, 1.0, 2.0, 1.0, 3.0],
                            "block_trade_id": [None] * 5, "combo_id": [None] * 5, "liquidation": [None] * 5})
        sp = W.spread_by_weekday_year(sel)
        self.assertAlmostEqual(sp[("Sat", 2025)]["half_iv"], 1.0)              # (41 - 39) / 2
        self.assertAlmostEqual(sp[("Sun", 2025)]["half_iv"], (50 - 44.5) / 2)  # sell IV (46 + 3*44) / 4 = 44.5

    def test_screen_drops_block_trades(self):
        sel = pd.DataFrame({"D": [SAT, SAT, SAT], "direction": ["buy", "sell", "buy"], "iv": [41.0, 39.0, 90.0],
                            "amount": [1.0, 1.0, 5.0], "block_trade_id": [None, None, "B1"],
                            "combo_id": [None] * 3, "liquidation": [None] * 3})
        self.assertAlmostEqual(W.spread_by_weekday_year(sel)[("Sat", 2025)]["half_iv"], 1.0)


class Settlement(unittest.TestCase):
    def test_index_at_entry_last_trade_in_half_hour_before_ten(self):
        d0 = E._ms(SAT)
        ts = [d0 + 9 * E.H + 29 * 60_000, d0 + 9 * E.H + 30 * 60_000, d0 + 9 * E.H + 59 * 60_000,
              d0 + 10 * E.H, E._ms(SUN) + 9 * E.H + 45 * 60_000]
        tr = pd.DataFrame({"timestamp": ts, "index_price": [1.0, 2.0, 3.0, 4.0, 5.0]})
        got = W.index_at_entry(tr)
        self.assertEqual(got[SAT], 3.0)                         # 09:59 wins; 09:29 and 10:00 are outside
        self.assertEqual(got[SUN], 5.0)
        tr2 = pd.DataFrame({"timestamp": [d0 + 9 * E.H + 10 * 60_000], "index_price": [1.0]})
        self.assertEqual(W.index_at_entry(tr2), {})

    def test_native_move_uses_next_day_delivery(self):
        mv = W.native_move(SAT, {SAT: 100.0}, {SUN: 101.0, SAT: 50.0})
        self.assertAlmostEqual(mv, math.log(1.01) * 1e4)
        self.assertIsNone(W.native_move(SAT, {SAT: 100.0}, {SAT: 50.0}))


class Verdict(unittest.TestCase):
    GOOD = {"net2_mean": 30.0, "net3_mean": 20.0, "net2_t": 2.5, "net2_boot_t": 2.4, "net1_without_largest": 35.0,
            "h1_net2_mean": 25.0, "h2_net2_mean": 35.0, "wdcost_net2_mean": 20.0, "native_net2_mean": 28.0,
            "gross_t": 4.0}

    def test_pass_and_each_condition_blocks(self):
        self.assertEqual(W.decide(self.GOOD), "PASS")
        for k, bad in (("net2_mean", -1.0), ("net3_mean", -0.1), ("net2_t", 1.99), ("net2_boot_t", 1.9),
                       ("net1_without_largest", 0.0), ("h1_net2_mean", -2.0), ("h2_net2_mean", -2.0),
                       ("wdcost_net2_mean", -1.0), ("native_net2_mean", -1.0), ("net2_t", float("nan"))):
            m = dict(self.GOOD, **{k: bad})
            self.assertNotEqual(W.decide(m), "PASS", k)

    def test_null_fail_partial(self):
        base = dict(self.GOOD, net2_mean=-5.0)
        self.assertEqual(W.decide(dict(base, gross_t=0.99)), "NULL")
        self.assertEqual(W.decide(dict(base, gross_t=-0.99)), "NULL")
        self.assertEqual(W.decide(dict(base, gross_t=float("nan"))), "NULL")
        self.assertEqual(W.decide(dict(base, gross_t=1.0)), "PARTIAL")
        self.assertEqual(W.decide(dict(base, gross_t=-1.0)), "FAIL")


class Stats(unittest.TestCase):
    def test_halves_and_yield_line(self):
        vals = [(date(2025, 11, 22), {0: 10.0, 1: 2.0, 2: -6.0, 3: -14.0}),
                (date(2025, 11, 29), {0: 30.0, 1: 22.0, 2: 14.0, 3: 6.0}),
                (date(2026, 11, 7), {0: 20.0, 1: 12.0, 2: 4.0, 3: -4.0})]
        s = W.stats(vals, n_cal=739)
        self.assertEqual(s["h1"]["days"], 1)                    # 2025-11-22 < SPLIT 2025-11-25
        self.assertAlmostEqual(s["h1"]["net2_mean_bp"], -6.0)
        self.assertAlmostEqual(s["h2"]["net2_mean_bp"], 9.0)
        self.assertEqual(s["fresh"]["days"], 1)
        self.assertAlmostEqual(s["bp_day_net1"], 36.0 / 739)
        self.assertAlmostEqual(s["net1_without_largest_mean_bp"], 7.0)
        self.assertEqual(s["largest_day"]["D"], "2025-11-29")

    def test_power_sim_monotone(self):
        sp, _ = W.sd_pair("Sat")
        self.assertGreater(W.p_pass(200.0, sp, 53, 53, sims=2000), 0.99)
        self.assertLess(W.p_pass(0.0, sp, 53, 53, sims=2000), 0.01)

    def test_sd_from_published_rows(self):
        _, sd = W.sd_pair("Sat")
        self.assertAlmostEqual(sd["BTC"], 47.81 * math.sqrt(248) / 7.34, places=6)
        self.assertTrue(np.isfinite(sd["ETH"]))


if __name__ == "__main__":
    unittest.main()
