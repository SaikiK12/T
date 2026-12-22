import math
import unittest

import numpy as np
import pandas as pd

from lab import xfund_v2 as v2
from scripts import run_a_cashbasis as C
from scripts import run_a_levbook as LB
from scripts import run_a_wfcarry as R
from tests.test_run_a_wfcarry import END, ND, T0, noisy_prices, synth

DAY = R.DAY


def pair_legs(rate_hi=4e-5, rate_lo=0.0, seed=5):
    """Two perps of one asset at the same price path; gate funds more, so the book is long hyperliquid, short gate."""
    px = noisy_prices(ND - 1, seed)
    rates = {("gate", "AAA_USDT", "AAAUSDT"): rate_hi, ("hyperliquid", "AAA", "AAAUSDT"): rate_lo}
    fund, bars = synth(rates, {k: px for k in rates})
    return C.merge_legs(R.build_legs(fund, bars, t0=T0, end=END), [])


def flat_ranges(legs):
    """High and low equal to the close (no intraday move beyond close to close)."""
    c = np.vstack([s.close for s in legs.series])
    return c.copy(), c.copy()


class TestMargin(unittest.TestCase):
    def setUp(self):
        self.legs = pair_legs()
        self.lo_i = self.legs.names.index("hyperliquid|AAA")
        self.hi_i = self.legs.names.index("gate|AAA_USDT")
        self.d = 50
        v = self.legs.val
        self.p = v2.Position(0, self.lo_i, self.hi_i, self.d, 0.1, pl_e=float(v[self.lo_i, self.d]),
                             ph_e=float(v[self.hi_i, self.d]))

    def margin(self, lev, low_move, high_move=0.0, spot=None, policy="iso_daily"):
        hi, lo = flat_ranges(self.legs)
        c = self.legs.series[self.lo_i].close[self.d]
        lo[self.lo_i, self.d + 1] = c * (1 - low_move)                     # the long leg's venue wicks down
        hi[self.hi_i, self.d + 1] = self.legs.series[self.hi_i].close[self.d] * (1 + high_move)
        return LB.Margin(self.legs, hi, lo, lev, policy, spot)

    def test_liquidation_when_adverse_move_exhausts_the_leg_margin(self):
        m = self.margin(2, 0.40)
        self.assertEqual(m.start(self.d, [(self.p, {"asset": "AAAUSDT"})]), {})     # 50% margin survives 40%
        m = self.margin(3, 0.40)
        out = m.start(self.d, [(self.p, {"asset": "AAAUSDT"})])
        self.assertEqual(set(out), {id(self.p)})
        leg, loss = out[id(self.p)]
        self.assertEqual(leg, "lo")
        self.assertAlmostEqual(loss, -1.0 / 3.0)                                      # the leg's whole equity
        self.assertEqual(len(m.events), 1)
        m = self.margin(2, 0.4901)                                                     # 0.5 - 0.4901 < mm
        self.assertIn(id(self.p), m.start(self.d, [(self.p, {"asset": "AAAUSDT"})]))

    def test_no_margin_shared_across_venues(self):
        # the short leg on the other venue gains on the same day; its profit does not save the long leg
        m = self.margin(3, 0.40, high_move=0.0)
        out = m.start(self.d, [(self.p, {"asset": "AAAUSDT"})])
        self.assertEqual(out[id(self.p)][0], "lo")
        # only the short leg's own high can liquidate it
        m = self.margin(3, 0.0, high_move=0.40)
        self.assertEqual(m.start(self.d, [(self.p, {"asset": "AAAUSDT"})])[id(self.p)][0], "hi")
        # both venues wick on one day: both equities are lost
        m = self.margin(3, 0.40, high_move=0.40)
        leg, loss = m.start(self.d, [(self.p, {"asset": "AAAUSDT"})])[id(self.p)]
        self.assertEqual(len(m.events), 2)
        self.assertAlmostEqual(loss + m._survivor_pnl(self.p, self.d), -2.0 / 3.0)

    def test_funding_paid_counts_and_spot_is_never_liquidated(self):
        legs = pair_legs(rate_hi=4e-5, rate_lo=1e-3)        # the long leg pays 2.4% that day
        hi, lo = flat_ranges(legs)
        lo_i, hi_i = legs.names.index("hyperliquid|AAA"), legs.names.index("gate|AAA_USDT")
        d = 50
        p = v2.Position(0, lo_i, hi_i, d, 0.1, pl_e=float(legs.val[lo_i, d]), ph_e=float(legs.val[hi_i, d]))
        lo[lo_i, d + 1] = legs.series[lo_i].close[d] * (1 - 0.47)
        self.assertIn(id(p), LB.Margin(legs, hi, lo, 2, "iso_daily").start(d, [(p, {"asset": "A"})]))
        legs0 = pair_legs(rate_lo=0.0)
        self.assertEqual(LB.Margin(legs0, hi, lo, 2, "iso_daily").start(d, [(p, {"asset": "A"})]), {})
        spot = np.zeros(len(legs), bool)
        spot[lo_i] = True
        lo[lo_i, d + 1] = legs.series[lo_i].close[d] * 0.05
        self.assertEqual(LB.Margin(legs, hi, lo, 5, "iso_daily", spot).start(d, [(p, {"asset": "A"})]), {})

    def test_replay_closes_a_liquidated_pair_and_pays_the_survivor_leg(self):
        legs = pair_legs()
        cost = np.full(len(legs), 5e-4)
        pi, pj = R.all_pairs(legs)
        days = R.rebalance_days(legs.nd, t0=T0, lmax=14)
        tables = R.build_tables(legs, cost, pi, pj, 14, days)
        hooks = C.r600_hooks(legs, tables, 14)
        base, tr0, _ = C.replay(legs, cost, days, 1, *hooks)
        e = int(tr0.entry_day.iloc[0])
        X = e + 10
        hi, lo = flat_ranges(legs)
        lo_i = legs.names.index(tr0.long.iloc[0])
        lo[lo_i, X + 1] = legs.series[lo_i].close[X] * 0.5
        m = LB.Margin(legs, hi, lo, 3, "iso_daily")
        daily, tr, _ = C.replay(legs, cost, days, 1, *C.r600_hooks(legs, tables, 14), risk=m)
        self.assertEqual(tr.reason.iloc[0], "liquidated")
        self.assertEqual(int(tr.exit_day.iloc[0]), X + 1)
        self.assertAlmostEqual(tr.cost1.iloc[0], 3 * 5e-4)                  # entry 2 legs, exit the survivor only
        row = daily.set_index("day").loc[X]
        cur = legs.val[lo_i, X] / legs.val[lo_i, e]
        hi_i = legs.names.index(tr0.short.iloc[0])
        qh = 1.0 / legs.val[hi_i, e]
        short_pnl = -qh * (legs.val[hi_i, X + 1] - legs.val[hi_i, X]) + qh * legs.val[hi_i, X] * \
            legs.series[hi_i].fund_on(X + 1)
        self.assertAlmostEqual(row.gross, -cur / 3.0 + short_pnl, places=12)
        self.assertEqual(int(row.liquidated), 1)
        before = daily[daily.day < X]
        pd.testing.assert_frame_equal(before[["gross", "cost1"]], base[base.day < X][["gross", "cost1"]])

    def test_roe_and_equity_per_pair(self):
        d = pd.DataFrame({"gross": [0.01, -0.02], "cost1": [0.001, 0.0]})
        np.testing.assert_allclose(LB.roe(d, 2, 10, "perp_perp", 1.0), R.net_series(d, 2, 10))
        np.testing.assert_allclose(LB.roe(d, 2, 10, "spot_perp", 1.0), R.net_series(d, 2, 10))
        np.testing.assert_allclose(LB.roe(d, 1, 10, "perp_perp", 2.0), 2 * R.net_series(d, 1, 10))
        np.testing.assert_allclose(LB.roe(d, 1, 10, "spot_perp", 2.0), (d.gross - d.cost1) / (10 * 1.5))
        self.assertAlmostEqual(LB.max_drawdown([0.01, -0.03, 0.01, -0.01]), 0.03)


class TestCostsByStake(unittest.TestCase):
    def test_walk_the_book_cost_by_stake(self):
        rows = []
        for ts in (1, 2, 3, 4):
            rows.append({"ts": ts, "venue": "okx", "kind": "perp", "symbol": "AAA-USDT-SWAP", "asset": "AAAUSDT",
                         "buy_10k_bp": 2.0, "sell_10k_bp": 4.0, "buy_50k_bp": 5.0, "sell_50k_bp": 7.0,
                         "buy_250k_bp": 10.0 + ts, "sell_250k_bp": 12.0 + ts})
            rows.append({"ts": ts, "venue": "gate", "kind": "perp", "symbol": "AAA_USDT", "asset": "AAAUSDT",
                         "buy_10k_bp": 1.0, "sell_10k_bp": 1.0, "buy_50k_bp": 3.0, "sell_50k_bp": 3.0,
                         "buy_250k_bp": np.nan, "sell_250k_bp": np.nan})               # thinner than $250k
        books = pd.DataFrame(rows)
        legs = pair_legs()
        legs.names[legs.names.index("hyperliquid|AAA")] = "okx|AAA-USDT-SWAP"
        legs.venue[legs.venue == "hyperliquid"] = "okx"
        o, g = legs.names.index("okx|AAA-USDT-SWAP"), legs.names.index("gate|AAA_USDT")
        want = {"10k": 3e-4, "50k": 6e-4, "250k": 13.5e-4, "1m": 27e-4}
        for s, w in want.items():
            c, imp, _ = C.perp_costs(legs, books, s)
            self.assertAlmostEqual(imp[o], w)
            self.assertAlmostEqual(c[o], 5e-4 + w)
        for s, ok in (("10k", True), ("50k", True), ("250k", False), ("1m", False)):
            c, _, _ = C.perp_costs(legs, books, s)
            self.assertEqual(math.isfinite(c[g]), ok)


class TestSizing(unittest.TestCase):
    def test_no_trade_band(self):
        self.assertEqual(LB.band(1.0, 1.2), 1.0)
        self.assertEqual(LB.band(1.0, 1.3), 1.3)
        self.assertEqual(LB.band(2.0, 1.6), 2.0)
        self.assertEqual(LB.band(2.0, 1.4), 1.4)
        self.assertEqual(LB.band(2.0, 2.5), 2.0)            # exactly 25%: no change

    def test_schedule_needs_history_and_clips(self):
        rng = np.random.default_rng(0)
        days = np.arange(0, 400)
        r = 0.002 + rng.normal(0, 0.001, len(days))           # a steady positive book
        moves = {int(d): [0.02, 0.03] for d in days}
        sched, rows = LB.schedule(days, [100, 200, 300], r, moves)
        self.assertEqual(sched[100], 1.0)                      # fewer than 180 rows
        self.assertGreaterEqual(sched[200], 1.0)
        self.assertLessEqual(sched[300], 5.0)
        tgt, info = LB.target_leverage(r[:365], [0.02] * 100)
        self.assertEqual(tgt, float(np.clip(info["leverage"], 1, 5)))
        self.assertEqual(LB.target_leverage(-np.abs(r[:365]), [0.02])[0], 1.0)   # no growth: floor at 1
        f = LB.lev_fn({7: 2.0, 14: 3.0})
        self.assertEqual((f(6), f(7), f(13), f(14), f(99)), (1.0, 2.0, 2.0, 3.0, 3.0))


if __name__ == "__main__":
    unittest.main()
