"""Hand-computed cases for scripts/run_letf_close.py (R1410)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_letf_close as s  # noqa: E402

T = pd.Timestamp
HOURS = pd.date_range("2026-08-05", "2026-08-15", freq="h")


def path(*steps):
    """A price at 100 that changes at the given instants (seen from the first hour whose end is at or after them)."""
    x = pd.Series(100., HOURS)
    for when, value in steps:
        x[x.index >= T(when)] = value
    return x


def world(news, shares, paid=0.):
    price = {"XYZ100": news, "SMSN": shares, "SKHX": shares}
    pay = {c: pd.Series(paid if c == "SMSN" else 0., HOURS) for c in price}
    return price, pay


class Clock(unittest.TestCase):
    def test_new_york_close(self):
        self.assertEqual(s.new_york_close(T("2026-08-10")), T("2026-08-07 20:00"))    # Monday in Seoul: Friday in New York, summer time
        self.assertEqual(s.new_york_close(T("2026-11-03")), T("2026-11-02 21:00"))    # winter time since 1 November
        self.assertEqual(s.new_york_close(T("2026-09-08")), T("2026-09-04 20:00"))    # Labor Day on the 7th

    def test_seoul_days(self):
        self.assertEqual([f"{d:%m-%d}" for d in s.seoul("2026-10-01", "2026-10-12")], ["10-01", "10-02", "10-06", "10-07", "10-08", "10-12"])

    def test_old_price_is_missing(self):
        x = pd.Series([1., 2.], [T("2026-08-05 01:00"), T("2026-08-05 03:00")])
        self.assertEqual(s.at(x, T("2026-08-05 05:00")), 2)
        self.assertTrue(np.isnan(s.at(x, T("2026-08-05 06:00"))))


class Day(unittest.TestCase):
    """Seoul's 6, 7 and 10 August: the bet of the 7th is held from Friday 07:00 UTC to Monday 07:00 UTC; New York's night before it is 5 to 6 August, 20:00 UTC."""

    def row(self, news, shares, paid=0.):
        return s.table(*world(news, shares, paid), "2026-08-06", "2026-08-10").iloc[0]

    def test_sold_after_a_rise(self):
        """New York +0.5%: half a bet sold; the shares lose 2% and the Nasdaq 1% while it is held."""
        r = self.row(path(("2026-08-06 15:00", 100.5), ("2026-08-07 15:00", 99.495)), path(("2026-08-07 12:00", 98)))
        self.assertAlmostEqual(r.w, -.5)
        self.assertAlmostEqual(r.alone, 100)
        self.assertAlmostEqual(r.hedge, -80)                                    # 1.6 bought for each dollar sold
        self.assertAlmostEqual(r.net, 100 - 80 - 4)

    def test_full_bet_and_payments(self):
        """New York −3%: one bet bought, never more; 72 hourly payments of 1 bp on one of the two shares cost 36 bp."""
        r = self.row(path(("2026-08-06 15:00", 97)), path(), 1e-4)
        self.assertAlmostEqual(r.w, 1)
        self.assertAlmostEqual(r.paid, -36)
        self.assertAlmostEqual(r.net, -36 - 8)

    def test_payments_of_the_hedge(self):
        """One bet bought: 1.6 of Nasdaq is sold and receives 72 payments of 1 bp."""
        price, pay = world(path(("2026-08-06 15:00", 97)), path())
        pay["XYZ100"] = pd.Series(1e-4, HOURS)
        self.assertAlmostEqual(s.table(price, pay, "2026-08-06", "2026-08-10").paid.iloc[0], 1.6 * 72)

    def test_move_after_the_bet_is_not_seen(self):
        """What New York does after Seoul's open of the 7th changes no weight."""
        r = self.row(path(("2026-08-07 01:00", 110)), path())
        self.assertEqual(r.w, 0)

    def test_the_mark_is_seven_utc(self):
        """A jump of the shares at 07:00 belongs to the day before the bet; one at 08:00 to the bet."""
        news = path(("2026-08-06 15:00", 90))
        self.assertAlmostEqual(self.row(news, path(("2026-08-07 07:00", 110))).alone, 0)
        self.assertAlmostEqual(self.row(news, path(("2026-08-07 08:00", 110))).alone, 1000)


class Word(unittest.TestCase):
    def book(self, week, net_off=0.):
        """One gain a week on Mondays; costs of `net_off`."""
        i = pd.date_range("2026-08-03", periods=len(week), freq="7D")
        g = pd.Series(np.array(week, float), i)
        return pd.DataFrame({"gross": g, "net": g - net_off})

    def test_words(self):
        self.assertEqual(s.word(self.book([-1, 0, -1, 0])), "GONE")
        self.assertEqual(s.word(self.book([1, 2, 1, 2])), "PAYS")
        self.assertEqual(s.word(self.book([1, 2, 1, 2], 1.4)), "UNDECIDED")     # t 0.35
        self.assertEqual(s.word(self.book([0, 2, 0, 2])), "UNDECIDED")          # t 1.73 against 2.35
        self.assertEqual(s.word(self.book([1, 3, 1, 3])), "PAYS")               # t 3.46
        self.assertEqual(s.word(self.book([1, 2, 1, 2], 2)), "UNDECIDED")       # a gain that costs eat is not gone

    def test_week_sums(self):
        x = pd.Series([1., 2., 4.], [T("2026-08-03"), T("2026-08-07"), T("2026-08-10")])
        m, t, n = s.weekly(x)
        self.assertEqual(n, 2)
        self.assertAlmostEqual(m, 7 / 3)
        self.assertAlmostEqual(t, 3.5 / (.5 ** .5) / 2 ** -.5)                  # weeks 3 and 4

    def test_slope(self):
        i = pd.date_range("2026-08-03", periods=6)
        o = pd.DataFrame({"move": [1., -1, 2, 0, 1, -2], "after": [0., 1, 0, 1, 1, 0]}, index=i)
        o["next"] = -2 * o.move + 3 * o.after + [.1, -.1, 0, .1, -.1, 0]
        self.assertAlmostEqual(s.slope(o)[0], -2, delta=.1)


if __name__ == "__main__":
    unittest.main()
