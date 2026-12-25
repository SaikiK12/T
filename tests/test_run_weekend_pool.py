"""Hand-computed cases for scripts/run_weekend_pool.py (R1411)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_fund_weekend_fwd as F  # noqa: E402
import run_twin_fwd as W  # noqa: E402
import run_weekend_pool as P  # noqa: E402

FRI = pd.date_range("2026-12-04", periods=4, freq="7D")


def table(shares, twins, funds):
    return pd.DataFrame({"shares": shares, "twins": twins, "funds": funds}, index=FRI[:len(shares)])


class Words(unittest.TestCase):
    def test_a_third_of_each_and_zero_for_a_book_that_did_not_trade(self):
        self.assertEqual(list(P.together(table([30., np.nan], [6., 9.], [np.nan, np.nan]))), [12., 3.])

    def test_the_friday_before_a_reopening(self):
        for day, want in (("2026-12-07", "2026-12-04"), ("2027-01-19", "2027-01-15"), ("2027-03-29", "2027-03-26"), ("2027-05-10", "2027-05-07")):
            self.assertEqual(P.friday(pd.Timestamp(day)), pd.Timestamp(want))

    def test_the_words(self):
        w = table([3., 3., 3., 3.], [3., 0., 3., 0.], [0., 0., 0., 0.])
        self.assertAlmostEqual(P.tstat(P.together(w)), 1.5 / (np.sqrt(1 / 3) / 2))   # 2, 1, 2, 1
        self.assertEqual((P.word(w, 1), P.word(w, 2)), ("PAYS", "PAYS"))
        say = self.under
        for t, one, two in ((3.90, "PAYS", "PAYS"), (3.88, "CONTINUE", "PAYS"), (2.78, "CONTINUE", "PAYS"), (2.76, "CONTINUE", "UNDECIDED")):   # bars with 3 degrees: 3.896 at 1.5%, 2.763 at 3.5%
            self.assertEqual((say(t, w, 1), say(t, w, 2)), (one, two), t)
        self.assertEqual(say(9., table([30.] * 4, [1.] * 4, [-1.] * 4), 1), "CONTINUE")   # the shares alone: twins and funds give nothing
        self.assertEqual(say(-1., table([-3., 3.] * 2, [0.] * 4, [0.] * 4), 1), "FADED")
        self.assertEqual(say(-1., table([-3., 1.] * 2, [0.] * 4, [0.] * 4), 2), "FADED")

    def under(self, t, x, k):
        with mock.patch.object(P, "tstat", lambda _: t):
            return P.word(x, k)


class Seals(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.s, self.a, self.b = (Path(d.name) / n for n in "sab")
        for p in (self.s / "journal", self.a / "results", self.b / "results"):
            p.mkdir(parents=True)

    def late(self, look):
        return P.waiting(look, self.s, self.a, self.b)

    def status(self, **k):
        (self.s / "journal/status.json").write_text(json.dumps(k))

    def test_each_book_reads_first(self):
        twin, fund = (lambda k, x, d=d: (d / f"results/look{k}.txt").write_text(f"look {k}, to a day: {x}\nCONTINUE PAYS") for d in (self.a, self.b))
        self.status(state="PENDING")
        self.assertEqual(self.late(1), ["R530", "R1404", "R1408"])
        self.status(state="PENDING", look_20={})
        twin(1, "CONTINUE"), fund(1, "PAYS")
        self.assertEqual(self.late(1), ["R1404", "R1408"])                     # R1408's page reads on after a PAYS
        twin(1, "PAYS")
        self.assertEqual(self.late(1), ["R1408"])                              # R1404 stops after one
        twin(1, "CONTINUE"), twin(2, "CONTINUE"), fund(2, "PAYS")
        self.assertEqual(self.late(1), [])
        self.assertEqual(self.late(2), ["R530", "R1404", "R1408"])
        fund(2, "FADED")
        self.status(state="NULL")
        self.assertEqual(self.late(2), ["R1404"])
        twin(3, "UNDECIDED")
        self.assertEqual(self.late(2), [])
        self.status(state="PASS")
        self.assertEqual(self.late(2), [])

    def test_sealed_before_its_day(self):
        for k, day in ((1, "2027-06-01"), (2, "2027-08-31")):
            with self.assertRaisesRegex(SystemExit, f"opens on {day}"):
                P.look(k)

    def test_the_week_ends_the_share_book_must_have_scored(self):
        import run_xyzbal_fwd as x
        import run_xyzwknd_fwd as b
        due = b.due_weekends(int(pd.Timestamp("2027-12-01").timestamp() * 1000), first=x.FIRST_FRIDAY)
        for k, (last, _, _) in P.LOOKS.items():
            self.assertEqual(sum(pd.Timestamp(w["F"]) <= pd.Timestamp(last) for w in due), P.DUE[k])

    def test_each_book_comes_from_its_own_program_on_its_own_friday(self):
        fri, asked = pd.date_range("2026-12-04", "2027-05-07", freq="W-FRI"), []
        k = pd.DataFrame({"friday": fri[:19].strftime("%Y-%m-%d"), "status": ["ok"] * 17 + ["one_sided", "ok"], "net_1x": np.arange(19.)})
        k.loc[17, "friday"], k.loc[18, "friday"] = "2027-05-07", "2027-05-14"  # the last Friday of the look counts; the next one is neither counted nor read
        k.to_csv(self.s / "journal/weekends.csv", index=False)
        twins = pd.DataFrame({"friday": [fri[0], fri[0]], "traded": True, "net": [2., 4.]})
        funds = pd.DataFrame({"day": pd.to_datetime(["2027-01-19", "2027-01-19"]), "traded": True, "net": [5., 9.]})
        with (mock.patch.object(P, "STOCK", self.s), mock.patch.object(W, "day", lambda f, d: d == "2027-05-10" or None), mock.patch.object(F, "lighter", lambda d: d if d == "2027-05-10" else None),
              mock.patch.object(W, "rows", lambda f: asked.append(list(f)) or twins), mock.patch.object(F, "table", lambda last: asked.append(last) or funds)):
            w = P.books(1)
            with mock.patch.object(F, "lighter", lambda d: None), self.assertRaisesRegex(SystemExit, "not here"):
                P.books(1)
            with mock.patch.object(W, "day", lambda f, d: None), self.assertRaisesRegex(SystemExit, "not here"):
                P.books(1)
            k[:17].to_csv(self.s / "journal/weekends.csv", index=False)
            with self.assertRaisesRegex(SystemExit, "scored 17 week-ends of 18"):
                P.books(1)
        self.assertEqual((asked[:2], list(w.index)), (["2027-05-10", list(fri)], list(fri)))
        self.assertTrue(list(w.shares[:17]) == list(np.arange(17.)) and w.shares[17:].isna().all())
        self.assertEqual((w.twins[fri[0]], w.twins.count(), w.funds[pd.Timestamp("2027-01-15")], w.funds.count()), (3, 1, 7, 1))
        with np.errstate(all="ignore"):
            text = P.report(w, 1).splitlines()
        self.assertEqual(text[0], "look 1, 23 Fridays to 2027-05-07: PAYS")
        self.assertIn(f"{(136 + 3 + 7) / 3 / 23:+6.1f} bp a week-end", text[1])
        self.assertIn(f"{5 * 146 / 3 / 23 / 7:+.2f} bp of the capital a day, {146 / 3 / 23 / 7:+.2f} euros", text[2])


if __name__ == "__main__":
    unittest.main()
