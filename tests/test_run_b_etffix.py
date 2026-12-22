"""R651 runner: New York clock across daylight saving, the NYSE calendar, the sign rules, costs, the decision and the
holdout guard, on synthetic prices only (never the lane's data)."""
import io
import json
import math
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from scripts import run_b_etffix as r


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)


def series(points):
    """P from {tau_ms: price}: the bar opening at tau - 1 min closes at price."""
    t = np.array(sorted(points), dtype=np.int64)
    return t - r.MIN, np.array([points[k] for k in sorted(points)], dtype=float)


class Clock(unittest.TestCase):
    def test_march_dst_switch(self):
        # 2024-03-10 is the switch: Friday 03-08 is EST (UTC-5), Monday 03-11 is EDT (UTC-4)
        self.assertEqual(utc(r.ny_ms(date(2024, 3, 8), 15, 0)).hour, 20)
        self.assertEqual(utc(r.ny_ms(date(2024, 3, 11), 15, 0)).hour, 19)
        self.assertEqual(utc(r.ny_ms(date(2024, 3, 11), 16, 0)).hour, 20)

    def test_november_dst_switch(self):
        # 2024-11-03 is the switch back: Friday 11-01 EDT, Monday 11-04 EST
        self.assertEqual(utc(r.ny_ms(date(2024, 11, 1), 15, 0)).hour, 19)
        self.assertEqual(utc(r.ny_ms(date(2024, 11, 4), 15, 0)).hour, 20)
        self.assertEqual(utc(r.ny_ms(date(2024, 11, 4), 17, 0)).hour, 22)


class Calendar(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(r.day_class(date(2024, 3, 29)), "holiday")      # Good Friday
        self.assertEqual(r.day_class(date(2025, 1, 9)), "holiday")       # National Day of Mourning
        self.assertEqual(r.day_class(date(2024, 11, 29)), "early")
        self.assertEqual(r.day_class(date(2024, 11, 30)), "weekend")
        self.assertEqual(r.day_class(date(2024, 11, 27)), "trading")

    def test_holidays_and_early_closes_leave_the_scored_set(self):
        s = r.day_sets("dev", "BTC")
        trade = set(s["trade"])
        for d in (date(2024, 3, 29), date(2025, 1, 9), date(2024, 12, 25), date(2024, 12, 24), date(2025, 7, 3)):
            self.assertNotIn(d, trade)
        self.assertIn(date(2025, 1, 9), s["p1"])
        self.assertIn(date(2024, 12, 24), s["early"])
        self.assertFalse(trade & set(s["p1"]) or trade & set(s["p2"]) or trade & set(s["early"]))
        self.assertEqual(min(trade), date(2024, 1, 11))
        self.assertEqual(max(trade), date(2026, 9, 30))
        self.assertEqual(max(s["p2"]), date(2024, 1, 10))
        self.assertEqual(min(r.day_sets("dev", "ETH")["trade"]), date(2024, 7, 23))

    def test_matches_the_lab_calendar_except_the_mourning_day(self):
        from lab.sessions import NYSEHolidays
        lab_h = {d.date() for d in NYSEHolidays().holidays("2023-01-01", "2026-12-31")}
        weekday_lab = {d for d in lab_h if d.weekday() < 5}
        self.assertEqual(set(r.HOLIDAYS) - weekday_lab, {date(2025, 1, 9)})
        self.assertEqual(weekday_lab - set(r.HOLIDAYS), set())

    def test_trading_day_counts_per_year(self):
        n = {y: sum(1 for d in r.days_between(date(y, 1, 1), date(y, 12, 31)) if r.day_class(d) in ("trading", "early"))
             for y in (2023, 2024, 2025, 2026)}
        self.assertEqual(n, {2023: 250, 2024: 252, 2025: 250, 2026: 251})


class Rule(unittest.TestCase):
    D = date(2025, 3, 12)

    def prices(self, prev16, p1459, p15, p1559, p16, p17):
        d, prev = self.D, self.D - timedelta(1)
        return series({r.ny_ms(prev, 16, 0): prev16, r.ny_ms(d, 14, 59): p1459, r.ny_ms(d, 15, 0): p15,
                       r.ny_ms(d, 15, 59): p1559, r.ny_ms(d, 16, 0): p16, r.ny_ms(d, 17, 0): p17})

    def test_chase_follows_the_move_since_the_previous_16(self):
        P = self.prices(100, 101, 101, 102, 102, 101)
        s, g, sig = r.cell_trade(P, self.D, "fix_chase")
        self.assertEqual(s, 1)
        self.assertAlmostEqual(g, 1e4 * math.log(102 / 101))
        self.assertAlmostEqual(sig, 1e4 * math.log(101 / 100))
        P = self.prices(100, 99, 99.5, 99, 99, 99)
        s, g, _ = r.cell_trade(P, self.D, "fix_chase")
        self.assertEqual(s, -1)
        self.assertAlmostEqual(g, -1e4 * math.log(99 / 99.5))

    def test_signal_ends_a_minute_before_the_entry(self):
        # the 15:00 price moves against the 14:59 signal; the side follows 14:59
        P = self.prices(100, 100.5, 99, 99, 99, 99)
        self.assertEqual(r.cell_trade(P, self.D, "fix_chase")[0], 1)

    def test_post_reversal_and_long(self):
        P = self.prices(100, 100, 100, 101, 101.5, 101)
        s, g, _ = r.cell_trade(P, self.D, "post_rev")
        self.assertEqual(s, -1)
        self.assertAlmostEqual(g, -1e4 * math.log(101 / 101.5))
        s, g, _ = r.cell_trade(P, self.D, "fix_long")
        self.assertEqual(s, 1)
        self.assertAlmostEqual(g, 1e4 * math.log(101.5 / 100))

    def test_flat_signal_and_missing_price(self):
        P = self.prices(100, 100, 100, 100, 100, 100)
        self.assertEqual(r.cell_trade(P, self.D, "fix_chase")[0], 0)
        t, c = self.prices(100, 101, 101, 102, 102, 101)
        P = (t[1:], c[1:])                               # the previous 16:00 bar is missing: no carry-forward
        self.assertIsNone(r.cell_trade(P, self.D, "fix_chase"))

    def test_costs(self):
        self.assertEqual(r.COST1X, {"taker": 11.0, "maker": 4.0})
        self.assertEqual([r.net(10.0, "taker", k) for k in r.MULTS], [-1.0, -12.0, -23.0])
        self.assertEqual([r.net(10.0, "maker", k) for k in r.MULTS], [6.0, 2.0, -2.0])


class Data(unittest.TestCase):
    def _zip(self, folder, name, lines):
        p = Path(folder) / name
        with zipfile.ZipFile(p, "w") as z:
            z.writestr(name.replace(".zip", ".csv"), "\n".join(lines) + "\n")
        return p

    def test_header_and_microseconds(self):
        row = "{t},1,1,1,{c},1,0,1,{n},0,0,0"
        with tempfile.TemporaryDirectory() as tmp:
            a = self._zip(tmp, "a.zip", [",".join(r.COLS), row.format(t=1735689600000, c=5, n=3)])
            b = self._zip(tmp, "b.zip", [row.format(t=1735689660000000, c=6, n=0)])
            ta, ca, na = r.read_zip(a)
            tb, cb, nb = r.read_zip(b)
        self.assertEqual(list(ta), [1735689600000])
        self.assertEqual(list(tb), [1735689660000])
        self.assertEqual((ca[0], na[0], nb[0]), (5.0, 3, 0))

    def test_price_lookup_exact_bar_only(self):
        P = (np.array([0, 2 * r.MIN], dtype=np.int64), np.array([1.0, 3.0]))
        self.assertEqual(r.price(P, r.MIN), 1.0)
        self.assertIsNone(r.price(P, 2 * r.MIN))
        self.assertEqual(r.price(P, 3 * r.MIN), 3.0)


class Guard(unittest.TestCase):
    def test_days(self):
        r.guard("dev", date(2026, 9, 30))
        r.guard("holdout", date(2026, 10, 1))
        with self.assertRaises(r.SealedError):
            r.guard("dev", date(2026, 10, 1))
        with self.assertRaises(r.SealedError):
            r.guard("dev", date(2022, 12, 30))
        with self.assertRaises(r.SealedError):
            r.guard("holdout", date(2026, 9, 30))

    def test_files(self):
        dev = r.periods("dev")
        self.assertEqual((dev[0], dev[-1]), ("2023-01", "2026-09"))
        self.assertFalse([p for p in dev if p >= "2026-10"])
        hold = r.periods("holdout")
        self.assertEqual((hold[0], hold[-1]), ("2026-09", "2026-12-20"))
        self.assertTrue(all(d <= r.HOLD_END for s in r.day_sets("holdout", "BTC").values() for d in s))

    def test_holdout_refuses_without_a_passed_dev_verdict(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("lab.prereg.verify"), \
                mock.patch.object(r, "check_hashes"), mock.patch.object(r, "RES", Path(tmp)), \
                mock.patch.object(r, "run_stage", side_effect=AssertionError("read")):
            with self.assertRaises(SystemExit):
                r.main(["holdout"])
            (Path(tmp) / "dev_verdict.json").write_text(json.dumps({"gate0_pass": False}))
            with self.assertRaises(SystemExit):
                r.main(["holdout"])

    def test_dev_refuses_twice(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("lab.prereg.verify"), \
                mock.patch.object(r, "check_hashes"), mock.patch.object(r, "RES", Path(tmp)), \
                mock.patch.object(r, "run_stage", side_effect=AssertionError("read")):
            (Path(tmp) / "dev_verdict.json").write_text("{}")
            with self.assertRaises(SystemExit):
                r.main(["dev"])


class Decision(unittest.TestCase):
    def frame(self, gross_trade, gross_p1, gross_p2):
        rows = []
        for s, g in (("trade", gross_trade), ("p1", gross_p1), ("p2", gross_p2)):
            for i, x in enumerate(g):
                d = (date(2024, 1, 11) + timedelta(i)).isoformat() if s != "p2" else \
                    (date(2023, 1, 3) + timedelta(i)).isoformat()
                for coin in r.COINS:
                    for cell in r.CELLS:
                        rows.append({"market": "um", "coin": coin, "cell": cell, "set": s, "day": d,
                                     "status": "trade", "side": 1, "gross_bp": x, "signal_bp": 1.0})
        return pd.DataFrame(rows)

    def test_planted_edge_passes_and_noise_fails(self):
        rng = np.random.default_rng(0)
        df = self.frame(40 + rng.normal(0, 30, 400), rng.normal(0, 30, 300), rng.normal(0, 30, 300))
        sc = r.score(df, "dev")
        checks, ok = r.gate0(sc["primary"])
        self.assertTrue(ok, checks)
        self.assertEqual(r.verdict(checks, ok), "DEV_PASS_HOLDOUT_PENDING")
        self.assertAlmostEqual(sc["primary"]["trade_taker2x"], sc["primary"]["trade_gross"] - 22.0)
        self.assertAlmostEqual(sc["primary"]["trade_maker3x"], sc["primary"]["trade_gross"] - 12.0)
        df = self.frame(rng.normal(0, 30, 400), rng.normal(0, 30, 300), rng.normal(0, 30, 300))
        checks, ok = r.gate0(r.score(df, "dev")["primary"])
        self.assertFalse(ok)
        self.assertEqual(r.verdict(checks, ok), "NULL")

    def test_effect_also_on_placebo_fails_the_difference(self):
        rng = np.random.default_rng(1)
        df = self.frame(40 + rng.normal(0, 30, 400), 40 + rng.normal(0, 30, 300), rng.normal(0, 30, 300))
        checks, ok = r.gate0(r.score(df, "dev")["primary"])
        self.assertFalse(checks["diff_p1_t_ge_1_65"])
        self.assertFalse(ok)

    def test_insufficient_and_holdout_verdicts(self):
        rng = np.random.default_rng(2)
        df = self.frame(40 + rng.normal(0, 30, 100), rng.normal(0, 30, 100), rng.normal(0, 30, 100))
        checks, ok = r.gate0(r.score(df, "dev")["primary"])
        self.assertEqual(r.verdict(checks, ok), "INSUFFICIENT")
        full = {k: True for k in checks}
        self.assertEqual(r.verdict(full, True, {"a": True, "b": False}), "DEV_ONLY")
        self.assertEqual(r.verdict(full, True, {"a": True, "b": True}), "PASS")

    def test_halves_are_in_day_order(self):
        x = pd.DataFrame({"day": [(date(2024, 2, 1) + timedelta(i)).isoformat() for i in range(10)],
                          "gross_bp": [30.0] * 5 + [0.0] * 5})
        st = r.cell_stats(x)
        self.assertAlmostEqual(st["taker2x_half1"], 8.0)
        self.assertAlmostEqual(st["taker2x_half2"], -22.0)


if __name__ == "__main__":
    unittest.main()
