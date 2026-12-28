"""scripts/record_vol_books_live.py on books worked out by hand."""
import hashlib
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import record_vol_books_live as B  # noqa: E402


class Books(unittest.TestCase):
    def test_through(self):
        self.assertAlmostEqual(B.through([(50, 10), (40, 100)], 900), 45)
        self.assertEqual(B.through([(50, 20)], 1000), 50)
        self.assertIsNone(B.through([(50, 19)], 1000))

    def test_row(self):
        r = dict(zip(B.FIELDS, B.row("v", "c", [(99.5, 20), (98, 1000)], [(100.5, 10), (102, 20)], True)))
        self.assertEqual((r["half_spread_bp"], r["sell_1000_bp"], r["bid"], r["ask"]), (50, 50, 99.5, 100.5))
        self.assertAlmostEqual(r["buy_1000_bp"], 50, 2)
        self.assertAlmostEqual(r["sell_3000_bp"], 1e4 * (1 - 3000 / (20 + 1010 / 98) / 100), 2)
        self.assertEqual((r["buy_10000_bp"], r["bid_usd_1pct"], r["ask_usd_1pct"]), ("", 1990, 1005))

    def test_empty_and_one_sided_books_leave_a_date_and_blanks(self):
        for bids, asks in (([], []), ([(99, 1)], []), ([], [(101, 1)])):
            r = B.row("v", "c", bids, asks, True)
            self.assertEqual((r[1:3], r[3:], len(r)), (["v", "c"], [""] * (len(B.FIELDS) - 3), len(B.FIELDS)))

    def test_bitfinex_keeps_no_price_and_sorts_the_sides(self):
        book = [[99, 1, 5], [99.5, 2, 20], [101, 1, -30], [100.5, 1, -20]]
        with mock.patch.object(B, "get", lambda *a: book):
            r = dict(zip(B.FIELDS, B.bitfinex("BVIV")))
        self.assertEqual((r["half_spread_bp"], r["sell_1000_bp"], r["buy_1000_bp"], r["bid"], r["ask"]), (50, 50, 50, "", ""))

    def test_bitfinex_one_sided_book_does_not_crash(self):
        book = [[99.5, 2, 20]]
        with mock.patch.object(B, "get", lambda *a: book):
            r = dict(zip(B.FIELDS, B.bitfinex("EVIV")))
        self.assertEqual((r["venue"], r["contract"], r["half_spread_bp"], r["bid"], r["ask"]), ("bitfinex", "EVIV", "", "", ""))

    def test_live_recorder_asks_bitfinex_only(self):
        self.assertEqual(B.CONTRACTS, ("BVIV", "EVIV"))
        self.assertFalse(hasattr(B, "hyperliquid"))

    def test_the_frozen_recorder_is_the_one_r597_pins(self):
        pin = json.loads((ROOT / "experiments/vol_weekend_v1/inputs.json").read_text())["scripts/record_vol_books.py"]
        self.assertEqual(hashlib.sha256((ROOT / "scripts/record_vol_books.py").read_bytes()).hexdigest(), pin)


if __name__ == "__main__":
    unittest.main()
