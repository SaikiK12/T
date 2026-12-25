"""Hand-computed cases for scripts/run_fund_weekend.py (R1407)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_fund_weekend as f  # noqa: E402

FRI = pd.Timestamp("2026-10-02", tz="America/New_York")


def book(ref, seen, enter, leave, friday=FRI):
    """Five-minute candles around the three instants: the last trade before each, then a different first trade after it."""
    a, b, c = f.clock(friday)
    m = pd.Timedelta("5min")
    rows = [(a - m, ref), (a, 999.0), (b - m, seen), (b, enter), (b + m, 999.0), (c - m, 999.0), (c, leave), (c + m, 999.0)]
    return pd.DataFrame([{"start": s, "end": s + m, "close": p} for s, p in rows])


class Rule(unittest.TestCase):
    def test_new_york_clock(self):
        utc = lambda d: [t.strftime("%m-%d %H:%M") for t in f.clock(pd.Timestamp(d, tz="America/New_York"))]  # noqa: E731
        self.assertEqual(utc("2026-10-02"), ["10-03 00:00", "10-04 20:00", "10-05 04:00"])
        self.assertEqual(utc("2026-10-30"), ["10-31 00:00", "11-01 21:00", "11-02 05:00"])   # winter time starts on that Sunday
        self.assertEqual((len(f.FRIDAYS_A), len(f.FRIDAYS_B)), (22, 6))

    def test_double_fund(self):
        """The share rises 1%; its double should rise 2% and rises 2.6%: sold against two dollars of the share."""
        b = {"F": book(100, 102.6, 102.5, 102.0), "U": book(50, 50.5, 50.5, 50.6)}
        x = f.one(b, "F", pd.Series({"U": 2.0}), FRI, {"F": 4.0, "U": 1.0}, None)
        self.assertAlmostEqual(x["gap"], 60 / 3)
        self.assertAlmostEqual(x["gross"], (1e4 * (1 - 102 / 102.5) + 2e4 * (50.6 / 50.5 - 1)) / 3)
        self.assertAlmostEqual(x["cost"], 2 * (4 + 2 * 1) / 3)
        self.assertTrue(x["trade"])                                            # 20 bp against twice 4
        self.assertEqual(x["day"], pd.Timestamp("2026-10-04"))

    def test_reverse_triple(self):
        """The share rises 1%; the fund that pays three times the reverse falls 2.4% only: sold, and the share is sold with it."""
        b = {"F": book(100, 97.6, 97.6, 97.0), "U": book(50, 50.5, 50.5, 50.5)}
        x = f.one(b, "F", pd.Series({"U": -3.0}), FRI, {"F": 1.0, "U": 1.0}, None)
        self.assertAlmostEqual(x["gap"], 60 / 4)
        self.assertAlmostEqual(x["gross"], 1e4 * (1 - 97 / 97.6) / 4)
        self.assertAlmostEqual(x["cost"], 2.0)

    def test_reset_of_the_multiple(self):
        """The share gains 2% between 16:00 and 20:00 on Friday: from there its triple is worth 3 x 1.02 / 1.06 times, its reverse triple −3 x 1.02 / 0.94."""
        close = pd.Timestamp("2026-10-02 20:00", tz="UTC")
        m = pd.Timedelta("5min")
        first = pd.DataFrame([{"start": close - m, "end": close, "close": 50.0}, {"start": close, "end": close + m, "close": 999.0}])
        u = pd.concat([first, book(51, 51.51, 51.51, 51.51)])
        self.assertAlmostEqual(f.multiple(u, 3, FRI), 3 * 1.02 / 1.06)
        self.assertAlmostEqual(f.multiple(u, -3, FRI), -3 * 1.02 / .94)
        fair = 100 * (1 + 3 * (51.51 / 50 - 1)) / 1.06                         # the fund was at 106 for a close at 100
        x = f.one({"F": book(100, fair, fair, fair), "U": u}, "F", pd.Series({"U": 3.0}), FRI, {"F": 1.0, "U": 1.0}, None, True)
        self.assertAlmostEqual(x["gap"], 0)
        self.assertGreater(abs(f.one({"F": book(100, fair, fair, fair), "U": u}, "F", pd.Series({"U": 3.0}), FRI, {"F": 1.0, "U": 1.0}, None)["gap"]), 2)

    def test_exit_that_never_comes(self):
        b = {"F": book(100, 102.6, 102.5, 102.0), "U": book(50, 50.5, 50.5, 50.6)}
        x = f.clock(FRI)[2]
        late = pd.concat([b["U"][b["U"].start < x - pd.Timedelta("1h")], pd.DataFrame([{"start": x + pd.Timedelta("5h"), "end": x + pd.Timedelta("5h5min"), "close": 50.6}])])
        full, slow = (f.one(b | {"U": u}, "F", pd.Series({"U": 2.0}), FRI, {"F": 4.0, "U": 1.0}, None) for u in (b["U"], late))
        self.assertAlmostEqual(full["gross"], slow["gross"])                   # five hours without a trade: the exit waits
        t = f.table(b | {"U": late.iloc[:-1]}, {"F": pd.Series({"U": 2.0})}, [FRI], {"F": 4.0, "U": 1.0}, None)
        self.assertTrue(np.isnan(t.gross[0]) and t.trade[0])
        self.assertEqual(f.report(t, "x", 1), ["x: no trade"])

    def test_table(self):
        """Two week-ends asked, one has prices; the gain after costs is the gain less one cost, then less two."""
        b = {"F": book(100, 102.6, 102.5, 102.0), "U": book(50, 50.5, 50.5, 50.6)}
        x = f.table(b, {"F": pd.Series({"U": 2.0}), "G": pd.Series({"U": 2.0})}, [FRI, pd.Timestamp("2026-10-09", tz="America/New_York")], {"F": 4.0, "U": 1.0}, None)
        self.assertEqual(len(x), 1)
        self.assertAlmostEqual(x.net[0], x.gross[0] - 4)
        self.assertAlmostEqual(x.net2[0], x.gross[0] - 8)

    def test_threshold_and_missing(self):
        b = {"F": book(100, 100.24, 100.24, 100), "U": book(50, 50, 50, 50)}
        side = {"F": 2.0, "U": 2.0}                                            # cost 4 bp of all legs, distance 8
        self.assertTrue(f.one(b, "F", pd.Series({"U": 2.0}), FRI, side, 7.9)["trade"])
        self.assertFalse(f.one(b, "F", pd.Series({"U": 2.0}), FRI, side, 8.1)["trade"])
        self.assertFalse(f.one(b, "F", pd.Series({"U": 2.0}), FRI, {"F": 2.1, "U": 2.0}, None)["trade"])
        gone = b | {"U": b["U"][b["U"].start < f.clock(FRI)[1]]}
        self.assertIsNone(f.one(gone, "F", pd.Series({"U": 2.0}), FRI, side, None))

    def test_hourly_and_four_hour_books(self):
        """The first trade of an hour is the price after the instant, the last one of the hour before is the price at it."""
        b = f.clock(FRI)[1]
        k = pd.DataFrame({"t": [int((b + pd.Timedelta(hours=h)).timestamp() * 1000) for h in (-1, 0)], "o": [1.0, 3.0], "c": [2.0, 4.0], "v": [1.0, 1.0]})
        o = f.opened(k)
        self.assertEqual((f.before(o, b), f.after(o, b)), (2.0, 3.0))
        o = f.opened(k.assign(v=[0.0, 1.0]))
        self.assertTrue(np.isnan(f.before(o, b)))
        four = f.opened4(pd.DataFrame({"t": [int((b + pd.Timedelta(hours=h)).timestamp() * 1000) for h in (-4, 0)], "o": [1.0, 3.0], "c": [2.0, 4.0], "v": [1.0, 1.0]}))
        self.assertEqual((f.before(four, b), f.after(four, b)), (2.0, 3.0))

    def test_recipe(self):
        rng, t = np.random.default_rng(3), pd.date_range("2026-08-03", periods=300, freq="4h", tz="UTC")
        m = pd.DataFrame(rng.normal(0, .01, (300, 2)), t, ["EWY", "HOOD"])
        m["KORU"] = 3 * m.EWY
        m.loc[m.index.dayofweek >= 5, "KORU"] = .5                             # week-ends must not enter
        got = f.recipes(np.exp(m.cumsum()).assign(**{c: np.nan for cs in f.COUSINS.values() for c in cs if c not in m} | {n: np.nan for n in f.COUSINS if n not in m}))
        self.assertEqual(list(got), ["KORU"])
        self.assertAlmostEqual(got["KORU"]["EWY"], 3.0)

    def test_words(self):
        def b(net, cost=4.0):
            d = pd.DataFrame({"day": pd.date_range("2026-06-14", periods=len(net), freq="7D"), "net": np.array(net, float), "trade": True})
            return d.assign(gross=d.net + cost, net2=d.net - cost)
        self.assertEqual(f.word(b([10, 12, 8, 11] * 4)), "PAYS")
        self.assertEqual(f.word(b([3, 4, 2, 3] * 4)), "RETURNS")              # over zero after costs, under it at twice the costs
        self.assertEqual(f.word(b([-3, 1, -3, 1] * 4)), "ABSENT")
        self.assertEqual(f.word(b([-1, 1, -1, 1] * 4)), "RETURNS")
        self.assertEqual(f.word(b([-30, 30, -31, 31] * 4)), "UNDECIDED")
        two = pd.concat([b([10, 12]), b([20, 22])])                            # a week-end's trades count once
        self.assertEqual(list(f.weekends(two, "net")), [15, 17])


if __name__ == "__main__":
    unittest.main()
