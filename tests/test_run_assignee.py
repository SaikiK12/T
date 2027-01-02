"""Hand-computed checks of scripts/run_assignee.py (R1434)."""
import sys, unittest
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_assignee as a


def rows(l): return pd.DataFrame(l, columns=a.COLS)


def book(t, side, price, usd, mark=100.0, maker="Post"): return ("PF_A", t, maker, "IoC", side, usd / price, price, mark, usd)


class Assignee(unittest.TestCase):
    def test_lots_split_on_a_hole_over_one_second_and_by_side(self):
        z = a.lots(rows([book(0, "Buy", 99, 10, maker="Assignment"), book(1000, "Buy", 99, 10, maker="Assignment"), book(2001, "Buy", 99, 10, maker="Unwind"), book(500, "Sell", 101, 10, maker="Assignment"), book(600, "Buy", 99, 10)]))
        self.assertEqual(sorted(z.groupby("lot").size().tolist()), [1, 1, 2]); self.assertEqual(len(z), 4)
        self.assertTrue(np.allclose(z.edge, 100.0))

    def test_left_counts_dearer_members_and_unwinds_only(self):
        x = a.lots(rows([book(0, "Buy", 99.85, 500, maker="Assignment"), book(0, "Buy", 99.40, 70, maker="Assignment"), book(0, "Buy", 99.30, 300, maker="Assignment"), book(0, "Buy", 99.99, 40, maker="Unwind")]))
        self.assertAlmostEqual(a.left(x, 60.0), 340.0)            # 60 bp itself is not dearer than us; 70 bp and the unwind are
        self.assertEqual(a.left(a.lots(rows([book(0, "Buy", 97.5, 9000, maker="Assignment")])), 60.0), 0.0)
        self.assertEqual(a.left(a.lots(rows([book(0, "Sell", 100.7, 9000, maker="Assignment")])), 60.0), 0.0)       # may be the closed account's own price
        self.assertAlmostEqual(a.left(a.lots(rows([book(0, "Sell", 100.7, 9000, maker="Assignment"), book(0, "Sell", 100.71, 5, maker="Assignment"), book(0, "Sell", 100.72, 7, maker="Assignment")])), 60.0), 7.0)
        self.assertAlmostEqual(a.left(a.lots(rows([book(0, "Sell", 100.2, 1, maker="Assignment"), book(0, "Sell", 100.7, 9000, maker="Assignment")])), 60.0), 9000.0)
        self.assertAlmostEqual(a.left(a.lots(rows([book(0, "Sell", 100.2, 6, maker="Unwind")])), 60.0), 6.0)

    def test_gap_before_uses_five_last_hits_of_our_side_between_62_and_2_seconds(self):
        t = 100000; y = rows([book(t - 63000, "Buy", 50, 1), *[book(t - 60000 + i, "Buy", 90, 1) for i in range(1)], *[book(t - 50000 + i, "Buy", 99.0, 100) for i in range(4)], book(t - 2001, "Buy", 98.0, 100), book(t - 2000, "Buy", 10, 1), book(t - 9000, "Sell", 10, 1), book(t - 9000, "Buy", 10, 1, maker="Unwind")])
        self.assertAlmostEqual(a.gap_before(y, t, "Buy"), (4 * 100 + 200) / 5)
        self.assertTrue(np.isnan(a.gap_before(y, t + 200000, "Buy")))
        self.assertAlmostEqual(a.gap_before(rows([book(t - 3000, "Sell", 101, 5)]), t, "Sell"), 100.0)

    def test_gap_after_waits_then_covers_the_dollars(self):
        y = rows([book(4999, "Buy", 50, 1e6), book(5000, "Buy", 99.9, 100), book(6000, "Sell", 10, 1e6), book(7000, "Buy", 99.7, 300), book(8000, "Buy", 90, 1e6)])
        g, end = a.gap_after(y, 0, "Buy", 100.0, 200); self.assertAlmostEqual(g, (100 * 10 + 300 * 30) / 400); self.assertEqual(end, 7000)
        g, end = a.gap_after(y[y.t < 8000], 0, "Buy", 100.0, 4000); self.assertAlmostEqual(g, 30.0); self.assertEqual(end, 900000)     # not covered: the worst trade
        self.assertEqual(a.gap_after(y, 900000, "Buy", 100.0, 1), (a.NOSALE, 1800000))
        self.assertAlmostEqual(a.gap_after(rows([book(6000, "Sell", 99.8, 9)]), 0, "Sell", 100.0, 9)[0], -20.0)

    def test_queue_cap_and_money(self):
        q = a.queue(rows([book(0, "Buy", 99.8, 1, maker="Assignment"), book(0, "Buy", 99.3, 5000, maker="Assignment"), book(5000000, "Buy", 99.3, 400, maker="Unwind")]), 60.0)
        self.assertEqual(q.part.tolist(), [2000.0, 400.0]); self.assertEqual(q.left.tolist(), [5000.0, 400.0])
        m = a.money(q.assign(after=[10.0, 60.0])); self.assertAlmostEqual(m[0], 8.0); self.assertAlmostEqual(m[1], -0.4)

    def test_each_closed_account_has_its_own_queue_and_our_part_comes_from_the_first(self):
        x = rows([book(0, "Buy", 98.5, 5000, maker="Assignment"), book(300, "Buy", 99.67, 10, maker="Assignment"), book(300, "Buy", 99.2, 1500, maker="Assignment"),
                  book(900, "Buy", 97.0, 9000, mark=98.0, maker="Unwind"), book(1200, "Buy", 90.0, 9000, mark=96.0, maker="Unwind")])
        q = a.queue(x, 60.0); self.assertEqual(len(q), 1); e = q.iloc[0]
        self.assertAlmostEqual(e.left, 19500.0); self.assertAlmostEqual(e.part, 2000.0); self.assertEqual((e.t0, e.t1), (0, 900)); self.assertAlmostEqual(e.mark, (1500 * 100 + 500 * 98) / 2000)
        b = a.queue(x, 60.0, unwinds=False).iloc[0]; self.assertAlmostEqual(b.part, 1500.0); self.assertEqual(b.t1, 300)

    def test_equal_shares_are_all_counted(self):
        x = rows([book(0, "Buy", 99.8, 1, maker="Assignment")] + [book(0, "Buy", 99.3, 100, maker="Assignment")] * 7); self.assertAlmostEqual(a.queue(x, 60.0).left[0], 700.0)

    def test_each_class_has_its_own_ask(self):
        x = rows([book(0, "Buy", 99.99, 1, maker="Assignment"), book(0, "Buy", 99.74, 900, maker="Assignment")]); y = x.assign(coin="PF_XBTUSD")
        q = a.queue(pd.concat([x, y])).set_index("coin"); self.assertEqual(q.left.to_dict(), {"PF_A": 0.0, "PF_XBTUSD": 900.0}); self.assertEqual(q.ask.to_dict(), {"PF_A": 30.0, "PF_XBTUSD": 23.0})

    def test_never_more_than_the_limit_open_until_sold(self):
        q = pd.DataFrame(dict(t0=[0, 1000, 2000, 3000, 9001], end=[9000, 9001, 9001, 9001, 9999], part=[1000.0] * 5))
        self.assertEqual(a.cap_open(q, limit=3000).t0.tolist(), [0, 1000, 2000, 9001]); self.assertEqual(a.cap_open(q.assign(t0=[0, 1000, 2000, 3000, 9000]), limit=3000).t0.tolist(), [0, 1000, 2000, 9000]); self.assertEqual(a.cap_open(q, limit=1500).part.tolist(), [1000.0, 500.0, 1000.0])

    def test_report_known_answer(self):
        """Two lots a day for 15 days, sold at the mark: 2 x 2,000 dollars x 50 bp = 20 dollars on 15 of the 88 days."""
        t = [a.A * 1000 + (d * 24 + h) * 3600000 for d in range(15) for h in (1, 5)]
        q = pd.DataFrame(dict(coin="PF_A", side="Buy", t0=t, t1=t, mark=100.0, usd=9e3, left=9e3, part=2000.0, ask=60.0, before=0.0)); q["day"] = pd.to_datetime(q.t0, unit="ms").dt.strftime("%Y-%m-%d")
        for w in (1, 5, 30, 120): q[f"after{w}"] = 0.0; q[f"end{w}"] = q.t1 + 6000
        s = a.report(30, q, q); self.assertIn("WORD: PAYS", s); self.assertIn(f"{300 / 88:+.2f} $ a day", s); self.assertIn(f"fees twice: {240 / 88:+.2f}", s)
        self.assertIn("WORD: LOSES", a.report(30, q.assign(after5=[*[0.0] * 28, 1200.0, 1200.0]), q)); self.assertIn("no lot", a.report(30, q.assign(before=60.0), q))
        self.assertIn(f"without the five best lots {250 / 88:+.2f} a day, without the best day {280 / 88:+.2f}", s)
        one = q.assign(day=q.day.iloc[0]); one["after5"] = [0.0] * 29 + [50.0]                                   # one day makes it all: never PAYS
        self.assertNotIn("WORD: PAYS", a.report(30, one, q)); self.assertIn("without the best day +0.00", a.report(30, one, q))

    def test_score_counts_empty_days_and_words(self):
        d, mean, t = a.score(["2026-10-01", "2026-10-01", "2026-10-03"], [1.0, 2.0, 1.0], "2026-10-01", "2026-10-04")
        self.assertEqual(d.tolist(), [3.0, 0.0, 1.0, 0.0]); self.assertAlmostEqual(mean, 1.0); self.assertAlmostEqual(t, 1.0 / (2 ** .5 / 2))
        self.assertEqual([a.word(19, 9, 9, 9), a.word(9, 9, 9, 9, -400), a.word(20, 9, -2, 9), a.word(20, 1.2, 2, 1), a.word(20, 1.19, 2, 1), a.word(20, 3, 2, 0), a.word(20, 3, 1.99, 1)],
                         ["TOO FEW", "LOSES", "LOSES", "PAYS", "TOO SMALL", "UNDECIDED", "UNDECIDED"])


if __name__ == "__main__":
    unittest.main()
