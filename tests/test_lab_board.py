import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import lab_board as b


class Board(unittest.TestCase):
    def test_latest_date(self):
        obj = {"a": {"last": 1790809200000}, "b": [{"end": "2026-11-06"}], "c": {"first": 1}}
        self.assertEqual(b.latest_date(obj), "2026-11-06")
        self.assertEqual(b.latest_date({"last": 1790809200000}), "2026-09-30")

    def test_stale_labels(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "e1").mkdir()
            (root / "e1" / "FINDINGS.md").write_text("x")
            (root / "e2").mkdir()
            rows = [{"id": "R1", "status": "RUNNING", "path": "e1"}, {"id": "R2", "status": "RUNNING", "path": "e2"},
                    {"id": "R3", "status": "DONE", "path": "e1"}, {"id": "R4", "status": "REGISTERED", "path": "e1"}]
            self.assertEqual(b.stale_labels(rows, "| R4 closed |", root), ["R1"])

    def test_open_forecasts(self):
        rows = [{"row_id": "F1", "kind": "forecast", "forecast_id": "a"}, {"row_id": "F2", "kind": "resolve", "forecast_id": "a"},
                {"row_id": "F3", "kind": "forecast", "forecast_id": "b"}]
        self.assertEqual(b.open_forecasts(rows), ["F3 b"])

    def test_failing_robots(self):
        runs = [("a", "success", "1"), ("a", "failure", "3"), ("a", "failure", "2"), ("a", "", "4"), ("b", "failure", "1"), ("b", "success", "2"), ("b", "cancelled", "3"), ("c", "timed_out", "5")]
        self.assertEqual(b.failing(runs), [("a", 2, "3"), ("c", 1, "5")])

    def test_the_whole_board_prints(self):
        """The functions passed while a wrong name stopped main() at section 4 (2026-12-24)."""
        out = subprocess.run([sys.executable, "scripts/lab_board.py"], cwd=b.ROOT, capture_output=True, text=True)
        self.assertEqual((out.returncode, out.stderr), (0, ""))
        self.assertIn("## 6. Refresh queue", out.stdout)


if __name__ == "__main__":
    unittest.main()
