import tempfile
import unittest
from pathlib import Path

from scripts import seen_rounds as s


class Seen(unittest.TestCase):
    def test_gate_word_is_not_the_venue(self):
        g = s.venue_re("gate")
        self.assertIsNone(g.search("gate 1 on history; the gate passes"))
        self.assertIsNotNone(g.search("binance+gate carry"))
        self.assertIsNotNone(g.search("data/gate_hist/open"))
        self.assertIsNotNone(s.venue_re("kraken").search("Kraken + Hyperliquid"))

    def test_scan_overlap_and_registration_date(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for lane, text in (("a", "Kraken book, window 2025-11-17..2026-11-15"),
                               ("b", "Kraken book, window 2021-01-01..2026-10-01"),
                               ("c", "Kraken book 2026-10-05..2026-10-20")):
                (root / lane).mkdir()
                (root / lane / "PREREG.md").write_text(text)
            rows = [{"id": "R1", "date": "2026-11-18", "lane": "a", "verdict": "PASS", "title": "", "notes": "", "path": "a"},
                    {"id": "R2", "date": "2026-11-18", "lane": "b", "verdict": "PASS", "title": "", "notes": "", "path": "b"},
                    {"id": "R3", "date": "2026-09-01", "lane": "c", "verdict": "PASS", "title": "", "notes": "", "path": "c"}]
            out = {x["id"]: x for x in s.scan(rows, ["kraken"], "2026-10-01", "2026-11-17", root=root)}
            self.assertEqual(out["R1"]["overlap"], ["2025-11-17..2026-11-15"])
            self.assertEqual(out["R2"]["overlap"], [])      # an end on the start day is exclusive
            self.assertNotIn("R3", out)                     # registered before the window began

    def test_pages_need_every_term(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "docs" / "reviews").mkdir(parents=True)
            (root / "docs" / "reviews" / "a.md").write_text("Kraken and Hyperliquid dispersion; Kraken again")
            (root / "docs" / "reviews" / "b.md").write_text("Kraken only")
            out = s.pages(["kraken", "dispersion"], root=root)
            self.assertEqual(out, [("docs/reviews/a.md", 3)])


if __name__ == "__main__":
    unittest.main()
