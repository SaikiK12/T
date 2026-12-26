"""Offline tests for lab/predictive.py and scripts/update_conviction.py (R945's updates)."""
import csv
import datetime as dt
import tempfile
import unittest
from pathlib import Path

import numpy as np

from lab import predictive as pp
from scripts import score_forecasts as sf
from scripts import update_conviction as uc


class PredictiveTests(unittest.TestCase):
    def test_no_data_keeps_the_start_and_data_move_it(self):
        self.assertEqual(pp.posterior(3.0, 2.0, None, None), (3.0, 2.0))
        mean, sd = pp.posterior(3.0, 2.0, -1.0, 2.0)
        self.assertAlmostEqual(mean, 1.0)
        self.assertAlmostEqual(sd, 2.0**0.5)

    def test_bad_news_lowers_the_probability(self):
        win = lambda theta, rng: theta > 0
        before = pp.probability(5.0, 5.0, None, None, win)
        after = pp.probability(5.0, 5.0, -5.0, 3.0, win)
        self.assertGreater(before, 0.75)
        self.assertLess(after, 0.4)

    def test_noise_is_demeaned_and_drawn_in_blocks(self):
        rng = np.random.default_rng(1)
        x = pp.resample(np.arange(100.0), 25, 5, rng)
        self.assertEqual(len(x), 25)
        steps = np.diff(x[:5])
        self.assertTrue(np.all((steps == 1) | (steps == -99)))
        self.assertLessEqual(abs(x).max(), 49.5)


class AppendTests(unittest.TestCase):
    def test_an_update_is_appended_and_the_journal_stays_valid(self):
        first = "F1054,forecast,R945-R509,2026-12-26T02:05Z,R509 passes,0.25,x,,\n"
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "forecasts.csv"
            path.write_text(",".join(sf.COLS) + "\n" + first, encoding="utf-8")
            rid = uc.append(path, "R509", 0.48, "R509 passes (updated)", "n", dt.datetime(2026, 12, 28, tzinfo=dt.UTC))
            self.assertEqual(rid, "F1056")
            with path.open(newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual([r["p"] for r in rows], ["0.25", "0.48"])
            self.assertEqual(sf.check(rows), [])
            resolved = rows + [dict(rows[0], row_id="F9", kind="resolve", p="", outcome="1")]
            self.assertEqual(sf.pairs(resolved), [("R945-R509", 0.25, 1)])

    def test_other_ids_still_cannot_be_written_twice(self):
        row = dict.fromkeys(sf.COLS, "") | {"row_id": "1", "kind": "forecast", "forecast_id": "A", "p": "0.5"}
        self.assertIn("written twice", " ".join(sf.check([row, dict(row, row_id="2")])))


if __name__ == "__main__":
    unittest.main()
