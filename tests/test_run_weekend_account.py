"""R1444: hand-worked closures (8x lines, the words, the locks)."""
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "scripts")]
import run_weekend_account as acc  # noqa: E402

IX = pd.date_range("2027-01-02", periods=39, freq="W-SAT")
day = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc)  # noqa: E731


class Rule(unittest.TestCase):
    def lines(self, low, lev=acc.LEVERAGE, knock=acc.KNOCK):
        """One contract falls 300 bp (our purchase at -200 is served), then to `low`, then comes back to zero."""
        c = np.array([[0., -300, low, 0, 0]] + [[0., 0, 0, 0, 0]] * 2); panel = (["A", "B", "C"], c, c, c, np.zeros(5)); seen = {}
        def parent(p, days, cost): seen.update(lev=acc.rest.LEVERAGE, knock=acc.rest.KNOCK, cost=cost); return acc.rest.book(panel, np.ones(3), np.full((3, 5), 1e6)), None
        with mock.patch.object(acc.rest, "account", parent): q, _ = acc.account(None, None, lev=lev, knock=knock)
        self.assertEqual((acc.rest.LEVERAGE, acc.rest.KNOCK), (5, 1500.)); return [round(x[3]) for x in q], seen

    def test_a_line_ends_750_bp_against_us_and_costs_its_whole_margin(self):
        q, seen = self.lines(-940); self.assertEqual(q, [200]); self.assertEqual(seen, {"lev": 8, "knock": 750., "cost": 7.85}); self.assertEqual(self.lines(-950)[0], [-1250]); self.assertEqual(self.lines(-950, 5, 1500.)[0], [200])

    def test_the_imagined_worst_is_two_whole_lines(self): self.assertAlmostEqual(acc.WORST, 2 * acc.rest.SHARE / acc.LEVERAGE)

    def test_calendar(self):
        a, b = (acc.rest.closures(last=acc.LOOKS[i][0]) for i in (1, 2)); self.assertEqual((len(a), len(b)), (23, 39)); self.assertEqual((str(a[0][0].date()), str(b[-1][0].date())), ("2027-01-01", "2027-09-25"))


class Word(unittest.TestCase):
    def test_the_money_rule_with_the_worst_of_the_page(self):
        def t(a): r = np.append(a / 1e4, -.075); return r.mean() * len(r) ** .5 / r.std(ddof=1)
        a = pd.Series(np.tile([250., 50.], 20)[:39], IX); self.assertGreater(t(a), 2); self.assertEqual(acc.word(a, 2), "PAYS"); a = a - 100; self.assertLess(t(a), 2); self.assertEqual((acc.word(a, 1), acc.word(a, 2)), ("GO ON", "NOT YET"))
        self.assertEqual(acc.word(a - a.mean(), 2), "LOSES")

    def test_twenty_closures_at_least(self): self.assertEqual(acc.word(pd.Series(2500. + np.arange(19), IX[:19]), 1), "GO ON")

    def test_after_a_change_of_the_venue_the_new_closures_must_gain(self):
        a = pd.Series([450., 400.] * 18 + [-5.] * 3, IX); self.assertEqual([acc.word(a, 2), acc.word(a, 2, str(IX[36].date())), acc.word(a, 2, str(IX[30].date()))], ["PAYS", "NOT YET", "PAYS"])


class Locks(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.p = Path(self.t.name)
        for k in ("we", "ac"): (self.p / k / "results").mkdir(parents=True)
        for m in (mock.patch.object(acc.rest, "LANE", self.p / "we"), mock.patch.object(acc, "LANE", self.p / "ac"), mock.patch.object(acc.rest, "frozen")): m.start(); self.addCleanup(m.stop)

    def put(self, name, text): (self.p / name).write_text(text)

    def refused(self, which, now, text):
        with self.assertRaises(SystemExit) as e: acc.ready(which, day(now))
        self.assertIn(text, str(e.exception))

    def test_order_of_the_reads(self):
        self.refused(1, "2027-06-07", "not before"); self.refused(1, "2027-06-08", "R1425 reads first"); self.put("we/results/look.txt", "word (decides): UNDECIDED"); acc.ready(1, day("2027-06-08")); self.refused(2, "2027-09-30", "not before"); self.refused(2, "2027-10-01", "only after GO ON")
        self.put("ac/results/look1.txt", "WORD at look 1: GO ON"); acc.ready(2, day("2027-10-01")); self.refused(1, "2027-06-10", "already read"); self.put("we/results/look.txt", "word (decides): LOSES"); self.refused(2, "2027-10-01", "LOSES of R1425")
        self.put("we/results/look.txt", "word (decides): UNDECIDED"); self.put("ac/results/look1.txt", "WORD at look 1: PAYS"); self.refused(2, "2027-10-01", "only after GO ON")

    def test_when_the_first_page_never_speaks(self):
        self.refused(1, "2027-09-30", "R1425 reads first"); acc.ready(1, day("2027-10-01")); self.put("ac/results/look1.txt", "WORD at look 1: GO ON"); acc.ready(2, day("2027-10-01"))

    def look(self, alive=20):
        a = pd.Series(np.tile([350., 150.], 12)[:23], IX[:23]); q = pd.DataFrame({"friday": [IX[0]] * 2 + [IX[3]], "bare": [-1250., 40., 60.]}); seen = []
        def account(p, days, lev=8, knock=750., cost=7.85): seen.append((len(days), lev, knock, cost)); return a, q
        with mock.patch.object(acc, "ready"), mock.patch.object(acc.rest, "fetch", lambda until: (until, None)), mock.patch.object(acc, "account", account), mock.patch.object(acc, "alive", lambda p, *d: alive): return acc.look(1), seen

    def test_the_whole_look(self):
        s, seen = self.look(); self.assertEqual(seen, [(23, 8, 750., 7.85), (23, 8, 750., 15.7), (23, 5, 1500., 7.85), (23, 10, 500., 7.85)]); self.assertIn("WORD at look 1: PAYS", s); self.assertIn("  1 of 3 lines lost whole, at most 1 in a closure", s)
        self.assertIn(f"{a_day():+.2f} $ a day", s); self.assertEqual((self.p / "ac/results/look1.txt").read_text(), s + "\n"); self.assertEqual(len(pd.read_csv(self.p / "ac/results/closures1.csv")), 23)

    def test_no_word_when_the_contracts_are_gone(self): self.assertEqual(self.look(9)[0], "WORD at look 1: none, 9 contracts alive on one closure"); self.assertFalse((self.p / "ac/results/closures1.csv").exists())

    def test_alive_counts_the_contracts_that_traded_in_the_last_bar_before(self):
        at = int(pd.Timestamp("2027-01-02").value // 10 ** 6) - 4 * 3600 * 1000; p = pd.DataFrame({"coin": list("ABCA"), "t": [at, at, at + 1, at - 1], "n": [5, 0, 9, 9]}); self.assertEqual(acc.alive(p, pd.Timestamp("2027-01-02"), 12), 1); self.assertEqual(acc.alive(p[:0], pd.Timestamp("2027-01-02"), 12), 0)

    def test_lost_lines(self): self.assertEqual(acc.lost(pd.DataFrame({"friday": [1, 1, 2, 3], "bare": [-1000., -1000, -1000, -999]}), 10), "3 of 4 lines lost whole, at most 2 in a closure")


def a_day(): return (12 * 350 + 11 * 150) / 23 * .2 / 7


if __name__ == "__main__":
    unittest.main()
