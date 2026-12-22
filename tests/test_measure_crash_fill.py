import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import measure_crash_basis as cb  # noqa: E402
from scripts import measure_crash_fill as m  # noqa: E402


class Fill(unittest.TestCase):
    def test_first_common_minute_after_the_delay(self):
        a = {k * m.M: 100.0 + k for k in range(60)}
        b = {k * m.M: 200.0 + k for k in (3, 4, 9, 12)}
        self.assertEqual(m.fill(a, b, 0), (5 * m.M, 104.0, 204.0))      # the minute that ends five minutes later
        del b[4 * m.M]
        self.assertEqual(m.fill(a, b, 0), (10 * m.M, 109.0, 209.0))
        self.assertIsNone(m.fill(a, {40 * m.M: 1.0}, 0))

    def test_last_print_is_known_by_then(self):
        self.assertEqual(m.last({0: 1.0, m.M: 2.0, 2 * m.M: 3.0}, 2 * m.M), 2.0)


class Events(unittest.TestCase):
    def series(self, after):
        n = 400
        b = np.full(n, 100.0) * (1 + 1e-5 * (np.arange(n) % 2))
        a = b.copy()
        a[300], a[301] = 90.0, 100 * (1 - after)
        v = np.full(n, 10.0)
        return {"X": ((a, v, np.full(n, 2e6)), (b, v, None))}

    def test_a_gap_still_there_is_an_event_and_a_closed_one_is_not(self):
        e = m.events(self.series(0.03))
        self.assertEqual((len(e), e.e[0], e.q[0], e.sign[0]), (1, 301, 303, -1.0))   # A is cheap; back at 302, out at 303
        self.assertAlmostEqual(e.still_bp[0], 304.6, delta=1)
        self.assertEqual(len(m.events(self.series(0.015))), 0)

    def test_one_position_a_coin(self):
        s = self.series(0.1)
        s["X"][0][0][302:304] = 90.0                              # the parting lasts four hours: one event, not four
        e = m.events(s)
        self.assertEqual((e.e.tolist(), e.q.tolist()), ([301], [305]))

    def test_pnl_by_hand(self):
        ev = pd.DataFrame([{"coin": "X", "e": 0, "q": 2, "sign": -1.0, "hourly_bp": 0.0}])
        t1, t3 = cb.START + cb.H, cb.START + 3 * cb.H
        book = {"a": {t1 + 4 * m.M: 97.0, t3 + 4 * m.M: 99.0}, "b": {t1 + 4 * m.M: 100.0, t3 + 4 * m.M: 99.0}}
        with mock.patch.object(m, "minute_map", lambda v, s, t0, t: book[s]):
            d = m.price(ev, {"X": ("a", "b")}, "binance", "gate")
        self.assertAlmostEqual(d.gross[0], (99 / 97 - 1 + 1 - 99 / 100) * 1e4)       # long the cheap A, short B
        self.assertAlmostEqual(d.entry_raw_bp[0], -np.log(0.97) * 1e4)
        self.assertEqual(d.entry_min[0], 5)


if __name__ == "__main__":
    unittest.main()
