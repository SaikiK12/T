"""scripts/run_prize_quoters.py: money at the start, gain of the right week, prize at its payday, one witness an address, the three words."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_prize_quoters as t  # noqa: E402


def day(who, account, date, pnl, put=1000., out=0.):
    return dict(who=who, account=account, timestamp=int(pd.Timestamp(date).timestamp()), trade_pnl=pnl, inflow=put, outflow=out)


class PrizeQuoters(unittest.TestCase):
    def test_one_week(self):
        s = pd.DataFrame([day("a", "1", "2026-08-31", 5.), day("a", "1", "2026-09-01", 10.), day("a", "1", "2026-09-07", 60.), day("a", "1", "2026-09-08", 50.), day("a", "1", "2026-09-09", 999.),
                          day("a", "2", "2026-09-04", -20., put=300.), day("b", "3", "2026-08-25", 7., out=500.), day("c", "4", "2026-08-25", 0.)])
        lit = pd.Series([2., 3.], pd.to_datetime(["2026-09-06", "2026-09-07"]))
        prize = {"2026-08-24": {"a": 1., "b": 1., "gone": 9.}, "2026-08-31": {"a": 4., "c": 100.}}
        d = t.weeks(s, prize, lit, ["2026-08-31"]).set_index("who")
        self.assertEqual(d.index.tolist(), ["a", "b"])                          # c was not paid the week before; gone has no series
        self.assertEqual(d.loc["a", ["start", "had", "made", "prize"]].tolist(), [1010., 1060. + 280., 40. - 20., 12.])         # second account opened inside the week: its loss and its money count
        self.assertEqual(d.loc["b", ["start", "had", "made", "prize"]].tolist(), [507., 507., 0., 0.])                          # silent since: nothing made, no prize
        self.assertAlmostEqual(t.line(d.reset_index())[0], 32 / (1340 + 507) / 7 * 1e4)
        self.assertEqual(t.line(d.reset_index())[4], .5)

    def test_words(self):
        f = lambda net, weeks=12, n=30, shock=(0.,): pd.concat([pd.DataFrame(dict(who=[str(i) for i in range(n)], week=str(w), start=1000., had=1000., made=np.resize(net, n) + np.resize(shock, weeks)[w], prize=0.)) for w in range(weeks)])
        self.assertEqual(t.word(f([7.])), "PAYS")                               # 10 bp a day each
        self.assertEqual(t.word(f([-1.])), "LOSES")
        self.assertEqual(t.word(f([2.])), "UNDECIDED")                          # under 5 bp a day
        self.assertEqual(t.word(f([400.] + [-1.] * 29)), "UNDECIDED")           # one address makes it all: its twelve weeks are one witness
        self.assertEqual(t.word(f([7.], shock=(40., -40.))), "UNDECIDED")       # good and bad weeks for all
        self.assertEqual(t.word(f([-1.], shock=(40., -40.))), "UNDECIDED")      # under zero, but twelve such weeks do not say that it loses

    def test_the_weeks(self):
        self.assertEqual((t.WEEKS[0], t.LEARN[0], t.LEARN[-1], t.ASK[0], t.ASK[-1], len(t.WEEKS)), ("2026-08-24", "2026-08-31", "2026-09-21", "2026-09-28", "2026-12-14", 17))
        self.assertEqual(t.short("0x041Aabcdef44D8"), "0x041a...44d8")
        if not (t.LANE / "PREREG.sha256").exists():
            with self.assertRaises(SystemExit):
                t.main(["read"])


if __name__ == "__main__":
    unittest.main()
