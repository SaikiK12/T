"""Hand-computed cases for scripts/run_fund_weekend_fwd.py (R1408)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_fund_weekend_fwd as f  # noqa: E402

T, PAIR = pd.Timestamp, ("xyz", "F", "U", 2)
FRI, MON = T("2026-12-04"), T("2026-12-07")
CLOSE, NIGHT, ENTER, LEAVE = T("2026-12-04 21:00"), T("2026-12-05 01:00"), T("2026-12-06 21:00"), T("2026-12-07 05:00")   # winter time


def run(prices, pair=PAIR, last=FRI, opens=MON, miss=(), cost=None, **how):
    """Middles by (contract, hour), 100 elsewhere; the fund costs 3 bp to buy and 2 to sell, the share 1 and 1; fee 0.9; a purchase of the share pays 1 bp an hour."""
    def quote(v, c, h, big=False):
        side = cost or ((1., 1.) if big else (3., 2.))
        return None if (c, h) in miss else {"mid": prices.get((c, h), 100.), "buy": side[0], "sell": side[1]}
    with mock.patch.object(f, "quote", quote), mock.patch.object(f, "fee", lambda v, c, h: .9), mock.patch.object(f, "paid", lambda v, c, hours: float(len(hours)) if c == "U" else 0.):
        return f.trade(pair, last, opens, **how)


class Rule(unittest.TestCase):
    def test_closures(self):
        c = f.closures("2027-02-08")
        self.assertEqual(len(c), 14)
        self.assertEqual(c[0], (T("2026-11-13"), T("2026-11-16")))
        for pair in (("2026-11-25", "2026-11-27"), ("2026-12-24", "2026-12-28"), ("2026-12-31", "2027-01-04"), ("2027-01-15", "2027-01-19")):
            self.assertIn(tuple(map(T, pair)), c)
        self.assertEqual([len(f.closures(f.LOOKS[k][0])) for k in (2, 3)], [27, 40])

    def test_trade(self):
        """The share gains 1% by Sunday, its double 2.6%: sold at the bid, two dollars of the share bought; at midnight the fund is back at 102."""
        px = {("F", ENTER): 102.6, ("U", ENTER): 101., ("F", LEAVE): 102., ("U", LEAVE): 101.}
        x = run(px)
        self.assertAlmostEqual(x["drift"], 60 / 3)
        self.assertAlmostEqual(x["cost"], ((3 + 2 + 1.8) + 2 * (1 + 1 + 1.8)) / 3)
        self.assertAlmostEqual(x["price"], 1e4 * (1 - 102 / 102.6) / 3)
        sold = 1e4 * (1 - 102 * 1.0003 / (102.6 * .9998)) - 1.8
        bought = 1e4 * (.9999 / 1.0001 - 1) - 1.8 - 8                          # eight hours of payments
        self.assertAlmostEqual(x["net"], (sold + 2 * bought) / 3)
        self.assertEqual(x["late"], 0)

    def test_reverse_twin(self):
        """Two funds of opposite sign: one gains 1%, the other should lose 1% and loses 0.5%: it is sold, and so is the first."""
        px = {("U", ENTER): 101., ("U", LEAVE): 101., ("F", ENTER): 99.5, ("F", LEAVE): 99.}
        x = run(px, ("xyz", "F", "U", -1))
        self.assertAlmostEqual(x["drift"], 50 / 2)
        self.assertAlmostEqual(x["price"], 1e4 * (1 - 99 / 99.5) / 2)
        self.assertGreater(x["net"], run(px, ("xyz", "F", "U", -1), cost=(4., 4.))["net"])

    def test_multiple_and_early_close(self):
        """The share moved 2% between the close and 20:00: the double is worth 2 x 1.02 / 1.04 times from there. On 27 November the close is at 13:00."""
        px = {("U", NIGHT): 102., ("U", ENTER): 103.02, ("F", ENTER): 100 * (1 + 2 * .0302) / 1.04}
        self.assertAlmostEqual(run(px)["drift"], 0)
        day, mon = T("2026-11-27"), T("2026-11-30")
        px = {("U", T("2026-11-28 01:00")): 102., ("U", T("2026-11-29 21:00")): 103.02, ("F", T("2026-11-29 21:00")): 100 * (1 + 2 * .0302) / 1.04}
        self.assertAlmostEqual(run(px, last=day, opens=mon, miss={("U", T("2026-11-27 21:00"))})["drift"], 0)
        self.assertIsNone(run(px, last=day, opens=mon, miss={("U", T("2026-11-27 18:00"))}))

    def test_bar_wait_and_holes(self):
        px = {("F", ENTER): 102.6, ("U", ENTER): 101., ("F", LEAVE): 102., ("U", LEAVE): 101.}
        self.assertFalse(run({("F", ENTER): 100.27})["traded"])                # 9 bp against twice 4.8
        self.assertTrue(run({("F", ENTER): 100.30})["traded"])
        self.assertFalse(run(px, cost=(np.nan, 1.))["traded"])
        self.assertIsNone(run(px, miss={("F", ENTER)}))
        later = LEAVE + pd.Timedelta("30h")
        x = run(px | {("F", later): 102., ("U", later): 101.}, miss={("F", LEAVE + pd.Timedelta(hours=h)) for h in range(30)})
        self.assertEqual(x["late"], 30)
        self.assertAlmostEqual(x["price"], 1e4 * (1 - 102 / 102.6) / 3)
        self.assertTrue(np.isnan(run(px, miss={("F", LEAVE + pd.Timedelta(hours=h)) for h in range(f.WAIT)})["net"]))
        self.assertAlmostEqual(run(px | {("F", ENTER - pd.Timedelta("1h")): 101., ("U", ENTER - pd.Timedelta("1h")): 100.}, early=1)["drift"], 100 / 3)

    def test_records(self):
        """The columns read for a fund and for its share, on both platforms."""
        row = pd.Series({"bid": 99., "ask": 101., "buy_1000_bp": 1., "sell_1000_bp": 2., "buy_5000_bp": 3., "sell_5000_bp": 4.})
        with mock.patch.object(f.q, "seen", lambda c, h: row):
            self.assertEqual([list(f.quote("xyz", "F", ENTER, b).values()) for b in (False, True)], [[100., 1., 2.], [100., 3., 4.]])
        book = pd.DataFrame([{"symbol": "F", "hour": ENTER, "bid": 99., "ask": 101., "buy_1k_bp": 1., "sell_1k_bp": 2., "buy_10k_bp": 5., "sell_10k_bp": 6.}])
        with mock.patch.object(f, "lighter", lambda d: book if d == "2026-12-06" else None):
            self.assertEqual([list(f.quote("lighter", "F", ENTER, b).values()) for b in (False, True)], [[100., 1., 2.], [100., 5., 6.]])
            self.assertIsNone(f.quote("lighter", "G", ENTER))
            self.assertIsNone(f.quote("lighter", "F", LEAVE))
        self.assertEqual((f.fee("lighter", "F", ENTER), f.paid("lighter", "F", [ENTER])), (0., 0.))

    def test_words(self):
        good, flat, bad = (pd.Series(v * 6, dtype=float) for v in ([8, 12], [30, -25], [-9, 3]))
        self.assertEqual(f.word(good, 1), "PAYS")
        self.assertEqual([f.word(flat, k) for k in (1, 2, 3)], ["CONTINUE", "CONTINUE", "UNDECIDED"])
        self.assertEqual([f.word(bad, k) for k in (1, 2, 3)], ["CONTINUE", "FADED", "FADED"])
        self.assertEqual(f.word(good[:9], 1), "CONTINUE")
        b = pd.DataFrame({"day": [MON, MON, MON], "traded": [True, True, False], "net": [4., 8., 99.]})
        self.assertEqual(list(f.nights(b)), [6.])


if __name__ == "__main__":
    unittest.main()
