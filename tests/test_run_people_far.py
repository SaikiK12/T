"""R1437: the count of days and the words, on lots written by hand (the order itself is tested with R1436)."""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent.parent / "scripts")]
import run_people_far as r  # noqa: E402


class Far(unittest.TestCase):
    def test_judge(self):
        """Three days counted, one empty; the lot of the day before the start and the one after the end stay out."""
        day = 86_400; q = pd.DataFrame(dict(s=[.5 * day, 1.2 * day, 1.3 * day, 3.9 * day, 4.0 * day], usd=[2000.0, 1000.0, 2000.0, 500.0, 2000.0], net=[99.0, 30.0, -10.0, 40.0, 99.0]))
        y, mean, t, bare, word, k = r.judge(q, "2026-04-01", "2026-04-02", "2026-04-04"); self.assertEqual(list(y.round(6)), [1.0, 0.0, 2.0]); self.assertAlmostEqual(mean, 1.0); self.assertAlmostEqual(t, 1 / (1 / 3 ** .5)); self.assertAlmostEqual(bare, 0.0); self.assertEqual((word, len(k)), ("TOO FEW", 3))

    def test_the_windows(self):
        self.assertEqual((r.K, r.WINDOW, r.TAIL), (50, ("2026-04-01", "2026-08-31"), "2026-09-01")); self.assertEqual(r.p.FEE, .5)


if __name__ == "__main__":
    unittest.main()
