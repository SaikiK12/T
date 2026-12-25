"""Hand-computed cases for scripts/run_two_clocks_fwd.py (R1406)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_two_clocks as r  # noqa: E402
import run_two_clocks_fwd as f  # noqa: E402

T = pd.Timestamp
W = pd.Series([.5, -.3, -.2], ["EWY", "SMSN", "SKHX"])


class Rule(unittest.TestCase):
    def test_openings(self):
        a, b = dict(f.openings(*f.CANDLES)), dict(f.openings(f.QUOTES, f.LOOKS[2][0]))
        self.assertEqual((len(a), len(b)), (27, 54))
        self.assertEqual(a[T("2026-10-06")], T("2026-10-02"))                 # Seoul shut on Monday the 5th
        self.assertEqual(b[T("2027-01-04")], T("2026-12-30"))                 # shut on 31 December and 1 January; New York open on the 30th and 31st
        for d in ("2026-11-27", "2026-12-25", "2026-12-31", "2027-01-01"):    # after Thanksgiving's closed day; Seoul shut
            self.assertNotIn(T(d), b)
        self.assertIn(T("2027-01-19"), b | {T("2027-01-19"): 0})
        self.assertNotIn(T("2027-01-19"), b)                                  # Martin Luther King's day: no session in between

    def test_same_trades_as_the_parent(self):
        """On made-up walks the candle part gives R1405's trades to the last digit, payments left out."""
        rng, grid = np.random.default_rng(7), pd.date_range("2026-07-01", "2026-09-30", freq="4h")
        c = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, .006, (len(grid), 4)), axis=0)), grid, list(r.HALF))
        s = c * np.exp(rng.normal(0, .0005, c.shape))
        none = pd.DataFrame(0.0, pd.date_range(grid[0], grid[-1], freq="h"), list(r.HALF))
        mine = f.on_candles(c[list(f.COINS)], s[list(f.COINS)], "2026-09-08", "2026-09-29")
        his = r.trades(c, s, none).query("line == 'EWY' and day >= '2026-09-08'")
        self.assertGreater(len(mine), 5)
        self.assertEqual(list(mine.day), list(his.day))
        np.testing.assert_allclose(mine[["gap", "price", "net"]].to_numpy(), his[["gap", "gross", "net"]].to_numpy(), atol=1e-9)

    def book(self, prices, miss=()):
        """Middles by (contract, hour); buying costs 2 bp, selling 1; fee 0.9; one bp an hour paid by a purchase of SKHX."""
        def quote(c, h, need=("buy", "sell")):
            return None if (c, h) in miss else {"mid": prices.get((c, h), 100.0), "buy": 2.0, "sell": 1.0}
        return (mock.patch.object(f.q, "quote", quote), mock.patch.object(f.q, "fee", lambda c, h: .9),
                mock.patch.object(f.q, "funding", lambda c, hours: float(len(hours)) if c == "SKHX" else 0.0), mock.patch.object(f.r, "legs", lambda *a: W))

    def run_book(self, prices, miss=()):
        ps = self.book(prices, miss)
        for p in ps:
            p.start()
        try:
            return f.on_quotes(None, "2026-11-18", "2026-11-18")
        finally:
            for p in ps:
                p.stop()

    def test_quotes(self):
        """Wednesday 18 November: the fund is 1% up at 20:00 UTC of the 17th, its shares have not moved; they gain 1% by 04:00."""
        e, x = T("2026-11-17 20:00"), T("2026-11-18 04:00")
        px = {("EWY", e): 101.0, ("EWY", x): 101.0, ("SMSN", x): 101.0, ("SKHX", x): 101.0}
        b = self.run_book(px)
        self.assertEqual(len(b), 1)
        self.assertAlmostEqual(b.gap[0], .5 * 1e4 * np.log(1.01))
        self.assertAlmostEqual(b.price[0], .5 * 100)                          # half of the money sits in the shares
        sale = 1e4 * (1 - (101 * 1.0002) / (101 * .9999))                     # the fund: sold at the bid, bought back at the offer
        buy = 1e4 * ((101 * .9999) / (100 * 1.0002) - 1)
        self.assertAlmostEqual(b.net[0], .5 * sale + .5 * buy - 1.8 - .2 * 8)

    def test_quotes_late_exit_and_missing(self):
        e, x = T("2026-11-17 20:00"), T("2026-11-18 04:00")
        px = {("EWY", e): 101.0, ("SMSN", x): 150.0, ("SMSN", x + pd.Timedelta("1h")): 101.0}
        b = self.run_book(px, miss={("EWY", x)})                              # no price of the fund at 04:00: everything leaves at 05:00
        self.assertAlmostEqual(b.price[0], .3 * 100 + .5 * 1e4 * (1 - 100 / 101))
        self.assertEqual(len(self.run_book(px, miss={("SKHX", e)})), 0)
        gone = self.run_book(px, miss={("EWY", x + pd.Timedelta(hours=i)) for i in range(f.WAIT)})
        far = self.run_book(px, miss={("EWY", x + pd.Timedelta(hours=i)) for i in range(30)})
        self.assertAlmostEqual(far.price[0], .5 * 1e4 * (1 - 100 / 101))      # thirty hours without a price of the fund: the exit waits
        self.assertTrue(np.isnan(gone.net[0]))
        self.assertEqual(len(self.run_book({("EWY", e): 100.29})), 0)         # 14.5 bp of distance

    def test_words(self):
        d = pd.date_range("2026-10-06", periods=24, freq="7D")
        good, flat, bad = (pd.Series(np.tile(v, 12).astype(float), d) for v in ([20, 30], [60, -50], [-20, 10]))
        self.assertEqual(f.word(good, 1), "PAYS")
        self.assertEqual([f.word(flat, k) for k in (1, 2, 3)], ["CONTINUE", "CONTINUE", "UNDECIDED"])
        self.assertEqual([f.word(bad, k) for k in (1, 2, 3)], ["CONTINUE", "FADED", "FADED"])
        self.assertEqual(f.word(good[:9], 1), "CONTINUE")                     # too few nights


if __name__ == "__main__":
    unittest.main()
