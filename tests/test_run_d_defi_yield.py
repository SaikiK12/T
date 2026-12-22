"""R752 runner: point-in-time eligibility, accrual, peg price change, cash over weekends, rotation choice, switch and
rebalance costs, sUSDe conversion, Newey-West t and the verdict boundaries, on synthetic data only (never the lane's
data)."""
import math
import unittest
from datetime import date, timedelta

import numpy as np

from scripts import run_d_defi_yield as r

D = date(2026, 3, 2)                        # a Monday


def days(start, n):
    return [start + timedelta(days=i) for i in range(n)]


def pool(pid="a", chain="Ethereum", under="USDC", first=None, n=200, tvl=100e6, base=3.65, apy=None, rows=None):
    first = first or D - timedelta(days=150)
    if rows is None:
        rows = {d: (tvl, base, base if apy is None else apy) for d in days(first, n)}
    return r.Pool(pid, chain, under, rows=rows)


def flat(v, start=date(2025, 1, 1), n=800):
    return {d: v for d in days(start, n)}


GAS = {"ethereum": flat(1.0), "arbitrum": flat(0.01), "base": flat(0.02)}
PRICES = {u: flat(1.0) for u in ("USDC", "USDT", "DAI", "USDS", "USDe")}


class Eligibility(unittest.TestCase):
    def test_uses_the_row_of_d_minus_1_only(self):
        p = pool()
        p.rows[D - timedelta(days=1)] = (40e6, 3.0, 3.0)        # d-1 below the floor
        p.rows[D] = (500e6, 3.0, 3.0)                           # d itself is above: must not count
        self.assertFalse(r.eligible(p, D))
        p.rows[D - timedelta(days=1)] = (50e6, 3.0, 3.0)        # exactly the floor counts
        p.rows[D] = (1e6, 3.0, 3.0)
        self.assertTrue(r.eligible(p, D))

    def test_missing_d_minus_1_row_or_rate(self):
        p = pool()
        del p.rows[D - timedelta(days=1)]
        self.assertFalse(r.eligible(p, D))
        p.rows[D - timedelta(days=1)] = (100e6, None, 4.0)
        self.assertFalse(r.eligible(p, D, "apyBase"))
        self.assertTrue(r.eligible(p, D, "apy"))

    def test_ninety_days_of_history(self):
        self.assertTrue(r.eligible(pool(first=D - timedelta(days=90)), D))
        self.assertFalse(r.eligible(pool(first=D - timedelta(days=89)), D))


class Accrual(unittest.TestCase):
    def test_formula(self):
        self.assertAlmostEqual(r.accrual(3.65) * 1e4, 1.0)
        self.assertEqual(r.accrual(None), 0.0)

    def test_rate_is_d_minus_1_then_stale_fill(self):
        p = pool(rows={D - timedelta(days=1): (1e8, 5.0, 5.0), D: (1e8, 9.0, 9.0)})
        self.assertEqual(r.rate(p, D), 5.0)                     # never the row of d
        q = pool(rows={D - timedelta(days=8): (1e8, 4.0, 4.0)})
        self.assertEqual(r.rate(q, D), 4.0)                     # d-8 is the oldest allowed
        q = pool(rows={D - timedelta(days=9): (1e8, 4.0, 4.0)})
        self.assertIsNone(r.rate(q, D))

    def test_haircut(self):
        self.assertAlmostEqual(r.HAIRCUT * 1e4, 0.136986, places=5)

    def test_susde_conversion_inverts_weekly_compounding(self):
        apy = 10.0
        daily = r.susde_daily(apy)
        self.assertAlmostEqual((1 + daily * 365 / 52) ** 52, 1.10)


class Peg(unittest.TestCase):
    def test_change_and_forward_fill(self):
        px = r.ffill_daily({D - timedelta(days=1): 1.0, D: 0.999, D + timedelta(days=2): 1.0},
                           D - timedelta(days=1), D + timedelta(days=2))
        self.assertAlmostEqual(r.peg(px, D) * 1e4, -10.0)
        self.assertEqual(px[D + timedelta(days=1)], 0.999)      # missing day filled from the last price
        self.assertAlmostEqual(r.peg(px, D + timedelta(days=1)), 0.0)
        self.assertAlmostEqual(r.peg(px, D + timedelta(days=2)), 1.0 / 0.999 - 1)

    def test_no_price_no_change(self):
        self.assertEqual(r.peg({}, D), 0.0)


class Cash(unittest.TestCase):
    def test_weekend_uses_friday(self):
        fri = date(2026, 3, 6)
        dgs = r.ffill_daily({fri: 3.65, fri + timedelta(days=3): 7.30}, fri, fri + timedelta(days=4))
        self.assertAlmostEqual(r.cash(dgs, fri + timedelta(days=1)) * 1e4, 1.0)   # Saturday: Friday's print
        self.assertAlmostEqual(r.cash(dgs, fri + timedelta(days=2)) * 1e4, 1.0)   # Sunday
        self.assertAlmostEqual(r.cash(dgs, fri + timedelta(days=3)) * 1e4, 1.0)   # Monday: d-1 is Sunday
        self.assertAlmostEqual(r.cash(dgs, fri + timedelta(days=4)) * 1e4, 2.0)   # Tuesday: Monday's print


class Rotation(unittest.TestCase):
    def test_picks_highest_trailing_mean_of_d_minus_7_to_d_minus_1(self):
        a = pool("a", base=4.0)
        b = pool("b", base=3.0)
        for k in range(1, 8):
            b.rows[D - timedelta(days=k)] = (1e8, 5.0, 5.0)
        b.rows[D] = (1e8, 0.0, 0.0)                              # d's row is not read
        self.assertEqual(r.t2_weights({"a": a, "b": b}, D, "apyBase"), {"b": 1.0})
        a.rows[D - timedelta(days=8)] = (1e8, 99.0, 99.0)       # d-8 is outside the window
        self.assertEqual(r.t2_weights({"a": a, "b": b}, D, "apyBase"), {"b": 1.0})

    def test_needs_five_values_and_ties_go_to_lower_id(self):
        a = pool("a", base=4.0)
        b = pool("b", base=4.0)
        self.assertEqual(r.t2_weights({"b": b, "a": a}, D, "apyBase"), {"a": 1.0})
        c = pool("c", base=3.0)
        for k in range(3, 8):
            del c.rows[D - timedelta(days=k)]
        c.rows[D - timedelta(days=1)] = (1e8, 50.0, 50.0)
        self.assertIsNone(r.trailing_mean(c, D))
        self.assertEqual(r.t2_weights({"c": c, "b": b}, D, "apyBase"), {"b": 1.0})

    def test_rebalance_days(self):
        start = date(2026, 3, 4)
        self.assertTrue(r.rebalance_day("T2", start, start))
        self.assertTrue(r.rebalance_day("T2", date(2026, 3, 9), start))     # Monday
        self.assertFalse(r.rebalance_day("T2", date(2026, 3, 10), start))
        self.assertTrue(r.rebalance_day("T1", date(2026, 4, 1), start))
        self.assertFalse(r.rebalance_day("T1", date(2026, 3, 9), start))


class Costs(unittest.TestCase):
    def setUp(self):
        self.pools = {"a": pool("a", "Ethereum", "USDC"), "b": pool("b", "Base", "USDC"),
                      "c": pool("c", "Ethereum", "USDT"), "d": pool("d", "Ethereum", "USDC")}

    def tr(self, old, new):
        return r.transition(old, new, self.pools, GAS, D)

    def test_no_change_no_cost(self):
        self.assertEqual(self.tr({"a": 1.0}, {"a": 1.0})["usd"], 0.0)

    def test_entry_and_exit(self):
        e = self.tr({}, {"a": 1.0})                              # approve + deposit on Ethereum
        self.assertEqual(e["tx"], 2)
        self.assertAlmostEqual(e["usd"], 2 * 4 * 1.0)
        x = self.tr({"a": 1.0}, {})                              # withdraw
        self.assertEqual(x["tx"], 1)
        self.assertAlmostEqual(x["usd"], 4.0)

    def test_same_chain_same_coin_switch(self):
        c = self.tr({"a": 1.0}, {"d": 1.0})                      # 1 withdraw + 2 deposit on Ethereum
        self.assertEqual(c["tx"], 3)
        self.assertAlmostEqual(c["usd"], 12.0)
        self.assertEqual(c["swap_usd"], 0.0)

    def test_cross_chain_switch_adds_a_bridge_on_each_chain(self):
        c = self.tr({"a": 1.0}, {"b": 1.0})
        self.assertEqual(c["tx"], 1 + 2 + 2)
        self.assertAlmostEqual(c["usd"], 4 * (1.0 + 2 * 0.02 + 1.0 + 0.02))

    def test_underlying_change_pays_three_bp_and_a_swap_tx(self):
        c = self.tr({"a": 1.0}, {"c": 1.0})
        self.assertAlmostEqual(c["swap_usd"], 3e-4 * 2000.0)
        self.assertEqual(c["tx"], 1 + 2 + 1)
        self.assertAlmostEqual(c["usd"], 4 * 4.0 + 0.6)

    def test_t1_rebalance_resizes_every_continuing_pool(self):
        old = {"a": 0.5, "b": 0.5}
        new = {"a": 1 / 3, "b": 1 / 3, "d": 1 / 3}
        c = self.tr(old, new)
        # a resize 1 (Eth), b resize 1 (Base), d open 2 (Eth), bridge: Base weight falls 1 tx, Eth rises 1 tx
        self.assertEqual(c["tx"], 1 + 1 + 2 + 2)
        self.assertAlmostEqual(c["usd"], 4 * (1.0 + 0.02 + 2.0 + 0.02 + 1.0))
        self.assertEqual(c["swap_usd"], 0.0)

    def test_start_from_wallet_swaps_non_usdc(self):
        c = self.tr({}, {"a": 0.5, "c": 0.5})
        self.assertAlmostEqual(c["swap_usd"], 3e-4 * 0.5 * 2000.0)


class Simulate(unittest.TestCase):
    def test_t2_charges_only_when_the_pool_changes(self):
        start = D
        a = pool("a", base=3.65, first=start - timedelta(days=150), n=200)
        b = pool("b", base=3.0, first=start - timedelta(days=150), n=200)
        for k in range(8, 20):                                   # b leads from d+8 on: chosen on Monday d+14
            b.rows[start + timedelta(days=k)] = (1e8, 9.0, 9.0)
        dgs = flat(0.0, start - timedelta(days=200), 400)
        rows = r.simulate("T2", start, start + timedelta(days=20), {"a": a, "b": b}, PRICES, dgs, GAS)
        sw = [x["date"] for x in rows if x["cost_usd"] > 0]
        self.assertEqual(rows[0]["weights"], {"a": 1.0})
        self.assertEqual(sw[0], start)                           # entry
        self.assertIn(start + timedelta(days=14), sw)            # the Monday after b leads
        self.assertNotIn(start + timedelta(days=7), sw)          # a Monday with no change: no cost
        self.assertEqual(sw[-1], start + timedelta(days=20))     # exit
        self.assertAlmostEqual(rows[1]["gross"] * 1e4, 1.0)      # 3.65%/yr with flat prices

    def test_t1_monthly_rebalance_cost_and_hold_between(self):
        start = date(2026, 3, 30)
        a = pool("a", first=start - timedelta(days=150), n=250)
        b = pool("b", first=start - timedelta(days=89), n=250)   # eligible from start + 1 (90 days)
        dgs = flat(0.0, start - timedelta(days=200), 400)
        rows = r.simulate("T1", start, start + timedelta(days=5), {"a": a, "b": b}, PRICES, dgs, GAS)
        self.assertEqual(rows[0]["weights"], {"a": 1.0})
        self.assertEqual(rows[1]["weights"], {"a": 1.0})        # b eligible but no rebalance on the 31st
        self.assertEqual(rows[2]["date"], date(2026, 4, 1))
        self.assertEqual(rows[2]["weights"], {"a": 0.5, "b": 0.5})
        self.assertAlmostEqual(rows[2]["cost_usd"], 4 * 1.0 * (1 + 2))   # resize a, open b, all on Ethereum
        self.assertEqual(rows[3]["cost_usd"], 0.0)

    def test_net_and_excess_series(self):
        rows = [{"gross": 2e-4, "cost_usd": 2.0, "cash": 1e-4}]
        net, ex = r.series(rows, 2, haircut=True)
        self.assertAlmostEqual(net[0], 2e-4 - r.HAIRCUT - 2 * 2.0 / 2000.0)
        self.assertAlmostEqual(ex[0], net[0] - 1e-4)
        net0, _ = r.series(rows, 1, haircut=False)
        self.assertAlmostEqual(net0[0], 2e-4 - 1e-3)


class Stats(unittest.TestCase):
    def test_newey_west_hand_computed(self):
        # mean 2.5, z = -1.5 -0.5 0.5 1.5, s = 5 + 2 * 0.5 * (0.75 - 0.25 + 0.75) = 6.25, se = 2.5 / 4, t = 4
        self.assertAlmostEqual(r.nw_t([1, 2, 3, 4], lag=1), 4.0)

    def test_max_drawdown(self):
        self.assertAlmostEqual(r.max_drawdown([0.1, -0.5, 0.2]), -0.5)


class Verdict(unittest.TestCase):
    def test_pass_boundary(self):
        self.assertEqual(r.decide(0.5, 2.0, 1.52, 0.6, 3.0), "PASS")
        self.assertEqual(r.decide(0.5, 1.99, 1.52, 0.6, 3.0), "CASH-LIKE")
        self.assertEqual(r.decide(0.5, 2.0, 1.519, 0.6, 3.0), "ABOVE-CASH")
        self.assertEqual(r.decide(0.0, 5.0, 1.6, 0.0, 5.0), "CASH-LIKE")

    def test_fail_at_1x(self):
        self.assertEqual(r.decide(-0.5, -3.0, 0.5, -0.4, -2.0), "FAIL")
        self.assertEqual(r.decide(-0.5, -3.0, 0.5, -0.4, -1.99), "CASH-LIKE")

    def test_band_and_nan(self):
        self.assertEqual(r.decide(0.2, 9.0, 1.0, 0.3, 9.0), "CASH-LIKE")
        self.assertEqual(r.decide(0.21, 9.0, 1.0, 0.3, 9.0), "ABOVE-CASH")
        self.assertEqual(r.decide(0.5, float("nan"), 2.0, 0.5, float("nan")), "CASH-LIKE")
        self.assertEqual(r.REGISTRY_LABEL["CASH-LIKE"], "NULL")
        self.assertEqual(r.REGISTRY_LABEL["ABOVE-CASH"], "PARTIAL")


class Summary(unittest.TestCase):
    def test_summary_on_a_synthetic_path(self):
        start = date(2026, 1, 1)
        pools = {"a": pool("a", base=7.3, first=start - timedelta(days=150), n=600)}
        dgs = flat(3.65, start - timedelta(days=200), 900)
        rows = r.simulate("T1", start, start + timedelta(days=99), pools, PRICES, dgs, GAS)
        s = r.summarize(rows, pools)
        self.assertAlmostEqual(s["haircut"]["1x"]["excess_bp_day"],
                               round(2.0 - 1.0 - r.HAIRCUT * 1e4 - 12.0 / 2000 / 100 * 1e4, 4), places=3)
        self.assertEqual(s["switches"], 1)
        self.assertEqual(s["tx"], 3)
        self.assertIn(s["verdict"], ("PASS", "ABOVE-CASH", "CASH-LIKE", "FAIL"))
        self.assertTrue(math.isfinite(s["max_drawdown_net1"]))
        c = r.pool_contributions(rows, pools, PRICES)
        self.assertAlmostEqual(c["a"], 100 * 7.3 / 100 / 365)


if __name__ == "__main__":
    unittest.main()
