"""scripts/run_lighter_served.py on fills and books worked out by hand."""
import gzip
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_lighter_served as r  # noqa: E402


def fills(rows):
    """account, day, dollars, value five minutes later, fee"""
    return pd.DataFrame([dict(market="SOL", account=a, role="M", n=1, usd=u, fee=f, e0=0., m10=0., m60=0., m300=v, m1800=0., day=d, hour=f"{d}T10") for a, d, u, v, f in rows])


def rest(rows):
    return pd.DataFrame([dict(market="SOL", account=a, usd=u, day=d, hour=f"{d}T10") for a, d, u in rows])


class Served(unittest.TestCase):
    def test_worth_is_value_less_fee_over_dollars(self):
        self.assertAlmostEqual(r.worth(fills([(1, "a", 1000., .5, .04), (2, "a", 3000., .1, .12)])), (.6 - .16) / 4000 * 1e4)

    def test_small_is_what_rests_in_all_markets_together(self):
        b = pd.concat([rest([(1, "a", 6000.), (2, "a", 9000.), (3, "a", 30000.), (3, "b", 1000.)]), rest([(1, "a", 6000.)]).assign(market="ETH")])
        self.assertEqual(list(r.small(b).index), [2])                             # 1 rests 12,000 on two markets; 3 rests 15,500 on average

    def test_words(self):
        rng, days = np.random.default_rng(0), [f"d{i:02d}" for i in range(20)]
        rows = lambda m, n=40: [(a, d, 1000., 1000 * (m + rng.normal(0, 1)) / 1e4, 0.) for a in range(n) for d in days]
        book = rest([(a, d, 1000.) for a in range(40) for d in days])
        self.assertEqual(r.judge(fills(rows(5.)), book, 20)["word"], "PAYS")       # 24 dollars a day for one resting, 5 bp each: 24 euros a day
        self.assertAlmostEqual(r.judge(fills(rows(5.)), book, 20)["euros"], 24, delta=1.5)
        self.assertEqual(r.judge(fills(rows(.1)).assign(m300=.02), book, 20)["word"], "TOO SMALL")   # 0.2 bp for sure, 0.96 euro a day
        self.assertEqual(r.judge(fills(rows(-5.)), book, 20)["word"], "LOSES")
        self.assertEqual(r.judge(fills(rows(0.)), book, 20)["word"], "UNDECIDED")
        five = fills(rows(-1.) + [(100 + a, d, 1000., 5., 0.) for a in range(5) for d in days])
        self.assertEqual(r.judge(five, book, 20)["word"], "UNDECIDED")             # five accounts make it all

    def test_a_day_that_moves_everybody_widens_the_bounds(self):
        days = [f"d{i:02d}" for i in range(20)]
        x = fills([(a, d, 1000., 5. if i == 0 else -.2, 0.) for a in range(40) for i, d in enumerate(days)])
        self.assertLess(r.judge(x, rest([(a, d, 1000.) for a in range(40) for d in days]), 20)["low"], 0)

    def test_files_of_the_recorder(self):
        with tempfile.TemporaryDirectory() as t:
            for day in ("2026-12-28", "2026-12-29"):                              # the first day is not asked
                d = Path(t) / day
                d.mkdir()
                (d / "10.fills.csv.gz").write_bytes(gzip.compress(b"market,account,role,n,usd,fee,e0,m10,m60,m300,m1800\nSOL,7,M,2,1000,0.04,0,0,0,0.5,0\nSOL,8,T,2,1000,0.28,0,0,0,-0.5,0\nSOL,9,M,1,500,0,0,0,0,-1,0\n"))
                (d / "10.book.csv.gz").write_bytes(gzip.compress(b"market,side,account,within,usd,snaps\nSOL,bid,7,5,24000,12\nSOL,ask,7,5,12000,12\nSOL,ask,9,5,1200000,12\n"))
            f, b, hours = r.load(t, "2026-12-29", "2026-12-29")
            self.assertEqual((hours, len(f), dict(zip(b.account, b.usd))), (1, 3, {7: 3000., 9: 100000.}))
            with redirect_stdout(StringIO()) as out:
                r.report(t, "design")
            self.assertIn("1 of them small", out.getvalue())
            self.assertIn("8.0 dollars served a day", out.getvalue())             # 1,000 in one hour is 24,000 a day, for 3,000 resting


if __name__ == "__main__":
    unittest.main()
