import hashlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import run_resting_fwd as r                                                      # noqa: E402


def panel(rows, m=None, n=6):
    """rows: {name: (closes, {bar: low}, {bar: high})}, all in bp; the middle contract stays at zero unless given."""
    names, c = list(rows), np.array([rows[k][0] for k in rows], float)
    lo, h = c.copy(), c.copy()
    for i, k in enumerate(names):
        for b, x in rows[k][1].items():
            lo[i, b] = x
        for b, x in rows[k][2].items():
            h[i, b] = x
    return names, c, h, lo, np.zeros(n) if m is None else np.array(m, float)


RICH = np.full((9, 6), 1e6)


class Forward(unittest.TestCase):
    def test_closures(self):
        d = dict((str(s.date()), b) for s, b in r.closures())
        self.assertEqual(len(d), 23)
        self.assertEqual({k for k, b in d.items() if b == 18}, {"2027-01-01", "2027-01-16", "2027-02-13", "2027-03-26", "2027-05-29"})
        self.assertEqual((d["2027-01-09"], list(d)[-1]), (12, "2027-06-05"))

    def test_nearest_in_steps_not_in_points(self):
        rows = {"QUIET": ([0, -150, 0, 0, 0, 0], {2: -260}, {}), "WILD": ([0, -100, 0, 0, 0, 30], {2: -260}, {})}
        f = r.book(panel(rows), [10., 50.], RICH)                               # 50 points at 10 a step is five steps, 100 at 50 is two
        self.assertEqual([x[:3] for x in f], [("WILD", 1, 2)])
        self.assertAlmostEqual(f[0][3], 230)
        self.assertEqual([x[0] for x in r.book(panel(rows), [50., 50.], RICH)], ["QUIET"])
        self.assertEqual(len(r.book(panel(rows), [10., 50.], RICH, each=2)), 2)

    def test_never_more_than_one_line_one_way(self):
        falls = {f"F{i}": ([0, 0, -900, -900, -900, -900], {1: -300}, {}) for i in range(5)}
        self.assertEqual(len(r.book(panel(falls), [50.] * 5, RICH)), 1)
        rows = {"A": ([0, -100, -100, 0, 0, 0], {2: -300}, {}), "B": ([0] * 6, {}, {3: 300}), "C": ([0] * 6, {}, {3: 300}), "D": ([0] * 6, {}, {3: 300})}
        f = r.book(panel(rows), [30., 40., 40., 40.], RICH)                      # one bought at bar 2, so two sales may wait, not three
        self.assertEqual([x[:3] for x in f], [("A", 1, 2), ("B", -1, 3), ("C", -1, 3)])
        self.assertLessEqual(abs(sum(x[1] for x in f)), 1)

    def test_price_already_past_the_order(self):
        thin = RICH.copy()
        thin[:, 1] = 0                                                          # nobody is served in the bar of the fall
        f = r.book(panel({"A": ([0, -350, -300, -300, -300, -100], {2: -360}, {})}), [50.], thin)
        self.assertEqual((f[0][2], round(f[0][3])), (2, 250))                    # bought at the last trade, -350
        self.assertEqual(r.book(panel({"A": ([0, -350, -300, -300, -300, -100], {2: -354}, {})}), [50.], np.where(np.arange(6) == 2, 1e6, 0) * np.ones((1, 1))), [])

    def test_the_order_follows_the_middle_contract(self):
        f = r.book(panel({"A": ([0, 0, 0, 0, 0, 0], {2: -110}, {})}, m=[0, 100, 100, 100, 100, 100]), [50.], RICH)
        self.assertEqual((f[0][2], round(f[0][3])), (2, 100))

    def test_a_poor_bar_fills_nobody_and_the_last_bar_is_the_exit(self):
        rows = {"A": ([0] * 6, {1: -300}, {})}
        self.assertEqual(r.book(panel(rows), [50.], np.full((1, 6), 2999.)), [])
        self.assertEqual(len(r.book(panel(rows), [50.], np.full((1, 6), 3000.))), 1)
        self.assertEqual(r.book(panel({"A": ([0] * 6, {5: -300}, {})}), [50.], RICH), [])

    def test_a_line_can_be_lost_whole_and_no_more(self):
        self.assertEqual(r.book(panel({"A": ([0] * 6, {1: -1700}, {})}), [50.], RICH)[0][3], -2000)
        self.assertEqual(r.book(panel({"A": ([0] * 6, {1: -300, 5: -1700}, {})}), [50.], RICH)[0][3], -2000)
        self.assertEqual(r.book(panel({"A": ([0] * 6, {}, {1: 210, 4: 1699})}), [50.], RICH)[0][3], 200)
        self.assertEqual(r.book(panel({"A": ([0] * 6, {}, {1: 210, 5: 1700})}), [50.], RICH)[0][3], -2000)

    def test_a_side_of_a_contract_is_served_once_and_a_still_one_never(self):
        twice = panel({"A": ([0] * 6, {1: -300, 2: -300}, {})})
        self.assertEqual(len(r.book(twice, [50.], RICH, each=2)), 1)
        self.assertEqual(r.book(twice, [0.], RICH), [])

    def test_fourteen_lines(self):
        rows = {f"{s}{i:02d}": ([0] * 6, {1: -300} if s == "B" else {}, {1: 300} if s == "S" else {}) for i in range(12) for s in "BS"}
        self.assertEqual(len(r.book(panel(rows), [50.] * 24, np.full((24, 6), 1e6), each=24)), 14)

    def test_steps_and_account_by_hand(self):
        s0 = pd.Timestamp("2027-01-09")
        t0 = int(s0.value // 10 ** 6)
        rows = []
        for j, n in enumerate(("LEFT", "MID1", "RIGHT")):
            for k in range(-170, 16):
                own = -900 if k == -170 and j == 0 else 5000 if k == -100 and j == 0 else [-1, 0, 1][j] * (k % 2) * (60 if k > 0 and j == 2 else 20)      # 20 bp away from the middle one, then back; louder before the 28 days and after the start
                y = 100 * np.exp((own + (50 * (k % 2) if k < -2 else 0)) / 1e4)   # a move of all three does not count
                lo = 100 * np.exp(-300 / 1e4) if (n, k) == ("LEFT", 2) else y
                rows.append((n, t0 + k * r.BAR, y, y, lo, y, 50., 5))
        p = pd.DataFrame(rows, columns="coin t o h l c v n".split())
        self.assertTrue(np.allclose(r.steps(p, s0, ["LEFT", "MID1", "RIGHT"]), [20, 0, 20], atol=1e-6))
        a, q = r.account(p, [(s0, 12)])
        self.assertEqual((len(q), q.coin[0], q.bar[0]), (1, "LEFT", 3))
        at0, end = -20., -0. if 12 % 2 == 0 else -20.                            # bar 0 is k = -1 (odd), the exit bar k = 12 (even)
        self.assertAlmostEqual(q.bare[0], (end - at0) + 200, 4)
        self.assertAlmostEqual(a.iloc[0], .30 * (220 - 7.85), 4)

    def test_the_word(self):
        a = pd.Series([90., 110., 100., 95., 105., -10., -20.], pd.date_range("2027-01-02", periods=7, freq="7D"))
        self.assertEqual(r.verdict(a, [1], [10, 12]), "PAYS")
        self.assertEqual(r.verdict(-a, [1], [10, 12], "2027-02-06"), "LOSES")
        self.assertTrue(r.verdict(a, [1], [10, 9]).startswith("none, 9"))
        self.assertTrue(r.verdict(a, [], [10, 12]).startswith("none, no fill"))
        self.assertTrue(r.verdict(a, [1], [10, 12], "2027-02-06").startswith("UNDECIDED"))
        self.assertEqual(r.verdict(a, [1], [10, 12], "2027-01-30"), "PAYS")
        self.assertEqual(r.verdict(a, [1], [10, 12], "2027-06-30"), "PAYS")

    def test_the_look_has_a_date_a_parent_and_one_life(self):
        rng = np.random.default_rng(3)
        rows = []
        for i in range(12):
            y = 100 * np.exp(np.cumsum(rng.normal(0, 60, 1300)) / 1e4)
            for k, x in enumerate(y):
                rows.append((f"C{i:02d}", int(pd.Timestamp("2026-11-20").value // 10 ** 6) + k * r.BAR, x, x * 1.01, x * .99, x, 1e4, 9))
        p = pd.DataFrame(rows, columns="coin t o h l c v n".split())
        with tempfile.TemporaryDirectory() as d:
            lane, par = Path(d), Path(d) / "parent"
            (lane / "results").mkdir()
            par.mkdir()
            (lane / "PREREG.md").write_text("page")
            (lane / "PREREG.sha256").write_text(hashlib.sha256(b"page").hexdigest() + "  PREREG.md\n")
            day, got = datetime(2027, 6, 8, tzinfo=timezone.utc), lambda last: (p, p)
            for when, why in ((datetime(2027, 6, 7, tzinfo=timezone.utc), "not before"), (day, "R1416")):
                with self.assertRaises(SystemExit) as e:
                    r.look(lane, when, par, got)
                self.assertIn(why, str(e.exception))
            (lane / "change.csv").write_text("first_closed_day,url,quote,read_on\n2027-05-01,u,q,2027-05-03\n")
            with redirect_stdout(StringIO()):
                r.look(lane, datetime(2027, 9, 1, tzinfo=timezone.utc), par, got)      # the parent is no longer waited for
            self.assertIn("since", (lane / "results/look.txt").read_text())
            (lane / "results/look.txt").unlink()
            (lane / "change.csv").unlink()
            (par / "look_20.txt").write_text("x")
            with redirect_stdout(StringIO()):
                r.look(lane, day, par, got)
            text = (lane / "results/look.txt").read_text()
            self.assertIn("23 closures", text)
            bp = pd.read_csv(lane / "results/closures.csv").bp
            self.assertNotEqual(r.rest.word(bp), r.rest.word(-bp))
            self.assertTrue(text.startswith(f"word (decides): {r.rest.word(bp)}\n"))
            self.assertIn("Lighter", text)
            self.assertEqual(len(pd.read_csv(lane / "results/closures.csv")), 23)
            with self.assertRaises(SystemExit) as e:
                r.look(lane, day, par, got)
            self.assertIn("already", str(e.exception))
            (lane / "PREREG.md").write_text("other")
            with self.assertRaises(SystemExit):
                r.look(lane, day, par, got)


if __name__ == "__main__":
    unittest.main()
