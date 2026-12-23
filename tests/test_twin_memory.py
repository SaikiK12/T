"""R583: R582's rule with a habit that never forgets. Every expected number is worked out by hand."""
import contextlib
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_twin_brazil as B  # noqa: E402
import run_twin_memory as T  # noqa: E402
from test_twin_brazil import ln, market  # noqa: E402

VALUE = {"AAAA3": 200_000, "AAAA4": 900_000}


class Habit(unittest.TestCase):
    def test_the_habit_is_the_mean_of_every_past_close(self):
        """200 closes at zero, then 2,231 bp under for good. Closes are read by the middle of five: 198 middles at zero, then the others under."""
        M, D = market({"AAAA3": [10.0] * 200 + [8.0] * 600, "AAAA4": [20.0] * 800}, VALUE)
        d = T.never(M)[:, 0]
        for t in (202, 400, 799):
            under, all_of_them = t - 201, t - 3                        # middles known at t: one a day since day 4
            self.assertAlmostEqual(d[t], ln(8, 10) * (1 - under / all_of_them), places=6)
        self.assertAlmostEqual(M.dist[799, 0], 0.0, places=6)          # R582's habit has forgotten the old level by then
        self.assertIs(T.recalls(M).gap, M.gap)
        self.assertAlmostEqual(T.recalls(M).dist[799, 0], d[799], places=6)
        self.assertAlmostEqual(M.dist[799, 0], 0.0, places=6)          # and the first market is left as it was

    def test_who_forgets_sells_who_remembers_waits(self):
        """The rare class falls by a fifth on day 200 and comes back on day 700. The habit that learns has gone down to the price and sells at a loss before; the other one waits for the way back."""
        M, D = market({"AAAA3": [10.0] * 200 + [8.0] * 500 + [10.0] * 60, "AAAA4": [20.0] * 760}, VALUE)
        way = 10 + ln(1.005, 1) + ln(1, 0.995)
        M.dist[:, 0] = np.where(np.arange(760) >= 703, 1.0, np.where(np.arange(760) >= 690, 0.0, M.dist[:, 0]))      # the last step of a habit that has caught up, without its rounding
        learns, waits = B.play(M, D[0], D[-1])["trades"][0], B.play(T.recalls(M), D[0], D[-1])["trades"][0]
        self.assertEqual((learns["since"], learns["to"], learns["end"]), (D[203], D[691], "back"))
        self.assertAlmostEqual(learns["net"], -2 * way, places=6)
        self.assertEqual((waits["since"], waits["to"], waits["end"]), (D[203], D[703], "back"))
        self.assertAlmostEqual(waits["net"], ln(10, 8) - 2 * way, places=6)


class Whole(unittest.TestCase):
    def setUp(self):
        self.keep = T.SPAN, T.LANE, B.LANE, B.rows

    def tearDown(self):
        T.SPAN, T.LANE, B.LANE, B.rows = self.keep

    def test_the_read_from_end_to_end(self):
        """Two companies, one call each: 2,231 bp come back for who waits, nothing for who forgets. What is saved and what is printed say so."""
        path = {"3": [10.0] * 200 + [8.0] * 500 + [10.0] * 60, "4": [20.0] * 760}
        M, D = market({firm + c: path[c] for firm in ("AAAA", "BBBB") for c in path}, VALUE | {"BBBB3": 200_000, "BBBB4": 900_000})
        way, day = 10 + ln(1.005, 1) + ln(1, 0.995), np.arange(760)[:, None]
        M.dist = np.where(day >= 703, 1.0, np.where(day >= 690, 0.0, M.dist))
        with tempfile.TemporaryDirectory() as d:
            B.LANE, T.SPAN = Path(d), ((D[0], D[-1]),)
            say = io.StringIO()
            with contextlib.redirect_stdout(say):
                out = T.reading(M)
        waits, forgets = (ln(10, 8) - 2 * way) / 500, -2 * way / 488             # bought at the close of day 203, sold at that of day 703, or 691
        self.assertAlmostEqual(out["1. EVERY CALL ITS OWN PLACE, net, bp a day of a whole place out"]["mean"], waits, places=6)
        self.assertAlmostEqual(out["R582's habit"]["mean"], forgets, places=6)
        self.assertAlmostEqual(out["less R582's habit"]["mean"], waits - forgets, places=6)
        self.assertIn(f"before costs {ln(10, 8) / 500:+.2f} a day, less {2 * way:.0f} bp a call over 500 days; 2 calls", say.getvalue())
        self.assertIn(f"before costs +0.00 a day, less {2 * way:.0f} bp a call over 488 days; 2 calls", say.getvalue())

    def test_nothing_after_september_2026_is_kept(self):
        line = lambda day, code: dict(date=day, code=code, last="10", bid="9.9", ask="10.1", value="200000", issue="1")
        B.rows = lambda first, last: [line(day, c) for day in ("2026-09-29", "2026-09-30", "2026-10-01") for c in ("AAAA3", "AAAA4")]
        self.assertEqual(T.opened(2026).days, ["2026-09-29", "2026-09-30"])
        self.assertEqual(B.LANE, T.LANE)                                          # and what is written goes to this lane


class Contest(unittest.TestCase):
    def test_the_difference_by_hand(self):
        a, b = {1: [6.0, 2.0], 2: [0.0, 1.0], 3: [3.0, 1.0]}, {1: [2.0, 1.0], 2: [2.0, 1.0]}
        s = T.paired(a, b)                                              # 9 / 4 less 4 / 2
        self.assertAlmostEqual(s["mean"], 0.25)
        e = [(6 - 4.5) / 4 - 0.0, (0 - 2.25) / 4 - 0.0, (3 - 2.25) / 4]
        self.assertAlmostEqual(s["se"], math.sqrt(sum(x * x for x in e) * 3 / 2))
        self.assertEqual(s["quarters"], 3)
        same = T.paired(a, a)
        self.assertEqual((same["mean"], same["se"]), (0.0, 0.0))

    def test_quarters_of_the_year(self):
        b = dict(days=["2020-01-02", "2020-03-31", "2020-04-01", "2020-04-02"], on=np.array([True, True, True, False]), gain=np.array([1.0, 2.0, 4.0, 8.0]), out=np.array([0.5, 0.5, 1.0, 1.0]))
        self.assertEqual(T.by_quarter([b]), {("2020", 0): [3.0, 1.0], ("2020", 1): [4.0, 1.0]})


class Once(unittest.TestCase):
    def test_read_once_and_only_the_frozen_code(self):
        keep = T.LANE, B.LANE, B.frozen
        try:
            with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
                T.LANE = Path(d)
                with self.assertRaises(FileNotFoundError) as e:
                    T.run()
                self.assertIn("PREREG.sha256", str(e.exception))        # nothing frozen yet: stopped there, before any price
                B.LANE, B.frozen = keep[1], lambda: None
                (Path(d) / "results").mkdir()
                (Path(d) / "results" / "run.txt").write_text("begun")
                self.assertRaises(SystemExit, T.run)
        finally:
            T.LANE, B.LANE, B.frozen = keep

    def test_the_years_read_are_the_new_ones(self):
        self.assertEqual(T.SPAN, (("2020-01-02", "2026-09-30"),))
        self.assertLess(T.SEEN[1], T.SPAN[0][0])
        self.assertLessEqual(T.SPAN[0][1], B.LAST_LOOK[-1][1])


if __name__ == "__main__":
    unittest.main()
