import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_1x_fwd_fixed as r                                             # noqa: E402


class PromisedLines(unittest.TestCase):
    def test_synthetic_look_prints_every_promised_line(self):
        days = [(pd.Timestamp("2027-01-02") + pd.Timedelta(days=7 * i), 12) for i in range(6)]
        idx = pd.DatetimeIndex([s for s, _ in days])
        capped = pd.Series([10., 40., -5., 80., 20., 15.], index=idx)
        uncapped = pd.Series([30., 50., -8., 90., 25., 18.], index=idx)
        taken = pd.DataFrame([
            (idx[0], "AAA", 1, 1, 40.),
            (idx[1], "BBB", -1, 2, 80.),
            (idx[3], "AAA", 1, 1, 120.),
            (idx[4], "CCC", -1, 3, 30.),
        ], columns="start coin side bar bare".split())
        text = r.promised(capped, taken, uncapped, days)
        for needle in (
            "costs twice",
            "costs three times",
            "without the five best closures",
            "without the largest coin",
            "uncapped R1425 account",
            "cash: 0.24 EUR a day on 2,000",
        ):
            self.assertIn(needle, text)
        self.assertIn("AAA", text)


if __name__ == "__main__":
    unittest.main()
