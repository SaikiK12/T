"""R1436: every formula line of the runner on numbers computed by hand."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent.parent / "scripts")]
import run_people_only as r  # noqa: E402

B, M = np.full(7200, 100.0), np.full(120, 101.0)                                   # Binance at 100, the mark at 101: fair is 101


def tape(rows):
    d = pd.DataFrame(rows, columns=["s", "side", "kind", "price", "usd"]); return d.assign(id=range(len(d)), q=d.usd / d.price)


class People(unittest.TestCase):
    def test_fair(self):
        b = B.copy(); b[1001] = 110.0; b[1002] = 90.0; f = r.fair(np.array([1003, 1002]), b, M); self.assertAlmostEqual(f[0], 110 * 1.01); self.assertAlmostEqual(f[1], 101.0)
        b = B.copy(); b[1019] = 50.0; m = M.copy(); f = r.fair(np.array([1030, 1650]), b, m); self.assertAlmostEqual(f[0], 100 * (9 * 1.01 + 2.02) / 10); self.assertAlmostEqual(f[1], 101.0)   # one of the ten opens counts double, and is forgotten ten minutes later

    def test_a_lot(self):
        """Fair 101. Our buy waits at 101 x (1 - 0.002) = 100.798. A person sells 600 at 100.5 and 900 at 100.4, robots 5,000 at 100.3 (not ours), then 4,500 dollars are covered by sales at 100.9 from the fifth second on."""
        d = tape([(1000.0, "SELL", "RPI", 100.9, 50), (1000.2, "SELL", "RPI", 100.5, 600), (1000.4, "SELL", "RPI", 100.4, 900), (1000.5, "SELL", "FILL", 100.3, 5000), (1003.0, "SELL", "RPI", 99.0, 9000), (1005.3, "SELL", "FILL", 100.9, 4000), (1009.0, "SELL", "RPI", 100.8, 500), (1010.0, "SELL", "RPI", 90.0, 9000)])
        x = r.lots(d, B, M, 20); y = x.iloc[0]; self.assertEqual(y.usd, 1500.0); q = 101 * .998; px = (4000 * 100.9 + 500 * 100.8) / 4500; self.assertAlmostEqual(y.net, 1e4 * (px / q - 1) - .5); self.assertEqual(y.free, 1009.0)
        self.assertEqual(list(x.s), [1000.2, 1010.0]); self.assertAlmostEqual(x.net[1], -500.5)                       # the second lot finds nobody afterwards; the trade at 1003 comes while the first is not sold
        self.assertEqual(r.lots(d, B, M, 20, cap=700.0).usd[0], 700.0); self.assertAlmostEqual(r.lots(d, B, M, 20, worse=5.0).net[0], y.net - 5)

    def test_the_other_side_and_the_worst(self):
        """A person buys at 101.5 from our sale at 101.202; two later buys do not cover: the dearer one counts."""
        d = tape([(1000.0, "BUY", "RPI", 101.5, 1000), (1100.0, "BUY", "RPI", 101.1, 10), (1200.0, "BUY", "FILL", 101.4, 10), (2806.0, "BUY", "FILL", 150.0, 9000)])
        x = r.lots(d, B, M, 20); q = 101 * 1.002; self.assertAlmostEqual(x.net[0], -1e4 * (101.4 / q - 1) - .5); self.assertEqual(x.free[0], 1000 + 5 + 1800)

    def test_the_worst_price(self):
        d = tape([(1000.0, "SELL", "RPI", 100.5, 1000), (1005.0, "SELL", "FILL", 100.9, 2000), (1006.0, "SELL", "FILL", 100.6, 1000), (1007.0, "SELL", "FILL", 100.1, 1000)]); q = 101 * .998
        self.assertAlmostEqual(r.lots(d, B, M, 20).net[0], 1e4 * ((2000 * 100.9 + 1000 * 100.6) / 3000 / q - 1) - .5); self.assertAlmostEqual(r.lots(d, B, M, 20, worst=True).net[0], 1e4 * (100.6 / q - 1) - .5)

    def test_choose(self):
        """What was kept decides, not what was served: 15,000 x 5 + 5,000 x -2 = 65,000 at 10; 7,000 x 9 = 63,000 at 20. Counted 28 days back, and only once sold."""
        day = 86_400; z = lambda s, usd, net, late=0.0: pd.DataFrame(dict(s=[x * day for x in s], usd=usd, net=net, free=[x * day + late for x in s]))  # noqa: E731
        book = {k: z([5.0], [100.0], [0.0]) for k in r.ASKS}; book[10] = z([1.0, 20.0], [15000.0, 5000.0], [5.0, -2.0]); book[20] = z([20.0, 30.0], [7000.0, 90000.0], [9.0, 9.0])
        self.assertEqual(r.choose(book, 28 * day), 10); self.assertEqual(r.choose(book, 29 * day), 10); self.assertEqual(r.choose(book, 29 * day + 1), 20); self.assertEqual(r.choose(book, 1 * day - 1), 50)
        book[20].loc[0, "net"] = 9.4; self.assertEqual(r.choose(book, 28 * day), 20); book[20].loc[0, "free"] = 28 * day + 1; self.assertEqual(r.choose(book, 28 * day), 10)
        book[30] = book[10].copy(); self.assertEqual(r.choose(book, 28 * day), 10)                                       # equal: the smallest
        book[30]["net"] = -1.0
        book[10]["net"] = -1.0; self.assertEqual(r.choose(book, 28 * day), 50)

    def test_follow_and_answer(self):
        """2026-09-07 is a Monday. The first week follows what paid before it (20), the second what paid before the 14th (10)."""
        day = 86_400; z = lambda s, k, usd, net: pd.DataFrame(dict(s=[x * day for x in s], side="SELL", k=k, usd=usd, net=net, free=[x * day + 5 for x in s]))  # noqa: E731
        book = {k: z([], k, [], []) for k in r.ASKS}; book[20] = z([1.0, 6.5, 13.5], 20, [2000.0, 2000.0, 2000.0], [10.0, 20.0, 99.0]); book[10] = z([7.0, 12.9, 13.0], 10, [9000.0, 9000.0, 1000.0], [5.0, 7.0, 30.0])
        q, w = r.follow(book, "2026-09-01", "2026-09-07", "2026-09-15"); self.assertEqual(w, {"2026-09-07": 20, "2026-09-14": 10}); self.assertEqual(list(q.net), [20.0, 30.0]); self.assertEqual(list(q.day), ["2026-09-07", "2026-09-14"])
        y, mean, t, bare, word, _ = r.answer(q, "2026-09-07", "2026-09-15"); self.assertEqual(len(y), 9); self.assertAlmostEqual(mean, (4.0 + 3.0) / 9); self.assertAlmostEqual(bare, 0.0); self.assertEqual(word, "TOO FEW")

    def test_without_the_best(self):
        """Seven lots: six of 1 dollar on one day, one of 3 on the next, and a loss of 2.5. Total 6.5; without the five best lots -0.5; without the best day 0.5."""
        q = pd.DataFrame(dict(day=["2026-09-07"] * 6 + ["2026-09-08", "2026-09-09"], usd=1e4, net=[1.0] * 6 + [3.0, -2.5])); self.assertAlmostEqual(r.answer(q, "2026-09-07", "2026-09-09")[3], -.5)
        q = pd.DataFrame(dict(day=["2026-09-07"] * 9 + ["2026-09-08"], usd=1e4, net=[1.0] * 9 + [-3.0])); self.assertAlmostEqual(r.answer(q, "2026-09-07", "2026-09-08")[3], -3.0)

    def test_at_our_price_is_not_beyond(self):
        q = 101 * (1 - 1 * 20 / 1e4); self.assertEqual(len(r.lots(tape([(1000.0, "SELL", "RPI", q, 900), (1100.0, "SELL", "FILL", 100.9, 9000)]), B, M, 20)), 0)

    def test_the_words(self):
        """40 days: 12 at +10, then 28 at +1.2 (PAYS) or just under (STOPPED)."""
        y = pd.Series([10.0] * 12 + [1.2] * 28); self.assertEqual(r.verdict(30, y, y.mean(), 3.0, 5.0), "PAYS"); y.iloc[-1] = 1.1; self.assertEqual(r.verdict(30, y, y.mean(), 3.0, 5.0), "STOPPED")
        self.assertEqual(r.verdict(30, y, y.mean(), 1.9, 5.0), "UNDECIDED"); self.assertEqual(r.verdict(19, y, y.mean(), 3.0, 5.0), "TOO FEW"); self.assertEqual(r.verdict(30, y, 1.1, 3.0, 5.0), "TOO SMALL"); self.assertEqual(r.verdict(30, y, 2.0, 3.0, 0.0), "UNDECIDED"); y.iloc[3] = -400.0; self.assertEqual(r.verdict(30, y, 2.0, 3.0, 5.0), "LOSES")

    def test_load(self):
        with tempfile.TemporaryDirectory() as f:
            for i, d in enumerate(("2026-09-01", "2026-09-02")):
                t = r.day_ms(d); b = np.full(86_400, 100.0 + i); b[10] = np.nan; np.save(f"{f}/BTC_{d}.npy", b); pd.DataFrame(dict(t=[t // 1000, t // 1000 + 120], mark=[101.0, 102.0])).to_parquet(f"{f}/BTC_{d}.marks.parquet")
                pd.DataFrame(dict(id=["1", "2"], t=[t + 1500, t + 500], side="SELL", kind=["RPI", "BLOCK_TRADE"], price=10.0, q=3.0)).to_parquet(f"{f}/BTC_{d}.trades.parquet")
            d, b, m = r.load("2026-09-01", "2026-09-02", folder=f); self.assertEqual(list(d.s), [1.5, 86_401.5]); self.assertEqual(list(d.usd), [30.0, 30.0]); self.assertEqual((b[10], b[86_410], m[1], m[2], m[1441], len(m)), (100.0, 101.0, 101.0, 102.0, 101.0, 2880))
            d, b, m = r.load("2026-09-01", "2026-09-01", folder=f, tail="2026-09-02"); self.assertEqual((len(d), len(b)), (2, 86_400)); self.assertTrue(np.isnan(r.fair(np.array([86_401]), b, m)[0])); self.assertEqual(r.fair(np.array([86_399]), b, m)[0], 102.0)
            x = r.lots(d.assign(price=[90.0, 95.0], q=[1.0, 9.0], usd=[90.0, 855.0], s=[86_390.0, 86_401.5]), b, m, 20); self.assertEqual(len(x), 1); self.assertAlmostEqual(x.net[0], 1e4 * (95 / (102 * .998) - 1) - .5)  # sold the day after; that day opens no lot


if __name__ == "__main__":
    unittest.main()
