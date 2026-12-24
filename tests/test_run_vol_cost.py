"""R596: orders through the book, orders that wait, the estimate and the words of scripts/run_vol_cost.py, against figures worked out by hand."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_vol_cost as C  # noqa: E402

M, H = C.MIN, 60 * C.MIN


def book(*rows):
    return pd.DataFrame(rows, columns=["t", "bid", "ask", "sell", "buy"])


def minutes(*rows):
    return pd.DataFrame(rows, columns=["t", "high", "low", "volume"])


class Cost(unittest.TestCase):
    def test_through(self):
        self.assertAlmostEqual(C.through([(50, 10), (40, 100)], 900), 900 / (10 + 10))
        self.assertEqual(C.through([(50, 20)], 1000), 50)
        self.assertTrue(np.isnan(C.through([(50, 19)], 1000)))

    def test_sides(self):
        b = book((0, 99, 101, 98, 102), (12 * H, 109, 111, 108, 112), (37 * H, 1, 1, 1, 1))
        # served for the sale: two minutes wholly above 101 worth 510 + 612 dollars; the purchase never is: one minute under 99, too small, one large at 99 exactly, one large before the record, one large after the twelve hours
        m = minutes((-M, 98, 97, 50), (M, 102, 102, 5), (2 * M, 103, 102, 6), (3 * M, 98, 97, 5), (4 * M, 99, 99, 50), (12 * H, 98, 90, 50))
        s = C.sides(b, m)
        self.assertEqual(list(s.t), [0])                                                # nothing recorded within a day after the second one
        r = s.iloc[0]
        np.testing.assert_allclose([r.cross_sale, r.cross_purchase], [1 - .98 * (1 - 9e-4), 1.02 * (1 + 9e-4) - 1])
        self.assertEqual((r.sold, r.bought), (True, False))
        np.testing.assert_allclose([r.wait_sale, r.wait_purchase], [1 - 1.01 * (1 - 3e-4), 1.12 * (1 + 9e-4) - 1])
        np.testing.assert_allclose([r.cross, r.wait], [(r.cross_sale + r.cross_purchase) / 2, (r.wait_sale + r.wait_purchase) / 2])

    def test_sides_a_served_purchase_and_a_missing_depth(self):
        b = book((0, 99, 101, 98, 102), (H, 99, 101, np.nan, 102), (12 * H, 109, 111, 108, 112), (13 * H, 1, 1, 1, 1))
        r = C.sides(b, minutes((M, 98, 98, 11)))
        self.assertEqual(list(r.t), [0])
        self.assertAlmostEqual(r.wait_purchase[0], .99 * (1 + 3e-4) - 1)
        self.assertAlmostEqual(r.wait_sale[0], 1 - 1.08 * (1 - 9e-4))

    def test_strict_and_easy(self):
        b, m = book((0, 99, 101, 98, 102), (12 * H, 109, 111, 108, 112)), minutes((M, 102, 100, 11), (2 * M, 101, 98, 11))      # each goes beyond a price, neither wholly
        self.assertEqual(C.sides(b, m)[["sold", "bought"]].iloc[0].tolist(), [False, False])
        self.assertEqual(C.sides(b, m, strict=False)[["sold", "bought"]].iloc[0].tolist(), [True, True])
        small = minutes((M, 130, 102, 9), (2 * M, 98, 98, 10), (3 * M, 101, 101, 50), (4 * M, 99, 99, 50))                        # 918 and 980 dollars beyond, the rest at the price
        for strict in (True, False):
            self.assertEqual(C.sides(b, small, strict)[["sold", "bought"]].iloc[0].tolist(), [False, False])

    def test_an_unserved_order_waits_for_a_full_book(self):
        b = book((0, 99, 101, 98, 102), (12 * H, 1, 1, np.nan, 5), (13 * H, 109, 111, 108, 112))
        r = C.sides(b, minutes((M, 100, 100, 1)))
        self.assertAlmostEqual(r.wait_sale[0], 1 - 1.08 * (1 - 9e-4))
        self.assertAlmostEqual(r.wait_purchase[0], 1.12 * (1 + 9e-4) - 1)

    def test_cut_stops_at_the_date_or_at_the_first_day_with_enough(self):
        D, day = 24 * H, pd.Timestamp("2027-01-25").value // 10**6
        b = book(*[(day + k * 12 * H, 99, 101, 98, 102) for k in range(-6, 8)])                                                    # every twelve hours, three days before to three days after
        m = minutes((day - 6 * D, 100, 100, 1))
        self.assertEqual(len(C.cut(b, m, "2027-01-25", 5, 3)[0]), 5)                                                               # six records before the date, the last without a next one
        self.assertEqual(len(C.cut(b, m, "2027-01-25", 6, 3)[0]), 7)
        self.assertEqual(len(C.cut(b, m, "2027-01-25", 5, 4)[0]), 7)
        with self.assertRaisesRegex(AssertionError, "not enough"):
            C.cut(b, m, "2027-01-25", 50, 3)
        strict, easy = C.cut(b, minutes((day - 18 * H, 102, 100, 11)), "2027-01-25", 5, 3)                                          # goes beyond the sale's price, not wholly
        self.assertEqual([strict.sold.sum(), easy.sold.sum()], [0, 1])

    def test_a_look_from_end_to_end(self):
        """A still book, 99 to 101, 98 and 102 for the order's size; every sale is served, no purchase is: waiting costs (-0.9697% + 2.0918%) / 2 = 56.1 bp a side, crossing 209 bp."""
        day = pd.Timestamp("2026-01-10").value // 10**6
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "results").mkdir()
            (d / "PREREG.md").write_text("x")
            (d / "PREREG.sha256").write_text(hashlib.sha256(b"x").hexdigest() + "  PREREG.md")
            (d / "inputs.json").write_text("{}")
            book(*[(day + k * 12 * H, 99, 101, 98, 102) for k in range(-9, 1)]).to_csv(d / "b.csv", index=False)
            minutes(*[(day + k * 12 * H + M, 102, 102, 10) for k in range(-9, 1)]).to_csv(d / "m.csv", index=False)
            with mock.patch.multiple(C, LANE=d, BOOK=d / "b.csv", MINUTES=d / "m.csv", LOOKS={1: ("2026-01-10", 5, 3), 2: ("2026-01-10", 5, 3)}), mock.patch("builtins.print"):
                with self.assertRaises(FileNotFoundError):                              # the second look needs the first
                    C.look(2)
                C.look(1)
                out = (d / "results/look1.txt").read_text()
                self.assertIn("ANSWER: DEAR. 8 records, 5 days.", out)
                self.assertIn("waiting +56 (error 0), crossing +209 (error 0); waiting, served more easily +56 (error 0, sales 100%, purchases 0%)", out)
                self.assertIn("sales 100%, purchases 0%; waiting, sale -97, purchase +209; when served -97, when not +209", out)
                with self.assertRaisesRegex(AssertionError, "has been read"):
                    C.look(1)
                with self.assertRaisesRegex(AssertionError, "has answered"):
                    C.look(2)

    def test_estimate(self):
        day = pd.Series([1, 1, 2, 3, 4])
        m, e = C.estimate(pd.Series([1., 3., 4., 0., 2.]), day)                        # days: 2, 4, 0, 2; mean 2; gaps 0, 2, -2, 0
        self.assertEqual(m, 2)
        self.assertAlmostEqual(e, ((8 + 2 * (2 / 3 * -4 + 1 / 3 * 0)) / 4 / 3) ** .5)

    def test_words(self):
        for m, e, w in ((20e-4, 9e-4, "CHEAP"), (21e-4, 9e-4, "UNDECIDED"), (50e-4, 9e-4, "DEAR"), (49e-4, 9e-4, "UNDECIDED")):
            self.assertEqual(C.word(m, e), w)

    def test_looks_are_sealed(self):
        with mock.patch.object(C, "LOOKS", {1: ("2999-01-01", 1, 1), 2: ("2999-01-01", 1, 1)}):
            with self.assertRaisesRegex(AssertionError, "sealed"):
                C.look(1)

    def test_record_keeps_whole_traded_minutes_once(self):
        level = lambda p, z: {"px": str(p), "sz": str(z)}
        answers = {"l2Book": {"time": 100 * M + 5, "levels": [[level(50, 100)], [level(51, 100)]]}, "candleSnapshot": [dict(t=97 * M, h="2", l="1", v="3"), dict(t=98 * M, h="2", l="1", v="0.0"), dict(t=99 * M, h="4", l="3", v="1"), dict(t=100 * M, h="9", l="9", v="9")]}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(C, "BOOK", Path(d) / "b.csv"), mock.patch.object(C, "MINUTES", Path(d) / "m.csv"), mock.patch.object(C, "post", lambda **k: answers[k["type"]]), mock.patch("builtins.print"):
            C.record()
            C.record()
            self.assertEqual(list(pd.read_csv(C.MINUTES).t), [97 * M, 99 * M])
            b = pd.read_csv(C.BOOK)
            self.assertEqual(list(b.columns), C.FIELDS)
            self.assertEqual([len(b), b.bid[0], b.ask[0], b.sell[0], b.buy[0]], [2, 50, 51, 50, 51])


if __name__ == "__main__":
    unittest.main()
