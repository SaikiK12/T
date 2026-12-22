"""lab/xfund_v3: the reused-ticker fix (docs/reviews/track_a_carry_campaign_20261221.md section 3).

The NUUSDT fixture copies the shape of the real case (data/allvenue_funding/panel_bars_daily.parquet): long Binance
NUUSDT, short Gate NU_USDT near $0.52; Binance's last trade at $0.5265 (2022-02-15), Gate's at $0.544 (2022-02-16);
Gate reuses NU_USDT for a stock perp first printed at $14.672 (2026-10-19), Binance relists NUUSDT at $12.29
(2026-11-12). The 1,700-day gap is shortened to about 60 days; nothing in either engine depends on its length.
"""
import math
import unittest

import numpy as np

from lab import xfund as v1
from lab import xfund_v2 as v2
from lab import xfund_v3 as v3


def daily(close, fresh=None, rates=None, counts=None):
    nd = len(close)
    fresh = np.ones(nd, bool) if fresh is None else np.asarray(fresh, bool)
    f = np.zeros(nd) if rates is None else np.asarray(rates, float)
    n = np.ones(nd, np.int64) if counts is None else np.asarray(counts, np.int64)
    return v2.Daily.build(np.asarray(close, float), fresh, f, n)


def universe(series, names=("binance", "gate")):
    nd = len(series[0][0].close)
    return v1.Universe([f"C{i}" for i in range(len(series))], list(names), series, 0, nd, corr_days=3, corr_min=-2.0,
                       corr_obs=0)


def nu_fixture(nd=130, last_bin=40, last_gate=41, reuse_gate=100, relist_bin=110):
    """(binance Daily, gate Daily): both trade days 0..last, then nothing until the reused tickers print."""
    d = np.arange(nd)
    base = 0.52 * np.exp(0.01 * np.sin(d / 3.0))
    pb, pg = base * 0.999, base * 1.004
    pb[last_bin] = 0.5265
    pg[last_gate] = 0.544
    fb, fg = d <= last_bin, d <= last_gate
    pb[last_bin + 1:] = 0.5265                        # carried forward
    pg[last_gate + 1:] = 0.544
    pg[reuse_gate:] = 14.672 + 0.01 * (d[reuse_gate:] - reuse_gate)
    pb[relist_bin:] = 12.29 + 0.01 * (d[relist_bin:] - relist_bin)
    fg = fg | (d >= reuse_gate)
    fb = fb | (d >= relist_bin)
    rb = np.where(fb, 0.0001, 0.0)                    # funding per day; Gate pays more before the delisting
    rg = np.where(d <= last_gate, 0.001, np.where(fg, 0.0001, 0.0))
    return daily(pb, fb, rb, fb.astype(int)), daily(pg, fg, rg, fg.astype(int))


def run(mod, series, **kw):
    u = universe(series)
    book = mod.Book([0, 1], lookback=7, threshold=0.05, slots=1, **kw)
    w0 = mod.window_start(u, [0, 1], 7)
    rows, trades = mod.replay(u, book, w0)
    return rows, trades


class NUCase(unittest.TestCase):
    def test_v2_keeps_the_dead_pair_open_and_books_the_reused_ticker_jump(self):
        b, g = nu_fixture()
        _, trades = run(v2, [[b, g]])
        t = trades[0]
        self.assertEqual((t["long"], t["short"]), ("binance", "gate"))
        self.assertEqual(t["exit_day"], 100)          # open across 58 untraded days, until Gate's reused ticker prints
        self.assertEqual(t["reason"], "blowout")
        self.assertGreaterEqual(t["unobserved"], 58)
        # the short leg's jump 0.544 -> 14.672 on q = 1 / entry price: about -27 units of one leg's notional
        self.assertLess(t["price_pnl"], -25.0)

    def test_v3_closes_the_pair_after_stale_days_and_books_no_jump(self):
        b, g = nu_fixture()
        _, trades = run(v3, [[b, g]])
        t = trades[0]
        self.assertEqual(t["entry_day"], 7)
        self.assertEqual(t["reason"], "stale")
        self.assertEqual(t["exit_day"], 40 + v3.STALE_DAYS)   # Binance untraded on days 41, 42, 43
        self.assertGreater(t["price_pnl"], -0.2)
        self.assertEqual(t["jump_pnl"], 0.0)
        self.assertEqual(len(trades), 1)              # no re-entry on the reused tickers in this fixture

    def test_the_stale_rule_does_not_need_the_last_traded_day_of_the_file(self):
        b, g = nu_fixture()
        self.assertEqual((b.last_fresh, g.last_fresh), (129, 129))   # what v2's dead rule reads
        p = v3.Position(0, 0, 1, 7, 1.0, pl_e=float(b.val[7]), ph_e=float(g.val[7]))
        self.assertIsNone(v3.exit_reason(b, g, p, 42))
        self.assertEqual(v3.exit_reason(b, g, p, 43), "stale")
        self.assertEqual(v3.exit_reason(b, g, p, 43, stale_days=10), None)
        self.assertEqual(v3.exit_reason(b, g, p, 50, stale_days=10), "stale")


class IdentityAfterGap(unittest.TestCase):
    def fixture(self, reprint):
        """Gate misses day 20 only, then prints `reprint` x the Binance price from day 21 on."""
        nd = 40
        d = np.arange(nd)
        pb = 0.52 * np.exp(0.01 * np.sin(d / 3.0))
        pg = pb * 1.003
        fg = np.ones(nd, bool)
        fg[20] = False
        pg[20] = pg[19]
        pg[21:] = pb[21:] * reprint
        rb = np.full(nd, 0.0001)
        rg = np.full(nd, 0.001)
        rg[20] = 0.0
        return daily(pb, None, rb), daily(pg, fg, rg, fg.astype(int))

    def test_a_reused_ticker_after_a_one_day_gap_exits_as_identity_without_the_jump(self):
        b, g = self.fixture(reprint=28.0)
        _, t2 = run(v2, [[b, g]])
        _, t3 = run(v3, [[b, g]])
        self.assertEqual((t2[0]["exit_day"], t2[0]["reason"]), (21, "blowout"))
        self.assertLess(t2[0]["price_pnl"], -25.0)
        self.assertEqual((t3[0]["exit_day"], t3[0]["reason"]), (21, "identity"))
        self.assertGreater(t3[0]["price_pnl"], -0.1)
        self.assertLess(t3[0]["jump_pnl"], -25.0)     # what was not booked is kept for the reader

    def test_a_genuine_one_day_gap_keeps_the_pair_exactly_as_v2(self):
        b, g = self.fixture(reprint=1.003)
        r2, t2 = run(v2, [[b, g]])
        r3, t3 = run(v3, [[b, g]])
        self.assertEqual([(t["exit_day"], t["reason"]) for t in t2], [(t["exit_day"], t["reason"]) for t in t3])
        np.testing.assert_allclose(r2.gross.to_numpy(), r3.gross.to_numpy(), rtol=0, atol=1e-15)

    def test_the_lane_guard_is_rechecked_after_a_gap(self):
        b, g = self.fixture(reprint=1.003)
        calls = []

        def guard(p, e):
            calls.append(e)
            return False

        _, t3 = run(v3, [[b, g]], identity_fn=guard)
        self.assertEqual(calls, [21])
        self.assertEqual((t3[0]["exit_day"], t3[0]["reason"]), (21, "identity"))

    def test_a_v2_position_from_a_custom_runner_works(self):
        b, g = self.fixture(reprint=28.0)
        p = v2.Position(0, 0, 1, 7, 1.0, pl_e=float(b.val[7]), ph_e=float(g.val[7]))
        for d in range(7, 20):
            v3.interval_one(b, g, p, d)
        _, _, n = v3.interval_one(b, g, p, 20)
        self.assertEqual((p.gap_break, n), (21, 1))
        self.assertEqual(v3.exit_reason(b, g, p, 21), "identity")


class Parity(unittest.TestCase):
    def test_without_gaps_v3_equals_v2(self):
        rng = np.random.default_rng(3)
        nd, series = 200, []
        for c in range(6):
            p = 10.0 * np.exp(np.cumsum(rng.normal(0, 0.03, nd)))
            legs = []
            for v in range(3):
                px = p * np.exp(rng.normal(0, 0.002, nd))
                if v == 2:
                    px[60 + 20 * c:] *= 1.5                 # one leg dislocates: blowout exits in both engines
                legs.append(daily(px, None, rng.normal(0.0003 * v, 0.002, nd)))
            series.append(legs)
        u = universe(series, names=("a", "b", "c"))
        for l in (3, 7):
            b2 = v2.Book([0, 1, 2], lookback=l, threshold=0.05, slots=3)
            b3 = v3.Book([0, 1, 2], lookback=l, threshold=0.05, slots=3)
            w0 = v2.window_start(u, [0, 1, 2], l)
            r2, t2 = v2.replay(u, b2, w0)
            r3, t3 = v3.replay(u, b3, w0)
            self.assertGreater(len(t2), 5)
            self.assertIn("blowout", {x["reason"] for x in t2})
            np.testing.assert_allclose(r2[["gross", "funding", "legs", "held"]].to_numpy(),
                                       r3[["gross", "funding", "legs", "held"]].to_numpy(), rtol=0, atol=1e-15)
            self.assertEqual([{k: x[k] for k in x if k != "jump_pnl"} for x in t3], t2)


class Runs(unittest.TestCase):
    def test_untraded_runs(self):
        self.assertEqual(list(v3.untraded_runs([True, False, False, True, False])), [0, 1, 2, 0, 1])
        self.assertEqual(list(v3.untraded_runs([False, False, True])), [1, 2, 0])

    def test_gap_tolerance_is_the_blowout_bar(self):
        self.assertEqual(v3.GAP_TOL, v2.BLOWOUT)
        self.assertTrue(math.isclose(v3.BLOWOUT, 0.20))


if __name__ == "__main__":
    unittest.main()
