"""Known-answer tests for scripts/kraken_impact.py: impact fits, book walk, best-quote replay, capacity arithmetic."""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np

_spec = importlib.util.spec_from_file_location("kraken_impact", Path(__file__).resolve().parents[1] / "scripts" / "kraken_impact.py")
K = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(K)


def _synthetic(Y, delta, n=30000, seed=7):
    rng = np.random.default_rng(seed)
    coin = rng.integers(0, 6, n)
    a = np.array([2.0, 5.0, 9.0, 12.0, 20.0, 30.0])[coin] / 1e4
    sigma = np.array([0.02, 0.03, 0.04, 0.05, 0.06, 0.08])[coin]
    x = np.exp(rng.uniform(np.log(1e-6), np.log(0.3), n))
    y = a + Y * sigma * x ** delta + rng.normal(0, 2e-4, n)
    return y, sigma, x, coin


class FitTest(unittest.TestCase):
    def test_sqrt_fit_recovers_Y(self):
        y, s, x, g = _synthetic(0.8, 0.5)
        f = K.fit_sqrt(y, s, x, g)
        self.assertAlmostEqual(f["Y"], 0.8, delta=0.01)
        self.assertAlmostEqual(f["a"][2] * 1e4, 9.0, delta=0.2)

    def test_power_fit_recovers_delta_and_Y(self):
        for Y, d in ((0.8, 0.5), (0.3, 0.8), (1.2, 0.35)):
            y, s, x, g = _synthetic(Y, d)
            f = K.fit_power(y, s, x, g)
            self.assertAlmostEqual(f["delta"], d, delta=0.02)
            self.assertAlmostEqual(f["Y"], Y, delta=0.06 * Y)

    def test_labels_and_codes_agree(self):
        y, s, x, g = _synthetic(0.5, 0.5, n=2000)
        lab = np.array([f"c{k}" for k in g])
        self.assertAlmostEqual(K.fit_sqrt(y, s, x, lab)["Y"], K.fit_sqrt(y, s, x, g)["Y"], places=12)


class BookTest(unittest.TestCase):
    bids = [(99.0, 1.0), (98.0, 2.0)]
    asks = [(101.0, 1.0), (102.0, 2.0)]

    def test_walk_buy(self):
        # $305: 1 @ 101 ($101), then $204 / 102 = 2 @ 102; VWAP 305 / 3 = 101.6667; mid 100 -> 166.67 bp
        vwap, cost, filled = K.walk_book(self.bids, self.asks, 305.0, +1)
        self.assertAlmostEqual(vwap, 305.0 / 3, places=9)
        self.assertAlmostEqual(cost, 166.6667, places=3)
        self.assertAlmostEqual(filled, 305.0, places=9)

    def test_walk_sell_and_thin_book(self):
        # $50 sell: 50/99 units @ 99 -> 100 bp below mid 100, a positive cost
        vwap, cost, _ = K.walk_book(self.bids, self.asks, 50.0, -1)
        self.assertAlmostEqual(vwap, 99.0)
        self.assertAlmostEqual(cost, 100.0, places=9)
        # $1,000 buy on $305 of asks: fills what is there and says so
        _, cost, filled = K.walk_book(self.bids, self.asks, 1000.0, +1)
        self.assertAlmostEqual(filled, 305.0, places=9)
        self.assertAlmostEqual(cost, 166.6667, places=3)

    def test_vwap_cost_signs(self):
        self.assertAlmostEqual(K.vwap_cost_bp([(100.5, 2.0), (101.5, 2.0)], +1, 100.0), 100.0)
        self.assertAlmostEqual(K.vwap_cost_bp([(99.0, 1.0)], -1, 100.0), 100.0)
        self.assertAlmostEqual(K.vwap_cost_bp([(101.0, 1.0)], -1, 100.0), -100.0)


class ReplayTest(unittest.TestCase):
    def test_toy_event_stream(self):
        ev = [
            {"ts": 1, "kind": "OrderPlaced", "uid": "b1", "dir": "B", "qty": "1", "price": "99", "otype": "Post"},
            {"ts": 2, "kind": "OrderPlaced", "uid": "s1", "dir": "S", "qty": "2", "price": "101", "otype": "Limit"},
            {"ts": 3, "kind": "OrderPlaced", "uid": "b2", "dir": "B", "qty": "1", "price": "100", "otype": "Post"},
            {"ts": 3, "kind": "OrderPlaced", "uid": "x", "dir": "S", "qty": "5", "price": "90", "otype": "IoC"},
            {"ts": 4, "kind": "OrderUpdated", "uid": "s1", "dir": "S", "qty": "2", "price": "100.5", "otype": "Limit"},
            {"ts": 5, "kind": "OrderCancelled", "uid": "b2", "dir": "B", "qty": "1", "price": "100", "otype": "Post"},
            {"ts": 6, "kind": "OrderUpdated", "uid": "b1", "dir": "B", "qty": "0", "price": "99", "otype": "Post"},
        ]
        got = K.replay_best_quotes(ev, [1, 2.5, 3.5, 4.5, 5.5, 6.5])
        self.assertEqual(got, [(None, None), (99.0, 101.0), (100.0, 101.0), (100.0, 100.5), (99.0, 100.5),
                               (None, 100.5)])


class TradeRefTest(unittest.TestCase):
    def test_grouping_and_trade_mid(self):
        rows = [
            {"ts": "1000", "taker_uid": "t1", "taker_dir": "B", "price": "101", "qty": "1", "usd": "101", "mark": "100"},
            {"ts": "2000", "taker_uid": "t2", "taker_dir": "S", "price": "99", "qty": "1", "usd": "99", "mark": "100"},
            {"ts": "3000", "taker_uid": "t3", "taker_dir": "B", "price": "101", "qty": "1", "usd": "101", "mark": "100"},
            {"ts": "3000", "taker_uid": "t3", "taker_dir": "B", "price": "102", "qty": "1", "usd": "102", "mark": "100"},
        ]
        o = K.taker_orders(rows)
        self.assertEqual([len(x["fills"]) for x in o], [1, 1, 2])
        self.assertAlmostEqual(o[2]["usd"], 203.0)
        refs = K.trade_refs(o)
        self.assertEqual(refs[0], (None, None))
        self.assertEqual(refs[2], (99.0, 100.0))           # last print 99; mid of last buy 101 and last sell 99
        self.assertAlmostEqual(K.vwap_cost_bp(o[2]["fills"], 1, refs[2][1]), 150.0)


class CapacityTest(unittest.TestCase):
    def test_leg_notional_and_drag(self):
        self.assertAlmostEqual(K.leg_notional(2000, 1.0, 20), 50.0)
        self.assertAlmostEqual(K.leg_notional(2000, 2.0, 20), 100.0)
        fns = {"kraken": lambda q: 23.0, "hyperliquid": lambda q: 12.0}
        trades = {"kraken": 1.1, "hyperliquid": 35 / 30}
        # (1.1 x 23 + 1.16667 x 12) x 50 / 2000 = 39.3 / 40 = 0.9825 bp/day of the stake
        self.assertAlmostEqual(K.cost_drag_bp_day(2000, 1.0, 20, trades, fns), 39.3 / 40, places=9)
        # 2x leverage doubles the drag per unit stake at constant cost per leg-side
        self.assertAlmostEqual(K.cost_drag_bp_day(2000, 2.0, 20, trades, fns), 2 * 39.3 / 40, places=9)

    def test_size_dependent_drag(self):
        # cost 10 + 0.01 sqrt(q) bp per leg-side, one leg-side a day: at S = 40,000, q = 1,000, cost 10.3162
        fns = {"kraken": lambda q: 10.0 + 0.01 * math.sqrt(q)}
        self.assertAlmostEqual(K.cost_drag_bp_day(40000, 1.0, 20, {"kraken": 1.0}, fns),
                               (10.0 + 0.01 * math.sqrt(1000.0)) / 40, places=9)

    def test_breakeven(self):
        net = lambda s: 3.0 - 0.001 * math.sqrt(s)  # noqa: E731 - excess 0 at (2 / 0.001)^2 = 4e6 with cash 1
        self.assertAlmostEqual(K.breakeven_stake(net, cash=1.0), 4e6, delta=1.0)
        self.assertIsNone(K.breakeven_stake(lambda s: 5.0, cash=1.0))

    def test_kraken_cost_fn(self):
        fit = {"a_median_bp": 10.0, "Y": 0.5, "sigma_median": 0.04, "adv_median_usd": 1e6}
        # 10 + 0.5 x 0.04 x sqrt(1e4 / 1e6) x 1e4 = 10 + 20 = 30, + fee 5, - maker 4.91
        self.assertAlmostEqual(K.kraken_cost_fn(fit)(1e4), 35.0)
        self.assertAlmostEqual(K.kraken_cost_fn(fit, maker=4.91)(1e4), 30.09)
        self.assertAlmostEqual(K.kraken_cost_fn(fit, mult=2.0)(1e4), 65.0)

    def test_sample_days_before_cut(self):
        d = K.sample_days("ATOM", 20)
        self.assertEqual(len(set(d)), 20)
        self.assertTrue(all(str(x) >= "2026-01-01" and str(x) < "2026-10-01" for x in d))
        self.assertEqual(d, K.sample_days("ATOM", 20))

    def test_kraken_page_refuses_reserved_window(self):
        with self.assertRaises(AssertionError):
            K.kraken_page("PF_XBTUSD", "executions", K.CUT_MS - 1000, K.CUT_MS + 1, 1, get=lambda u: ({}, {}))


if __name__ == "__main__":
    unittest.main()
