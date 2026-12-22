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

    def test_exit_five_minutes_after_the_hour_and_up_to_a_day_later(self):
        m = bars({8: (97, 100), 30: (98, 100), 63: (99, 100), 66: (100, 100), 70: (1, 100)})
        self.assertEqual(r.leave(m, T + 60 * M, 0), 3)
        self.assertEqual(r.leave(bars({8: (97, 100), 60 + 1440: (99, 100)}), T + 60 * M, 0), 1)
        self.assertIsNone(r.leave(bars({8: (97, 100), 60 + 1441: (99, 100)}), T + 60 * M, 0))
        self.assertIsNone(r.leave(m.iloc[:3], T + 60 * M, 0))
        self.assertIsNone(r.leave(bars({66: (97, 100)}), T + 60 * M, 0))                 # never the entry minute itself

    def test_a_venue_is_silent_when_its_next_day_is_empty(self):
        v = np.ones(60)
        w = v.copy()
        w[11:35] = 0
        self.assertTrue(r.silent(((0, v), (0, w)), 10))
        self.assertTrue(r.silent(((0, w), (0, v)), 10))
        w[34] = 1
        self.assertFalse(r.silent(((0, v), (0, w)), 10))
        w[34], w[10], w[35] = 0, 1, 1
        self.assertTrue(r.silent(((0, v), (0, w)), 10))

    def test_unit_step(self):
        self.assertTrue(r.unit_step(np.log(10) + 0.04))
        self.assertTrue(r.unit_step(-np.log(1000) - 0.04))
        self.assertFalse(r.unit_step(0.01))
        self.assertFalse(r.unit_step(np.log(10) + 0.06))

    def test_calm_is_the_last_known_rate_per_eight_hours(self):
        d = pd.DataFrame({"t": [T - 8 * H, T - 4 * H, T, T + 4 * H], "rate": [0.0, 0.0, -0.001, 0.5]})
        self.assertAlmostEqual(r.last_rate(d, T), 0.002)
        self.assertEqual(r.last_rate(d.iloc[:1], T), np.inf)

    def test_one_trade_by_hand_both_sides(self):
        e, q = 999, 1000                                         # hours that close at T and one hour later
        rows = {-10: (50.0, 100.0), 6: (97.0, 100.0), 7: (96.0, 100.0), 30: (98.0, 101.0), 66: (102.0, 101.0)}
        f = {"A": pd.DataFrame({"t": [T, T + 7 * M, T + 30 * M, T + 66 * M, T + 90 * M], "rate": [1.0, 1.0, -0.002, -0.001, 1.0]}),
             "B": pd.DataFrame({"t": [T + 30 * M], "rate": [0.004]})}
        m = bars(rows)
        half = lambda s: m[[f"{k}_{s}" for k in ("close", "v", "high", "low")]].set_axis(["close", "v", "high", "low"], axis=1)  # noqa: E731
        live = {"X": ((0, np.ones(2000)), (0, np.ones(2000)))}
        with mock.patch.object(r, "frame", lambda v, s, a, b: half(s.lower())), \
                mock.patch.object(r, "rates", lambda v, s, a, b: f[s][f[s].t <= b]):
            x = r.trade(NS(coin="X", e=e, q=q, sign=-1.0, med=0.0), {"X": ("A", "B")}, "gate", live)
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
            y = r.trade(NS(coin="X", e=e, q=q, sign=1.0, med=0.0), {"X": ("A", "B")}, "gate", live)
        self.assertAlmostEqual(y["price_bp"], x["price_bp"])
        self.assertAlmostEqual(y["worst_bp"], x["worst_bp"])
        self.assertAlmostEqual(y["leg_low"], x["leg_low"])


    def one(self, a, b, live, sign=-1.0):
        """a, b: {minute after T: price}; exit planned one hour after the decision."""
        def half(v, s, t0, t1):
            d = pd.DataFrame([{"t": T + (k - 1) * M, "close": p, "v": 1.0, "high": p, "low": p} for k, p in {"A": a, "B": b}[s].items()])
            return d.set_index("t")
        with mock.patch.object(r, "frame", half), mock.patch.object(r, "rates", lambda *z: pd.DataFrame({"t": [], "rate": []})):
            return r.trade(NS(coin="X", e=999, q=1000, sign=sign, med=0.0), {"X": ("A", "B")}, "gate", {"X": live})

    def test_a_halted_leg_keeps_its_last_print_while_the_other_moves(self):
        up, stop = np.ones(2000), np.ones(2000)
        stop[1001:1025] = 0
        a = {-5: 90.0, 6: 90.0, 7: 90.0, 20: 95.0}                                       # bought at 90, last print 95, then nothing
        b = {-5: 100.0, 6: 100.0, 7: 100.0, 20: 95.0, 80: 130.0, 95: 200.0}              # sold at 100, still trades
        x = self.one(a, b, ((0, stop), (0, up)))
        self.assertTrue(x["halted"])
        self.assertAlmostEqual(x["price_bp"], (95 / 90 - 1 + 1 - 130 / 100) * 1e4)       # not the 95 against 95 of minute 20
        self.assertAlmostEqual(x["hours"], (90 - 7) / 60)
        self.assertAlmostEqual(self.one(a, b | {80: 60.0}, ((0, stop), (0, up)))["price_bp"], (95 / 90 - 1 + 1 - 95 / 100) * 1e4)
        self.assertTrue(self.one({-5: 90.0, 6: 90.0, 7: 90.0}, b, ((0, stop), (0, up)))["halted"])  # stopped right after the entry

    def test_missing_minutes_are_a_hole_not_a_halt(self):
        up = (0, np.ones(2000))
        a, b = {-5: 90.0, 6: 90.0, 7: 90.0}, {-5: 100.0, 6: 100.0, 7: 100.0, 80: 130.0}
        self.assertEqual(self.one(a, b, (up, up)), "hole")
        self.assertEqual(self.one({6: 90.0, 7: 90.0, 66: 95.0}, b | {66: 95.0}, (up, up)), "hole")      # nothing before the decision
        seen = []
        with mock.patch.object(r, "frame", lambda v, s, t0, t1: seen.append((t0, t1)) or pd.DataFrame({"t": []})):
            r.trade(NS(coin="X", e=999, q=1000, sign=1.0, med=0.0), {"X": ("A", "B")}, "gate", {})
        self.assertEqual(seen[0], (T - H, T + H + 1440 * M))                                    # the day before is read at midnight
        self.assertEqual(self.one({-5: 90.0, 6: 99.5, 7: 99.5}, b, (up, up)), "no order")
        x = self.one(a | {64: 1.0, 70: 99.0}, b, (up, up))                                  # both trade, never together
        self.assertAlmostEqual(x["price_bp"], (99 / 90 - 1 + 1 - 130 / 100) * 1e4)
        self.assertAlmostEqual(x["hours"], (80 - 7) / 60)
        self.assertFalse(x["halted"])

    def test_a_unit_change_inside_the_hold_is_not_a_profit(self):
        up = (0, np.ones(2000))
        self.assertEqual(self.one({-5: 90.0, 6: 90.0, 7: 90.0, 66: 990.0}, {-5: 100.0, 6: 100.0, 7: 100.0, 66: 99.0}, (up, up)), "unit")


class Decision(unittest.TestCase):
    def rows(self, price=400.0, worst=300.0, halted=0, n=20):
        w = 50 * np.sin(np.arange(n))
        return pd.DataFrame({"price_bp": price + w, "worst_bp": worst + w, "fund_bp": 0.0, "halted": np.arange(n) < halted,
                             "day": np.arange(n)})

    def test_a_pass_must_hold_at_the_worst_prices_and_under_stress(self):
        self.assertEqual(r.verdict(self.rows())["verdict"], "PASS")
        self.assertEqual(r.verdict(self.rows(worst=120))["verdict"], "NULL")               # 92 after 28 of costs
        self.assertEqual(r.verdict(self.rows(worst=135))["verdict"], "PASS")
        self.assertEqual(r.verdict(self.rows(halted=1))["verdict"], "PASS")                 # 316 − 5000/20 = 66
        self.assertEqual(r.verdict(self.rows(halted=2))["verdict"], "NULL")
        self.assertAlmostEqual(r.verdict(self.rows(halted=1))["stressed_mean_3x"], self.rows().price_bp.mean() - 84 - 250)
        self.assertEqual(r.verdict(self.rows(), holes=2)["verdict"], "PASS")
        self.assertEqual(r.verdict(self.rows(), holes=3)["verdict"], "INCOMPLETE")
        self.assertEqual(r.verdict(self.rows(price=-300, worst=-400))["verdict"], "HARM")

    def test_the_book_drops_other_contracts_and_the_last_days_and_counts_them(self):
        n = (r.cb.END - r.cb.START) // H
        ev = pd.DataFrame({"coin": list("ABCDEF"), "e": 1000, "q": [1001, 1001, 1001, n - 10, 1001, 1001], "sign": 1.0,
                           "signal_bp": 900.0, "still_bp": [300.0, 300, 7000, 300, 300, 300], "hourly_bp": 0.0})
        t = {"price_bp": 1.0, "worst_bp": 1.0, "fund_bp": 0.0}
        with mock.patch.object(r, "series", lambda *a: dict.fromkeys("ABCDEF")), mock.patch.object(r.cf, "events", lambda s: ev), \
                mock.patch.object(r, "usual", lambda s, e: np.array([0, 0.3, 0, 0, 0, 0.0])), \
                mock.patch.object(r, "calm", lambda x, *a: 0.01 if x.coin == "E" else 0.0), \
                mock.patch.object(r, "trade", lambda x, *a: t if x.coin == "A" else "hole"):
            d, info = r.book({}, "gate")
        self.assertEqual(d.coin.tolist(), ["A"])
        self.assertEqual([info[k] for k in ("events", "dropped_not_the_same_price", "dropped_gap_of_two_or_more", "dropped_last_days",
                                            "dropped_funding_not_calm", "no_trade_hole", "no_trade_unit")], [6, 1, 1, 1, 1, 1, 0])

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

    def test_a_download_that_fails_leaves_no_attempt(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(r, "OUT", Path(t) / "o"), mock.patch.dict(r.cb.DIRS), \
                mock.patch.object(r, "book", mock.Mock(side_effect=RuntimeError("404"))):
            with self.assertRaises(RuntimeError):
                r.run()
            self.assertEqual(list(r.OUT.iterdir()), [])

    def test_fresh_coins_are_not_in_the_seen_list(self):
        n, seen = r.fresh(), set(pd.read_csv(r.cb.SYMBOLS, dtype=str).binance)
        self.assertEqual(len(n), 659)
        self.assertFalse(seen & {a for a, _ in n.values()})


if __name__ == "__main__":
    unittest.main()
