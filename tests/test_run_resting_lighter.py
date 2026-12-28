import hashlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "tests")]
import run_resting_lighter as r                                                  # noqa: E402
from test_run_resting_weekend import market, bars                                # noqa: E402

B = r.rest.BAR


class Lighter(unittest.TestCase):
    def test_the_pages_are_joined_once_and_a_bar_without_volume_is_no_trade(self):
        asked = []

        def ask(path, **q):
            asked.append((path, q["resolution"], q["start_timestamp"], q["end_timestamp"]))
            t = range(q["start_timestamp"], q["end_timestamp"] + 1, B)           # both ends given, as the platform may
            return {"c": [{"t": x, "o": 1, "h": 3, "l": .5, "c": 2, "v": 0 if x == B else 7} for x in t]}
        got = r.bars(ask, "A", 5, 0, 600 * B)
        self.assertEqual([len(asked), len(got), got[-1][1]], [2, 600, 599 * B])
        self.assertEqual(asked[1], ("candles", "4h", 480 * B, 600 * B))
        self.assertEqual(got[1], ("A", B, 1., 3., .5, 2., 0., 0))
        self.assertEqual(got[2][-1], 1)

    def test_the_list_leaves_out_the_contract_born_in_the_last_week(self):
        u = r.universe()
        self.assertEqual((len(u), "IREN" in set(u.coin), "TSLA" in set(u.coin)), (49, False, True))

    def test_the_read_runs_from_end_to_end_once(self):
        days = r.busy.weekends(r.FIRST, r.LAST)
        self.assertEqual(len(days), 42)
        some = [d for d in days if str(d) in ("2025-12-12", "2026-01-09", "2026-02-06", "2026-03-06", "2026-05-15", "2026-06-12", "2026-07-17", "2026-08-21")]
        p = pd.concat([market(bars("A", [0] * 14, low={3: -260 - 10 * i}, friday=s), friday=s)
                       for i, s in enumerate(int(pd.Timestamp(d).value // 10 ** 6) + 6 * B for d in some)]).drop_duplicates(["coin", "t"])
        with tempfile.TemporaryDirectory() as d:
            lane = Path(d)
            (lane / "results").mkdir()
            (lane / "PREREG.md").write_text("page")
            (lane / "PREREG.sha256").write_text(hashlib.sha256(b"page").hexdigest() + "  PREREG.md\n")
            with redirect_stdout(StringIO()):
                r.read(lane, p)
            text = (lane / "results/read.txt").read_text()
            self.assertIn("\n7 week-ends, 7 to 7 contracts, 4 fills", text)   # the four of last winter; the flat bars before each also make three quiet ones
            self.assertIn("May to 11 September, the weeks that chose the rule on trade.xyz:\n8 week-ends, 7 to 7 contracts, 4 fills", text)
            self.assertIn("control, New York open", text)
            with self.assertRaises(SystemExit):
                r.read(lane, p)


if __name__ == "__main__":
    unittest.main()
