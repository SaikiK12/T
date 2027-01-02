"""Hand cases for R1452's runner: each formula of the page, on made-up minutes."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_futures as r  # noqa: E402

SAT = pd.Timestamp("2026-07-11")                                      # New York is four hours behind: shut from Friday 21:00 to Sunday 22:00, out by Monday 00:00 UTC


def tape(moves, coin="SILVER", first="2026-07-03", volume=1e3):
    """Price 100 each minute of the closed days from `first`, except {minute: (low, high, close)}."""
    d = pd.date_range(first, "2026-07-13 02:00", freq="min")
    x = pd.DataFrame(dict(coin=coin, d=d, open=100., high=100., low=100., close=100., volume=float(volume)))
    for at, (low, high, close) in moves.items():
        x.loc[x.d == pd.Timestamp(at), ["low", "high", "close"]] = low, high, close
        x.loc[x.d > pd.Timestamp(at), ["low", "high", "close"]] = close
    return x


class Rule(unittest.TestCase):
    def fills(self, moves, **kw):
        keep = {k: kw.pop(k) for k in ("coin", "first", "volume") if k in kw}
        q, _ = r.play(tape(moves, **keep), **kw)
        return q[q.s == SAT].reset_index(drop=True)

    def test_clock_of_new_york_in_summer_and_in_winter(self):
        self.assertEqual([str(v) for v in r.shut(SAT)], ["2026-07-10 21:00:00", "2026-07-12 22:00:00", "2026-07-13 00:00:00"])
        self.assertEqual([str(v) for v in r.shut(pd.Timestamp("2026-01-10"))], ["2026-01-09 22:00:00", "2026-01-11 23:00:00", "2026-01-12 01:00:00"])
        self.assertEqual([str(v) for v in r.open_market(SAT)], ["2026-07-10 00:00:00", "2026-07-10 18:00:00", "2026-07-10 21:00:00"])

    def test_purchase_served_at_its_own_price_and_left_at_the_last_price(self):
        q = self.fills({"2026-07-11 06:10": (98.8, 100., 99.2), "2026-07-12 23:59": (99.5, 99.5, 99.5), "2026-07-13 00:00": (90., 90., 90.)})
        self.assertEqual((len(q), q.side[0], str(q.t[0])), (1, 1, "2026-07-11 06:10:00"))
        self.assertAlmostEqual(q.gross[0], (99.5 / 99. - 1) * 1e4)

    def test_sale_is_the_mirror(self):
        q = self.fills({"2026-07-11 06:10": (100., 101.2, 100.8), "2026-07-12 23:59": (100.5, 100.5, 100.5)})
        self.assertEqual((len(q), q.side[0]), (1, -1))
        self.assertAlmostEqual(q.gross[0], -(100.5 / 101. - 1) * 1e4)

    def test_must_go_five_points_past(self):
        self.assertEqual(len(self.fills({"2026-07-11 06:10": (98.96, 100., 100.)})), 0)     # 99 x 0.9995 = 98.9505
        self.assertEqual(len(self.fills({"2026-07-11 06:10": (98.94, 100., 100.)})), 1)
        self.assertEqual(len(self.fills({"2026-07-11 06:10": (100., 101.04, 100.)})), 0)    # 101 x 1.0005 = 101.0505
        self.assertEqual(len(self.fills({"2026-07-11 06:10": (100., 101.06, 100.)})), 1)

    def test_a_thousand_dollars_must_trade_past(self):
        self.assertEqual(len(self.fills({"2026-07-11 06:10": (98.8, 100., 100.)}, volume=9)), 0)
        self.assertEqual(len(self.fills({"2026-07-11 06:10": (98.8, 100., 100.)}, volume=10)), 1)
        q = self.fills({"2026-07-11 06:10": (98.8, 100., 100.), "2026-07-11 07:10": (98.8, 100., 100.)}, volume=5)
        self.assertEqual(str(q.t[0]), "2026-07-11 07:10:00")                                 # the sum of the two minutes

    def test_moved_every_four_hours_to_the_last_trade(self):
        # 21:00, 01:00, 05:00: a slide of 0.8 then 0.8 never meets an order that follows it, but does meet one set on Friday's close
        slide = {"2026-07-11 00:30": (99.2, 100., 99.2), "2026-07-11 02:30": (98.4, 99.2, 98.4)}
        self.assertEqual(len(self.fills(slide)), 0)
        self.assertEqual(len(self.fills(slide, ref="friday")), 1)

    def test_not_served_in_its_first_minute(self):
        self.assertEqual(len(self.fills({"2026-07-11 01:00": (98.8, 100., 100.)})), 0)
        self.assertEqual(len(self.fills({"2026-07-11 01:01": (98.8, 100., 100.)})), 1)

    def test_one_fill_a_side_and_nothing_after_the_reopening(self):
        q = self.fills({"2026-07-11 06:10": (98.8, 100., 100.), "2026-07-11 12:10": (98.8, 100., 100.), "2026-07-11 13:10": (100., 101.2, 100.)})
        self.assertEqual(sorted(q.side), [-1, 1])
        self.assertEqual(len(self.fills({"2026-07-12 22:00": (98.8, 100., 100.)})), 0)
        self.assertEqual(len(self.fills({"2026-07-12 21:59": (98.8, 100., 100.)})), 1)

    def test_only_saturdays_make_a_weekend(self):
        self.assertEqual([str(s.date()) for s in r.play(tape({}))[1]], ["2026-07-04", "2026-07-11"])

    def test_a_contract_enters_after_seven_days(self):
        drop = {"2026-07-11 06:10": (98.8, 100., 100.)}
        self.assertEqual(len(self.fills(drop, first="2026-07-04 00:00")), 1)
        self.assertEqual(len(self.fills(drop, first="2026-07-04 00:01")), 0)

    def test_hard_and_late_ways_out(self):
        m = {"2026-07-11 06:10": (98.8, 100., 99.2), "2026-07-12 23:59": (99.1, 99.7, 99.5), "2026-07-13 00:10": (99.8, 99.8, 99.8)}
        self.assertAlmostEqual(self.fills(m, hard=True).gross[0], (99.1 / 99. - 1) * 1e4)
        self.assertAlmostEqual(self.fills(m, late=15).gross[0], (99.8 / 99. - 1) * 1e4)


class Account(unittest.TestCase):
    def test_costs_share_of_capital_and_empty_weekends(self):
        sats = [SAT, SAT + pd.Timedelta(days=7), SAT + pd.Timedelta(days=14)]
        q = pd.DataFrame(dict(s=[SAT, SAT], coin=["SILVER", "GOLD"], side=[1, 1], gross=[25., 35.], t=[1, 2]))
        self.assertEqual(list(r.book(q, sats)[0]), [.5 * 20 + .5 * 20, 0., 0.])
        self.assertEqual(r.book(q, sats, 2.)[0].iloc[0], .5 * 15 + .5 * 5)
        self.assertEqual(r.COST, dict(GOLD=15., JP225=10., GBP=10., PALLADIUM=10.))
        self.assertEqual(len(r.book(q, sats, 1., sats[1])[0]), 2)

    def test_only_the_first_eight_fills(self):
        q = pd.DataFrame(dict(s=SAT, coin="SILVER", side=1, gross=[5.] * 8 + [1005.], t=range(9)))
        self.assertEqual(r.book(q.sample(frac=1, random_state=1), [SAT])[0].iloc[0], 0.)

    def test_words(self):
        self.assertEqual(r.word(pd.Series([1., 2., 3., 2.]))[0], "PAYS")
        self.assertEqual(r.word(pd.Series([-1., 1., -2.]))[0], "LOSES")
        self.assertEqual(r.word(pd.Series([-1., 3., 0., -1.5]))[0], "UNDECIDED")
        self.assertEqual(r.word(pd.Series([0., 0., 1., 2., -1., 1.]))[0], "UNDECIDED")      # t 1.17: above the 20% bar, under the 5% one
        e = pd.Series(np.r_[np.zeros(10), np.ones(10)])
        self.assertAlmostEqual(r.word(e)[1], .5 / e.std(ddof=1) * 20 ** .5)


if __name__ == "__main__":
    unittest.main()
