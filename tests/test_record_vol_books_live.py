"""scripts/record_vol_books_live.py: the frozen recorder's rows, and a blank one when Hyperliquid's contract is closed."""
import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import record_vol_books as frozen  # noqa: E402
import record_vol_books_live as live  # noqa: E402

HL = {"levels": [[{"px": "39", "sz": "100"}], [{"px": "41", "sz": "100"}]]}
BF = [[99, 1, 50], [101, 1, -50]]


class Live(unittest.TestCase):
    def rows(self, hl, bf=BF):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(frozen, "get", lambda u, *a: hl if "hyperliquid" in u else bf):
            bad = live.main(d)
            return bad, list(csv.DictReader(open(Path(d) / "vol_books.csv")))

    def test_an_open_market_gives_the_frozen_rows(self):
        bad, r = self.rows(HL)
        self.assertFalse(bad)
        self.assertEqual([(x["contract"], x["half_spread_bp"]) for x in r], [("mkts:BVIV", "250.0"), ("BVIV", "100.0"), ("EVIV", "100.0")])

    def test_a_closed_market_leaves_a_date_and_blanks(self):
        bad, r = self.rows({"levels": [[], []]})
        self.assertFalse(bad)
        self.assertEqual((r[0]["contract"], r[0]["half_spread_bp"], len(r[0]["utc"]), len(r)), ("mkts:BVIV", "", 20, 3))

    def test_an_empty_bitfinex_book_is_a_failure_as_before(self):
        bad, r = self.rows(HL, [])
        self.assertTrue(bad)
        self.assertEqual([x["contract"] for x in r], ["mkts:BVIV"])

    def test_the_frozen_recorder_is_the_one_r597_pins(self):
        pin = json.loads((ROOT / "experiments/vol_weekend_v1/inputs.json").read_text())["scripts/record_vol_books.py"]
        self.assertEqual(hashlib.sha256((ROOT / "scripts/record_vol_books.py").read_bytes()).hexdigest(), pin)


if __name__ == "__main__":
    unittest.main()
