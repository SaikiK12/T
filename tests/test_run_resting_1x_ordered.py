import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_1x as frozen                                                  # noqa: E402
import run_resting_1x_ordered as ordered                                         # noqa: E402


def panel(names, nbar=8):
    c = np.zeros((len(names), nbar))
    return names, c, c.copy(), c.copy(), np.zeros(nbar)


class OrderedCap(unittest.TestCase):
    def test_a_late_bar_does_not_jump_an_earlier_bar(self):
        names = ["AAA", "BBB", "CCC", "DDD"]
        start = pd.Timestamp("2026-01-03")
        fills = pd.DataFrame([
            (start, "AAA", 1, 1, 10., 10., 800., 100.),   # bar 1, minute 100: first in time
            (start, "BBB", -1, 1, 10., 10., 800., 110.),
            (start, "CCC", 1, 1, 10., 10., 800., 120.),
            (start, "DDD", -1, 5, 900., 10., 800., 3.),    # minute 3 of bar 5: later, even though minute is smaller
        ], columns="start coin side bar bare price beyond minute".split())
        wrong = frozen.walk(fills, {start: panel(names)}, enforce=True)
        right = ordered.walk(fills, {start: panel(names)}, enforce=True)
        self.assertIn("DDD", set(wrong.coin))
        self.assertEqual(list(right.coin), ["AAA", "BBB", "CCC"])
        self.assertNotIn("DDD", set(right.coin))

    def test_a_line_that_has_not_opened_is_not_held(self):
        names = ["AAA", "BBB", "CCC", "DDD"]
        start = pd.Timestamp("2026-01-03")
        fills = pd.DataFrame([
            (start, "DDD", -1, 5, 10., 10., 800., 3.),
            (start, "AAA", 1, 1, 10., 10., 800., 10.),
            (start, "BBB", -1, 1, 10., 10., 800., 20.),
            (start, "CCC", 1, 1, 10., 10., 800., 30.),
        ], columns="start coin side bar bare price beyond minute".split())
        taken = ordered.walk(fills, {start: panel(names)}, enforce=True)
        self.assertEqual(list(taken.coin), ["AAA", "BBB", "CCC"])


if __name__ == "__main__":
    unittest.main()
