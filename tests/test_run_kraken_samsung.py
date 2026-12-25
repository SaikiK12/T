"""Hand-computed cases for scripts/run_kraken_samsung.py (R1409)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_kraken_samsung as s  # noqa: E402

T = pd.Timestamp
A, B = T("2026-10-01"), T("2026-10-15")
HOURS = pd.date_range(A - pd.Timedelta(days=8), B, freq="h", inclusive="left")


def flat(v):
    return pd.Series(float(v), HOURS)


class Book(unittest.TestCase):
    def test_sold_on_kraken(self):
        """24 bp a day: in on the first day; its hour of 16:00 is filled at its end; payments from 17:00 to the last hour; prices part by 10 bp at the end."""
        rho = flat(5)
        rho.iloc[-1] = 15
        o, t = s.book(flat(1), rho, A, B, cost=40)
        self.assertEqual((len(t), t.side[0], t["in"][0], t.out[0]), (1, 1, T("2026-10-01 17:00"), B))
        n = 13 * 24 + 7
        self.assertAlmostEqual(o.paid.sum(), n / 2)
        self.assertAlmostEqual(o.price.sum(), -10 / 2)
        self.assertAlmostEqual(o.cost.sum(), -40 / 2)
        self.assertAlmostEqual(o.cost.iloc[0], -10)
        self.assertAlmostEqual(o.price.iloc[-1], -5)
        self.assertAlmostEqual(o.held.sum(), n / 24)
        self.assertAlmostEqual(o.net.sum(), n / 2 - 5 - 20)

    def test_bought_on_kraken(self):
        rho = flat(5)
        rho.iloc[-1] = 15
        o, t = s.book(flat(-1), rho, A, B, cost=40)
        self.assertEqual(t.side[0], -1)
        self.assertAlmostEqual(o.price.sum(), 5)
        self.assertGreater(o.paid.sum(), 0)

    def test_bar_exit_and_return(self):
        """Seven days must pay the cost: 5.6 bp a day against 40. The gap turns on 5 October: out when the week's mean is under 2.42."""
        self.assertEqual(len(s.book(flat(5.6 / 24), flat(0), A, B, cost=40)[1]), 0)
        self.assertEqual(len(s.book(flat(5.8 / 24), flat(0), A, B, cost=40)[1]), 1)
        g = flat(1)
        g[g.index >= T("2026-10-05 16:00")] = 0
        o, t = s.book(g, flat(0), A, B, cost=40)
        self.assertEqual((len(t), t.out[0], t.why[0]), (1, T("2026-10-12 17:00"), "gap"))      # at 16:00 on 11 October a day of 24 bp is left, 3.4 a day; on the 12th, nothing
        self.assertAlmostEqual(o.cost.sum(), -20)
        g[g.index >= T("2026-10-05 16:00")] = -4
        self.assertEqual(list(s.book(g, flat(0), A, B, cost=40)[1].side), [1, -1])

    def test_fill_waits(self):
        rho = flat(0).drop(pd.date_range("2026-10-01 16:00", "2026-10-01 20:00", freq="h"))
        o, t = s.book(flat(1), rho, A, B, cost=40)
        self.assertEqual(t["in"][0], T("2026-10-01 22:00"))
        self.assertAlmostEqual(o.paid.iloc[0], 1)
        self.assertEqual(s.fill(rho[:0], A), (None, s.fill(rho[:0], A)[1]))
        self.assertEqual(len(s.book(flat(1), rho[:0], A, B)[1]), 0)

    def test_signal_sees_nothing_after(self):
        g = flat(1)
        g[g.index >= T("2026-10-03 16:00")] = 99
        self.assertAlmostEqual(s.signal(g, T("2026-10-03 16:00")), 24)
        self.assertTrue(np.isnan(s.signal(g[g.index >= T("2026-09-28")], T("2026-10-03 16:00"))))

    def test_series(self):
        ms = lambda x: int(T(x).timestamp() * 1000)                          # noqa: E731
        kr = pd.DataFrame({"t": [ms("2026-10-01 01:00"), ms("2026-10-01 02:00")], "rate": [3e-4, 9e-4]})
        xyz = pd.DataFrame({"t": [ms("2026-10-01 01:00") + 90, ms("2026-10-01 03:00")], "rate": [1e-4, 0]})
        c = pd.DataFrame({"t": [ms("2026-10-01 01:00"), ms("2026-10-01 02:00")], "close": [101., 100.], "volume": [2, 0]})
        x = pd.DataFrame({"t": [ms("2026-10-01 01:00"), ms("2026-10-01 02:00")], "c": [100., 100.], "v": [1, 1]})
        gap, rho = s.series(kr, xyz, c, x)
        self.assertEqual((len(gap), len(rho)), (1, 1))
        self.assertAlmostEqual(gap.iloc[0], 2)
        self.assertAlmostEqual(rho.iloc[0], 1e4 * np.log(1.01))

    def test_words(self):
        d = pd.date_range(A, periods=41)
        f = lambda paid, cost: pd.DataFrame({"paid": paid, "price": 0., "cost": -cost, "net": np.asarray(paid) - cost}, index=d)   # noqa: E731
        wave = np.where(np.arange(41) // 7 % 2, 2., 1.)
        self.assertEqual(s.word(f(np.full(41, 1.2), 0)), "ABSENT")
        self.assertEqual(s.word(f(wave * 4, 1)), "PAYS")
        self.assertEqual(s.word(f(wave * 4, 5)), "UNDECIDED")
        weak = np.where(np.arange(41) // 7 % 2, 11., -4.)                   # weeks of 77 and -28: a mean above cash, t under one
        self.assertEqual(s.word(f(weak, 0)), "UNDECIDED")
        m, t, n = s.weekly(pd.Series(wave, d))
        self.assertEqual(n, 6)                                               # five weeks and the last six days
        w = np.array([1, 2, 1, 2, 1, 2.])
        self.assertAlmostEqual(t, w.mean() / w.std(ddof=1) * 6 ** .5)
        self.assertEqual(s.weekly(pd.Series(wave[:39], d[:39]))[2], 5)       # four days are not a block


if __name__ == "__main__":
    unittest.main()
