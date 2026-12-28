"""scripts/record_vol_books.py on books worked out by hand."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import record_vol_books as B  # noqa: E402


class Books(unittest.TestCase):
    def test_through(self):
        self.assertAlmostEqual(B.through([(50, 10), (40, 100)], 900), 45)
        self.assertEqual(B.through([(50, 20)], 1000), 50)
        self.assertIsNone(B.through([(50, 19)], 1000))

    def test_row(self):
        r = dict(zip(B.FIELDS, B.row("v", "c", [(99.5, 20), (98, 1000)], [(100.5, 10), (102, 20)], True)))
        self.assertEqual((r["half_spread_bp"], r["sell_1000_bp"], r["bid"], r["ask"]), (50, 50, 99.5, 100.5))
        self.assertAlmostEqual(r["buy_1000_bp"], 50, 2)                                # 1,005 dollars at the best price
        self.assertAlmostEqual(r["sell_3000_bp"], 1e4 * (1 - 3000 / (20 + 1010 / 98) / 100), 2)
        self.assertEqual((r["buy_10000_bp"], r["bid_usd_1pct"], r["ask_usd_1pct"]), ("", 1990, 1005))

    def test_bitfinex_keeps_no_price_and_sorts_the_sides(self):
        book = [[99, 1, 5], [99.5, 2, 20], [101, 1, -30], [100.5, 1, -20]]
        with mock.patch.object(B, "get", lambda *a: book):
            r = dict(zip(B.FIELDS, B.bitfinex("BVIV")))
        self.assertEqual((r["half_spread_bp"], r["sell_1000_bp"], r["buy_1000_bp"], r["bid"], r["ask"]), (50, 50, 50, "", ""))

    def test_hyperliquid(self):
        book = {"levels": [[{"px": "99.5", "sz": "20"}], [{"px": "100.5", "sz": "20"}]]}
        with mock.patch.object(B, "get", lambda *a: book):
            r = dict(zip(B.FIELDS, B.hyperliquid()))
        self.assertEqual((r["venue"], r["half_spread_bp"], r["bid"]), ("hyperliquid", 50, 99.5))


if __name__ == "__main__":
    unittest.main()
