"""Known-answer tests for scripts/carry_cleanroom.py (CARRYAUDIT, 2026-12-22): hand-computed legs, units and signs,
then the engines (lab/xfund.py, lab/xfund_v2.py) against the clean room on the same invented inputs."""
import unittest

import numpy as np
import pandas as pd

from scripts import carry_cleanroom as cr

DAY, HOUR = cr.DAY, cr.HOUR


def flat_bars(n_days, price=100.0):
    return pd.DataFrame({"t": [k * DAY for k in range(n_days)], "open": [price] * n_days, "close": [price] * n_days})


def interval_change():
    """Day 1 settles every 8 h at 1e-4 (the 0.01%/8 h floor), day 2 every hour at 1.25e-5 (the same floor, hourly)."""
    t = [DAY + 8 * HOUR, DAY + 16 * HOUR, 2 * DAY] + [2 * DAY + k * HOUR for k in range(1, 25)]
    return pd.DataFrame({"t": t, "rate": [1e-4] * 3 + [1.25e-5] * 24})


def doubling_bars():
    """Day 0 at 100; day 1 climbs from 100 to 200 (linear inside the day); day 2 stays at 200."""
    return pd.DataFrame({"t": [0, DAY, 2 * DAY], "open": [100.0, 100.0, 200.0], "close": [100.0, 200.0, 200.0]})


def hourly(n=48, rate=1e-5, start=DAY):
    return pd.DataFrame({"t": [start + k * HOUR for k in range(1, n + 1)], "rate": [rate] * n})


class HandComputed(unittest.TestCase):
    def test_interval_change_needs_no_scaling(self):
        # 3 x 1e-4 = 3e-4 on day 1 and 24 x 1.25e-5 = 3e-4 on day 2, received by the short, paid by the long
        st = interval_change()
        short = cr.leg_cash(cr.Leg("gate", -1, DAY, 3 * DAY, qty_rule="fixed_notional"), st, flat_bars(4))
        long_ = cr.leg_cash(cr.Leg("gate", +1, DAY, 3 * DAY, qty_rule="fixed_notional"), st, flat_bars(4))
        by_day = cr.daily(short, 0)
        self.assertAlmostEqual(by_day[2], 3e-4, places=15)
        self.assertAlmostEqual(by_day[3], 3e-4, places=15)
        self.assertAlmostEqual(long_.cash.sum(), -6e-4, places=15)
        self.assertEqual(len(short), 27)

    def test_price_doubles(self):
        # short, q = 1/100. Day 1: sum_k 0.01 x (100 + 100 k/24) x 1e-5 = 1e-7 x (2400 + 1250) = 3.65e-4.
        # Day 2: 24 x 0.01 x 200 x 1e-5 = 4.8e-4. Fixed notional re-bases to q = 1/200 on day 2: 2.4e-4.
        st, bars = hourly(), doubling_bars()
        fq = cr.leg_cash(cr.Leg("hyperliquid", -1, DAY, 3 * DAY, qty_rule="fixed_qty"), st, bars)
        fn = cr.leg_cash(cr.Leg("hyperliquid", -1, DAY, 3 * DAY, qty_rule="fixed_notional"), st, bars)
        self.assertAlmostEqual(cr.daily(fq, 0)[2], 3.65e-4, places=15)
        self.assertAlmostEqual(cr.daily(fq, 0)[3], 4.8e-4, places=15)
        self.assertAlmostEqual(fq.cash.sum(), 8.45e-4, places=15)
        self.assertAlmostEqual(fn.cash.sum(), 6.05e-4, places=15)
        self.assertAlmostEqual(st.rate.sum(), 4.8e-4, places=15)        # the raw rate sum
        # price P&L of the short: fixed quantity -0.01 x (200 - 100) = -1; re-based: -(200/100 - 1) - 0 = -1
        self.assertAlmostEqual(cr.leg_price_pnl(cr.Leg("hyperliquid", -1, DAY, 3 * DAY), bars), -1.0, places=12)
        self.assertAlmostEqual(cr.leg_price_pnl(cr.Leg("hyperliquid", -1, DAY, 3 * DAY, qty_rule="fixed_notional"),
                                                bars), -1.0, places=12)

    def test_entry_and_exit_on_a_stamp(self):
        # 8 h venue: stamps at DAY (entry, not collected), +8 h, +16 h, 2 DAY (exit, collected), 2 DAY + 8 h (after)
        st = pd.DataFrame({"t": [DAY, DAY + 8 * HOUR, DAY + 16 * HOUR, 2 * DAY, 2 * DAY + 8 * HOUR],
                           "rate": [1e-4, 2e-4, 3e-4, 4e-4, 5e-4]})
        rows = cr.leg_cash(cr.Leg("binance", +1, DAY, 2 * DAY, qty_rule="fixed_notional"), st, flat_bars(4))
        self.assertEqual(rows.t.tolist(), [DAY + 8 * HOUR, DAY + 16 * HOUR, 2 * DAY])
        self.assertAlmostEqual(rows.cash.sum(), -9e-4, places=15)        # the long pays 2 + 3 + 4 bp
        # Hyperliquid stamps a few ms after the hour: floored, so the same rule holds
        st_hl = pd.DataFrame({"t": [DAY + 56, DAY + HOUR + 56, 2 * DAY + 56], "rate": [1e-5, 2e-5, 3e-5]})
        rows = cr.leg_cash(cr.Leg("hyperliquid", -1, DAY, 2 * DAY), st_hl, flat_bars(4))
        self.assertEqual(rows.t.tolist(), [DAY + HOUR, 2 * DAY])
        self.assertAlmostEqual(rows.cash.sum(), 5e-5, places=15)
        # Kraken accrues the rate stamped s over [s, s + 1 h): open over [DAY, DAY + 2.5 h) collects 1 + 1 + 0.5 hours
        st_k = pd.DataFrame({"t": [DAY + k * HOUR for k in range(-1, 4)], "rate": [1e-5] * 5})
        rows = cr.leg_cash(cr.Leg("kraken", -1, DAY, DAY + 5 * HOUR // 2), st_k, flat_bars(4))
        self.assertEqual(rows.share.tolist(), [1.0, 1.0, 0.5])
        self.assertAlmostEqual(rows.cash.sum(), 2.5e-5, places=15)

    def test_dead_contract(self):
        # Gate settles 8-hourly to day 3, then nothing for 4 days; a reused ticker reprints at 50x with 1%/8 h rates
        st = pd.DataFrame({"t": [DAY + k * 8 * HOUR for k in range(1, 7)] +
                           [7 * DAY + k * 8 * HOUR for k in range(1, 10)], "rate": [1e-4] * 6 + [1e-2] * 9})
        bars = pd.DataFrame({"t": [k * DAY for k in range(11)], "open": [100.0] * 7 + [5000.0] * 4,
                             "close": [100.0] * 7 + [5000.0] * 4})
        dead = cr.dead_after_gap(st, DAY, 10 * DAY)
        self.assertEqual(dead, 3 * DAY)
        leg = cr.Leg("gate", -1, DAY, 10 * DAY, dead_ms=dead)
        self.assertAlmostEqual(cr.leg_cash(leg, st, bars).cash.sum(), 6e-4, places=15)
        self.assertAlmostEqual(cr.leg_price_pnl(leg, bars), 0.0, places=12)
        alive = cr.Leg("gate", -1, DAY, 10 * DAY)                      # what booking the reprint would give
        self.assertAlmostEqual(cr.leg_price_pnl(alive, bars), -49.0, places=9)
        self.assertGreater(cr.leg_cash(alive, st, bars).cash.sum(), 4.0)
        self.assertIsNone(cr.dead_after_gap(hourly(), DAY, 3 * DAY))


class EngineParity(unittest.TestCase):
    """The engines against the clean room. lab/xfund.py books funding per unit of a daily re-based notional; lab/xfund_v2
    and v3 on a fixed base quantity at the day-start price."""

    def engine_daily(self, bars, st, nd, mod):
        from lab import xfund
        close, fresh = xfund.daily_prices(bars.t.to_numpy(np.float64), bars.close.to_numpy(np.float64),
                                          np.ones(len(bars)), 24 * HOUR, 0, nd)
        f, n = xfund.daily_funding(st.t.to_numpy(np.float64), st.rate.to_numpy(np.float64), 0, nd)
        return mod.Daily.build(close, fresh, f, n)

    def test_v1_equals_fixed_notional_over_an_interval_change(self):
        from lab import xfund
        st, bars = interval_change(), pd.DataFrame({"t": [k * DAY for k in range(4)], "open": [100, 120, 90, 300.0],
                                                     "close": [120, 90, 300, 310.0]})
        x = self.engine_daily(bars, st, 4, xfund)
        rows = cr.leg_cash(cr.Leg("gate", -1, DAY, 3 * DAY, qty_rule="fixed_notional"), st, bars, price_rule="start")
        by_day = cr.daily(rows, 0)
        for d in (2, 3):
            self.assertAlmostEqual(x.fund_on(d), by_day[d], places=15)

    def test_v2_equals_fixed_quantity_at_day_start_prices(self):
        from lab import xfund, xfund_v2
        # the short leg's price rises 5x over the hold, the long leg's with it; Gate long 8-hourly, HL short hourly
        nd = 6
        px = [100.0, 100.0, 180.0, 260.0, 420.0, 500.0]
        bars = pd.DataFrame({"t": [k * DAY for k in range(nd)], "open": px, "close": px[1:] + [500.0]})
        st_h = pd.DataFrame({"t": [DAY + k * HOUR + 56 for k in range(1, 4 * 24 + 1)], "rate": [2e-5] * 96})
        st_g = pd.DataFrame({"t": [DAY + k * 8 * HOUR for k in range(1, 13)], "rate": [5e-5] * 12})
        a, h = self.engine_daily(bars, st_g, nd, xfund_v2), self.engine_daily(bars, st_h, nd, xfund_v2)
        u = xfund.Universe(["X"], ["gate", "hyperliquid"], [[a, h]], 0, nd)
        p = xfund_v2.Position(0, 0, 1, 1, 0.1, pl_e=float(a.val[1]), ph_e=float(h.val[1]))
        book = xfund_v2.Book([0, 1], 14, 0.05, 1)
        book.open = [p]
        eng = {d + 1: book.interval(u, d)[1] for d in range(1, 5)}
        legs = [cr.Leg("gate", +1, DAY, 5 * DAY), cr.Leg("hyperliquid", -1, DAY, 5 * DAY)]
        cash = sum(cr.daily(cr.leg_cash(lg, s, bars, price_rule="start"), 0) for lg, s in zip(legs, (st_g, st_h)))
        for d in range(2, 6):
            self.assertAlmostEqual(eng[d], cash[d], places=14)
        raw = st_h.rate.sum() - st_g.rate.sum()                       # 96 x 2e-5 - 12 x 5e-5 = 1.32e-3
        self.assertAlmostEqual(raw, 1.32e-3, places=15)
        # current notional: (4.8e-4 - 1.5e-4) a day x day-start price / 100 = 3.3e-4 x (1 + 1.8 + 2.6 + 4.2) = 3.168e-3
        self.assertAlmostEqual(sum(eng.values()), 3.168e-3, places=15)


if __name__ == "__main__":
    unittest.main()
