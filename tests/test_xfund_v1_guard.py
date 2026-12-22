"""lab/xfund (v1) has v2's dead-leg / reused-ticker flaw; lab/xfund_v1_guard removes it (tests/test_xfund_v3.py's
NUUSDT fixture: long Binance, short Gate near $0.52; Gate reuses NU_USDT at $14.672 on day 100, Binance relists NUUSDT
at $12.29 on day 110; both stop trading on days 40/41)."""
import math
import unittest

import numpy as np

from lab import xfund as v1
from lab import xfund_v1_guard as guard


def daily(close, fresh=None, rates=None, counts=None):
    nd = len(close)
    fresh = np.ones(nd, bool) if fresh is None else np.asarray(fresh, bool)
    f = np.zeros(nd) if rates is None else np.asarray(rates, float)
    n = np.ones(nd, np.int64) if counts is None else np.asarray(counts, np.int64)
    return v1.Daily.build(np.asarray(close, float), fresh, f, n)


def universe(series, names=("binance", "gate")):
    nd = len(series[0][0].close)
    return v1.Universe([f"C{i}" for i in range(len(series))], list(names), series, 0, nd, corr_days=3, corr_min=-2.0,
                       corr_obs=0)


def nu_fixture(nd=130, last_bin=40, last_gate=41, reuse_gate=100, relist_bin=110):
    d = np.arange(nd)
    base = 0.52 * np.exp(0.01 * np.sin(d / 3.0))
    pb, pg = base * 0.999, base * 1.004
    pb[last_bin], pg[last_gate] = 0.5265, 0.544
    fb, fg = d <= last_bin, d <= last_gate
    pb[last_bin + 1:], pg[last_gate + 1:] = 0.5265, 0.544
    pg[reuse_gate:] = 14.672 + 0.01 * (d[reuse_gate:] - reuse_gate)
    pb[relist_bin:] = 12.29 + 0.01 * (d[relist_bin:] - relist_bin)
    fg, fb = fg | (d >= reuse_gate), fb | (d >= relist_bin)
    rb = np.where(fb, 0.0001, 0.0)
    rg = np.where(d <= last_gate, 0.001, np.where(fg, 0.0001, 0.0))
    return daily(pb, fb, rb, fb.astype(int)), daily(pg, fg, rg, fg.astype(int))


def run(series, guarded, names=("binance", "gate"), vset=(0, 1), lookback=7, slots=1):
    u = universe(series, names)
    book = v1.Book(list(vset), lookback=lookback, threshold=0.05, slots=slots)
    w0 = v1.window_start(u, list(vset), lookback)
    return (guard.replay if guarded else v1.replay)(u, book, w0)


def one_day_gap(reprint=None, step_from=21, gap=True):
    """Gate misses day 20 (if gap), then prints `reprint` x Binance's price from day step_from on."""
    nd = 40
    d = np.arange(nd)
    pb = 0.52 * np.exp(0.01 * np.sin(d / 3.0))
    pg = pb * 1.003
    fg = np.ones(nd, bool)
    if gap:
        fg[step_from - 1] = False
        pg[step_from - 1] = pg[step_from - 2]
    if reprint is not None:
        pg[step_from:] = pb[step_from:] * reprint
    rb, rg = np.full(nd, 0.0001), np.full(nd, 0.001)
    rg[~fg] = 0.0
    return daily(pb, None, rb), daily(pg, fg, rg, fg.astype(int))


class V1Flaw(unittest.TestCase):
    def test_v1_keeps_the_dead_pair_open_and_books_both_reprints(self):
        b, g = nu_fixture()
        self.assertEqual((b.last_fresh, g.last_fresh), (129, 129))      # what v1's dead rule reads
        rows, trades = run([[b, g]], guarded=False)
        t = trades[0]
        self.assertEqual((t["long"], t["short"], t["entry_day"]), ("binance", "gate", 7))
        self.assertGreater(t["exit_day"], 110)        # open across 58 untraded days, past both reprints
        self.assertFalse(t["forced"])
        r = rows.set_index("day").gross
        # the short leg's re-based return 0.544 -> 14.672 on day 99 -> 100, the long's 0.5265 -> 12.29 on 109 -> 110
        self.assertAlmostEqual(r[99], -(14.672 / 0.544 - 1) + 0.0001, places=9)
        self.assertAlmostEqual(r[109], 12.29 / 0.5265 - 1, delta=0.01)
        self.assertLess(r[99], -25.0)
        self.assertGreater(r[109], 22.0)

    def test_the_guard_closes_the_pair_on_the_third_untraded_day(self):
        b, g = nu_fixture()
        rows, trades = run([[b, g]], guarded=True)
        t = trades[0]
        self.assertEqual((t["exit_day"], t["reason"], t["forced"]), (43, "stale", True))
        self.assertLess(rows.gross.abs().max(), 0.05)
        self.assertEqual(len(trades), 1)              # no re-entry on the reused tickers in this fixture

    def test_guard_stale_rule_is_carrylanes_rule(self):
        # lab/carrylane.py:695: stale = dd >= sd - 1 and not x.fresh[dd - sd + 1: dd + 1].any()
        rng = np.random.default_rng(5)
        for _ in range(50):
            fresh = rng.random(60) < 0.6
            x = daily(np.ones(60), fresh)
            for sd in (1, 3, 5):
                for dd in range(60):
                    ref = dd >= sd - 1 and not x.fresh[dd - sd + 1: dd + 1].any()
                    self.assertEqual(guard.stale(x, dd, sd), ref)


class Identity(unittest.TestCase):
    def test_reuse_after_a_one_day_gap_is_held_flat_and_exits(self):
        b, g = one_day_gap(reprint=28.0)
        r1, t1 = run([[b, g]], guarded=False)
        r2, t2 = run([[b, g]], guarded=True)
        self.assertLess(r1.set_index("day").gross[20], -25.0)            # v1 books the reused ticker's print
        self.assertEqual((t2[0]["exit_day"], t2[0]["reason"]), (21, "identity"))
        self.assertGreater(r2.set_index("day").gross[20], -0.01)
        self.assertLess(t2[0]["jump_pnl"], -25.0)                         # what was not booked is kept

    def test_a_genuine_one_day_gap_is_booked_exactly_as_v1(self):
        b, g = one_day_gap(reprint=1.003)
        r1, t1 = run([[b, g]], guarded=False)
        r2, t2 = run([[b, g]], guarded=True)
        np.testing.assert_allclose(r1.gross.to_numpy(), r2.gross.to_numpy(), rtol=0, atol=1e-15)
        self.assertEqual([(t["entry_day"], t["exit_day"]) for t in t1], [(t["entry_day"], t["exit_day"]) for t in t2])

    def test_a_redenomination_without_a_gap_is_caught_and_a_real_dislocation_is_not(self):
        b, g = one_day_gap(reprint=1.003 / 1000, gap=False)          # Gate quotes 1000 contracts as one from day 21
        r1, _ = run([[b, g]], guarded=False)
        r2, t2 = run([[b, g]], guarded=True)
        self.assertGreater(r1.set_index("day").gross[20], 0.99)          # v1 books the short leg's -99.9% as a gain
        self.assertEqual((t2[0]["exit_day"], t2[0]["reason"]), (21, "identity"))
        self.assertLess(abs(r2.set_index("day").gross[20]), 0.01)
        b, g = one_day_gap(reprint=1.003 * 1.3, gap=False)            # a 30% move of one venue: kept, as v1
        r1, t1 = run([[b, g]], guarded=False)
        r2, t2 = run([[b, g]], guarded=True)
        np.testing.assert_allclose(r1.gross.to_numpy(), r2.gross.to_numpy(), rtol=0, atol=1e-15)

    def test_breaks_reports_before_booking(self):
        b, g = one_day_gap(reprint=28.0)
        u = universe([[b, g]])
        book = v1.Book([0, 1], 7, 0.05, 1)
        book.open = [v1.Position(0, 0, 1, 7, 1.0)]
        self.assertEqual(guard.breaks(u, book, 19), [])
        (p, why, step), = guard.breaks(u, book, 20)
        self.assertEqual(why, "gap")
        self.assertAlmostEqual(step, -math.log(28.0 / 1.003), places=9)   # long/short ratio falls by 28 / 1.003


class Parity(unittest.TestCase):
    def test_without_gaps_or_power_of_ten_steps_the_guard_equals_v1(self):
        rng = np.random.default_rng(3)
        nd, series = 200, []
        for c in range(6):
            p = 10.0 * np.exp(np.cumsum(rng.normal(0, 0.03, nd)))
            legs = []
            for v in range(3):
                px = p * np.exp(rng.normal(0, 0.002, nd))
                if v == 2:
                    px[60 + 20 * c:] *= 1.5
                legs.append(daily(px, None, rng.normal(0.0003 * v, 0.002, nd)))
            series.append(legs)
        for lb in (3, 7):
            r1, t1 = run(series, False, names=("a", "b", "c"), vset=(0, 1, 2), lookback=lb, slots=3)
            r2, t2 = run(series, True, names=("a", "b", "c"), vset=(0, 1, 2), lookback=lb, slots=3)
            self.assertGreater(len(t1), 5)
            np.testing.assert_allclose(r1[["gross", "funding", "legs", "held"]].to_numpy(),
                                       r2[["gross", "funding", "legs", "held"]].to_numpy(), rtol=0, atol=1e-15)
            self.assertEqual([{k: x[k] for k in x if k not in ("reason", "jump_pnl")} for x in t2], t1)

    def test_pow10(self):
        self.assertEqual(guard.pow10(math.log(1000)), 3)
        self.assertEqual(guard.pow10(-math.log(1000) + 0.1), -3)
        self.assertEqual(guard.pow10(math.log(1.3)), 0)
        self.assertEqual(guard.pow10(math.nan), 0)


if __name__ == "__main__":
    unittest.main()
