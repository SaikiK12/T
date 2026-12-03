import csv
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from scripts import forward_passive_kraken as FP
from scripts import run_maker_fwd_exec as Z

T0 = 1_800_000_000_000
TP = 1_760_000_000_000                 # a past instant for run(), which refuses a future asof


def snap(side="buy", walk="10.0"):
    return {"snap_ms": T0, "mid": 100.0, "side": side, "bid": 99.9, "ask": 100.1, "walk_1000_bp": walk}


MARKS = pd.DataFrame({"t": [T0, T0 + FP.H_MS, T0 + 6 * FP.H_MS], "open": [100.0, 100.4, 100.8]})


class TestMakerFwdExec(unittest.TestCase):
    def test_fill_strict_and_window(self):
        px = [(T0, 99.0, 0.0), (T0 + 1000, 99.9, 0.0)]          # at the snapshot instant; at the limit
        f, p, t = Z.evaluate_exec(snap(), px, MARKS, 1)
        self.assertFalse(f)
        self.assertAlmostEqual(t, 10.0 + FP.TAKER_BP)
        self.assertAlmostEqual(p, (100.4 / 100 - 1) * 1e4 + t)
        f, p, _ = Z.evaluate_exec(snap(), px + [(T0 + FP.H_MS, 99.8, 0.0)], MARKS, 1)   # at t + H: inside
        self.assertTrue(f)
        self.assertAlmostEqual(p, (99.9 / 100 - 1) * 1e4 + FP.MAKER_BP)
        f, _, _ = Z.evaluate_exec(snap(), px + [(T0 + FP.H_MS + 1, 99.8, 0.0)], MARKS, 1)
        self.assertFalse(f)

    def test_sell_and_default_walk(self):
        f, p, t = Z.evaluate_exec(snap("sell", ""), [(T0 + 5, 100.2, 0.0)], MARKS, 6)
        self.assertTrue(f)
        self.assertAlmostEqual(t, 21.0)
        self.assertAlmostEqual(p, -(100.1 / 100 - 1) * 1e4 + FP.MAKER_BP)

    def test_matches_r514_without_artifact(self):
        # a candle stream whose only through price is a carried open: R514 fills, executions do not
        tr = pd.DataFrame({"t": [T0 - 600_000, T0 - (T0 % FP.M5_MS) + FP.M5_MS],
                           "low": [99.5, 99.5], "high": [99.5, 100.0], "open": [99.5, 99.5], "volume": [1.0, 1.0]})
        f514, _, _ = FP.evaluate_one(snap(), tr, MARKS, 1)
        fx, _, _ = Z.evaluate_exec(snap(), [(T0 + 400_000, 99.95, 0.0)], MARKS, 1)
        self.assertTrue(f514)
        self.assertFalse(fx)

    def test_decide(self):
        rows = []
        for d in range(35):
            for k in range(3):
                rows.append({"snap_ms": T0 + d * 86_400_000, "h": 1, "late": "false", "filled": "true",
                             "saving_bp": 3.0 + (k - 1) * 0.5 + (d % 4) * 0.1})
        r = Z.decide(pd.DataFrame(rows))
        self.assertEqual(r["verdict"], "PASS")
        neg = pd.DataFrame(rows).assign(saving_bp=lambda x: -x.saving_bp)
        self.assertEqual(Z.decide(neg)["verdict"], "FAIL")
        self.assertEqual(Z.decide(pd.DataFrame(rows[:30]))["verdict"], "RUNNING")


def write_journal(folder, days, symbol="PF_TESTUSD"):
    """Synthetic R514 journal: one on-time buy snapshot a day, and R514-style evaluations (candle fills true)."""
    folder.mkdir(parents=True)
    snaps, evs = [], []
    for d in range(days):
        t0 = TP + d * 86_400_000
        snaps.append({"lane": "R509", "run": f"r{d}", "day": str(d), "book": "b", "action": "enter", "coin": "TEST",
                      "symbol": symbol, "side": "buy", "ticket_ms": t0, "snap_ms": t0, "late": "false", "bid": 99.9,
                      "ask": 100.1, "mid": 100.0, "walk_1000_bp": "10.0"})
        for h in (1, 6):
            evs.append({"lane": "R509", "run": f"r{d}", "day": str(d), "action": "enter", "coin": "TEST",
                        "symbol": symbol, "side": "buy", "late": "false", "snap_ms": t0, "h": h, "filled": "true",
                        "passive_bp": "-8", "taker_bp": "15", "saving_bp": "23", "eval_utc": "x"})
    for name, rows, cols in (("snapshots.csv", snaps, FP.SNAP_COLS), ("evaluations.csv", evs, FP.EVAL_COLS)):
        with open(folder / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


class TestRun(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.lane, self.data, self.journal = self.tmp / "lane", self.tmp / "data", self.tmp / "journal"
        self.lane.mkdir()
        self.calls = []

    def page(self, sym, a, b, max_pages=0):
        self.calls.append(a)
        if (a - TP) // 86_400_000 == 3 and self.calls.count(a) < 9:
            raise RuntimeError("HTTP 429")                       # day 3 always fails within its tries
        d = (a - TP) // 86_400_000
        px = 99.8 if d % 2 else 99.95                            # odd days: a print through the bid
        return [{"uid": str(a), "event": {"Execution": {"execution": {"timestamp": a + 60_000, "price": px,
                                                                      "markPrice": 100.0}}}}], 1, False

    def charts(self, tick, sym, res, a, b):
        if (a - TP) // 86_400_000 == 5:
            return pd.DataFrame({"t": [], "open": []})          # day 5: no marks
        ts = list(range(a, b, 60_000))
        return pd.DataFrame({"t": ts, "open": [100.2] * len(ts)})

    def go(self, days, asof_days):
        write_journal(self.journal, days)
        asof = str(pd.Timestamp(TP + asof_days * 86_400_000, unit="ms").date())
        return Z.run(asof, lane=self.lane, journal=self.journal, data=self.data, page_fn=self.page,
                     charts_fn=self.charts, checks=False, pause=0)

    def test_refuses_early_and_writes_nothing(self):
        with self.assertRaises(SystemExit):
            self.go(20, 25)
        self.assertFalse((self.lane / "results" / "started.json").exists())

    def test_full_run(self):
        out = self.go(40, 45)
        self.assertEqual(out["bad_reasons"], {"fetch failed": 1, "marks missing": 1})
        self.assertFalse((self.data / f"PF_TESTUSD_{TP + 3 * 86_400_000}.json").exists())   # failure not cached
        a = out["agreement"]["1"]
        self.assertEqual(a["candle_fills_not_confirmed"], a["pairs"] - round(a["exec_fill_rate"] * a["pairs"]))
        self.assertEqual(out["sets"]["R514_only"], 4)            # days 3 and 5, both horizons
        self.assertIn(out["decided_h1"]["verdict"], ("PASS", "FAIL", "RUNNING"))
        with self.assertRaises(SystemExit):                      # read once
            Z.run("2030-01-01", lane=self.lane, journal=self.journal, data=self.data, page_fn=self.page,
                  charts_fn=self.charts, checks=False, pause=0)


if __name__ == "__main__":
    unittest.main()
