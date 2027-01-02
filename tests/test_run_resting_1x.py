import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_1x as r                                                       # noqa: E402
from lab.prereg import verify                                                    # noqa: E402


def panel(names, nbar=6):
    """Flat book: no knock. Columns 0..nbar-1, last column is the exit."""
    c = np.zeros((len(names), nbar))
    return names, c, c.copy(), c.copy(), np.zeros(nbar)


class Cap(unittest.TestCase):
    def test_page_is_frozen(self):
        verify(ROOT / "experiments/resting_1x_v1/PREREG.md")

    def test_frozen_share_is_unchanged(self):
        self.assertEqual(r.SHARE, 0.30)
        self.assertEqual(r.CAPITAL, 2000.)

    def test_first_come_first_served_skips_the_fill_that_would_pass_the_cap(self):
        names = ["AAA", "BBB", "CCC", "DDD"]
        start = pd.Timestamp("2026-01-03")
        fills = pd.DataFrame([
            (start, "AAA", 1, 1, 100., 10., 800., 1.),
            (start, "BBB", -1, 1, 900., 10., 800., 2.),
            (start, "CCC", 1, 2, 50., 10., 800., 3.),
            (start, "DDD", -1, 3, 800., 10., 800., 4.),   # best gain, but last: must be skipped
        ], columns="start coin side bar bare price beyond minute".split())
        taken = r.walk(fills, {start: panel(names)}, enforce=True)
        self.assertEqual(list(taken.coin), ["AAA", "BBB", "CCC"])
        self.assertNotIn("DDD", set(taken.coin))

    def test_no_cap_keeps_every_served_fill(self):
        names = ["AAA", "BBB", "CCC", "DDD"]
        start = pd.Timestamp("2026-01-03")
        fills = pd.DataFrame([
            (start, "AAA", 1, 1, 100., 10., 800., 1.),
            (start, "BBB", -1, 1, 900., 10., 800., 2.),
            (start, "CCC", 1, 2, 50., 10., 800., 3.),
            (start, "DDD", -1, 3, 800., 10., 800., 4.),
        ], columns="start coin side bar bare price beyond minute".split())
        taken = r.walk(fills, {start: panel(names)}, enforce=False)
        self.assertEqual(len(taken), 4)

    def test_a_knock_frees_room_for_a_later_fill(self):
        names = ["AAA", "BBB", "CCC", "DDD"]
        start = pd.Timestamp("2026-01-03")
        names_, c, h, lo, m = panel(names)
        lo = lo.copy()
        lo[0, 2] = -1800.                                                        # AAA knocked in bar 2: entry is 200 bp under, 15% knock is 1,500
        fills = pd.DataFrame([
            (start, "AAA", 1, 1, -2000., 10., 800., 1.),
            (start, "BBB", -1, 1, 10., 10., 800., 2.),
            (start, "CCC", 1, 1, 10., 10., 800., 3.),
            (start, "DDD", -1, 3, 40., 10., 800., 4.),
        ], columns="start coin side bar bare price beyond minute".split())
        taken = r.walk(fills, {start: (names_, c, h, lo, m)}, enforce=True)
        self.assertEqual(list(taken.coin), ["AAA", "BBB", "CCC", "DDD"])

    @unittest.skipUnless((ROOT / "data/xyz_4h").exists() and (ROOT / "data/xyz_fills").exists(), "opened weekend data absent")
    def test_no_cap_reproduces_4_32(self):
        verify(ROOT / "experiments/resting_1x_v1/PREREG.md")
        text, uncapped, capped = r.report(r.load_candles(), r.opened_days())
        published = (ROOT / "experiments/far_still_v1/results/served.txt").read_text().splitlines()[3]
        self.assertIn("not a test", text)
        self.assertIn("700 $ served 244 of 265 92%", text)
        self.assertIn(r.rest.line("", uncapped).strip(), published)
        self.assertIn("+4.32 euros a day on 2,000", published)
        self.assertAlmostEqual(r.euros(uncapped), 4.32, places=2)
        self.assertIn("capped beside 4.32", text)
        self.assertEqual(len(capped), 49)


if __name__ == "__main__":
    unittest.main()
