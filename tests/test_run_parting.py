import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import run_parting as r  # noqa: E402

M, H, T = r.cf.M, r.cb.H, r.cb.START + 1000 * r.cb.H


def bars(rows, t=T):
    """rows: {minute that ends k minutes after t: (price A, price B)}; highs 1% above, lows 1% below."""
    d = pd.DataFrame([{"t": t + (k - 1) * M, "close_a": a, "close_b": b, "v_a": 10.0, "v_b": 5.0, "high_a": a * 1.01,
                       "low_a": a * 0.99, "high_b": b * 1.01, "low_b": b * 0.99} for k, (a, b) in rows.items()])
    return d.set_index("t")


class Fills(unittest.TestCase):
    def test_the_order_needs_the_gap_and_fills_a_minute_later(self):
        m = bars({3: (90, 100), 5: (99, 100), 8: (97, 100), 11: (98.5, 100), 20: (90, 100)})
        k = r.enter(m, -1, 0.0, T)
        self.assertEqual(k, 3)                                   # seen at minute 8 (3%), filled at the next common minute, 11
        self.assertIsNone(r.enter(m, 1, 0.0, T))                 # the other side has no gap
        self.assertIsNone(r.enter(bars({3: (90, 100), 31: (90, 100), 32: (90, 100)}), -1, 0.0, T))
        self.assertIsNone(r.enter(bars({8: (90, 100)}), -1, 0.0, T))
        self.assertIsNone(r.enter(bars({8: (90, 100), 39: (90, 100)}), -1, 0.0, T))
        self.assertIsNone(r.enter(m, -1, np.log(0.97), T + 10 * M))      # the usual gap is not a parting
        n = bars({8: (87, 100), 9: (87, 100)})
        self.assertEqual(r.enter(n, -1, np.log(0.9), T), 1)              # 87 against a usual 90
        self.assertIsNone(r.enter(n, -1, np.log(0.88), T))

    def test_exit_five_minutes_after_the_hour_or_the_last_common_minute(self):
        m = bars({8: (97, 100), 30: (98, 100), 63: (99, 100), 66: (100, 100), 70: (1, 100)})
        self.assertEqual(r.leave(m, T + 60 * M, 0), 3)
        self.assertEqual(r.leave(m.iloc[:3], T + 60 * M, 0), 2)

    def test_calm_is_the_last_known_rate_per_eight_hours(self):
        d = pd.DataFrame({"t": [T - 8 * H, T - 4 * H, T, T + 4 * H], "rate": [0.0, 0.0, -0.001, 0.5]})
        self.assertAlmostEqual(r.last_rate(d, T), 0.002)
        self.assertEqual(r.last_rate(d.iloc[:1], T), np.inf)

    def test_one_trade_by_hand_both_sides(self):
        e, q = 999, 1000                                         # hours that close at T and one hour later
        rows = {6: (97.0, 100.0), 7: (96.0, 100.0), 30: (98.0, 101.0), 66: (102.0, 101.0)}
        f = {"A": pd.DataFrame({"t": [T, T + 7 * M, T + 30 * M, T + 66 * M, T + 90 * M], "rate": [1.0, 1.0, -0.002, -0.001, 1.0]}),
             "B": pd.DataFrame({"t": [T + 30 * M], "rate": [0.004]})}
        m = bars(rows)
        half = lambda s: m[[f"{k}_{s}" for k in ("close", "v", "high", "low")]].set_axis(["close", "v", "high", "low"], axis=1)  # noqa: E731
        with mock.patch.object(r, "frame", lambda v, s, a, b: half(s.lower())), \
                mock.patch.object(r, "rates", lambda v, s, a, b: f[s][f[s].t <= b]):
            x = r.trade(NS(coin="X", e=e, q=q, sign=-1.0, med=0.0), {"X": ("A", "B")}, "gate")
        self.assertAlmostEqual(x["price_bp"], (102 / 96 - 1 + 1 - 101 / 100) * 1e4)        # long A, short B
        self.assertAlmostEqual(x["worst_bp"], (102 * .99 / (96 * 1.01) - 1 + 1 - 101 * 1.01 / 99) * 1e4)
        self.assertAlmostEqual(x["fund_bp"], (0.003 + 0.004) * 1e4)                       # A pays its longs, B its shorts
        self.assertAlmostEqual(x["leg_low"], -0.01)
        self.assertEqual((x["in_min"], x["hours"]), (7, 59 / 60))
        self.assertAlmostEqual(x["gap_in_bp"], -np.log(0.96) * 1e4)
        flip = bars({k: (b, a) for k, (a, b) in rows.items()})
        m = flip
        with mock.patch.object(r, "frame", lambda v, s, a, b: half({"A": "a", "B": "b"}[s])), \
                mock.patch.object(r, "rates", lambda v, s, a, b: f[s] * 0):
            y = r.trade(NS(coin="X", e=e, q=q, sign=1.0, med=0.0), {"X": ("A", "B")}, "gate")
        self.assertAlmostEqual(y["price_bp"], x["price_bp"])
        self.assertAlmostEqual(y["worst_bp"], x["worst_bp"])
        self.assertAlmostEqual(y["leg_low"], x["leg_low"])


class Decision(unittest.TestCase):
    def go(self, mean, n=60, k=3, wiggle=50):
        day = np.repeat(pd.date_range("2025-01-01", periods=n // k), k)
        return r.decide(mean + wiggle * np.sin(np.arange(n) // k), day)

    def test_verdicts(self):
        self.assertEqual(self.go(300)["verdict"], "PASS")
        self.assertEqual(self.go(80)["verdict"], "NULL")                       # significant but under the margin
        self.assertEqual(self.go(-300)["verdict"], "HARM")
        self.assertEqual(self.go(300, n=27)["verdict"], "INCOMPLETE")          # nine days
        self.assertAlmostEqual(self.go(300)["crit"], 2.093, places=3)          # Student, 19 degrees of freedom
        x = self.go(-30, wiggle=60)
        self.assertTrue(-4.5 < x["t"] < -x["crit"], x)
        self.assertEqual((x["verdict"], x["days"]), ("HARM", 20))

    def test_a_day_counts_once_by_hand(self):
        day = np.array(list("aaaabcdefghi") + ["j"])
        x = r.decide([100.0, 300, 100, 300] + [0.0] * 8 + [100.0], day)
        u = np.array([200.0] + [0] * 8 + [100])
        self.assertAlmostEqual(x["mean"], 30)
        self.assertAlmostEqual(x["t"], 30 / (u.std(ddof=1) / 10 ** 0.5))
        self.assertAlmostEqual(x["without_best_day"], 100 / 9)

    def test_a_result_carried_by_one_day_does_not_pass(self):
        with mock.patch.object(r, "student", NS(ppf=lambda *a: 0.5)):
            self.assertEqual(r.decide([5000.0] + [-1.0] * 19, np.arange(20))["verdict"], "NULL")

    def test_slots_by_hand(self):
        w = pd.Timestamp("2025-01-01")
        d = pd.DataFrame({"when": [w] * 6 + [w + pd.Timedelta(hours=3)], "still_bp": [1, 6, 5, 4, 3, 2, 9], "hours": 2.0,
                          "in_min": 6.0})
        x = r.slots(d, pd.Series([1000.0, 10, 10, 10, 10, 10, 50]))
        self.assertEqual(x["trades"], 6)                                      # the narrowest finds no place, the later one does
        self.assertAlmostEqual(x["best_day_bp"], 100 / 10)

    def test_units(self):
        self.assertEqual(r.same_asset(np.array([0.01, np.log(1000) + 0.04, 0.2, -np.log(10)])).tolist(), [True, True, False, True])

    def test_second_run_refused(self):
        d = pd.DataFrame({"x": [1]})
        with tempfile.TemporaryDirectory() as t, mock.patch.object(r, "OUT", Path(t) / "o"), mock.patch.dict(r.cb.DIRS), \
                mock.patch.object(r, "book", lambda *a: (d, {})), mock.patch.object(r, "report", lambda *a: {"verdict": "NULL"}), \
                contextlib.redirect_stdout(io.StringIO()):
            r.run()
            self.assertEqual(json.loads((r.OUT / "decision.json").read_text())["verdict"], "NULL")
            with self.assertRaises(SystemExit):
                r.run()

    def test_fresh_coins_are_not_in_the_seen_list(self):
        n, seen = r.fresh(), set(pd.read_csv(r.cb.SYMBOLS, dtype=str).binance)
        self.assertEqual(len(n), 659)
        self.assertFalse(seen & {a for a, _ in n.values()})


if __name__ == "__main__":
    unittest.main()
