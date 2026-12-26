import unittest

from scripts import run_x_conviction as x


class ConvictionTests(unittest.TestCase):
    def test_weighting_by_confidence_favours_the_likely_winner(self):
        out = x.score([(0.8, 0.8, 1), (0.2, 0.2, 0)])
        self.assertEqual(out["equal"], 0.5)
        self.assertAlmostEqual(out["static"], 0.8)
        self.assertEqual(out["word"], "HELPS")

    def test_an_update_written_after_the_read_does_not_count(self):
        bets = [{"bet": "R1", "forecast_row": "F1"}]
        rows = [{"row_id": "F1", "kind": "forecast", "forecast_id": "R1-x", "written_utc": "2026-12-26", "p": "0.4"},
                {"row_id": "F2", "kind": "forecast", "forecast_id": "R945-R1", "written_utc": "2027-01-01", "p": "0.1"},
                {"row_id": "F3", "kind": "forecast", "forecast_id": "R945-R1", "written_utc": "2027-03-01", "p": "0.9"}]
        self.assertEqual(x.probabilities(bets, rows, {"R1": "2027-02-01"}), {"R1": (0.4, 0.1)})
        self.assertEqual(x.probabilities(bets, rows, {}), {"R1": (0.4, 0.9)})

    def test_a_worse_update_gives_not(self):
        self.assertEqual(x.score([(0.8, 0.2, 1), (0.2, 0.8, 0)])["word"], "NOT")


if __name__ == "__main__":
    unittest.main()
