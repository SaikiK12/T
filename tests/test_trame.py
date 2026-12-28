import csv
import unittest
from pathlib import Path

from scripts import trame

ROOT = Path(__file__).resolve().parents[1]


class TrameTests(unittest.TestCase):
    def test_every_code_names_a_registered_round_once(self):
        with (ROOT / "registry" / "rounds.csv").open(newline="", encoding="utf-8") as f:
            registered = {r["id"] for r in csv.DictReader(f)}
        ids = [r["round"] for r in trame.rows()]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sorted(set(ids) - registered), [])

    def test_rate_counts_unseen_and_seen_positives(self):
        sel = [{"outcome": o} for o in "YyNw"]
        self.assertEqual(trame.rate(sel), (4, 0.25, 0.5))
        self.assertEqual(trame.rate([]), (0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
