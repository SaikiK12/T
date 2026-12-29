"""R1441: hand-worked days for the six coins (the hedge's cost, the words, the lock)."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "scripts")]
import run_people_coins as k  # noqa: E402

D = "2026-10-05"; T0 = k.r.day_ms(D); KIND = "id t side kind price q".split()


class Day(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.p = Path(self.d.name); np.save(self.p / f"SOL_{D}.npy", np.full(86_400, 100.0)); pd.DataFrame({"t": T0 // 1000 + np.arange(1440) * 60, "mark": 100.0}).to_parquet(self.p / f"SOL_{D}.marks.parquet")
        pd.DataFrame([("1", T0 + 1_000_500, "SELL", "RPI", 99.7, 30.0), ("2", T0 + 1_100_500, "BUY", "FILL", 100.5, 90.0), ("3", T0 + 1_200_500, "BUY", "RPI", 100.05, 90.0)], columns=KIND).to_parquet(self.p / f"SOL_{D}.trades.parquet")
    def tearDown(self): self.d.cleanup()

    def test_one_round_trip(self):
        with mock.patch.object(k, "MINUTES", self.p / "no"): row = k.day(("SOL", D, self.p, self.p / "ms"))
        coins = 2000 / 99.8; back = coins * 100.02; want = coins * (100.02 - 99.8) - (2000 + back) * (0.5 + 2.0) / 1e4          # bought at 99.80, sold at 100.02, hedged at 100 both ways
        self.assertEqual(row["services"], 2); self.assertAlmostEqual(row["gain"], want, 6); self.assertAlmostEqual(row["hedge at 5 bp each way"], want - (2000 + back) * 3 / 1e4, 6); self.assertAlmostEqual(row["people"], 2991 + 9004.5)
        self.assertAlmostEqual(row["held"][0][1], 2000); self.assertAlmostEqual(row["held"][1][1], 0); self.assertNotIn("hedge at the close of Lighter's minute", row)

    def test_lighter_minute(self):
        x = pd.DataFrame({"t": T0 // 1000 + np.arange(1440) * 60, "close": 100.0, "usd": 5.0}); x.loc[1002 // 60, "close"] = 101.0; x.to_parquet(self.p / f"SOL_{D}.parquet")
        with mock.patch.object(k, "MINUTES", self.p): row = k.day(("SOL", D, self.p, self.p / "ms"))
        self.assertAlmostEqual(row["hedge at the close of Lighter's minute"] - row["gain"], 2000 / 99.8, 1)                     # the first hedge is sold one dollar higher

    def test_what_is_left_at_the_end_on_lighter(self):
        x = pd.DataFrame({"t": T0 // 1000 + np.arange(1440) * 60, "close": 100.0, "usd": 5.0}); x.loc[1400, "close"] = 103.0; x.to_parquet(self.p / f"SOL_{D}.parquet")                # 23:20 is minute 1400
        q = pd.read_parquet(self.p / f"SOL_{D}.trades.parquet"); q[q.id != "3"].to_parquet(self.p / f"SOL_{D}.trades.parquet", index=False)
        with mock.patch.object(k, "MINUTES", self.p): row = k.day(("SOL", D, self.p, self.p / "ms"))
        c = 2000 / 99.8; want = c * (100 * (1 - 1e-4) - 99.8) + c * (100 - 103 * (1 + 1e-4)) - c * 100 * 15 / 1e4 - (2000 + c * 100) * 1.5 / 1e4          # sold at 100 on Lighter, bought back there at 103
        self.assertEqual(row["services"], 1); self.assertAlmostEqual(row["hedge at the close of Lighter's minute"], want, 6); self.assertAlmostEqual(row["gain"], c * (100 - 99.8) - c * 100 * 15 / 1e4 - (2000 + c * 100) * 2.5 / 1e4, 6)

    def test_the_price_is_300_ms_old_not_older(self):
        b = np.full(86_400, 100.0); b[999:] = 99.5; np.save(self.p / f"SOL_{D}.npy", b)                                                                             # Binance fell one second before: at 99.70 nobody is served any more
        with mock.patch.object(k, "MINUTES", self.p / "no"): self.assertEqual(k.day(("SOL", D, self.p, self.p / "ms"))["held"][0][0], 1200.5)

    def test_same_as_the_parent_at_its_own_cost(self):
        with mock.patch.object(k, "HEDGE", 1.0), mock.patch.object(k, "MINUTES", self.p / "no"): row = k.day(("SOL", D, self.p, self.p / "ms"))
        x, b, m = k.n.day("SOL", D, self.p); self.assertAlmostEqual(row["gain"], k.g.money(k.g.play(x, b, m), b, m)[0], 9)


class Word(unittest.TestCase):
    def table(self, a, b): return pd.DataFrame({"SOL": np.resize(a, 88), "ZEC": np.resize(b, 88)}, dtype=float)

    def test_each_word(self):
        self.assertEqual(k.word(self.table([1, 3], [0, 2]), 75), "PAYS"); self.assertEqual(k.word(self.table([1, 3], [0, 2]), 74), "TOO FEW"); self.assertEqual(k.word(self.table([0.5, 1], [0, 0.2]), 90), "TOO SMALL")
        self.assertEqual(k.word(self.table([9, -9], [0, 1]), 90), "UNDECIDED"); self.assertEqual(k.word(self.table([-1, -3], [0, 1]), 90), "LOSES")
        z = self.table([1, 3], [0, 2]); z.iloc[4, 0] = -200; self.assertEqual(k.word(z, 9), "LOSES"); self.assertEqual(k.word(self.table([2, 4], [0, -0.5]), 90), "UNDECIDED")          # the best coin carries it all
        z = self.table([1, 3], [0, 2]); z.iloc[4, 0] = -150; self.assertNotEqual(k.word(z, 90), "LOSES"); y = self.table([13.0, -9.0], [0.01]); self.assertTrue(1.5 < k.g.stat(y.sum(axis=1))[1] < 2); self.assertEqual(k.word(y, 90), "UNDECIDED")
        z = self.table([0], [0]); z.iloc[:5] = 40; self.assertEqual(k.word(z, 90), "UNDECIDED")                                                                                # five days carry it all

    def test_edges(self): self.assertEqual(k.word(self.table([1.0, 1.0, 1.0, 1.1], [0.2]), 90), "PAYS"); self.assertEqual(k.word(self.table([0.9, 1.0, 1.0, 1.1], [0.19]), 90), "TOO SMALL")


class Lock(unittest.TestCase):
    def test_not_frozen_or_already_read(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(k, "LANE", Path(d)):
            with self.assertRaisesRegex(SystemExit, "not frozen"): k.read()
            (Path(d) / "results").mkdir(); (Path(d) / "results/read.txt").write_text("x")
            with self.assertRaisesRegex(SystemExit, "already read"): k.read()

    def test_the_days_and_the_coins(self): self.assertEqual((k.DAYS[0], k.DAYS[-1], len(k.DAYS), len(k.jobs(k.DAYS))), ("2026-10-01", "2026-12-27", 88, 528)); self.assertEqual(sorted(k.COINS), ["BNB", "HYPE", "PAXG", "SOL", "XRP", "ZEC"])


if __name__ == "__main__": unittest.main()
