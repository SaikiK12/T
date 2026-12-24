"""R593: the words, the dates and the week table of scripts/run_vol_paper.py."""
import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_vol_paper as P  # noqa: E402

H = P.HOUR


class Paper(unittest.TestCase):
    def test_weeks_and_dates(self):
        for k, n in ((1, 38), (2, 77)):
            f = pd.date_range(P.FIRST, P.LAST[k], freq="W-FRI")
            self.assertEqual((len(f), f"{f[0]:%Y-%m-%d}", f"{f[-1]:%Y-%m-%d}"), (n, P.FIRST, P.LAST[k]))
            self.assertGreater(P.DATE[k], (f[-1] + pd.Timedelta(days=9)).date())
        if dt.date.today() < P.DATE[1]:
            with self.assertRaises(SystemExit):
                P.look(1)

    def test_words(self):
        x = np.tile([1., -1.], 40)
        with mock.patch.object(P.M, "nw", lambda g: g[0]):
            w = lambda t, k, m=1.: P.word(np.r_[t, np.full(9, m)], k)
            self.assertEqual([w(2.3, 1), w(2.2, 1), w(-.9, 1), w(-1., 1)], ["PAYS", "GO ON", "GO ON", "STOP"])
            self.assertEqual([w(1.75, 2), w(1.7, 2), w(1., 2, -1.), w(-2., 2, 1.)], ["PAYS", "UNDECIDED", "GONE", "UNDECIDED"])
        self.assertEqual(P.word(x, 2), "GONE")

    def test_prices_and_rows(self):
        gap = None
        d = pd.Timestamp("2025-03-07")
        t0 = int(d.value // 10 ** 6)

        def table(path):
            if "funding" in path:
                return pd.DataFrame({0: [float(t0 + 16 * H + 3)], 1: [8], 2: ["0.001"]}) if gap is None else None
            a = int(pd.Timestamp(path[-14:-4]).value // 10 ** 6)
            return pd.DataFrame({0: [float(a + i * H) for i in range(24)], 1: 0, 2: 0, 3: 0, 4: [str(100. + (a + i * H >= t0 + 174 * H)) for i in range(24)]})

        def trades(cur, a, b):
            self.assertEqual((cur, a, b), ("USDC", t0 + 8 * H, t0 + 20 * H))
            c = P.M.V.bs(100., 100., 166.5 / 8760, .6)[0]
            return [["1", t0 + 9 * H + H // 2, "SOL_USDC-14MAR25-100-C", c, c, 60., 100., "sell", 10.]]
        with mock.patch.object(P, "table", table), mock.patch.object(P.D, "days", trades):
            S, F, R = P.prices("SOL", d, d + pd.Timedelta(days=7))
            k = (t0 + 175 * H - P.M.T0) // H                         # the bar that opens at +174 h closes at +175 h
            self.assertEqual((S[k - 1], S[k], list(F), list(R)), (100., 101., [t0 + 16 * H], [.001]))
            (r,) = P.rows("2025-03-07", "2025-03-07", ("SOL",))
            with mock.patch.object(P.D, "days", lambda *_: []), self.assertRaisesRegex(RuntimeError, "no option trade on .*2025-03-07"):
                P.rows("2025-03-07", "2025-03-07", ("SOL",))
            gap = 1
            with self.assertRaisesRegex(RuntimeError, "month of funding"):
                P.prices("SOL", d, d)
        self.assertAlmostEqual(r["iv"], 60, 5)
        c, p, _ = P.M.V.bs(100., 100., 166 / 8760, .6)
        q = lambda h: 2 * P.M.V.ncdf(P.M.V.bs(100., 100., h / 8760, .6)[2]) - 1
        self.assertAlmostEqual(r["gross"], 100 * (c + p - 1 + q(2) - q(161) * .1), 3)    # up by 1 in the last hour but one; funding 0.1% at 16:00
        self.assertGreater(r["one"], r["cost"])


if __name__ == "__main__":
    unittest.main()
