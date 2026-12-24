"""R595: the hours, the payments, the gains and the words of scripts/run_vol_week.py, against figures worked out by hand."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_vol_week as W  # noqa: E402

T = pd.Timestamp


def book(rows):
    """rows: time, middle, rate shown."""
    return pd.DataFrame({"mid": [float(r[1]) for r in rows], "paid": [float(r[2]) for r in rows]}, index=pd.DatetimeIndex([T(r[0]) for r in rows]))


class Week(unittest.TestCase):
    def test_at_takes_the_first_row_within_ten_minutes(self):
        d = book([("2024-04-04 08:59:59", 1, 0), ("2024-04-04 09:00:00", 2, 0), ("2024-04-05 09:10:00", 3, 0), ("2024-04-06 09:10:01", 4, 0)])
        q = W.at(d, [T("2024-04-04 09:00"), T("2024-04-05 09:00"), T("2024-04-06 09:00"), T("2024-04-07 09:00")]).mid
        self.assertEqual(list(q[:2]), [2, 3])
        self.assertTrue(q[2:].isna().all())

    def test_charged_is_the_rate_of_the_hours_that_end(self):
        d = book([("2024-04-04 07:00", 1, .001), ("2024-04-04 07:59", 1, .002), ("2024-04-04 08:00", 1, .003), ("2024-04-04 15:59", 1, .004), ("2024-04-05 12:00", 1, .005)])
        f = W.charged(d)
        self.assertEqual([str(x)[5:13] for x in f.index], ["04-04 08", "04-04 16", "04-05 00", "04-05 08"])
        np.testing.assert_allclose(f, [.004, 0, 0, .005])                          # shown until 16:00; nothing shown from 16:00 to 08:00; shown at noon
        np.testing.assert_allclose(W.charged(d, "earlier"), [.002, .004, 0, 0])

    def test_a_week_by_hand(self):
        # Thursday 100, Saturday 97, Monday 101; a long pays 10 bp at each payment until Saturday 09:00, then a short pays 20; the payment of Thursday 08:00 (90) and of Monday 16:00 (70) are not ours
        rows = [("2024-04-04 07:30", 100, .5), ("2024-04-04 09:00", 100, .009)] + [(str(T("2024-04-04 16:01") + pd.Timedelta(hours=8 * k)), 99, .001 if k < 6 else -.002) for k in range(12)] + [("2024-04-06 09:00", 97, .001), ("2024-04-08 09:00", 101, -.002), ("2024-04-08 16:01", 101, .007), ("2024-04-09 01:00", 101, 0)]
        with mock.patch.object(W, "LAST", T("2024-04-04")):
            w = W.weeks(book(sorted(rows)))
            free = W.weeks(book(sorted(rows)), pay=None)
        self.assertEqual(list(w.index), [T("2024-04-04")])
        np.testing.assert_allclose(free.iloc[0], [.03, 101 / 97 - 1])
        np.testing.assert_allclose(w.iloc[0], [.03 + 6 * .001, 101 / 97 - 1 + 6 * .002])     # six payments in each half

    def test_first_day_is_a_thursday(self):
        self.assertEqual((W.FIRST.day_name(), W.LAST.day_name()), ("Thursday", "Thursday"))

    def test_pair(self):
        i = pd.date_range("2024-04-04", periods=3, freq="7D")
        a = pd.DataFrame({"short": [.01, .02, np.nan], "long": [.01, .02, .03]}, index=i)
        b = pd.DataFrame({"short": [.03, np.nan, .05], "long": [.03, .01, .05]}, index=i)
        np.testing.assert_allclose(W.pair([a, b]), [.04, .04, .10])

    def test_words(self):
        i = pd.date_range(W.FIRST, W.LAST, freq="7D")
        x = pd.Series(1e-3, index=i)
        for t, net, w in ((2., x, "PAYS"), (1.9, x, "UNDECIDED"), (3., x.where(i < W.RECENT, -1e-4), "UNDECIDED"), (-1., -x, "ABSENT"), (0., x * 0, "ABSENT")):
            with mock.patch.object(W.M, "nw", lambda g: t):
                self.assertEqual(W.word(net), w)
                self.assertEqual(W.left(net), "LEFT" if t >= 2 else "NOT SEEN")


if __name__ == "__main__":
    unittest.main()
