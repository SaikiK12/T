import hashlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "tests")]
import run_resting_holiday as r                                                  # noqa: E402
from test_run_resting_weekend import market, bars                                # noqa: E402

B = r.rest.BAR


def ms(day):
    return int(pd.Timestamp(day).value // 10 ** 6)


class Holiday(unittest.TestCase):
    def test_two_closed_days_give_the_frozen_fills(self):
        rng = np.random.default_rng(5)
        p = market(*[bars(f"R{i}", np.r_[0, rng.normal(0, 150, 13)], {k: 400 for k in rng.integers(1, 13, 3)}, {k: -400 for k in rng.integers(1, 13, 3)}) for i in range(12)])
        a = r.rest.fills(r.rest.panel(p, ["2026-05-08"]))
        b = r.fills(pd.Timestamp("2026-05-08"), *r.panel(p, "2026-05-09", 12))
        self.assertGreater(len(a), 15)
        pd.testing.assert_frame_equal(a, b)

    def test_the_third_day_can_fill_and_the_exit_is_after_it(self):
        p = market(bars("A", [0] * 19 + [60], low={18: -260}), common=[0] * 20)
        q = r.fills("x", *r.panel(p, "2026-05-09"))
        self.assertEqual((len(q), q.bar.iloc[0]), (1, 18))
        self.assertAlmostEqual(q.bare.iloc[0], 260, 6)
        self.assertEqual(len(r.fills("x", *r.panel(market(bars("A", [0] * 20, low={19: -900}), common=[0] * 20), "2026-05-09"))), 0)

    def test_the_seven_start_on_a_closed_day(self):
        self.assertEqual([pd.Timestamp(d).day_name()[:3] for d in r.SHUT.values()], ["Sat", "Sat", "Fri", "Sat", "Fri", "Fri", "Sat"])

    def test_the_read_runs_from_end_to_end_once(self):
        p = pd.concat([market(bars("A", [0] * 20, low={3 + i: -260}, friday=ms(d)), common=[0] * 20, friday=ms(d)) for i, d in enumerate(r.SHUT.values())])
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d)
            (lane / "results").mkdir()
            (lane / "PREREG.md").write_text("page")
            (lane / "PREREG.sha256").write_text(hashlib.sha256(b"page").hexdigest() + "  PREREG.md\n")
            with redirect_stdout(StringIO()):
                r.read(lane, p.drop_duplicates(["coin", "t"]))
            text = (lane / "results/read.txt").read_text()
            self.assertIn("7 long week-ends, 7 fills", text)
            self.assertIn("+188 a fill, account   +29", text)
            with self.assertRaises(SystemExit):
                r.read(lane, p)


if __name__ == "__main__":
    unittest.main()
